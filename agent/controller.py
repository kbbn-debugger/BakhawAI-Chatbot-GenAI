"""Ask the model what to do next. Only the workflow executes tools."""

import json
import logging
import os
from functools import lru_cache

from langchain_google_genai import ChatGoogleGenerativeAI

from agent.prompt import SYSTEM_PROMPT
from tools.registry import TOOLS

logger = logging.getLogger(__name__)


def api_keys():
    """Keys 1 then 2 (slot empty or 1). Slot 2 or 3 uses only that key; key 3 is a reserve."""
    slot = os.getenv("GEMINI_KEY_SLOT", "").strip()
    keys = (os.getenv(f"GEMINI_API_KEY_{n}", "").strip() for n in (["1", "2"] if slot in ("", "1") else [slot]))
    return [key for key in keys if key]


def key_problem(error):
    """True when another key could still work: quota used up, or this key rejected."""
    code = getattr(error.__cause__, "code", None)
    return code in (401, 403, 429) or "API_KEY_INVALID" in str(error)


def ask(messages):
    keys = api_keys()
    for number, key in enumerate(keys, start=1):
        try:
            return model(key).invoke(messages)
        except Exception as error:
            if number == len(keys) or not key_problem(error):
                raise
            logger.warning("Gemini key unavailable (%s); trying the next one", type(error).__name__)


@lru_cache(maxsize=3)
def model(key):
    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        api_key=key,
        max_retries=0,
        timeout=25,
        max_output_tokens=1500,
    )
    if TOOLS:
        return llm.bind_tools([tool.declaration(name) for name, tool in TOOLS.items()])
    return llm


# The system prompt alone lost to an earlier Filipino turn in history, so the rule is repeated next to the query.
LANGUAGE_REMINDER = ("\n\nWrite your reply in the language of the message below, whatever language history is in. "
                     "If the message is in English, reply in English.\nMessage: ")


def choose(state):
    # Keep the page usable while you configure your project.
    if not api_keys():
        return {"answer": "Add your Gemini key (GEMINI_API_KEY_1) to .env, then restart the server."}

    # The model sees a bounded snapshot. Observations belong to this turn only.
    data = {key: state[key] for key in ("query", "history", "site", "observations")}
    response = ask([
        ("system", SYSTEM_PROMPT),
        ("human", json.dumps(data, ensure_ascii=False) + LANGUAGE_REMINDER + json.dumps(state["query"], ensure_ascii=False)),
    ])
    if response.tool_calls:
        # The graph runs one action per decision and sends its result back.
        call = response.tool_calls[0]
        return {"tool": call["name"], "args": call["args"]}
    if getattr(response, "invalid_tool_calls", None):
        return {"answer": "I couldn't read the tool request. Please rephrase your question."}
    content = response.content
    if isinstance(content, list):
        content = "\n".join(
            block["text"] for block in content
            if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str)
        )
    return {"answer": str(content or "").strip() or "Could you clarify what you need?"}
