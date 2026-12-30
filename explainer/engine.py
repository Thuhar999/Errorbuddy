"""Rule-based explanation engine for Error Buddy.

The engine reads common error rules from data/errors.json and matches a
pasted error message against them. It never runs submitted code and does
not use AI.
"""

import json
from pathlib import Path

# Build paths from this file's location so the app works from any folder.
BASE_DIR = Path(__file__).resolve().parent.parent
KNOWLEDGE_BASE_PATH = BASE_DIR / "data" / "errors.json"

SUPPORTED_LANGUAGES = ("python", "javascript")
LANGUAGE_NAMES = {
    "python": "Python",
    "javascript": "JavaScript",
}
MAX_ERROR_MESSAGE_LENGTH = 4000


def load_rules(path=KNOWLEDGE_BASE_PATH):
    """Load and return the list of error rules from the JSON knowledge base."""
    with Path(path).open("r", encoding="utf-8") as file:
        return json.load(file)


# Load the rules once when the app starts. Requests reuse this list.
RULES = load_rules()


def _normalize(text):
    """Lowercase text and collapse repeated whitespace for stable matching."""
    return " ".join(text.lower().split())


def _matching_terms(terms, normalized_message):
    """Return the terms that appear inside the normalized error message."""
    matches = []
    for term in terms:
        normalized_term = _normalize(term)
        if normalized_term and normalized_term in normalized_message:
            matches.append(normalized_term)
    return matches


def _score_rule(rule, normalized_message):
    """Score one rule against a message, or return None if it does not match.

    Evidence levels:
      3 = both the error name and a message detail matched (strongest)
      2 = only a message detail matched
      1 = only the error name matched (weakest)

    More specific matches win when several rules can match the same message.
    """
    detail_matches = _matching_terms(rule["detail_terms"], normalized_message)
    strong_matches = _matching_terms(rule["strong_terms"], normalized_message)

    if not detail_matches and not strong_matches:
        return None

    level = (2 if detail_matches else 0) + (1 if strong_matches else 0)
    all_matches = detail_matches + strong_matches

    return {
        "rule": rule,
        "level": level,
        "longest_match": max(len(term) for term in all_matches),
        "number_of_matches": len(all_matches),
    }


def _best_match(rules, normalized_message):
    """Return the highest-scoring match from a list of rules, or None."""
    best = None

    for rule in rules:
        match = _score_rule(rule, normalized_message)
        if match is None:
            continue

        if best is None or (
            match["level"],
            match["longest_match"],
            match["number_of_matches"],
        ) > (
            best["level"],
            best["longest_match"],
            best["number_of_matches"],
        ):
            best = match

    return best


def _rule_response(rule):
    """Turn a matched knowledge-base rule into the API response shape."""
    return {
        "matched": True,
        "error_id": rule["id"],
        "language": rule["language"],
        "title": rule["title"],
        "meaning": rule["meaning"],
        "causes": list(rule["causes"]),
        "fixes": list(rule["fixes"]),
        "prevention": list(rule["prevention"]),
        "suggested_language": None,
    }


def _fallback_response(language, suggested_language=None):
    """Build a helpful response when no rule matches in the selected language."""
    selected_name = LANGUAGE_NAMES[language]

    if suggested_language is not None:
        suggested_name = LANGUAGE_NAMES[suggested_language]
        return {
            "matched": False,
            "error_id": None,
            "language": language,
            "title": "Language mismatch",
            "meaning": (
                f"This message looks like a {suggested_name} error, but "
                f"{selected_name} is selected. Choose {suggested_name} from the "
                "language menu and press Explain Error again."
            ),
            "causes": [
                f"The message contains wording usually produced by {suggested_name}.",
                f"The language selector is currently set to {selected_name}.",
            ],
            "fixes": [
                f"Change the language selector to {suggested_name}.",
                "Press Explain Error again so the message is matched against the right rules.",
            ],
            "prevention": [
                "Check the language selector before submitting an error message.",
                "Paste the original error message without rewriting its wording.",
            ],
            "suggested_language": suggested_language,
        }

    return {
        "matched": False,
        "error_id": None,
        "language": language,
        "title": "Error not recognized yet",
        "meaning": (
            f"Error Buddy does not have a rule for this {selected_name} message "
            "yet. It may be outside the eight common errors in this version, or "
            "the message may be incomplete."
        ),
        "causes": [
            "The pasted text may not include the final error line, such as 'NameError: ...'.",
            "The selected language may not match the language that produced the error.",
            "This version only recognizes eight common Python and JavaScript errors.",
        ],
        "fixes": [
            "Paste the final line of the error message, including the error name.",
            "Check that the correct language is selected.",
            "Read the line number in the traceback, then inspect that line and the line just before it.",
        ],
        "prevention": [
            "Keep the full error message when asking for help.",
            "Check spelling, indentation, and variable names before running your code.",
        ],
        "suggested_language": None,
    }


def explain_error(language, error_message):
    """Validate input and return a structured explanation for one error message.

    Raises:
        ValueError: If the language is unsupported or the message is empty/long.
    """
    if not isinstance(language, str) or language.strip().lower() not in SUPPORTED_LANGUAGES:
        raise ValueError("Please choose a supported language: Python or JavaScript.")

    if not isinstance(error_message, str) or not error_message.strip():
        raise ValueError("Please paste an error message.")

    if len(error_message) > MAX_ERROR_MESSAGE_LENGTH:
        raise ValueError("Error message must be 4,000 characters or fewer.")

    selected_language = language.strip().lower()
    normalized_message = _normalize(error_message)

    rules_by_language = {code: [] for code in SUPPORTED_LANGUAGES}
    for rule in RULES:
        if rule["language"] in rules_by_language:
            rules_by_language[rule["language"]].append(rule)

    selected_match = _best_match(rules_by_language[selected_language], normalized_message)

    # Check the other language too. This lets us notice when the user selected
    # the wrong language instead of returning a misleading explanation.
    other_language = next(
        code for code in SUPPORTED_LANGUAGES if code != selected_language
    )
    other_match = _best_match(rules_by_language[other_language], normalized_message)

    # Only a message detail (level 2 or 3) is strong enough to suggest that the
    # user picked the wrong language. A bare shared name such as "SyntaxError"
    # must not make us claim that a JavaScript message is really Python.
    if other_match is not None and other_match["level"] >= 2:
        if selected_match is None:
            return _fallback_response(selected_language, other_language)

        # Another language has stronger evidence: both name and detail matched,
        # or a detail matched while our selected language only matched an error name.
        other_is_more_specific = (
            other_match["level"] == 3 and selected_match["level"] < 3
        ) or (
            other_match["level"] == 2 and selected_match["level"] == 1
        )
        if other_is_more_specific:
            return _fallback_response(selected_language, other_language)

    if selected_match is None:
        return _fallback_response(selected_language)

    return _rule_response(selected_match["rule"])
