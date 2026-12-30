"""Tests for the Flask page and POST /api/explain endpoint."""

import json

import pytest

from app import app

API_SAMPLES = [
    ("python", "NameError: name 'score' is not defined", "NameError"),
    ("python", "IndentationError: expected an indented block", "IndentationError"),
    ("python", "SyntaxError: invalid syntax", "SyntaxError"),
    (
        "python",
        "TypeError: unsupported operand type(s) for +: 'int' and 'str'",
        "TypeError",
    ),
    ("python", "IndexError: list index out of range", "IndexError"),
    ("python", "ZeroDivisionError: division by zero", "ZeroDivisionError"),
    ("javascript", "ReferenceError: score is not defined", "ReferenceError"),
    (
        "javascript",
        "TypeError: Cannot read properties of undefined (reading 'name')",
        "TypeError",
    ),
]


@pytest.fixture
def client():
    app.config.update(TESTING=True)
    with app.test_client() as test_client:
        yield test_client


def post_json(client, payload):
    return client.post("/api/explain", json=payload)


def test_home_page_loads(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.mimetype == "text/html"
    html = response.get_data(as_text=True)
    assert "Error Buddy" in html
    assert 'id="explain-form"' in html
    assert 'id="result-panel"' in html


@pytest.mark.parametrize("language,message,expected_title", API_SAMPLES)
def test_explain_returns_a_rule_based_match(
    client, language, message, expected_title
):
    response = post_json(
        client, {"language": language, "error_message": message}
    )

    assert response.status_code == 200
    assert response.is_json
    data = response.get_json()

    assert data["matched"] is True
    assert data["language"] == language
    assert data["title"] == expected_title
    assert data["error_id"].startswith(language + "-")
    assert data["suggested_language"] is None
    assert isinstance(data["meaning"], str) and data["meaning"].strip()

    for field in ("causes", "fixes", "prevention"):
        assert isinstance(data[field], list) and data[field]
        assert all(isinstance(item, str) and item.strip() for item in data[field])


def test_explain_returns_200_with_fallback_for_unknown_error(client):
    response = post_json(
        client,
        {"language": "python", "error_message": "RecursionError: too deep"},
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["matched"] is False
    assert data["error_id"] is None
    assert data["title"] == "Error not recognized yet"
    assert data["suggested_language"] is None
    assert data["causes"] and data["fixes"] and data["prevention"]


def test_explain_does_not_mislabel_javascript_syntax_error(client):
    response = post_json(
        client,
        {
            "language": "javascript",
            "error_message": "SyntaxError: Unexpected token '}' in JSON",
        },
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["matched"] is False
    assert data["title"] == "Error not recognized yet"
    assert data["suggested_language"] is None


def test_explain_flags_a_language_mismatch(client):
    response = post_json(
        client,
        {"language": "python", "error_message": "ReferenceError: score is not defined"},
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["matched"] is False
    assert data["title"] == "Language mismatch"
    assert data["language"] == "python"
    assert data["suggested_language"] == "javascript"


def test_explain_accepts_uppercase_language(client):
    response = post_json(
        client,
        {"language": "Python", "error_message": "IndexError: list index out of range"},
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["matched"] is True
    assert data["language"] == "python"


@pytest.mark.parametrize(
    "payload,expected_fragment",
    [
        ({}, "supported language"),
        ({"language": "python"}, "paste an error message"),
        ({"language": "ruby", "error_message": "NameError: x"}, "supported language"),
        ({"language": "python", "error_message": "   "}, "paste an error message"),
        ({"language": "python", "error_message": None}, "paste an error message"),
        ({"language": "python", "error_message": 42}, "paste an error message"),
        ({"language": "python", "error_message": ["x"]}, "paste an error message"),
        ({"language": "javascript", "error_message": "x" * 4001}, "4,000"),
    ],
)
def test_explain_rejects_invalid_fields_with_400_json(
    client, payload, expected_fragment
):
    response = post_json(client, payload)

    assert response.status_code == 400
    assert response.is_json
    data = response.get_json()
    assert isinstance(data["error"], str)
    assert expected_fragment in data["error"]


def test_explain_rejects_missing_json_body(client):
    response = client.post("/api/explain", data="language=python")

    assert response.status_code == 400
    assert response.is_json
    assert response.get_json()["error"] == "Request body must be valid JSON."


def test_explain_rejects_malformed_json(client):
    response = client.post(
        "/api/explain",
        data="{not valid json",
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "Request body must be valid JSON."


def test_explain_rejects_non_object_json(client):
    response = client.post("/api/explain", json=["NameError"])

    assert response.status_code == 400
    assert response.get_json()["error"] == "Request body must be valid JSON."


def test_message_at_the_length_limit_is_not_rejected_as_too_large(client):
    # json.dumps escapes each emoji, so this 4,000-character message becomes a
    # much larger request body. It must still be accepted because it is valid.
    payload = {"language": "python", "error_message": "\U0001f600" * 4000}
    response = client.post(
        "/api/explain",
        data=json.dumps(payload),
        content_type="application/json",
    )

    assert response.status_code == 200
    assert response.get_json()["matched"] is False


def test_explain_rejects_oversized_request_with_json_413(client):
    response = post_json(
        client,
        {"language": "python", "error_message": "x" * (70 * 1024)},
    )

    assert response.status_code == 413
    assert response.is_json
    assert response.get_json()["error"] == "Request body is too large."


def test_explain_does_not_echo_script_tags(client):
    response = post_json(
        client,
        {
            "language": "python",
            "error_message": "<script>alert('xss')</script>",
        },
    )

    assert response.status_code == 200
    assert response.get_json()["matched"] is False
    assert "<script>" not in response.get_data(as_text=True)


def test_explain_only_accepts_post(client):
    response = client.get("/api/explain")

    assert response.status_code == 405
