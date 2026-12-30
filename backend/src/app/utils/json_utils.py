import json
import re
from typing import Any


FENCED_JSON_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def parse_json_object(raw: str) -> dict[str, Any]:
    text = raw.strip()
    match = FENCED_JSON_RE.search(text)
    if match:
        text = match.group(1).strip()
    return json.loads(text)


def coerce_json_object(raw: str) -> dict[str, Any]:
    try:
        return parse_json_object(raw)
    except json.JSONDecodeError as exc:
        start = raw.find("{")
        end = raw.rfind("}")
        if start >= 0 and end > start:
            try:
                return json.loads(raw[start : end + 1])
            except json.JSONDecodeError:
                pass
        salvaged = salvage_partial_array_object(raw, keys=("items", "recommended_words"))
        if salvaged is not None:
            return salvaged
        raise exc


def salvage_partial_array_object(raw: str, keys: tuple[str, ...]) -> dict[str, Any] | None:
    """Recover completed objects from a top-level JSON array cut off mid-generation."""
    for key in keys:
        key_match = re.search(rf'"{re.escape(key)}"\s*:\s*\[', raw)
        if not key_match:
            continue
        items = complete_objects_from_array(raw[key_match.end() :])
        if items:
            return {key: items}
    return None


def complete_objects_from_array(text: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    in_string = False
    escaped = False
    depth = 0
    object_start: int | None = None

    for index, char in enumerate(text):
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
            continue
        if char == "{":
            if depth == 0:
                object_start = index
            depth += 1
            continue
        if char == "}":
            if depth == 0:
                continue
            depth -= 1
            if depth == 0 and object_start is not None:
                try:
                    item = json.loads(text[object_start : index + 1])
                except json.JSONDecodeError:
                    object_start = None
                    continue
                if isinstance(item, dict):
                    items.append(item)
                object_start = None
            continue
        if char == "]" and depth == 0:
            break

    return items
