import asyncio
import json
import re
from pathlib import Path
from typing import Annotated, Any, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from app.knowledge.rag import parse_tool_result
from app.knowledge.tools import calculate_expression, search_course_pdf
from app.services.llm_service import llm_service


PROMPT_PATH = Path(__file__).parents[1] / "prompts" / "knowledge_qa.txt"
CALCULATION_PATTERN = re.compile(
    r"\b(?:calculate|compute)\s+([0-9][0-9\s()+\-*/%.]{0,117})",
    re.IGNORECASE,
)


class KnowledgeState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    retrieved_context: str
    sources: list[dict]
    calculation: str | None
    tool_usage: list[str]
    answer: str


def _latest_question(messages: list[AnyMessage]) -> str:
    for message in reversed(messages):
        if isinstance(message, HumanMessage):
            return str(message.content)
    raise ValueError("A user question is required")


def _calculation_expression(question: str) -> str | None:
    match = CALCULATION_PATTERN.search(question)
    if not match:
        return None
    expression = match.group(1).strip().rstrip("?.!,;")
    return expression if expression else None


async def research_node(state: KnowledgeState) -> dict[str, Any]:
    question = _latest_question(state["messages"])
    raw = await asyncio.to_thread(
        search_course_pdf.invoke,
        {"query": question},
    )
    retrieved = parse_tool_result(raw)
    expression = _calculation_expression(question)
    calculation = None
    tool_usage = ["search_course_pdf"]
    if expression:
        calculation = calculate_expression.invoke({"expression": expression})
        tool_usage.append("calculate_expression")
    return {
        "retrieved_context": retrieved["context"],
        "sources": retrieved["sources"],
        "calculation": calculation,
        "tool_usage": tool_usage,
    }


async def answer_node(state: KnowledgeState) -> dict[str, Any]:
    question = _latest_question(state["messages"])
    if not state.get("retrieved_context"):
        raise ValueError("The PDF retriever returned no matching passages")

    system_text = PROMPT_PATH.read_text(encoding="utf-8")
    system_text += "\n\nRetrieved passages:\n" + state["retrieved_context"]
    if state.get("calculation") is not None:
        system_text += "\n\nCalculator tool result: " + state["calculation"]

    if llm_service.enabled:
        response = await llm_service.text_model.ainvoke(
            [SystemMessage(content=system_text), *state["messages"]]
        )
        answer = str(response.content).strip()
        if not answer:
            raise ValueError("The configured model returned an empty answer")
    else:
        answer = (
            "Relevant passages from the selected PDF:\n\n"
            + state["retrieved_context"]
        )
        if state.get("calculation") is not None:
            answer += "\n\nCalculator result: " + state["calculation"]

    return {"answer": answer, "messages": [AIMessage(content=answer)]}


def build_knowledge_graph():
    graph = StateGraph(KnowledgeState)
    graph.add_node("research_agent", research_node)
    graph.add_node("answer_agent", answer_node)
    graph.add_edge(START, "research_agent")
    graph.add_edge("research_agent", "answer_agent")
    graph.add_edge("answer_agent", END)
    return graph.compile(checkpointer=MemorySaver())


knowledge_graph = build_knowledge_graph()
