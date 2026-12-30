"""Tests for the rule-based explanation engine."""

import pytest

from explainer import engine
from explainer.engine import explain_error

EXPECTED_RULE_IDS = {
    "python-nameerror",
    "python-indentationerror",
    "python-syntaxerror",
    "python-typeerror",
    "python-indexerror",
    "python-zerodivisionerror",
    "javascript-referenceerror",
    "javascript-typeerror",
}

# One realistic pasted error for each of the eight knowledge-base rules.
SAMPLE_ERRORS = [
    (
        "python",
        "Traceback (most recent call last):\n"
        '  File "main.py", line 1, in <module>\n'
        "    print(score)\n"
        "NameError: name 'score' is not defined",
        "python-nameerror",
        "NameError",
    ),
    (
        "python",
        '  File "main.py", line 2\n'
        "    print('hi')\n"
        "IndentationError: expected an indented block after 'if' statement on line 1",
        "python-indentationerror",
        "IndentationError",
    ),
    (
        "python",
        '  File "main.py", line 1\n'
        '    if True print("hi")\n'
        "           ^^^^^\n"
        "SyntaxError: invalid syntax",
        "python-syntaxerror",
        "SyntaxError",
    ),
    (
        "python",
        "TypeError: unsupported operand type(s) for +: 'int' and 'str'",
        "python-typeerror",
        "TypeError",
    ),
    (
        "python",
        "Traceback (most recent call last):\n"
        '  File "main.py", line 3, in <module>\n'
        "    print(items[5])\n"
        "IndexError: list index out of range",
        "python-indexerror",
        "IndexError",
    ),
    (
        "python",
        "ZeroDivisionError: division by zero",
        "python-zerodivisionerror",
        "ZeroDivisionError",
    ),
    (
        "javascript",
        "ReferenceError: score is not defined",
        "javascript-referenceerror",
        "ReferenceError",
    ),
    (
        "javascript",
        "TypeError: Cannot read properties of undefined (reading 'name')",
        "javascript-typeerror",
        "TypeError",
    ),
]


def test_knowledge_base_has_eight_complete_rules():
    rules = engine.load_rules()

    assert len(rules) == 8
    assert {rule["id"] for rule in rules} == EXPECTED_RULE_IDS

    by_language = {"python": 0, "javascript": 0}
    required_text_fields = ("title", "meaning")
    required_list_fields = (
        "strong_terms",
        "detail_terms",
        "causes",
        "fixes",
        "prevention",
    )

    for rule in rules:
        assert rule["language"] in by_language
        by_language[rule["language"]] += 1

        for field in required_text_fields:
            assert isinstance(rule[field], str) and rule[field].strip()

        for field in required_list_fields:
            assert isinstance(rule[field], list) and rule[field]
            assert all(isinstance(item, str) and item.strip() for item in rule[field])

        # Every rule must still be findable if only its error name is pasted.
        assert rule["title"].lower() in rule["strong_terms"]

    assert by_language == {"python": 6, "javascript": 2}


@pytest.mark.parametrize(
    "language,message,expected_id,expected_title", SAMPLE_ERRORS
)
def test_each_supported_error_returns_its_explanation(
    language, message, expected_id, expected_title
):
    result = explain_error(language, message)

    assert result["matched"] is True
    assert result["error_id"] == expected_id
    assert result["title"] == expected_title
    assert result["language"] == language
    assert result["suggested_language"] is None
    assert isinstance(result["meaning"], str) and result["meaning"].strip()

    for field in ("causes", "fixes", "prevention"):
        assert isinstance(result[field], list) and result[field]
        assert all(isinstance(item, str) and item.strip() for item in result[field])


def test_matching_ignores_case_and_extra_whitespace():
    result = explain_error(
        "Python",
        "  NAMEERROR:\n\n   name 'score' is not defined  ",
    )

    assert result["matched"] is True
    assert result["title"] == "NameError"
    assert result["language"] == "python"


def test_language_name_is_normalized():
    result = explain_error("  JavaScript  ", "ReferenceError: total is not defined")

    assert result["matched"] is True
    assert result["language"] == "javascript"


@pytest.mark.parametrize(
    "language,message,expected_title",
    [
        ("python", "name 'total' is not defined", "NameError"),
        ("python", "list index out of range", "IndexError"),
        ("python", "division by zero", "ZeroDivisionError"),
        ("python", "unterminated string literal", "SyntaxError"),
        ("javascript", "Cannot read properties of null (reading 'value')", "TypeError"),
        ("javascript", "Cannot access 'count' before initialization", "ReferenceError"),
        ("javascript", "items is not iterable", "TypeError"),
    ],
)
def test_detail_terms_match_without_the_error_name(language, message, expected_title):
    result = explain_error(language, message)

    assert result["matched"] is True
    assert result["title"] == expected_title


def test_unknown_error_returns_a_helpful_fallback():
    result = explain_error("python", "RecursionError: maximum recursion depth exceeded")

    assert result["matched"] is False
    assert result["error_id"] is None
    assert result["language"] == "python"
    assert result["suggested_language"] is None
    assert result["title"] == "Error not recognized yet"
    assert "RecursionError" not in result["meaning"]
    for field in ("causes", "fixes", "prevention"):
        assert isinstance(result[field], list) and result[field]


def test_unknown_javascript_syntax_error_is_not_called_python():
    # JavaScript also has SyntaxError, but only Python rules cover it in this
    # version. A bare shared error name must not trigger a false Python hint.
    result = explain_error("javascript", "SyntaxError: Unexpected token '}' in JSON")

    assert result["matched"] is False
    assert result["title"] == "Error not recognized yet"
    assert result["suggested_language"] is None


def test_javascript_error_selected_as_python_suggests_javascript():
    result = explain_error("python", "ReferenceError: score is not defined")

    assert result["matched"] is False
    assert result["title"] == "Language mismatch"
    assert result["language"] == "python"
    assert result["suggested_language"] == "javascript"
    assert "JavaScript" in result["meaning"]
    assert "Python" in result["meaning"]


def test_python_error_selected_as_javascript_suggests_python():
    result = explain_error(
        "javascript",
        "NameError: name 'score' is not defined",
    )

    assert result["matched"] is False
    assert result["title"] == "Language mismatch"
    assert result["language"] == "javascript"
    assert result["suggested_language"] == "python"
    assert "Python" in result["meaning"]


def test_shared_type_error_name_uses_the_selected_language():
    python_result = explain_error(
        "python",
        "TypeError: unsupported operand type(s) for +: 'int' and 'str'",
    )
    javascript_result = explain_error(
        "python",
        "TypeError: Cannot read properties of undefined (reading 'name')",
    )

    assert python_result["matched"] is True
    assert python_result["error_id"] == "python-typeerror"
    assert javascript_result["matched"] is False
    assert javascript_result["title"] == "Language mismatch"
    assert javascript_result["suggested_language"] == "javascript"


@pytest.mark.parametrize(
    "language,message,expected_fragment",
    [
        ("ruby", "NameError: name 'x' is not defined", "supported language"),
        (None, "NameError: name 'x' is not defined", "supported language"),
        (123, "NameError: name 'x' is not defined", "supported language"),
        ("python", "", "paste an error message"),
        ("python", "   \n\t  ", "paste an error message"),
        ("python", None, "paste an error message"),
        ("python", ["NameError"], "paste an error message"),
        ("python", "x" * 4001, "4,000"),
    ],
)
def test_invalid_input_raises_a_readable_value_error(
    language, message, expected_fragment
):
    with pytest.raises(ValueError) as error_info:
        explain_error(language, message)

    assert expected_fragment in str(error_info.value)


def test_message_at_the_length_limit_is_accepted():
    result = explain_error("python", "x" * 4000)

    assert result["matched"] is False
    assert result["title"] == "Error not recognized yet"


def test_results_are_copies_of_knowledge_base_lists():
    first = explain_error("python", "NameError: name 'x' is not defined")
    first["causes"].append("This edit must not leak into the knowledge base.")
    first["causes"].clear()

    second = explain_error("python", "NameError: name 'x' is not defined")
    assert len(second["causes"]) >= 2
