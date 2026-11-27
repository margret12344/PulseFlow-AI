import json
import re
from typing import Any

from pulseflow.llm.client import OllamaClient

CATEGORIES = [
    "Software Failure",
    "Facilities",
    "Medical Equipment Failure",
    "Network",
    "Access/Permissions",
    "Billing",
]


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

Required JSON format:
{
    "category": "Network",
    "confidence": 0.95,
    "reasoning": "Brief explanation"
}
"""


class ClassificationError(Exception):
    """Raised when ticket classification fails."""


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

    prompt = f"""
Classify the following hospital IT support ticket.

Ticket description:
{description}

Return the classification in the required JSON format.
"""

    try:
        response = llm_client.generate(
            prompt=prompt,
            system_prompt=SYSTEM_PROMPT,
            num_predict=256,
        )

        # Extract JSON even if the model wraps it in Markdown.
        match = re.search(r"\{.*\}", response, re.DOTALL)

        if not match:
            raise ClassificationError(
                "The model did not return a valid JSON object."
            )

        result = json.loads(match.group())

        category = result.get("category")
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

    except (json.JSONDecodeError, TypeError, AttributeError) as exc:
        raise ClassificationError(
            "Failed to parse the model classification response."
        ) from exc

    except Exception as exc:
        raise ClassificationError(
            "Ticket classification failed."
        ) from exc