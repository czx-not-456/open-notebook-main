import operator
import re
from typing import Annotated, List

from ai_prompter import Prompter
from langchain_core.exceptions import OutputParserException
from langchain_core.output_parsers.pydantic import PydanticOutputParser
from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

from open_notebook.ai.provision import provision_langchain_model
from open_notebook.database.repository import ensure_record_id, repo_query
from open_notebook.domain.notebook import Notebook, vector_search
from open_notebook.exceptions import (
    ExternalServiceError,
    IncompleteGenerationError,
    InvalidInputError,
    OpenNotebookError,
)
from open_notebook.utils import clean_thinking_content
from open_notebook.utils.chunking import chunk_text
from open_notebook.utils.error_classifier import classify_error
from open_notebook.utils.text_utils import extract_text_content

# Output budget shared by the three Ask stages (strategy, per-search answers,
# final synthesis). Matches chat and transformations. The previous 2000 cap
# silently truncated answers in token-dense languages and left reasoning
# models with no budget for the visible answer after their thinking (#1221).
ASK_MAX_TOKENS = 8192


class SubGraphState(TypedDict):
    question: str
    term: str
    instructions: str
    results: dict
    answer: str
    ids: list  # Added for provide_answer function
    notebook_ids: list  # Notebook scope forwarded from ThreadState (#574, #87)


class Search(BaseModel):
    term: str
    instructions: str = Field(
        description="Tell the answeting LLM what information you need extracted from this search"
    )


class Strategy(BaseModel):
    reasoning: str
    searches: List[Search] = Field(
        default_factory=list,
        description="You can add up to five searches to this strategy",
    )


class ThreadState(TypedDict):
    question: str
    mode: str
    topic: str
    strategy: Strategy
    answers: Annotated[list, operator.add]
    final_answer: str
    # Optional notebook scope: when non-empty, every search the strategy fans
    # out runs only against sources/notes linked to these notebooks (#574, #87).
    notebook_ids: list
    comparison: list


class EvidenceField(BaseModel):
    value: str = "未在文献中报告"
    evidence: List[str] = Field(default_factory=list)
    source_id: str = ""
    chunk_id: str = ""
    verified: bool = False


class SourceComparison(BaseModel):
    research_problem: EvidenceField
    method: EvidenceField
    contribution: EvidenceField
    experiment: EvidenceField
    result: EvidenceField
    limitation: EvidenceField


COMPARISON_SOURCE_LIMIT = 6
COMPARISON_TEXT_LIMIT = 6500
NUMBER_PATTERN = re.compile(r"(?<![\w])-?\d[\d,]*(?:\.\d+)?%?")
ASPECT_TERMS = (
    ("research problem", "motivation", "abstract", "introduction"),
    ("method", "methodology", "proposed", "approach"),
    ("experiment", "evaluation", "dataset", "benchmark"),
    ("results", "performance", "ablation", "comparison"),
    ("limitation", "discussion", "future work", "conclusion"),
)
FIELD_ROLES = {
    "research_problem": {"opening", "problem"},
    "method": {"opening", "method"},
    "contribution": {"opening", "method"},
    "experiment": {"method", "experiment", "result"},
    "result": {"method", "experiment", "result"},
    "limitation": {"limitation", "tail"},
}
NEGATIVE_ATTRIBUTION_TERMS = (
    "othermethod",
    "priorwork",
    "relatedwork",
    "baseline",
    "incontrastto",
    "unlikeour",
)


def _render_chunks(chunks: list[dict]) -> str:
    return "\n\n[EXCERPT]\n".join(
        f"[CHUNK {chunk['id']} | {chunk['role']}]\n{chunk['content']}"
        for chunk in chunks
    )


async def source_evidence_chunks(
    source_id: str, full_text: str
) -> tuple[list[dict], bool]:
    """Select source-owned chunks with stable IDs and field-specific roles."""
    if len(full_text) <= COMPARISON_TEXT_LIMIT:
        return [
            {"id": f"{source_id}#full_text", "role": "full_text", "content": full_text}
        ], False
    records = await repo_query(
        "SELECT id, content, order FROM source_embedding WHERE source = $source ORDER BY order",
        {"source": ensure_record_id(source_id)},
    )
    chunks = [
        {
            "id": str(row.get("id") or f"{source_id}#chunk-{index}"),
            "content": row["content"],
        }
        for index, row in enumerate(records or [])
        if row.get("content")
    ]
    if not chunks:
        chunks = [
            {"id": f"{source_id}#chunk-{index}", "content": content}
            for index, content in enumerate(chunk_text(full_text))
        ]
    if chunks and re.sub(r"\s+", "", chunks[0]["content"][:200].lower()) == re.sub(
        r"\s+", "", full_text[:200].lower()
    ):
        opening = {**chunks[0], "role": "opening"}
    else:
        opening = {
            "id": f"{source_id}#opening",
            "role": "opening",
            "content": full_text[:1500],
        }
    selected = [opening]
    seen = {selected[0]["content"]}
    seen_ids = {selected[0]["id"]}
    budget = COMPARISON_TEXT_LIMIT - len(selected[0]["content"])
    for aspect_index, terms in enumerate(ASPECT_TERMS):
        if budget <= 0:
            break
        ranked = sorted(
            enumerate(chunks),
            key=lambda pair: (
                -sum(
                    re.sub(r"\s+", "", pair[1]["content"].lower()).count(
                        re.sub(r"\s+", "", term)
                    )
                    for term in terms
                ),
                pair[0] if aspect_index < 2 else -pair[0],
            ),
        )
        for _, chunk in ranked:
            if chunk["id"] in seen_ids:
                continue
            content = chunk["content"]
            normalized = re.sub(r"\s+", "", content.lower())
            if not any(re.sub(r"\s+", "", term) in normalized for term in terms):
                continue
            excerpt = content[: min(950, budget)]
            if excerpt and excerpt not in seen:
                selected.append(
                    {
                        **chunk,
                        "content": excerpt,
                        "role": (
                            "problem",
                            "method",
                            "experiment",
                            "result",
                            "limitation",
                        )[aspect_index],
                    }
                )
                seen.add(excerpt)
                seen_ids.add(chunk["id"])
                budget -= len(excerpt)
                break
    tail = full_text[-min(1000, budget) :] if budget > 0 else ""
    if tail and tail not in seen:
        selected.append({"id": f"{source_id}#tail", "role": "tail", "content": tail})
    return selected, True


async def source_evidence(source_id: str, full_text: str) -> tuple[str, bool]:
    chunks, truncated = await source_evidence_chunks(source_id, full_text)
    return _render_chunks(chunks), truncated


def verify_field(
    field: EvidenceField, source_id: str, chunks: list[dict], name: str
) -> dict:
    """Bind a claim to one source-owned quote and reject ambiguous attribution."""
    missing = EvidenceField(source_id=source_id).model_dump()
    if not field.value.strip() or field.value == "未在文献中报告":
        return missing
    if (
        field.source_id not in {source_id, source_id.removeprefix("source:")}
        or not field.evidence
    ):
        return missing
    if len(field.evidence) > 1:
        for quote_candidate in field.evidence:
            result = verify_field(
                field.model_copy(update={"evidence": [quote_candidate]}),
                source_id,
                chunks,
                name,
            )
            if result["verified"]:
                return result
        return missing
    quote = field.evidence[0].split("...")[0].split("…")[0].strip()
    quote = re.split(r"(?<=[a-z])\.\s*(?=[A-Z])", quote, maxsplit=1)[0]
    if len(quote) < 16 or quote.count(")") > quote.count("("):
        return missing
    if name == "limitation" and not any(
        marker in re.sub(r"\s+", "", quote.lower())
        for marker in (
            "limitation",
            "assum",
            "cannot",
            "challeng",
            "futurework",
            "depend",
            "require",
            "fail",
            "sensitive",
            "notperform",
        )
    ):
        return missing

    def normalize_with_positions(text: str) -> tuple[str, list[int]]:
        positions = [index for index, char in enumerate(text) if not char.isspace()]
        return "".join(text[index].lower() for index in positions), positions

    needle, _ = normalize_with_positions(quote)
    match = None
    for chunk in chunks:
        if chunk["role"] not in FIELD_ROLES[name] and chunk["role"] != "full_text":
            continue
        haystack, positions = normalize_with_positions(chunk["content"])
        offset = haystack.find(needle)
        if offset >= 0:
            match = (
                chunk,
                [(positions[offset], positions[offset + len(needle) - 1] + 1)],
            )
            break
        # Two-column OCR can interleave unrelated text inside a sentence.
        # Require two ordered exact anchors before accepting such a quote.
        anchors = [
            needle[index : index + 24] for index in range(0, len(needle) - 23, 8)
        ]
        found = []
        next_offset = 0
        for anchor in anchors:
            at = haystack.find(anchor, next_offset)
            if at >= 0:
                found.append((positions[at], positions[at + len(anchor) - 1] + 1))
                next_offset = at + len(anchor)
        if len(found) >= 2:
            match = (chunk, found)
            break
    if match is None:
        return missing
    chunk, spans = match
    own_experiment = name in {"experiment", "result"} and re.sub(
        r"\s+", "", quote.lower()
    ).startswith(("we", "our"))
    if any(
        any(
            marker
            in re.sub(
                r"\s+", "", chunk["content"][max(0, start - 80) : end + 20].lower()
            )
            for marker in NEGATIVE_ATTRIBUTION_TERMS
            if marker != "baseline" or not own_experiment
        )
        for start, end in spans
    ):
        return missing
    snippets = [chunk["content"][start:end].strip() for start, end in spans]
    actual = " … ".join(snippets)
    if any(
        number not in set(NUMBER_PATTERN.findall(actual))
        for number in NUMBER_PATTERN.findall(field.value)
    ):
        return missing
    return EvidenceField(
        value=actual,
        evidence=snippets,
        source_id=source_id,
        chunk_id=chunk["id"],
        verified=True,
    ).model_dump()


async def compare_sources(state: ThreadState, config: RunnableConfig) -> dict:
    """Read every linked source, because global top-k Ask search can omit papers."""
    try:
        notebook_ids = state.get("notebook_ids") or []
        if len(notebook_ids) != 1:
            raise InvalidInputError("Comparison requires exactly one notebook")
        notebook = await Notebook.get(notebook_ids[0])
        sources = await notebook.get_sources(include_full_text=True)
        if not 2 <= len(sources) <= COMPARISON_SOURCE_LIMIT:
            raise InvalidInputError(
                f"Comparison requires 2 to {COMPARISON_SOURCE_LIMIT} sources in the notebook"
            )

        parser: PydanticOutputParser[SourceComparison] = PydanticOutputParser(
            pydantic_object=SourceComparison
        )
        comparisons = []
        for source in sources:
            source_id = str(source.id)
            text = source.full_text or ""
            chunks, truncated = await source_evidence_chunks(source_id, text)
            evidence = _render_chunks(chunks)
            extraction_failed = False
            if text.strip():
                candidates = None
                parts = evidence.split("\n\n[EXCERPT]\n")
                compact = "\n\n[EXCERPT]\n".join(
                    part[:750] if index == 0 else part[:450]
                    for index, part in enumerate(parts)
                )
                for attempt_evidence in (evidence, compact):
                    prompt = Prompter(
                        prompt_template="ask/comparison_source", parser=parser
                    ).render(
                        data={
                            "question": state["question"],
                            "source_id": source_id,
                            "title": source.title or source_id,
                            "content": attempt_evidence,
                            "truncated": truncated,
                        }
                    )
                    model = await provision_langchain_model(
                        prompt,
                        config.get("configurable", {}).get("answer_model"),
                        "tools",
                        max_tokens=ASK_MAX_TOKENS,
                        temperature=0,
                        structured=dict(type="json"),
                    )
                    response = await model.ainvoke(prompt)
                    content = clean_thinking_content(
                        extract_text_content(response.content)
                    )
                    try:
                        candidates = parser.parse(content)
                        break
                    except OutputParserException:
                        continue
                if candidates is None:
                    extraction_failed = True
                    details = {
                        name: EvidenceField(source_id=source_id).model_dump()
                        for name in SourceComparison.model_fields
                    }
                else:
                    details = {
                        name: verify_field(
                            getattr(candidates, name), source_id, chunks, name
                        )
                        for name in SourceComparison.model_fields
                    }
            else:
                details = {
                    name: EvidenceField(source_id=source_id).model_dump()
                    for name in SourceComparison.model_fields
                }
            comparisons.append(
                {
                    "id": source_id,
                    "title": source.title or source_id,
                    "truncated": truncated,
                    "extraction_failed": extraction_failed,
                    **details,
                }
            )
        return {
            "comparison": comparisons,
            "answers": [
                f"{item['title']} [{item['id']}]: "
                f"{item['research_problem']['value']}; {item['method']['value']}; "
                f"{item['contribution']['value']}; {item['experiment']['value']}; "
                f"{item['result']['value']}; {item['limitation']['value']}"
                for item in comparisons
            ],
        }
    except OpenNotebookError:
        raise
    except Exception as e:
        error_class, user_message = classify_error(e)
        raise error_class(user_message) from e


def _table_cell(field: dict, source_id: str) -> str:
    if not field.get("verified") or field.get("source_id") != source_id:
        return "未在文献中报告"
    text = (field.get("value") or "").strip() or "未在文献中报告"
    text = text.replace("[source:", "［source:").replace("[note:", "［note:")
    chunk_id = str(field.get("chunk_id") or "").replace("|", "｜")
    return f"{text.replace('|', '｜').replace(chr(10), ' ')} [{source_id}] (chunk: {chunk_id})"


def _evidence_lines(comparisons: list[dict]) -> str:
    lines = []
    for item in comparisons:
        for name in SourceComparison.model_fields:
            field = item[name]
            if field.get("verified"):
                quote = (
                    " … ".join(field["evidence"])
                    .replace("\n", " ")
                    .replace("|", "｜")
                    .replace("[source:", "［source:")
                    .replace("[note:", "［note:")
                )
                lines.append(
                    f"- {item['title']} / {name}: “{quote}” "
                    f"[{item['id']}] (chunk: {field['chunk_id']})"
                )
    return "\n".join(lines) if lines else "未找到通过核验的逐字段证据。"


async def write_comparison(state: ThreadState, config: RunnableConfig) -> dict:
    comparisons = state["comparison"]
    rows = [
        "| 文献 | 研究问题 | 核心方法 | 主要贡献 | 实验 | 结果 | 局限性 |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for item in comparisons:
        source_id = item["id"]
        columns = [
            item["research_problem"],
            item["method"],
            item["contribution"],
            item["experiment"],
            item["result"],
            item["limitation"],
        ]
        cells = [_table_cell(value, source_id) for value in columns]
        title = str(item["title"]).replace("|", "｜")
        rows.append(f"| {title} [{source_id}] | " + " | ".join(cells) + " |")

    def bullets(field: str) -> str:
        return "\n".join(
            f"- {item['title']}: {_table_cell(item[field], item['id'])}"
            for item in comparisons
        )

    lines = [
        "## 文献横向对比",
        "",
        "> 以下字段由模型从选段提取；Source 引用仅标识来源，关键结论仍需核对原文。",
        "",
        *rows,
        "",
        "## 研究方法的联系与区别",
        "",
        "下列方法描述逐篇列出；相同术语不自动证明方法等价。",
        "",
        bullets("method"),
        "",
        "## 技术发展脉络",
        "",
        "仅凭当前提取字段无法可靠确定发表先后及技术继承关系；需核对原文日期和明确的引用关系。",
        "",
        "## 各研究的优点与局限",
        "",
        "创新点（原文提取）：",
        "",
        bullets("contribution"),
        "",
        "局限性（原文提取）：",
        "",
        bullets("limitation"),
        "",
        "## 综合研究结论",
        "",
        "以下是各文献报告的结果，不将不同实验直接合并为统一效果：",
        "",
        bullets("experiment"),
        "",
        bullets("result"),
        "",
        "## 当前研究空白与未来方向",
        "",
        "综合分析：可能的研究空白仅从上述局限性推导，属于后续研究建议，不能视为论文已经验证的结论。"
        "可优先设计针对各项局限性的补充实验，并核对原文证据。",
        "",
        "## 原文证据与引用来源",
        "",
        _evidence_lines(comparisons),
    ]
    if any(item["truncated"] for item in comparisons):
        lines.extend(
            [
                "",
                "> 部分文献正文较长，按研究问题、方法、实验、结果和局限性选取了跨章节片段；"
                "未报告表示所选片段中未找到，结论需结合完整原文复核。",
            ]
        )
    if any(item.get("extraction_failed") for item in comparisons):
        lines.extend(
            [
                "",
                "> 部分文献的模型提取失败，相关字段标记为未在文献中报告；请重试或更换模型。",
            ]
        )
    return {"final_answer": "\n".join(lines)}


async def write_survey(state: ThreadState, config: RunnableConfig) -> dict:
    """Build a source-attributed survey from the same per-paper extraction."""
    papers = state["comparison"]
    topic = (state.get("topic") or "").strip()
    if not topic:
        topic = "、".join(str(p["title"]) for p in papers)
        topic = f"系统根据所选文献标题生成的主题概括：{topic}"

    def lines_for(field: str) -> str:
        return "\n".join(
            f"- {p['title']}：{_table_cell(p[field], p['id'])}" for p in papers
        )

    comparison_text = (await write_comparison(state, config))["final_answer"]
    table = "\n".join(
        line for line in comparison_text.splitlines() if line.startswith("|")
    )
    report = [
        f"# 研究主题：{topic}",
        "",
        "本报告仅涵盖当前 Notebook 中的文献。",
        "模型从选段提取的事实需复核原文，Source 引用不等于逐句事实验证。",
        "",
        "## 1. 研究背景与问题",
        "",
        lines_for("research_problem"),
        "",
        "## 2. 代表性研究",
        "",
        lines_for("method"),
        "",
        "主要贡献：",
        "",
        lines_for("contribution"),
        "",
        "## 3. 方法分类与比较",
        "",
        "按文献报告的方法逐篇列出；缺乏充分依据时不强行合并为类别。",
        "",
        lines_for("method"),
        "",
        "## 4. 技术发展脉络",
        "",
        "从本组文献可观察到以下不同方法路线；发表先后和直接继承关系未由当前提取信息证实。",
        "",
        lines_for("method"),
        "",
        "## 5. 横向对比表",
        "",
        table,
        "",
        "## 6. 当前研究的共同不足",
        "",
        "### 文献明确指出的局限",
        "",
        lines_for("limitation"),
        "",
        "### 系统综合归纳（综合分析）",
        "",
        "不同研究的实验设置不可直接合并比较；需进一步核对原文的任务与评价指标。",
        "",
        "## 7. 潜在研究方向",
        "",
        "> 以下内容属于基于当前文献的综合分析与潜在研究方向，不代表论文作者原始结论。",
        "",
        "可针对上列局限设计补充实验，并在相同任务与指标下复核方法差异。",
        "",
        "## 8. 总结",
        "",
        "研究问题：",
        "",
        lines_for("research_problem"),
        "",
        "主要技术路线：",
        "",
        lines_for("method"),
        "",
        "实验与结果：",
        "",
        lines_for("experiment"),
        "",
        lines_for("result"),
        "",
        "尚待解决的问题：",
        "",
        lines_for("limitation"),
        "",
        "## 原文证据与引用来源",
        "",
        _evidence_lines(papers),
    ]
    if any(p["truncated"] for p in papers):
        report.extend(
            ["", "> 长论文仅使用按主题选取的片段，未报告内容须复核完整原文。"]
        )
    if any(p.get("extraction_failed") for p in papers):
        report.extend(
            [
                "",
                "> 部分文献的模型提取失败，相关字段标记为未在文献中报告；请重试或更换模型。",
            ]
        )
    return {"final_answer": "\n".join(report)}


async def call_model_with_messages(state: ThreadState, config: RunnableConfig) -> dict:
    try:
        parser: PydanticOutputParser[Strategy] = PydanticOutputParser(
            pydantic_object=Strategy
        )
        system_prompt = Prompter(prompt_template="ask/entry", parser=parser).render(  # type: ignore[arg-type]
            data=state  # type: ignore[arg-type]
        )
        model = await provision_langchain_model(
            system_prompt,
            config.get("configurable", {}).get("strategy_model"),
            "tools",
            max_tokens=ASK_MAX_TOKENS,
            structured=dict(type="json"),
        )
        # model = model.bind_tools(tools)
        # First get the raw response from the model
        ai_message = await model.ainvoke(system_prompt)

        # Clean the thinking content from the response
        message_content = extract_text_content(ai_message.content)
        cleaned_content = clean_thinking_content(message_content)

        # Parse the cleaned JSON content
        strategy = parser.parse(cleaned_content)

        # A reasoning model that spends its whole budget thinking returns a
        # syntactically valid strategy with blank search terms. Drop those and
        # fail loudly when nothing usable remains, instead of running empty
        # vector searches and answering "no documents found".
        strategy.searches = [s for s in strategy.searches if s.term.strip()]
        if not strategy.searches:
            raise ExternalServiceError(
                "The strategy model returned no search terms for this question. "
                "This usually means the model spent its output budget on reasoning "
                "or returned an empty response. Pick a different strategy model in "
                "the Ask page's advanced model options, or rephrase the question."
            )

        return {"strategy": strategy}
    except OpenNotebookError:
        raise
    except Exception as e:
        error_class, user_message = classify_error(e)
        raise error_class(user_message) from e


async def trigger_queries(state: ThreadState, config: RunnableConfig):
    return [
        Send(
            "provide_answer",
            {
                "question": state["question"],
                "instructions": s.instructions,
                "term": s.term,
                "notebook_ids": state.get("notebook_ids") or [],
                # "type": s.type,
            },
        )
        for s in state["strategy"].searches
    ]


async def provide_answer(state: SubGraphState, config: RunnableConfig) -> dict:
    try:
        payload = state
        # if state["type"] == "text":
        #     results = text_search(state["term"], 10, True, True)
        # else:
        results = await vector_search(
            state["term"],
            10,
            True,
            True,
            notebook_ids=state.get("notebook_ids") or None,
        )
        if len(results) == 0:
            return {"answers": []}
        payload["results"] = results
        ids = [r["id"] for r in results]
        payload["ids"] = ids
        system_prompt = Prompter(prompt_template="ask/query_process").render(
            data=payload  # type: ignore[arg-type]
        )
        model = await provision_langchain_model(
            system_prompt,
            config.get("configurable", {}).get("answer_model"),
            "tools",
            max_tokens=ASK_MAX_TOKENS,
        )
        ai_message = await model.ainvoke(system_prompt)
        ai_content = clean_thinking_content(extract_text_content(ai_message.content))
        if not ai_content.strip():
            # Nothing left after stripping thinking content — an empty partial
            # answer only pollutes the final synthesis.
            return {"answers": []}
        return {"answers": [ai_content]}
    except OpenNotebookError:
        raise
    except Exception as e:
        error_class, user_message = classify_error(e)
        raise error_class(user_message) from e


async def write_final_answer(state: ThreadState, config: RunnableConfig) -> dict:
    try:
        system_prompt = Prompter(prompt_template="ask/final_answer").render(data=state)  # type: ignore[arg-type]
        model = await provision_langchain_model(
            system_prompt,
            config.get("configurable", {}).get("final_answer_model"),
            "tools",
            max_tokens=ASK_MAX_TOKENS,
        )
        ai_message = await model.ainvoke(system_prompt)
        final_content = clean_thinking_content(extract_text_content(ai_message.content))
        if not final_content.strip():
            raise IncompleteGenerationError(
                "The final answer model returned an empty response. Try again, or "
                "pick a different final answer model in the Ask page's advanced "
                "model options."
            )
        return {"final_answer": final_content}
    except OpenNotebookError:
        raise
    except Exception as e:
        error_class, user_message = classify_error(e)
        raise error_class(user_message) from e


agent_state = StateGraph(ThreadState)
agent_state.add_node("agent", call_model_with_messages)
agent_state.add_node("provide_answer", provide_answer)
agent_state.add_node("write_final_answer", write_final_answer)
agent_state.add_node("compare_sources", compare_sources)
agent_state.add_node("write_comparison", write_comparison)
agent_state.add_node("write_survey", write_survey)
agent_state.add_conditional_edges(
    START,
    lambda state: (
        "compare_sources" if state.get("mode") in ("compare", "survey") else "agent"
    ),
    ["agent", "compare_sources"],
)
agent_state.add_conditional_edges("agent", trigger_queries, ["provide_answer"])
agent_state.add_edge("provide_answer", "write_final_answer")
agent_state.add_edge("write_final_answer", END)
agent_state.add_conditional_edges(
    "compare_sources",
    lambda state: (
        "write_survey" if state.get("mode") == "survey" else "write_comparison"
    ),
    ["write_survey", "write_comparison"],
)
agent_state.add_edge("write_comparison", END)
agent_state.add_edge("write_survey", END)

graph = agent_state.compile()
