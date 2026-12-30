# Error Buddy - Development Plan

**Status:** Draft for approval  
**Project type:** College technical challenge  
**Stack:** HTML, CSS, vanilla JavaScript, Python Flask (AI added later)

## 1. Project Snapshot

The project folder (`C:\Users\HP\OneDrive\Desktop\error buddy`) is currently empty. Nothing needs to be preserved or overwritten.

Local tools already available:

- Python 3.10.11
- pip 26.1.2
- Flask 3.1.3

**Goal:** Help beginners understand programming errors in plain English and learn how to fix them.

**MVP user journey:**

1. The user chooses a language (Python or JavaScript).
2. The user pastes an error message.
3. Error Buddy returns:
   - what the error means,
   - common causes,
   - numbered steps to fix it,
   - a small wrong/right code example.
4. If Error Buddy does not recognize the error yet, it shows a friendly fallback with general debugging tips instead of failing.

The MVP uses a **rule-based explanation engine** backed by a JSON knowledge base. No AI is needed for the first working version. AI will be added later behind a separate, optional module.

### Guiding principles

- **Do not execute user code.** The app only reads pasted error text.
- **Do not store submissions.** There is no database, login, or history in the MVP.
- **Rule-based first.** The app must work end to end before AI is introduced.
- **AI-ready, not AI-dependent.** AI will be optional and will fall back to the rule-based engine.
- **Beginner-friendly.** Small files, clear names, helpful comments, and no unnecessary frameworks.
- **Step by step.** We build and verify one milestone at a time.

## 2. MVP Scope

### In scope

- Single-page interface with a language selector, error message input, and result panel.
- Rule-based backend endpoint that explains at least 8 common errors.
- Initial set of errors:
  - Python: `NameError`, `IndentationError`, `TypeError`, `IndexError`, `ZeroDivisionError`, `SyntaxError`
  - JavaScript: `ReferenceError`, `TypeError`
- Friendly fallback for unrecognized errors.
- Empty, loading, success, and error states in the interface.
- Responsive layout and keyboard-accessible form controls.
- Backend tests and a manual browser test checklist.
- README with setup, run, test, and demo instructions.

### Proposed MVP decisions

- The first input is **language + error message**.
- The optional **code snippet** field is added in the AI milestone, so the MVP does not show an input that it cannot yet use.
- The app runs locally for the challenge demo; deployment is a separate stretch goal.
- Visual direction: clean, friendly, light interface with one strong accent color. Final colors can be chosen in Milestone 2.

### Out of scope for the MVP

- Running or compiling submitted code.
- Accounts, saved history, or a database.
- Uploading files or screenshots.
- Supporting every language or every possible error.
- AI calls, API keys, or paid services.
- Deployment and custom domains (may be added later if needed).

## 3. Architecture

```text
Browser
  index.html + style.css + app.js
        |
        |  POST /api/explain  (JSON)
        v
Flask backend (app.py)
  - serves the page
  - validates the request
  - returns JSON
        |
        v
Explainer engine (explainer/engine.py)
        |
        v
Knowledge base (data/errors.json)        [MVP]

Later, optional branch:
Explainer engine ---> AI provider (explainer/ai_provider.py)
                      - used only when configured
                      - falls back to the rule-based engine on failure
```

### API contract

Request:

```json
{
  "language": "python",
  "error_message": "NameError: name 'score' is not defined"
}
```

Success response when a rule matches:

```json
{
  "matched": true,
  "error_id": "python-nameerror",
  "language": "python",
  "title": "NameError",
  "meaning": "Python does not recognize a name you tried to use.",
  "causes": ["The variable was never created.", "The name is spelled differently."],
  "fixes": ["Check the spelling.", "Create the variable before using it."],
  "example": {
    "wrong": "print(score)",
    "right": "score = 10\nprint(score)"
  }
}
```

Unrecognized errors still return HTTP 200 with `"matched": false` and a helpful fallback. Invalid input returns HTTP 400 with a readable error message that the interface can display.

## 4. Planned Folder Structure

```text
error buddy/
|-- app.py                  # Flask entry point: page route + explain API
|-- requirements.txt        # Runtime Python dependency (Flask)
|-- requirements-dev.txt    # Development dependency (pytest)
|-- .gitignore              # Excludes .venv, __pycache__, .env, etc.
|-- README.md               # Setup, usage, testing, demo notes
|-- DEVELOPMENT_PLAN.md     # This plan
|-- data/
|   `-- errors.json         # Explainable errors and their teaching content
|-- explainer/
|   |-- __init__.py         # Marks this folder as a Python package
|   |-- engine.py           # Normalizes input, matches rules, builds response
|   `-- ai_provider.py      # Added later, only for the AI milestone
|-- templates/
|   `-- index.html          # The single page served by Flask
|-- static/
|   |-- css/
|   |   `-- style.css       # All visual styling
|   `-- js/
|       `-- app.js          # Form handling, fetch request, result rendering
`-- tests/
    |-- test_engine.py      # Unit tests for matching and the fallback
    `-- test_routes.py      # API tests using Flask's test client
```

### Knowledge base entry shape

Each error in `data/errors.json` follows the same structure, so adding a new error means adding content, not rewriting logic:

```json
{
  "id": "python-nameerror",
  "language": "python",
  "title": "NameError",
  "match_terms": ["nameerror", "is not defined"],
  "meaning": "Plain-English explanation.",
  "causes": ["One cause per item."],
  "fixes": ["One action per item."],
  "example": {
    "wrong": "Incorrect snippet",
    "right": "Corrected snippet"
  }
}
```

## 5. Step-by-Step Roadmap

We complete one milestone, test it, and review it together before starting the next.

| Milestone | Outcome | Main files |
|---|---|---|
| 1. Setup | Flask serves a first "Error Buddy" page | `app.py`, `templates/index.html`, `requirements.txt`, `.gitignore` |
| 2. Frontend shell | Responsive, accessible form and result panel | `templates/index.html`, `static/css/style.css` |
| 3. Explanation engine | Tested rule-based engine and knowledge base | `data/errors.json`, `explainer/engine.py`, `tests/test_engine.py` |
| 4. Full connection | Browser form calls Flask and displays a real explanation | `app.py`, `static/js/app.js`, `templates/index.html` |
| 5. Quality and demo | Expanded errors, API tests, polish, README, demo script | `data/errors.json`, `tests/test_routes.py`, `README.md`, UI files |
| 6. AI (later) | Optional AI explanations with rule-based fallback | `explainer/ai_provider.py`, `.env.example`, small UI updates |

### Milestone 1 - Project setup and first Flask page

**Goal:** Set up an isolated Python environment and confirm Flask can serve a page.

- Create a virtual environment in `.venv`.
- Create `requirements.txt` with the Flask version already installed locally.
- Add `.gitignore` entries for `.venv/`, `__pycache__/`, `.pytest_cache/`, and `.env`.
- Create a minimal `app.py` with a `/` route that renders `templates/index.html`.
- Create a minimal `templates/index.html` with an "Error Buddy" heading.

**You will learn:** What a virtual environment is, what a Flask route does, and how Flask finds a template.

**Done when:** Running the app shows the starter page at `http://127.0.0.1:5000`, and stopping the server works cleanly.

### Milestone 2 - Build the frontend shell

**Goal:** Make the page look and feel like Error Buddy before adding logic.

- Add the page header, short tagline, and the form (language selector + error message textarea).
- Add a hidden result panel and a hidden message area for form errors.
- Style the layout, spacing, colors, typography, and responsive behavior.
- Use proper `<label>` elements, clear focus outlines, and readable contrast.
- Do not add JavaScript behavior yet.

**You will learn:** Semantic HTML, CSS layout (Flexbox/Grid basics), responsive design, and accessible forms.

**Done when:** The page is usable with a keyboard, looks good on a desktop viewport and at roughly 360px width, and no result is shown before a request is made.

### Milestone 3 - Build the rule-based explanation engine

**Goal:** Turn an error message into a structured explanation without involving Flask or the browser yet.

- Create `data/errors.json` with the initial 8 errors.
- Create `explainer/engine.py` with small functions for:
  - normalizing the language and error message,
  - finding the best matching rule,
  - returning the fallback when nothing matches.
- Matching is case-insensitive and lives entirely in Python; the JSON file contains content only.
- Add `tests/test_engine.py` covering a known Python error, a known JavaScript error, and an unknown error.

**You will learn:** Separating data from logic, pure functions, and why unit tests make later changes safer.

**Done when:** All engine tests pass and the fallback returns useful debugging steps for unknown input.

### Milestone 4 - Connect Flask, JavaScript, and the engine

**Goal:** Deliver the first complete user journey.

- Add `POST /api/explain` to `app.py`.
- Validate that the request is JSON, the language is supported, and the error message is not empty.
- Return the engine result as JSON, or a readable 400 error for invalid input.
- Create `static/js/app.js` to:
  - intercept the form submission,
  - show a loading state and prevent double submissions,
  - send the request with `fetch`,
  - render the result using safe DOM methods (`textContent`, not `innerHTML` with user data),
  - show the matched explanation or the friendly fallback,
  - recover from network or server errors.
- Show a small result badge for "Rule-based match" versus "Not recognized yet".

**You will learn:** The request/response cycle, JSON APIs, async/await, loading states, and safe DOM updates.

**Done when:** Submitting each of the 8 sample errors in the browser produces the expected explanation, and an unrecognized error produces the fallback.

### Milestone 5 - Expand, test, and prepare the demo

**Goal:** Make the project reliable and easy to present.

- Review the explanations for plain language and accuracy; expand to 10-12 errors if time allows (for example Python `KeyError` / `AttributeError`, JavaScript `SyntaxError`).
- Add `tests/test_routes.py` using Flask's test client for valid input, invalid JSON, unsupported language, empty message, and unknown error.
- Add quality-of-life touches only if they stay simple: for example, a "Try an example" button that fills a sample error, and a "Clear" button.
- Check keyboard navigation, focus states, mobile layout, and visible error messages.
- Write `README.md`: what the project does, folder overview, setup, run, test, AI integration status, and limitations.
- Write a short demo script: one Python error, one JavaScript error, one unknown error.

**You will learn:** Integration testing, user-focused review, and explaining your project clearly.

**Done when:** All automated tests pass, the manual checklist passes, and a new person can run the app using only the README.

### Milestone 6 - AI integration (deferred)

**Goal:** Add an optional AI-assisted explanation path after the MVP is complete and approved.

- Add `explainer/ai_provider.py` with a small interface such as `explain_with_ai(language, error_message, code_snippet)`.
- Keep the rule engine as the default and as the fallback.
- Read the AI API key from an environment variable; never put keys in frontend files or commit them.
- Add `.env.example` with placeholder names only.
- Optionally add the "code snippet" textarea and an AI-disabled badge in the UI.
- Handle timeouts, rate limits, malformed AI responses, and missing configuration gracefully.
- Test with a fake provider so tests do not need a real API key.

**Done when:** The app behaves exactly as before when AI is disabled, and uses AI only when it is explicitly configured and the rule engine has no good answer.

## 6. Definition of Done for the MVP

- [ ] App starts locally from the README instructions.
- [ ] A beginner can submit a Python or JavaScript error and read a clear explanation.
- [ ] At least 8 errors are covered, with meaning, causes, fixes, and an example.
- [ ] Unknown errors receive a helpful fallback.
- [ ] Invalid or empty input is handled without a crash.
- [ ] No user code is executed and no submissions are stored.
- [ ] Automated tests pass.
- [ ] Page is usable on mobile-sized screens and with a keyboard.
- [ ] README and a short demo script exist.

## 7. How We Will Work Together

- We build **one milestone at a time** and stop for your confirmation before moving on.
- Before adding a file, I will explain what it is for.
- I will not overwrite an existing file without asking first.
- I will keep code small, commented where it helps a beginner, and consistent with the existing style.
- After each milestone, we run the app or tests and verify the "Done when" checklist together.
- Only this plan has been created so far. No application code exists yet.

## 8. Confirm Before Milestone 1

The plan assumes these defaults:

1. **MVP input:** language + error message; code snippet comes with the AI milestone.
2. **Languages and starter errors:** Python and JavaScript with the 8 errors listed above.
3. **Environment:** use a local `.venv` with Flask pinned to the installed 3.1.3 version.
4. **Visual style:** clean and friendly, with final colors chosen during Milestone 2.
5. **AI:** deferred until the rule-based MVP is working.

Reply with "start Milestone 1" to accept these defaults, or tell me what you want to change first.
