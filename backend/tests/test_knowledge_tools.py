import json

import pytest

from app.knowledge import chat_graph
from app.knowledge.tools import calculate_expression
from app.services.llm_service import llm_service
from langchain_core.messages import HumanMessage


class FakeSearchTool:
    def invoke(self, payload):
        return json.dumps({
            "context": "[Page 12]\nA checkpointer saves graph state for a thread.",
            "sources": [{"file": "lecture.pdf", "page": 12}],
        })


def test_calculator_basic_arithmetic():
    assert calculate_expression.invoke({"expression": "12 * 8"}) == "96"


def test_calculator_rejects_code():
    with pytest.raises(ValueError):
        calculate_expression.invoke({"expression": "__import__('os').system('whoami')"})


@pytest.mark.asyncio
async def test_pdf_retrieval_calculator_and_thread_memory(monkeypatch):
    monkeypatch.setattr(llm_service, "enabled", False)
    monkeypatch.setattr(chat_graph, "search_course_pdf", FakeSearchTool())
    config = {"configurable": {"thread_id": "course-memory-test"}}

    first = await chat_graph.knowledge_graph.ainvoke(
        {"messages": [HumanMessage(content="What does a checkpointer save?")]},
        config,
    )
    assert first["sources"][0]["page"] == 12
    assert first["tool_usage"] == ["search_course_pdf"]
    assert len(first["messages"]) == 2

    second = await chat_graph.knowledge_graph.ainvoke(
        {"messages": [HumanMessage(content="Calculate 12 * 8 and repeat the answer.")]},
        config,
    )
    assert second["calculation"] == "96"
    assert second["tool_usage"] == ["search_course_pdf", "calculate_expression"]
    assert len(second["messages"]) == 4
    assert "Page 12" in second["answer"]
