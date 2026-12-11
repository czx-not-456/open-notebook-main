"""
Unit tests for the Ask graph (open_notebook.graphs.ask).

Covers the output token budget shared by the three model stages and the
handling of empty strategies / empty partial answers produced by reasoning
models that exhaust their budget while thinking (#1221).
"""

import json
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.runnables import RunnableConfig

from open_notebook.exceptions import ExternalServiceError
from open_notebook.graphs.ask import (
    ASK_MAX_TOKENS,
    Search,
    Strategy,
    ThreadState,
    call_model_with_messages,
    compare_sources,
    provide_answer,
    source_evidence,
    trigger_queries,
    write_comparison,
    write_final_answer,
    write_survey,
)

EMPTY_CONFIG = cast(RunnableConfig, {"configurable": {}})


def _model_returning(content: str) -> MagicMock:
    model = MagicMock()
    model.ainvoke = AsyncMock(return_value=MagicMock(content=content))
    return model


def _strategy_json(terms: list[str]) -> str:
    return json.dumps(
        {
            "reasoning": "look things up",
            "searches": [{"term": t, "instructions": "extract"} for t in terms],
        }
    )


class TestAskTokenBudget:
    def test_budget_matches_other_workflows(self):
        """Ask uses the same 8192 budget as chat and transformations."""
        assert ASK_MAX_TOKENS == 8192

    @pytest.mark.asyncio
    async def test_strategy_stage_uses_shared_budget(self):
        state = cast(ThreadState, {"question": "q"})
        with patch(
            "open_notebook.graphs.ask.provision_langchain_model",
            new=AsyncMock(return_value=_model_returning(_strategy_json(["rag"]))),
        ) as provision:
            await call_model_with_messages(state, EMPTY_CONFIG)
        assert provision.call_args.kwargs["max_tokens"] == ASK_MAX_TOKENS

    @pytest.mark.asyncio
    async def test_answer_stage_uses_shared_budget(self):
        state = {"question": "q", "term": "rag", "instructions": "extract"}
        with (
            patch(
                "open_notebook.graphs.ask.vector_search",
                new=AsyncMock(return_value=[{"id": "source:1", "content": "x"}]),
            ),
            patch(
                "open_notebook.graphs.ask.provision_langchain_model",
                new=AsyncMock(return_value=_model_returning("partial")),
            ) as provision,
        ):
            await provide_answer(state, EMPTY_CONFIG)  # type: ignore[arg-type]
        assert provision.call_args.kwargs["max_tokens"] == ASK_MAX_TOKENS

    @pytest.mark.asyncio
    async def test_final_stage_uses_shared_budget(self):
        state = cast(
            ThreadState,
            {
                "question": "q",
                "strategy": Strategy(reasoning="r", searches=[]),
                "answers": ["a"],
            },
        )
        with patch(
            "open_notebook.graphs.ask.provision_langchain_model",
            new=AsyncMock(return_value=_model_returning("final")),
        ) as provision:
            result = await write_final_answer(state, EMPTY_CONFIG)
        assert provision.call_args.kwargs["max_tokens"] == ASK_MAX_TOKENS
        assert result == {"final_answer": "final"}


class TestEmptyStrategyHandling:
    @pytest.mark.asyncio
    async def test_blank_search_terms_are_dropped(self):
        state = cast(ThreadState, {"question": "q"})
        with patch(
            "open_notebook.graphs.ask.provision_langchain_model",
            new=AsyncMock(
                return_value=_model_returning(_strategy_json(["", "  ", "rag"]))
            ),
        ):
            result = await call_model_with_messages(state, EMPTY_CONFIG)
        assert [s.term for s in result["strategy"].searches] == ["rag"]

    @pytest.mark.asyncio
    async def test_all_blank_terms_raise_instead_of_silent_no_results(self):
        state = cast(ThreadState, {"question": "q"})
        with patch(
            "open_notebook.graphs.ask.provision_langchain_model",
            new=AsyncMock(return_value=_model_returning(_strategy_json(["", "", ""]))),
        ):
            with pytest.raises(ExternalServiceError, match="no search terms"):
                await call_model_with_messages(state, EMPTY_CONFIG)

    @pytest.mark.asyncio
    async def test_no_searches_raise(self):
        state = cast(ThreadState, {"question": "q"})
        with patch(
            "open_notebook.graphs.ask.provision_langchain_model",
            new=AsyncMock(return_value=_model_returning(_strategy_json([]))),
        ):
            with pytest.raises(ExternalServiceError):
                await call_model_with_messages(state, EMPTY_CONFIG)

    @pytest.mark.asyncio
    async def test_thinking_only_partial_answer_is_skipped(self):
        state = {"question": "q", "term": "rag", "instructions": "extract"}
        with (
            patch(
                "open_notebook.graphs.ask.vector_search",
                new=AsyncMock(return_value=[{"id": "source:1", "content": "x"}]),
            ),
            patch(
                "open_notebook.graphs.ask.provision_langchain_model",
                new=AsyncMock(
                    return_value=_model_returning("<think>only reasoning</think>")
                ),
            ),
        ):
            result = await provide_answer(state, EMPTY_CONFIG)  # type: ignore[arg-type]
        assert result == {"answers": []}

    @pytest.mark.asyncio
    async def test_truncated_thinking_partial_answer_is_skipped(self):
        """Budget exhausted inside <think> must not leak reasoning as an answer."""
        state = {"question": "q", "term": "rag", "instructions": "extract"}
        with (
            patch(
                "open_notebook.graphs.ask.vector_search",
                new=AsyncMock(return_value=[{"id": "source:1", "content": "x"}]),
            ),
            patch(
                "open_notebook.graphs.ask.provision_langchain_model",
                new=AsyncMock(return_value=_model_returning("<think>cut off mid")),
            ),
        ):
            result = await provide_answer(state, EMPTY_CONFIG)  # type: ignore[arg-type]
        assert result == {"answers": []}

    def test_search_model_accepts_blank_term(self):
        """The filter, not the schema, is responsible for blank terms."""
        assert Search(term="", instructions="x").term == ""


class TestNotebookScope:
    """The notebook scope travels from the thread state into every search (#574, #87)."""

    @pytest.mark.asyncio
    async def test_trigger_queries_forwards_scope_to_each_search(self):
        state = cast(
            ThreadState,
            {
                "question": "q",
                "notebook_ids": ["notebook:a"],
                "strategy": Strategy(
                    reasoning="r",
                    searches=[
                        Search(term="one", instructions="x"),
                        Search(term="two", instructions="y"),
                    ],
                ),
            },
        )
        sends = await trigger_queries(state, EMPTY_CONFIG)
        assert [s.arg["notebook_ids"] for s in sends] == [
            ["notebook:a"],
            ["notebook:a"],
        ]

    @pytest.mark.asyncio
    async def test_trigger_queries_defaults_to_global_scope(self):
        state = cast(
            ThreadState,
            {
                "question": "q",
                "strategy": Strategy(
                    reasoning="r", searches=[Search(term="one", instructions="x")]
                ),
            },
        )
        sends = await trigger_queries(state, EMPTY_CONFIG)
        assert sends[0].arg["notebook_ids"] == []

    @pytest.mark.asyncio
    async def test_provide_answer_scopes_vector_search(self):
        state = {
            "question": "q",
            "term": "rag",
            "instructions": "extract",
            "notebook_ids": ["notebook:a"],
        }
        with (
            patch(
                "open_notebook.graphs.ask.vector_search",
                new=AsyncMock(return_value=[{"id": "source:1", "content": "x"}]),
            ) as search,
            patch(
                "open_notebook.graphs.ask.provision_langchain_model",
                new=AsyncMock(return_value=_model_returning("partial")),
            ),
        ):
            await provide_answer(state, EMPTY_CONFIG)  # type: ignore[arg-type]
        assert search.await_args is not None
        assert search.await_args.kwargs["notebook_ids"] == ["notebook:a"]

    @pytest.mark.asyncio
    async def test_provide_answer_without_scope_searches_globally(self):
        state = {"question": "q", "term": "rag", "instructions": "extract"}
        with (
            patch(
                "open_notebook.graphs.ask.vector_search",
                new=AsyncMock(return_value=[]),
            ) as search,
        ):
            await provide_answer(state, EMPTY_CONFIG)  # type: ignore[arg-type]
        assert search.await_args is not None
        assert search.await_args.kwargs["notebook_ids"] is None


class TestLiteratureComparison:
    @pytest.mark.asyncio
    async def test_each_linked_source_is_analyzed_and_cited(self):
        sources = [
            SimpleNamespace(
                id="source:first", title="Paper A", full_text="Method A, result A"
            ),
            SimpleNamespace(
                id="source:second", title="Paper B", full_text="Method B, result B"
            ),
        ]
        notebook = MagicMock()
        notebook.get_sources = AsyncMock(return_value=sources)
        extracts = [
            {
                "research_question": "Q A",
                "method": "Method A",
                "innovation": "A",
                "experiments_and_results": "Result A",
                "limitations": "未在文献中报告",
            },
            {
                "research_question": "Q B",
                "method": "Method B",
                "innovation": "B",
                "experiments_and_results": "Result B",
                "limitations": "未在文献中报告",
            },
        ]
        model = MagicMock()
        model.ainvoke = AsyncMock(
            side_effect=[MagicMock(content=json.dumps(item)) for item in extracts]
        )
        state = cast(
            ThreadState,
            {
                "question": "Compare methods",
                "mode": "compare",
                "notebook_ids": ["notebook:research"],
            },
        )
        with (
            patch(
                "open_notebook.graphs.ask.Notebook.get",
                new=AsyncMock(return_value=notebook),
            ),
            patch(
                "open_notebook.graphs.ask.provision_langchain_model",
                new=AsyncMock(return_value=model),
            ),
        ):
            result = await compare_sources(state, EMPTY_CONFIG)
        notebook.get_sources.assert_awaited_once_with(include_full_text=True)
        assert model.ainvoke.await_count == 2
        assert [item["id"] for item in result["comparison"]] == [
            "source:first",
            "source:second",
        ]

        final = await write_comparison(
            cast(
                ThreadState,
                {"question": "Compare methods", "comparison": result["comparison"]},
            ),
            EMPTY_CONFIG,
        )
        answer = final["final_answer"]
        assert "| 文献 |" in answer
        assert "Method A [source:first]" in answer
        assert "Method B [source:second]" in answer
        assert "未在文献中报告 [source:first]" in answer

    @pytest.mark.asyncio
    async def test_model_supplied_citation_cannot_create_a_new_reference(self):
        item = {
            "id": "source:first",
            "title": "Paper A",
            "truncated": False,
            "research_question": "Q",
            "method": "M [source:invented]",
            "innovation": "I",
            "experiments_and_results": "R",
            "limitations": "L",
        }
        final = await write_comparison(
            cast(ThreadState, {"question": "Compare", "comparison": [item]}),
            EMPTY_CONFIG,
        )
        assert "[source:invented]" not in final["final_answer"]
        assert "[source:first]" in final["final_answer"]


@pytest.mark.asyncio
async def test_long_source_evidence_reaches_results_and_limitations():
    full_text = (
        "Introduction " + "x" * 17000 + "Discussion: limitations in late section"
    )
    records = [
        {"content": "methodology proposed approach", "order": 0},
        {"content": "evaluation dataset benchmark", "order": 1},
        {"content": "results performance ablation: 42%", "order": 2},
        {"content": "discussion limitation: small sample", "order": 3},
    ]
    with patch(
        "open_notebook.graphs.ask.repo_query", new=AsyncMock(return_value=records)
    ) as query:
        evidence, selected = await source_evidence("source:paper", full_text)
    assert selected
    assert "42%" in evidence
    assert "small sample" in evidence
    assert "late section" in evidence
    assert len(evidence) < 16000 + 100
    assert query.await_count == 1


@pytest.mark.asyncio
async def test_survey_uses_source_evidence_and_marks_inference():
    papers = [
        {
            "id": f"source:{label}",
            "title": label,
            "truncated": False,
            "research_question": f"Question {label}",
            "method": f"Method {label}",
            "innovation": "未在文献中报告",
            "experiments_and_results": f"Result {label}",
            "limitations": "未在文献中报告",
        }
        for label in ("a", "b")
    ]
    result = await write_survey(
        cast(ThreadState, {"comparison": papers, "topic": "Offline optimization"}),
        EMPTY_CONFIG,
    )
    report = result["final_answer"]
    assert "# 研究主题：Offline optimization" in report
    assert "## 5. 横向对比表" in report
    assert "| 文献 | 研究问题 |" in report
    assert "## 4. 技术发展脉络" in report
    assert "系统综合归纳" in report
    assert "不代表论文作者原始结论" in report
    assert "[source:a]" in report and "[source:b]" in report


@pytest.mark.asyncio
async def test_comparison_rejects_unsupported_experimental_number():
    sources = [
        SimpleNamespace(
            id="source:a", title="A", full_text="Experiment measured 42 points"
        ),
        SimpleNamespace(
            id="source:b", title="B", full_text="Experiment measured 55 points"
        ),
    ]
    notebook = MagicMock()
    notebook.get_sources = AsyncMock(return_value=sources)
    fields = {
        "research_question": "未在文献中报告",
        "method": "未在文献中报告",
        "innovation": "未在文献中报告",
        "experiments_and_results": "Result 999 points",
        "limitations": "未在文献中报告",
    }
    model = _model_returning(json.dumps(fields))
    with (
        patch(
            "open_notebook.graphs.ask.Notebook.get",
            new=AsyncMock(return_value=notebook),
        ),
        patch(
            "open_notebook.graphs.ask.provision_langchain_model",
            new=AsyncMock(return_value=model),
        ),
    ):
        result = await compare_sources(
            cast(
                ThreadState, {"question": "Compare", "notebook_ids": ["notebook:one"]}
            ),
            EMPTY_CONFIG,
        )
    assert all(
        p["experiments_and_results"] == "未在文献中报告" for p in result["comparison"]
    )
