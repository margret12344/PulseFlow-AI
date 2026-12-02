"""Reply-language handling for the AI agents.

Free-text answers (reasoning, suggested resolution) follow the language of the
ticket: Arabic tickets get Arabic answers, English tickets English ones. The
language is detected here, in code, instead of being left for a small model to
guess. Machine-readable values (category, priority, JSON keys) always stay in
English so they keep matching the database.
"""

import re

_ARABIC_LETTERS = re.compile(
    "[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufeff]"
)
_LATIN_LETTERS = re.compile(r"[A-Za-z]")

# An Arabic ticket often contains English terms (VPN, Wi-Fi, PACS...), so it
# counts as Arabic as soon as a good share of its letters are Arabic.
ARABIC_SHARE_THRESHOLD = 0.4


def detect_language(text: str) -> str:
    """Return "ar" for Arabic tickets and "en" for everything else."""

    arabic = len(_ARABIC_LETTERS.findall(text))
    latin = len(_LATIN_LETTERS.findall(text))
    letters = arabic + latin

    if letters == 0:
        return "en"

    return "ar" if arabic / letters >= ARABIC_SHARE_THRESHOLD else "en"


def free_text_instruction(language: str, fields: str) -> str:
    """Tell the model which language to write ``fields`` in."""

    if language == "ar":
        return (
            f"Write {fields} in clear, simple Modern Standard Arabic, because "
            "the ticket is written in Arabic. Keep technical terms, product "
            "names and acronyms (for example Wi-Fi, VPN, DNS, PACS) in English "
            "letters."
        )

    return f"Write {fields} in English."


def resolution_instruction(language: str) -> str:
    if language == "ar":
        return (
            "Write the entire suggestion in clear, simple Modern Standard "
            "Arabic, because the ticket is written in Arabic. The knowledge "
            "base context may be in English: translate its meaning faithfully, "
            "but keep commands, file paths, product names, acronyms and "
            "document titles exactly as written. Keep it short: at most 6 "
            "numbered steps, each one short sentence."
        )

    return (
        "Write the entire suggestion in English. Keep it short: at most 6 "
        "numbered steps, each one short sentence."
    )