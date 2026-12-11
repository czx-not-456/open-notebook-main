"""Comparison updates reuse the existing Ask SSE contract."""

import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from api.routers.search import stream_ask_response


@pytest.mark.asyncio
async def test_comparison_stream_emits_answers_and_final_table():
    async def updates(*, input, config, stream_mode):
        assert input["mode"] == "compare"
        assert input["notebook_ids"] == ["notebook:research"]
        assert stream_mode == "updates"
        yield {"compare_sources": {"answers": ["Paper A [source:a]"]}}
        yield {"write_comparison": {"final_answer": "| 文献 | 方法 |"}}

    model = SimpleNamespace(id="model:test")
    with patch("api.routers.search.ask_graph.astream", new=updates):
        events = [
            json.loads(frame.removeprefix("data: "))
            async for frame in stream_ask_response(
                "compare", model, model, model, ["notebook:research"], "compare"
            )
        ]

    assert [event["type"] for event in events] == ["answer", "final_answer", "complete"]
    assert events[-1]["final_answer"] == "| 文献 | 方法 |"


@pytest.mark.asyncio
async def test_survey_stream_emits_report():
    async def updates(*, input, config, stream_mode):
        assert input["mode"] == "survey"
        assert input["topic"] == "Offline optimization"
        yield {"compare_sources": {"answers": ["Paper A [source:a]"]}}
        yield {"write_survey": {"final_answer": "# 研究主题：Offline optimization"}}

    model = SimpleNamespace(id="model:test")
    with patch("api.routers.search.ask_graph.astream", new=updates):
        events = [
            json.loads(frame.removeprefix("data: "))
            async for frame in stream_ask_response(
                "survey",
                model,
                model,
                model,
                ["notebook:research"],
                "survey",
                "Offline optimization",
            )
        ]
    assert [event["type"] for event in events] == ["answer", "final_answer", "complete"]
    assert events[-1]["final_answer"].startswith("# 研究主题")
