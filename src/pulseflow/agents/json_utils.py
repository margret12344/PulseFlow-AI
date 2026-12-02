"""Reading the JSON answers of a small language model.

Small models regularly break the JSON they were asked for, most often with
Arabic text: a quote or a line break inside the "reasoning" sentence, a
trailing comma, or a missing closing brace. Instead of failing the whole
analysis for that, we first try strict parsing and then fall back to pulling
the three expected fields out of the text.
"""

import json
import re
from typing import Any

SNIPPET_LENGTH = 300

# Fields the agents ask the model for, besides the main value (category or
# priority).
_FREE_TEXT_STOPS = ("category", "priority", "confidence")


def snippet(text: str, limit: int = SNIPPET_LENGTH) -> str:
    """A short one-line excerpt of a model answer, for error messages."""

    return " ".join(text.split())[:limit]


def _loads(text: str) -> dict[str, Any] | None:
    try:
        # strict=False allows raw line breaks inside strings.
        value = json.loads(text, strict=False)
    except json.JSONDecodeError:
        return None

    return value if isinstance(value, dict) else None


def _number(text: str, key: str) -> float | None:
    match = re.search(rf'"{key}"\s*:\s*"?(-?\d+(?:\.\d+)?)"?', text)

    return float(match.group(1)) if match else None


def _short_text(text: str, key: str) -> str | None:
    match = re.search(rf'"{key}"\s*:\s*"([^"\n]*)"', text)

    return match.group(1).strip() if match else None


def _free_text(text: str, key: str) -> str | None:
    stops = "|".join(_FREE_TEXT_STOPS)
    complete = re.search(
        rf'"{key}"\s*:\s*"(.*?)"\s*(?:,\s*"(?:{stops})"|\}}|$)',
        text,
        re.DOTALL,
    )

    if complete:
        return complete.group(1).strip() or None

    # The answer was cut off before the closing quote: keep what is there.
    unfinished = re.search(rf'"{key}"\s*:\s*"(.*)$', text, re.DOTALL)

    if unfinished:
        return re.sub(r'["\s}`]+$', "", unfinished.group(1)).strip() or None

    return None


def parse_model_json(text: str, *, value_key: str) -> dict[str, Any] | None:
    """Parse a model answer into a dict, or return None if it is unusable.

    ``value_key`` is the main field: "category" or "priority". The result has
    that key and, when present, "confidence" and "reasoning".
    """

    match = re.search(r"\{.*\}", text, re.DOTALL)

    if match:
        parsed = _loads(match.group())

        if parsed is not None:
            return parsed

    value = _short_text(text, value_key)

    if value is None:
        return None

    result: dict[str, Any] = {value_key: value}
    confidence = _number(text, "confidence")
    reasoning = _free_text(text, "reasoning")

    if confidence is not None:
        result["confidence"] = confidence

    if reasoning is not None:
        result["reasoning"] = reasoning

    return result