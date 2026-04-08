"""
LangGraph workflow for the content moderation system.
"""

from typing import TypedDict, Literal, Optional
from datetime import datetime, timezone
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt
from langsmith import traceable, get_current_run_tree

from src.moderation import is_content_flagged


class GraphState(TypedDict):
    """State dictionary for the LangGraph workflow."""

    item_id: str
    content: str
    status: Literal[
        "safe", "bad", "clean", "flagged", "pending", "published", "rejected", "processing"
    ]
    timestamp: str
    content_preview: str
    moderation_result: Optional[str]
    human_decision: Optional[str]


def _add_trace_metadata(state: GraphState) -> None:
    """Helper to attach metadata to the current LangSmith trace."""
    run_tree = get_current_run_tree()
    if run_tree:
        run_tree.add_metadata(
            {
                "content_id": state.get("item_id"),
                "content_preview": state.get("content_preview"),
                "moderation_result": state.get("moderation_result"),
                "human_decision": state.get("human_decision"),
                "timestamp": state.get("timestamp"),
            }
        )


@traceable(name="input_node")
def input_node(state: GraphState) -> GraphState:
    """Initialize the state with preview and timestamp."""
    state["content_preview"] = state["content"][:50]
    state["timestamp"] = datetime.now(timezone.utc).isoformat()
    state["status"] = "processing"

    _add_trace_metadata(state)
    return state


@traceable(name="moderation_node")
def moderation_node(state: GraphState) -> GraphState:
    """Check content for toxicity."""
    flagged = is_content_flagged(state["content"])
    state["moderation_result"] = "bad" if flagged else "safe"
    state["status"] = "pending"

    _add_trace_metadata(state)
    return state


@traceable(name="human_approval_node")
def human_approval_node(state: GraphState) -> GraphState:
    """Pause the graph for human review using interrupt."""
    _add_trace_metadata(state)

    # Pause and wait for human decision
    decision = interrupt("Pending human approval")

    state["human_decision"] = str(decision)
    return state


def route_human_decision(state: GraphState) -> str:
    """Route based on human decision."""
    decision = state.get("human_decision")
    if decision == "approve":
        return "publish_node"
    return "reject_node"


@traceable(name="publish_node")
def publish_node(state: GraphState) -> GraphState:
    """Mark content as published."""
    state["status"] = "published"
    state["timestamp"] = datetime.now(timezone.utc).isoformat()
    _add_trace_metadata(state)
    return state


@traceable(name="reject_node")
def reject_node(state: GraphState) -> GraphState:
    """Mark content as rejected."""
    state["status"] = "rejected"
    state["timestamp"] = datetime.now(timezone.utc).isoformat()
    _add_trace_metadata(state)
    return state


# Build Graph
builder = StateGraph(GraphState)
builder.add_node("input_node", input_node)
builder.add_node("moderation_node", moderation_node)
builder.add_node("human_approval_node", human_approval_node)
builder.add_node("publish_node", publish_node)
builder.add_node("reject_node", reject_node)

builder.add_edge(START, "input_node")
builder.add_edge("input_node", "moderation_node")
builder.add_edge("moderation_node", "human_approval_node")
builder.add_conditional_edges(
    "human_approval_node",
    route_human_decision,
    {"publish_node": "publish_node", "reject_node": "reject_node"},
)
builder.add_edge("publish_node", END)
builder.add_edge("reject_node", END)

# Compile with memory
memory = MemorySaver()
graph = builder.compile(checkpointer=memory)
