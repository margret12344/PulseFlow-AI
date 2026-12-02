from typing import Any

from pulseflow.agents.json_utils import parse_model_json, snippet
from pulseflow.agents.language import detect_language, free_text_instruction
from pulseflow.llm.client import OllamaClient

CATEGORIES = [
    "Software Failure",
    "Facilities",
    "Medical Equipment Failure",
    "Network",
    "Access/Permissions",
    "Billing",
]

# A small model sometimes translates the category name when the ticket is in
# Arabic. These are accepted and mapped back to the exact English value.
CATEGORY_ALIASES = {
    "الشبكات": "Network",
    "الشبكة": "Network",
    "أعطال البرمجيات": "Software Failure",
    "البرمجيات": "Software Failure",
    "الحسابات والصلاحيات": "Access/Permissions",
    "الصلاحيات": "Access/Permissions",
    "المرافق والتجهيزات": "Facilities",
    "المرافق": "Facilities",
    "أعطال الأجهزة الطبية": "Medical Equipment Failure",
    "الأجهزة الطبية": "Medical Equipment Failure",
    "الفواتير والحسابات المالية": "Billing",
    "الفواتير": "Billing",
}


SYSTEM_PROMPT = """
You are a hospital IT support ticket classification agent.

Your task is to classify IT support tickets into exactly one category.

Available categories:
- Software Failure
- Facilities
- Medical Equipment Failure
- Network
- Access/Permissions
- Billing

Rules:
1. Select only one category from the available categories.
2. Do not invent categories.
3. Base your decision only on the ticket description.
4. Return valid JSON only.
5. Confidence must be a number between 0 and 1.
6. The "category" value must always be copied exactly from the available
   categories above, in English, even if the ticket is written in another
   language. Never translate it.

Required JSON format:
{
    "category": "Network",
    "confidence": 0.95,
    "reasoning": "Brief explanation"
}
"""


class ClassificationError(Exception):
    """Raised when ticket classification fails."""


def normalize_category(value: Any) -> Any:
    """Map a model answer to an exact category name when it clearly is one."""

    if not isinstance(value, str):
        return value

    cleaned = value.strip()

    if cleaned in CATEGORIES:
        return cleaned

    for category in CATEGORIES:
        if category.casefold() == cleaned.casefold():
            return category

    return CATEGORY_ALIASES.get(cleaned, cleaned)


def classify_ticket(
    description: str,
    llm_client: OllamaClient,
) -> dict[str, Any]:
    """
    Classify a hospital IT support ticket.

    Args:
        description: Ticket description.
        llm_client: Existing Ollama client instance.

    Returns:
        Dictionary containing category, confidence, and reasoning.

    Raises:
        ValueError: If the description is empty.
        ClassificationError: If the model returns invalid output.
    """

    if not description or not description.strip():
        raise ValueError("Ticket description cannot be empty.")

    language = detect_language(description)
    language_rule = free_text_instruction(language, 'the "reasoning" value')

    prompt = f"""
Classify the following hospital IT support ticket.

Ticket description:
{description}

Return the classification in the required JSON format.
{language_rule}
The "category" value must stay in English, exactly as listed.
"""

    try:
        response = llm_client.generate(
            prompt=prompt,
            system_prompt=SYSTEM_PROMPT,
            # Arabic needs many more tokens than English for the same text.
            num_predict=512 if language == "ar" else 256,
            json_mode=True,
        )

        result = parse_model_json(response, value_key="category")

        if result is None:
            raise ClassificationError(
                "The model did not return a valid JSON object: "
                f"{snippet(response)}"
            )

        category = normalize_category(result.get("category"))
        confidence = result.get("confidence")
        reasoning = result.get("reasoning")

        if category not in CATEGORIES:
            raise ClassificationError(
                f"Invalid category returned by model: {category}"
            )

        if (
            not isinstance(confidence, (int, float))
            or isinstance(confidence, bool)
            or not 0 <= confidence <= 1
        ):
            raise ClassificationError(
                "Confidence must be a number between 0 and 1."
            )

        if not isinstance(reasoning, str) or not reasoning.strip():
            raise ClassificationError(
                "The model did not provide a valid reasoning."
            )

        return {
            "category": category,
            "confidence": float(confidence),
            "reasoning": reasoning.strip(),
        }

    except ClassificationError:
        raise

    except (TypeError, AttributeError) as exc:
        raise ClassificationError(
            "Failed to parse the model classification response."
        ) from exc

    except Exception as exc:
        raise ClassificationError(
            "Ticket classification failed."
        ) from exc