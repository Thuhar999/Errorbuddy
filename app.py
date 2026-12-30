# Import Flask helpers for pages, JSON responses, and reading requests.
from flask import Flask, jsonify, render_template, request

# Import the rule-based engine that matches errors and builds explanations.
from explainer.engine import explain_error

# __name__ helps Flask locate the templates and static folders.
app = Flask(__name__)

# Limit request size to keep the API safe from very large payloads.
# 64 KB leaves room for 4,000 characters even when JSON escapes them.
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024


# When the browser visits the home URL "/", run the home() function.
@app.route("/")
def home():
    """Return the Error Buddy home page."""
    return render_template("index.html")


# The frontend sends a JSON POST request here with a language and error message.
@app.route("/api/explain", methods=["POST"])
def explain():
    """Return a rule-based explanation in JSON, or a readable 400 error."""
    # silent=True returns None for missing, invalid, or non-JSON bodies.
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be valid JSON."}), 400

    try:
        explanation = explain_error(data.get("language"), data.get("error_message"))
    except ValueError as error:
        # Input validation errors become a readable message for the frontend.
        return jsonify({"error": str(error)}), 400

    # Matched and fallback explanations both return HTTP 200 with matched=false
    # when the rule engine could not recognize the message.
    return jsonify(explanation)


@app.errorhandler(413)
def request_too_large(_error):
    """Return JSON instead of an HTML page when a request body is too large."""
    return jsonify({"error": "Request body is too large."}), 413


# Start the development server only when this file is run directly.
if __name__ == "__main__":
    # debug=True reloads the page when code changes. Use it only while developing.
    app.run(debug=True)
