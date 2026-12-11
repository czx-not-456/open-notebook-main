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


class SourceComparison(BaseModel):
    research_question: str
    method: str
    innovation: str
    experiments_and_results: str
    limitations: str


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


async def source_evidence(source_id: str, full_text: str) -> tuple[str, bool]:
    """Select source-owned chunks across paper sections within the model budget."""
    if len(full_text) <= COMPARISON_TEXT_LIMIT:
        return full_text, False
    records = await repo_query(
        "SELECT content, order FROM source_embedding WHERE source = $source ORDER BY order",
        {"source": ensure_record_id(source_id)},
    )
    chunks = [row["content"] for row in records or [] if row.get("content")]
    if not chunks:
        chunks = chunk_text(full_text)
    selected = [full_text[:1500]]
    seen = {selected[0]}
    budget = COMPARISON_TEXT_LIMIT - len(selected[0])
    for aspect_index, terms in enumerate(ASPECT_TERMS):
        ranked = sorted(
            enumerate(chunks),
            key=lambda pair: (
                -sum(pair[1].lower().count(term) for term in terms),
                pair[0] if aspect_index < 2 else -pair[0],
            ),
        )
        for _, chunk in ranked:
            if not any(term in chunk.lower() for term in terms):
                break
            if chunk not in seen and len(chunk) <= budget:
                selected.append(chunk)
                seen.add(chunk)
                budget -= len(chunk)
                break
    tail = full_text[-min(1000, budget) :] if budget > 0 else ""
    if tail and tail not in seen:
        selected.append(tail)
    return "\n\n[EXCERPT]\n".join(selected), True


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
            evidence, truncated = await source_evidence(source_id, text)
            extraction_failed = False
            if text.strip():
                details = None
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
                        structured=dict(type="json"),
                    )
                    response = await model.ainvoke(prompt)
                    content = clean_thinking_content(
                        extract_text_content(response.content)
                    )
                    try:
                        details = parser.parse(content).model_dump()
                        break
                    except OutputParserException:
                        continue
                if details is None:
                    extraction_failed = True
                    details = {
                        field: "未在文献中报告"
                        for field in SourceComparison.model_fields
                    }
                supported_numbers = set(NUMBER_PATTERN.findall(attempt_evidence))
                for field, value in details.items():
                    if any(
                        number not in supported_numbers
                        for number in NUMBER_PATTERN.findall(value)
                    ):
                        details[field] = "未在文献中报告"
            else:
                details = {
                    field: "未在文献中报告" for field in SourceComparison.model_fields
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
                f"{item['research_question']}; {item['method']}; {item['innovation']}; "
                f"{item['experiments_and_results']}; {item['limitations']}"
                for item in comparisons
            ],
        }
    except OpenNotebookError:
        raise
    except Exception as e:
        error_class, user_message = classify_error(e)
        raise error_class(user_message) from e


def _table_cell(value: str, source_id: str) -> str:
    text = (value or "").strip() or "未在文献中报告"
    text = text.replace("[source:", "［source:").replace("[note:", "［note:")
    return f"{text.replace('|', '｜').replace(chr(10), ' ')} [{source_id}]"


async def write_comparison(state: ThreadState, config: RunnableConfig) -> dict:
    comparisons = state["comparison"]
    rows = [
        "| 文献 | 研究问题 | 核心方法 | 创新点 | 实验设计与结果 | 局限性 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for item in comparisons:
        source_id = item["id"]
        columns = [
            item["research_question"],
            item["method"],
            item["innovation"],
            item["experiments_and_results"],
            item["limitations"],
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
        bullets("innovation"),
        "",
        "局限性（原文提取）：",
        "",
        bullets("limitations"),
        "",
        "## 综合研究结论",
        "",
        "以下是各文献报告的结果，不将不同实验直接合并为统一效果：",
        "",
        bullets("experiments_and_results"),
        "",
        "## 当前研究空白与未来方向",
        "",
        "可能的研究空白仅从上述局限性推导，属于后续研究建议，不能视为论文已经验证的结论。"
        "可优先设计针对各项局限性的补充实验，并核对原文证据。",
        "",
        "## 原文证据与引用来源",
        "",
        "\n".join(f"- {item['title']} [{item['id']}]" for item in comparisons),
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
        lines_for("research_question"),
        "",
        "## 2. 代表性研究",
        "",
        lines_for("method"),
        "",
        "主要贡献：",
        "",
        lines_for("innovation"),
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
        lines_for("limitations"),
        "",
        "### 系统综合归纳",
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
        lines_for("research_question"),
        "",
        "主要技术路线：",
        "",
        lines_for("method"),
        "",
        "实验与结果：",
        "",
        lines_for("experiments_and_results"),
        "",
        "尚待解决的问题：",
        "",
        lines_for("limitations"),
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
