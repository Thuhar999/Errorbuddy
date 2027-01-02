
from flask import Flask, jsonify, render_template, request

from explainer.engine import explain_error
from explainer.gemini_engine import explain_with_gemini

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 64 * 1024


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/explain", methods=["POST"])
def explain():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be valid JSON."}), 400

    try:
        language = data.get("language")
        error_message = data.get("error_message")

        # First, check the existing rule-based engine.
        explanation = explain_error(language, error_message)

        # If no rule matches, ask Gemini.
        if not explanation["matched"]:
            ai_explanation = explain_with_gemini(
                language,
                error_message
            )

            if ai_explanation:
                explanation["ai_powered"] = True
                explanation["ai_explanation"] = ai_explanation
            else:
                explanation["ai_powered"] = False

        else:
            explanation["ai_powered"] = False

        return jsonify(explanation)

    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify({"error": "Request body is too large."}), 413


if __name__ == "__main__":
    app.run(debug=True)
