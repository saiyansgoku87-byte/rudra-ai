from __future__ import annotations

import json
import re
from typing import Any

from core.llm import ask_llm
from core.memory import Memory
def interpret_command(command: str) -> list[dict]:
    original_command = command
    cleaned_command = _clean_input(original_command)

    if not cleaned_command or cleaned_command in IGNORE_COMMANDS:
        return []

    # 🔥 CONTEXT FOLLOW-UP
    context_tasks = _resolve_contextual_followup(cleaned_command)
    if context_tasks:
        _persist_result(original_command, context_tasks)
        return context_tasks

    # 🔥 RULE BASED
    rule_tasks = _build_rule_based_tasks(cleaned_command)
    if rule_tasks:
        _persist_result(original_command, rule_tasks)
        return rule_tasks

    # 🔥 LLM BASED
    llm_tasks = _build_llm_tasks(cleaned_command)
    if llm_tasks:
        _persist_result(original_command, llm_tasks)
        return llm_tasks

    memory.add_history(original_command, [])
    return []
VALID_ACTIONS: set[str] = {"open_app", "search_google", "type", "copy", "paste"}

OPEN_KEYWORDS: tuple[str, ...] = ("open", "launch", "start", "run", "execute")
SEARCH_KEYWORDS: tuple[str, ...] = ("search", "find", "look up", "google", "query")
TYPE_KEYWORDS: tuple[str, ...] = ("type", "write", "enter")

ACTION_KEYWORDS: tuple[str, ...] = OPEN_KEYWORDS + SEARCH_KEYWORDS + TYPE_KEYWORDS

STOPWORDS: set[str] = {
    "can",
    "you",
    "please",
    "i",
    "want",
    "to",
    "me",
    "for",
    "a",
    "an",
    "the",
    "is",
    "are",
    "be",
    "been",
    "being",
    "do",
    "does",
    "did",
    "will",
    "would",
    "could",
    "should",
    "ought",
    "by",
    "at",
    "in",
    "on",
    "with",
    "from",
    "app",
    "about",
    "browser",
    "application",
    "now",
}

FILLERS: set[str] = {"rudra", "hey", "okay", "ok", "alright", "sure", "just"}
IGNORE_COMMANDS: set[str] = {"", "nothing", "stop", "exit"}
COMMAND_SEPARATORS: tuple[str, ...] = (" and ", " then ", " & ", "&", ";")
FOLLOW_UP_TERMS: set[str] = {"it", "that", "same", "again"}

memory = Memory()



 

def _build_llm_tasks(command: str) -> list[dict[str, Any]]:
    llm_response = ask_llm(command)
    if not llm_response:
        return []

    json_payload = _extract_json_payload(llm_response)
    if not json_payload:
        return []

    try:
        parsed = json.loads(json_payload)
    except json.JSONDecodeError:
        return []

    if not isinstance(parsed, list):
        return []

    candidate_tasks: list[dict[str, Any]] = []
    for item in parsed:
        if isinstance(item, dict):
            candidate_tasks.append(item)

    return _sanitize_tasks(candidate_tasks)


def _sanitize_tasks(tasks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sanitized: list[dict[str, Any]] = []

    for task in tasks:
        action = str(task.get("action", "")).strip().lower()
        if action not in VALID_ACTIONS:
            continue

        value = task.get("value")
        if action in {"copy", "paste"}:
            sanitized.append({"action": action, "value": None})
            continue

        if not isinstance(value, str):
            continue

        cleaned_value = " ".join(value.strip().split())
        if not cleaned_value:
            continue

        sanitized.append({"action": action, "value": cleaned_value})

    return sanitized


def _persist_result(user_input: str, tasks: list[dict[str, Any]]) -> None:
    memory.add_history(user_input, tasks)
    _update_context(tasks)


def _update_context(tasks: list[dict[str, Any]]) -> None:
    if not tasks:
        return

    memory.set_context("last_tasks", tasks)
    memory.set_context("last_action", tasks[-1]["action"])

    for task in tasks:
        action = task["action"]
        value = task.get("value")

        if action == "open_app" and isinstance(value, str):
            memory.set_context("last_open_app", value)
        elif action == "search_google" and isinstance(value, str):
            memory.set_context("last_search_query", value)
        elif action == "type" and isinstance(value, str):
            memory.set_context("last_typed_text", value)


def _resolve_contextual_followup(command: str) -> list[dict[str, Any]]:
    if not any(term in command for term in FOLLOW_UP_TERMS):
        return []

    last_tasks = memory.get_context("last_tasks", [])
    last_action = memory.get_context("last_action", "")

    if not isinstance(last_tasks, list) or not last_tasks:
        return []

    # 🔥 CASE: "open it" after search → open browser
    if "open" in command and last_action == "search_google":
        last_app = memory.get_context("last_open_app", "chrome")
        return [{"action": "open_app", "value": last_app}]

    # 🔥 CASE: "search it" → reuse last search
    if "search" in command and last_action == "search_google":
        last_query = memory.get_context("last_search_query", "")
        if last_query:
            return [{"action": "search_google", "value": last_query}]

    return []


def _clean_input(text: str) -> str:
    text = text.lower().strip()
    text = " ".join(text.split())

    tokens = text.split()
    cleaned_words = [word for word in tokens if word not in FILLERS or word in ACTION_KEYWORDS]
    return " ".join(cleaned_words)


def _split_commands(command: str) -> list[str]:
    chunks = [command]

    for separator in COMMAND_SEPARATORS:
        split_chunks: list[str] = []
        for chunk in chunks:
            split_chunks.extend(chunk.split(separator))
        chunks = split_chunks

    return [" ".join(part.split()) for part in chunks if part.strip()]


def _detect_intent(command: str) -> str | None:
    if _contains_any_keyword(command, OPEN_KEYWORDS):
        return "open_app"
    if _contains_any_keyword(command, SEARCH_KEYWORDS):
        return "search_google"
    if _contains_any_keyword(command, TYPE_KEYWORDS):
        return "type"
    return None


def _extract_app(command: str) -> str:
    remainder = _remove_keywords(command, OPEN_KEYWORDS)
    words = [w for w in remainder.split() if w not in STOPWORDS]

    last_app = memory.get_context("last_open_app", "")

    # 🔥 CASE 1: open it / open that
    if not words or words[-1] in FOLLOW_UP_TERMS:
        if isinstance(last_app, str):
            return last_app.strip()
        return ""

    # 🔥 CASE 2: open it in edge / open that in chrome
    if any(term in words for term in FOLLOW_UP_TERMS):
        words = [w for w in words if w not in FOLLOW_UP_TERMS]

        if words:
            return words[-1]  # new app
        if isinstance(last_app, str):
            return last_app.strip()
        return ""

    # 🔥 NORMAL CASE
    return words[-1] if words else ""


def _extract_query(command: str) -> str:
    remainder = _remove_keywords(command, SEARCH_KEYWORDS)

    # clean basic stopwords
    query = re.sub(r"\b(for|about|on)\b", " ", remainder).strip()
    query = " ".join(query.split())

    last_query = memory.get_context("last_search_query", "")

    # 🔥 CASE 1: full follow-up (search that / search it)
    if not query or query in FOLLOW_UP_TERMS:
        if isinstance(last_query, str):
            return last_query.strip()
        return ""

    # 🔥 CASE 2: partial follow-up (search that but X)
    if any(term in query for term in FOLLOW_UP_TERMS) and isinstance(last_query, str):
        # remove follow-up words
        words = [w for w in query.split() if w not in FOLLOW_UP_TERMS]
        new_part = " ".join(words).strip()

        if new_part:
            return f"{last_query} {new_part}".strip()

        return last_query.strip()

    # 🔥 NORMAL CASE
    return query


def _extract_text(command: str) -> str:
    quoted = re.findall(r'"([^"]+)"', command)
    if quoted:
        return " ".join(quoted[-1].strip().split())

    text = _remove_keywords(command, TYPE_KEYWORDS)
    text = " ".join(text.split())

    last_text = memory.get_context("last_typed_text", "")

    # 🔥 CASE 1: type that / type it
    if not text or text in FOLLOW_UP_TERMS:
        if isinstance(last_text, str):
            return last_text.strip()
        return ""

    # 🔥 CASE 2: type that in uppercase / lowercase
    if any(term in text for term in FOLLOW_UP_TERMS) and isinstance(last_text, str):
        if "uppercase" in text:
            return last_text.upper()

        if "lowercase" in text:
            return last_text.lower()

        # remove follow-up words
        words = [w for w in text.split() if w not in FOLLOW_UP_TERMS]
        new_part = " ".join(words).strip()

        if new_part:
            return f"{last_text} {new_part}".strip()

        return last_text.strip()

    # 🔥 NORMAL CASE
    return text


def _contains_any_keyword(command: str, keywords: tuple[str, ...]) -> bool:
    tokens = command.split()

    for keyword in keywords:
        keyword_tokens = keyword.split()
        size = len(keyword_tokens)

        for index in range(0, len(tokens) - size + 1):
            if tokens[index : index + size] == keyword_tokens:
                return True

    return False


def _remove_keywords(command: str, keywords: tuple[str, ...]) -> str:
    tokens = command.split()
    sorted_keywords = sorted(keywords, key=lambda value: len(value.split()), reverse=True)

    result: list[str] = []
    index = 0

    while index < len(tokens):
        matched = False
        for keyword in sorted_keywords:
            keyword_tokens = keyword.split()
            size = len(keyword_tokens)

            if tokens[index : index + size] == keyword_tokens:
                index += size
                matched = True
                break

        if not matched:
            result.append(tokens[index])
            index += 1

    return " ".join(result).strip()


def _is_copy(command: str) -> bool:
    tokens = command.split()
    return "copy" in tokens


def _is_paste(command: str) -> bool:
    tokens = command.split()
    return "paste" in tokens


def _extract_json_payload(response: str) -> str:
    stripped = response.strip()
    if not stripped:
        return ""

    if stripped.startswith("[") and stripped.endswith("]"):
        return stripped

    fenced_match = re.search(r"```(?:json)?\s*(\[.*?\])\s*```", stripped, flags=re.DOTALL)
    if fenced_match:
        return fenced_match.group(1).strip()

    first_bracket = stripped.find("[")
    last_bracket = stripped.rfind("]")

    if first_bracket != -1 and last_bracket != -1 and last_bracket > first_bracket:
        return stripped[first_bracket : last_bracket + 1].strip()

    return ""

def _build_rule_based_tasks(command: str) -> list[dict]:
    tasks = []

    words = command.split()

    # OPEN APP
    for word in words:
        if word in ["chrome", "notepad", "calculator", "edge"]:
            tasks.append({"action": "open_app", "value": word})
            return tasks

    # SEARCH
    if any(k in command for k in ["search", "find", "google"]):
        query = command.replace("search", "").replace("find", "").replace("google", "").strip()
        if query:
            tasks.append({"action": "search_google", "value": query})
            return tasks

    # TYPE
    if any(k in command for k in ["type", "write", "enter"]):
        text = command.replace("type", "").replace("write", "").replace("enter", "").strip()
        if text:
            tasks.append({"action": "type", "value": text})
            return tasks

    return []