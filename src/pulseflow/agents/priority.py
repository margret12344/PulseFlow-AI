from typing import Any

from pulseflow.agents.json_utils import parse_model_json, snippet
from pulseflow.agents.language import detect_language, free_text_instruction
from pulseflow.llm.client import OllamaClient

PRIORITIES = ["Low", "Medium", "High", "Critical"]

# A small model sometimes translates the priority when the ticket is in Arabic.
# These are accepted and mapped back to the exact English value.
PRIORITY_ALIASES = {
    "منخفضة": "Low",
    "منخفض": "Low",
    "متوسطة": "Medium",
    "متوسط": "Medium",
    "عالية": "High",
    "عالي": "High",
    "حرجة": "Critical",
    "حرج": "Critical",
}


SYSTEM_PROMPT = """
You are a hospital IT support ticket priority assessment agent.

Assess the urgency and operational impact of the ticket.

Available priorities:
- Low: Minor issue with little operational impact.
- Medium: Issue affects an individual user or a limited workflow.
- High: Significant disruption affecting multiple users or an important service.
- Critical: Severe disruption affecting essential hospital IT operations
  or creating an immediate operational risk.

Rules:
1. Use only the ticket description.
2. Never assume a medical emergency or patient harm from vague wording.
3. Do not classify an issue as Critical without explicit evidence of severe impact.
4. Do not use the ticket's existing status or resolution information.
5. Return valid JSON only.
6. Confidence must be between 0 and 1.
7. The "priority" value must always be one of Low, Medium, High, Critical, in
   English, even if the ticket is written in another language. Never translate
   it.

Required JSON:
{
    "priority": "High",
    "confidence": 0.90,
    "reasoning": "Brief explanation"
}
"""


class PriorityAssessmentError(Exception):
    """Raised when priority assessment fails."""


def normalize_priority(value: Any) -> Any:
    """Map a model answer to an exact priority name when it clearly is one."""

    if not isinstance(value, str):
        return value

    cleaned = value.strip()

    if cleaned in PRIORITIES:
        return cleaned

    for priority in PRIORITIES:
        if priority.casefold() == cleaned.casefold():
            return priority

    return PRIORITY_ALIASES.get(cleaned, cleaned)


def assess_priority(
    description: str,
    llm_client: OllamaClient,
) -> dict[str, Any]:

    if not description or not description.strip():
        raise ValueError("Ticket description cannot be empty.")

    language = detect_language(description)
    language_rule = free_text_instruction(language, 'the "reasoning" value')

    prompt = f"""
Assess the priority of this hospital IT support ticket.

Ticket description:
{description}

Return the result in the required JSON format.
{language_rule}
The "priority" value must stay in English: Low, Medium, High or Critical.
"""

    try:
        response = llm_client.generate(
            prompt=prompt,
            system_prompt=SYSTEM_PROMPT,
            # Arabic needs many more tokens than English for the same text.
            num_predict=512 if language == "ar" else 256,
            json_mode=True,
        )

        result = parse_model_json(response, value_key="priority")

        if result is None:
            raise PriorityAssessmentError(
                "The model did not return a valid JSON object: "
                f"{snippet(response)}"
            )

        priority = normalize_priority(result.get("priority"))
        confidence = result.get("confidence")
        reasoning = result.get("reasoning")

        if priority not in PRIORITIES:
            raise PriorityAssessmentError(
                f"Invalid priority returned: {priority}"
            )

        if (
            not isinstance(confidence, (int, float))
            or isinstance(confidence, bool)
            or not 0 <= confidence <= 1
        ):
            raise PriorityAssessmentError(
                "Confidence must be between 0 and 1."
            )

        if not isinstance(reasoning, str) or not reasoning.strip():
            raise PriorityAssessmentError(
                "A valid reasoning is required."
            )

        return {
            "priority": priority,
            "confidence": float(confidence),
            "reasoning": reasoning.strip(),
        }

    except PriorityAssessmentError:
        raise

    except (TypeError, AttributeError) as exc:
        raise PriorityAssessmentError(
            "Failed to parse priority assessment response."
        ) from exc

    except Exception as exc:
        raise PriorityAssessmentError(
            "Priority assessment failed."
        ) from exc