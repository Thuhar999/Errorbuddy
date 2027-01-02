# Error Buddy 🐞

### Turn confusing programming errors into clear next steps.

Error Buddy is a beginner-friendly programming error explanation tool that helps new developers understand Python and JavaScript errors through simple explanations, possible causes, and practical solutions.

## 🚩 Problem Statement

Beginners often struggle to understand programming errors. Error messages can be confusing, and searching online for solutions can be time-consuming.

Error Buddy aims to make debugging easier by explaining common programming errors in simple English and providing actionable solutions.

## 💡 What Does Error Buddy Do?

Error Buddy provides:

- **Error Detection:** Accepts Python and JavaScript error messages.
- **Rule-Based Explanations:** Identifies supported errors using a predefined error knowledge base.
- **Possible Causes:** Explains why an error might occur.
- **Step-by-Step Fixes:** Provides practical instructions to solve errors.
- **Prevention Tips:** Helps beginners avoid similar mistakes.
- **Gemini AI Integration:** Uses the Gemini API to explain errors that are not recognized by the rule-based engine.
- **Markdown Formatting:** Displays AI explanations with readable headings, lists, bold text, and code blocks.

## ✨ AI Bonus Feature

Error Buddy integrates Google's Gemini API to provide explanations for programming errors that are not available in its existing rule-based knowledge base.

When an unknown error is submitted:

1. The backend checks the error using the rule-based engine.
2. If the error is not recognized, the backend sends the error details to Gemini.
3. Gemini generates a beginner-friendly explanation and possible solution.
4. The frontend displays the response with formatted Markdown.

## Screenshots

### Main Interface
![Error Buddy Interface](docs/images/error-buddy-interface.png)

### Gemini AI Explanation
![Gemini AI Explanation](docs/images/gemini-ai-explanation.png)
```

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application and API |
| HTML | Page structure |
| CSS | User interface and styling |
| JavaScript | Frontend interaction |
| JSON | Rule-based error knowledge base |
| Google Gemini API | AI-powered explanations |
| python-dotenv | Secure environment variable loading |

## 📂 Project Structure

```text
error buddy/
│
├── app.py
├── requirements.txt
├── .env
├── .gitignore
│
├── data/
│   └── errors.json
│
├── explainer/
│   ├── engine.py
│   └── gemini_engine.py
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
│
└── templates/
    └── index.html
```

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Thuhar999/Errorbuddy.git
cd Errorbuddy
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the virtual environment

**Windows PowerShell:**

```powershell
.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure the Gemini API key (Optional)

Create a `.env` file in the project root.

Add:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

Get an API key from Google AI Studio:

https://aistudio.google.com/

Never upload your actual API key to GitHub.

### 6. Run the application

```bash
python app.py
```

### 7. Open Error Buddy

Visit:

```text
http://127.0.0.1:5000
```

## 🔒 Security

- API keys are stored in environment variables.
- The `.env` file is excluded from Git tracking.
- Submitted code is not executed by the application.
- AI-generated content is rendered as safe text and formatted elements.

## 🎯 Goal

Our goal is to make programming less intimidating for beginners by turning confusing error messages into understandable explanations and practical learning opportunities.

---

**Built for SOSC Challenge 2.**