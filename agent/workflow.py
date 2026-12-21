"""Run a bounded decide → tool → decide loop, then return the reply."""

import json
import logging
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from agent.controller import choose
from tools.registry import TOOLS

MAX_DECISIONS = 4
logger = logging.getLogger(__name__)


class State(TypedDict):
    query: str
    history: list[dict]
    site: dict
    observations: list[dict]
    decision: dict
    steps: int
    answer: str


def decide(state):
    if state["steps"] >= MAX_DECISIONS:
        return {"answer": "I reached my step limit. Try asking for one thing at a time."}
    try:
        decision = choose(state)
    except Exception as error:
        # Log the error type only. Provider exception text can contain sensitive data.
        logger.warning("Model request failed (%s)", type(error).__name__)
        return {"answer": "The model could not respond. Try again shortly or check the server settings."}
    return {"decision": decision, "answer": decision.get("answer", ""), "steps": state["steps"] + 1}


def execute_tool(state):
    decision = state["decision"]
    site = state["site"]
    name = decision["tool"]
    tool = TOOLS.get(name)
    if tool is None:
        result = {"status": "error", "detail": "This tool is not available."}
    else:
        try:
            args = tool.inputs.model_validate(decision["args"])
            values = args.model_dump()
            if name == "recommend_species":
                if values.pop("new_site"):
                    site = {}
                # Fill in conditions the user gave earlier; new values replace old ones.
                values = {key: site.get(key) if value is None else value for key, value in values.items()}
            result = tool.run(**values)
            if name == "recommend_species" and result["status"] in ("ok", "no_match"):
                site = {**site, **result["site_used"]}
                site["last_recommended"] = [item["species"] for item in result.get("species", [])]
            if len(json.dumps(result, ensure_ascii=False)) > 4000:
                result = {"status": "error", "detail": "The tool result is too large. Narrow the request."}
        except ValidationError:
            result = {"status": "error", "detail": "Tool inputs are missing or invalid."}
        except Exception as error:
            logger.warning("Tool %s failed (%s)", name, type(error).__name__)
            result = {"status": "error", "detail": "The tool failed. Try a different request."}
    return {"observations": state["observations"] + [{"tool": name, "result": result}], "site": site}


def next_step(state):
    return "finish" if state["answer"] else "tool"


builder = StateGraph(State)
builder.add_node("decide", decide)
builder.add_node("tool", execute_tool)
builder.add_edge(START, "decide")
builder.add_conditional_edges("decide", next_step, {"finish": END, "tool": "tool"})
builder.add_edge("tool", "decide")
graph = builder.compile()


def reply(query, history, site=None):
    result = graph.invoke({
        "query": query,
        "history": history,
        "site": dict(site or {}),
        "observations": [],
        "decision": {},
        "steps": 0,
        "answer": "",
    })
    return {
        "answer": result["answer"][:4000],
        "tools": [item["tool"] for item in result["observations"]],
        "site": result["site"],
    }
