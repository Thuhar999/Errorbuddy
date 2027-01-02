
"use strict";

// ============================================================================
// Error Buddy - frontend JavaScript
// Features:
// 1. Character counter
// 2. Form validation
// 3. Flask API communication
// 4. Loading state
// 5. Rule-based explanation rendering
// 6. Gemini AI explanation rendering
// 7. Safe Markdown formatting
// 8. Error handling
// ============================================================================


// 1. Find HTML elements

const form = document.getElementById("explain-form");
const languageSelect = document.getElementById("language");
const errorMessageInput = document.getElementById("error-message");
const characterCount = document.getElementById("character-count");
const formMessage = document.getElementById("form-message");

const explainButton = document.getElementById("explain-button");
const explainButtonLabel = document.getElementById("explain-button-label");
const explainSpinner = document.getElementById("explain-spinner");
const explainButtonIcon = document.getElementById("explain-button-icon");
const requestStatus = document.getElementById("request-status");

const resultPanel = document.getElementById("result-panel");
const resultHeading = document.getElementById("result-heading");
const resultBadge = document.getElementById("result-badge");
const resultBadgeText = document.getElementById("result-badge-text");
const resultBadgeInfoIcon = document.getElementById("result-badge-icon-info");
const resultBadgeCheckIcon = document.getElementById("result-badge-icon-check");
const previewNote = document.getElementById("preview-note");

const resultTitle = document.getElementById("result-title");
const resultLanguage = document.getElementById("result-language");
const resultMeaning = document.getElementById("result-meaning");
const resultCauses = document.getElementById("result-causes");
const resultFixes = document.getElementById("result-fixes");
const resultPrevention = document.getElementById("result-prevention");

const resultContent = document.getElementById("result-content");


// API configuration

const API_URL = "/api/explain";
const MAX_MESSAGE_LENGTH = 4000;

const LANGUAGE_NAMES = {
  python: "Python",
  javascript: "JavaScript",
};

let isSubmitting = false;


// 2. Helper functions

function updateCharacterCount() {
  const currentLength = errorMessageInput.value.length;

  characterCount.textContent =
    currentLength.toLocaleString("en-US") +
    " / " +
    MAX_MESSAGE_LENGTH.toLocaleString("en-US");
}


function showFormMessage(message, markTextarea) {
  formMessage.hidden = false;
  formMessage.textContent = message;

  if (markTextarea) {
    errorMessageInput.setAttribute("aria-invalid", "true");
  }
}


function clearFormMessage() {
  formMessage.hidden = true;
  formMessage.textContent = "";
  errorMessageInput.removeAttribute("aria-invalid");
}


function setLoading(loading) {
  isSubmitting = loading;

  explainButton.disabled = loading;
  explainButton.setAttribute("aria-busy", loading ? "true" : "false");

  explainSpinner.hidden = !loading;
  explainButtonIcon.toggleAttribute("hidden", loading);

  explainButtonLabel.textContent = loading
    ? "Analyzing error..."
    : "Explain Error";

  requestStatus.textContent = loading
    ? "Analyzing your error message..."
    : "";
}


function fillList(listElement, items) {
  const fragment = document.createDocumentFragment();

  items.forEach(function (item) {
    const listItem = document.createElement("li");
    listItem.textContent = item;
    fragment.appendChild(listItem);
  });

  listElement.replaceChildren(fragment);
}


function isNonEmptyText(value) {
  return typeof value === "string" && value.trim().length > 0;
}


function isTextList(value) {
  return (
    Array.isArray(value) &&
    value.length > 0 &&
    value.every(function (item) {
      return isNonEmptyText(item);
    })
  );
}


function isValidExplanation(data) {
  return (
    data !== null &&
    typeof data === "object" &&
    typeof data.matched === "boolean" &&
    isNonEmptyText(data.title) &&
    isNonEmptyText(data.meaning) &&
    isTextList(data.causes) &&
    isTextList(data.fixes) &&
    isTextList(data.prevention)
  );
}


// Extract the error name from the user's original error message.

function getDetectedErrorName(errorMessage) {
  const match = errorMessage.match(
    /^\s*([A-Za-z_][A-Za-z0-9_]*(?:Error|Exception))\b/
  );

  return match ? match[1] : "AI-recognized error";
}


// 3. Safe Markdown rendering

// Format inline Markdown such as bold, italic and inline code.

function renderInlineMarkdown(parent, text) {
  const pattern = /(`[^`]+`|\*\*[^*]+\*\*|__[^_]+__|\*[^*]+\*|_[^_]+_)/g;

  let lastIndex = 0;
  let match;

  while ((match = pattern.exec(text)) !== null) {

    if (match.index > lastIndex) {
      parent.appendChild(
        document.createTextNode(text.slice(lastIndex, match.index))
      );
    }

    const token = match[0];
    let element;

    if (token.startsWith("`")) {

      element = document.createElement("code");
      element.textContent = token.slice(1, -1);

    } else if (token.startsWith("**") || token.startsWith("__")) {

      element = document.createElement("strong");
      element.textContent = token.slice(2, -2);

    } else {

      element = document.createElement("em");
      element.textContent = token.slice(1, -1);

    }

    parent.appendChild(element);

    lastIndex = pattern.lastIndex;
  }

  if (lastIndex < text.length) {
    parent.appendChild(
      document.createTextNode(text.slice(lastIndex))
    );
  }
}


// Convert AI-generated Markdown into safe HTML elements.

function renderMarkdown(container, markdown) {

  const lines = markdown
    .replace(/\\([*_`])/g, "$1")
    .replace(/\r\n/g, "\n")
    .split("\n");

  let paragraph = [];
  let currentList = null;
  let codeBlock = false;
  let codeLines = [];


  function flushParagraph() {

    if (paragraph.length === 0) {
      return;
    }

    const p = document.createElement("p");

    renderInlineMarkdown(p, paragraph.join(" "));

    container.appendChild(p);

    paragraph = [];
  }


  function closeList() {
    currentList = null;
  }


  function flushCode() {

    const pre = document.createElement("pre");
    const code = document.createElement("code");

    code.textContent = codeLines.join("\n");

    pre.appendChild(code);
    container.appendChild(pre);

    codeBlock = false;
    codeLines = [];
  }


  lines.forEach(function (rawLine) {

    const line = rawLine.trim();


    // Code block handling

    if (line.startsWith("```")) {

      flushParagraph();
      closeList();

      if (codeBlock) {
        flushCode();
      } else {
        codeBlock = true;
      }

      return;
    }


    if (codeBlock) {
      codeLines.push(rawLine);
      return;
    }


    // Empty lines

    if (!line) {

      flushParagraph();
      closeList();

      return;
    }


    // Headings

    const headingMatch = line.match(/^(#{1,4})\s+(.+)$/);

    if (headingMatch) {

      flushParagraph();
      closeList();

      const level = Math.min(headingMatch[1].length, 4);

      const heading = document.createElement("h" + level);

      renderInlineMarkdown(heading, headingMatch[2]);

      container.appendChild(heading);

      return;
    }


    // Bullet lists

    const bulletMatch = line.match(/^[-*]\s+(.+)$/);

    if (bulletMatch) {

      flushParagraph();

      if (!currentList || currentList.tagName !== "UL") {

        closeList();

        currentList = document.createElement("ul");

        container.appendChild(currentList);
      }

      const li = document.createElement("li");

      renderInlineMarkdown(li, bulletMatch[1]);

      currentList.appendChild(li);

      return;
    }


    // Numbered lists

    const numberMatch = line.match(/^\d+[.)]\s+(.+)$/);

    if (numberMatch) {

      flushParagraph();

      if (!currentList || currentList.tagName !== "OL") {

        closeList();

        currentList = document.createElement("ol");

        container.appendChild(currentList);
      }

      const li = document.createElement("li");

      renderInlineMarkdown(li, numberMatch[1]);

      currentList.appendChild(li);

      return;
    }


    closeList();

    paragraph.push(line);

  });


  // Handle unfinished code blocks.

  if (codeBlock) {
    flushCode();
  }

  flushParagraph();
}


// 4. Gemini AI explanation rendering

function renderAIExplanation(explanation) {

  // Remove previous AI explanation.

  const existingSection = document.getElementById(
    "ai-explanation-section"
  );

  if (existingSection) {
    existingSection.remove();
  }


  // Check whether Gemini returned an explanation.

  if (
    explanation.ai_powered !== true ||
    !isNonEmptyText(explanation.ai_explanation)
  ) {
    return;
  }


  const section = document.createElement("section");

  section.id = "ai-explanation-section";
  section.className = "result-section ai-explanation-card";


  // Heading

  const heading = document.createElement("h3");

  heading.className = "ai-explanation-heading";
  heading.textContent = "✨ Gemini AI Explanation";


  // Subtitle

  const description = document.createElement("p");

  description.className = "ai-explanation-subtitle";

  description.textContent =
    "An AI-generated explanation to help you understand this error.";


  // AI content

  const content = document.createElement("div");

  content.className = "ai-explanation-content";

  renderMarkdown(content, explanation.ai_explanation);


  // Assemble section

  section.appendChild(heading);
  section.appendChild(description);
  section.appendChild(content);

  resultContent.appendChild(section);
}


// 5. Render the complete explanation

function renderExplanation(explanation) {

  const matched = explanation.matched === true;
  const aiPowered = explanation.ai_powered === true;


  resultHeading.textContent = "Your explanation";


  // Display the actual error name when Gemini explains an unknown error.

  if (!matched && aiPowered) {

    resultTitle.textContent = getDetectedErrorName(
      errorMessageInput.value.trim()
    );

  } else {

    resultTitle.textContent = explanation.title;

  }


  resultLanguage.textContent =
    LANGUAGE_NAMES[explanation.language] || "Selected language";


  resultMeaning.textContent = explanation.meaning;


  fillList(resultCauses, explanation.causes);
  fillList(resultFixes, explanation.fixes);
  fillList(resultPrevention, explanation.prevention);


  // Display Gemini explanation.

  renderAIExplanation(explanation);


  // Update result badge.

  resultBadgeText.textContent = aiPowered
    ? "AI-powered explanation"
    : matched
      ? "Rule-based match"
      : explanation.suggested_language
        ? "Language mismatch"
        : "Not recognized yet";


  resultBadge.classList.remove(
    "result-badge--preview",
    "result-badge--matched",
    "result-badge--fallback"
  );


  resultBadge.classList.add(
    matched || aiPowered
      ? "result-badge--matched"
      : "result-badge--fallback"
  );


  resultBadgeInfoIcon.toggleAttribute(
    "hidden",
    matched || aiPowered
  );


  resultBadgeCheckIcon.toggleAttribute(
    "hidden",
    !(matched || aiPowered)
  );


  // Hide preview notice.

  previewNote.hidden = true;


  // Move focus to the result panel.

  resultPanel.focus({ preventScroll: true });


  if (window.matchMedia("(max-width: 960px)").matches) {
    resultPanel.scrollIntoView({ block: "start" });
  }

}


// 6. Communicate with Flask API

async function requestExplanation(language, errorMessage) {

  let response;

  try {

    response = await fetch(API_URL, {

      method: "POST",

      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },

      body: JSON.stringify({
        language: language,
        error_message: errorMessage,
      }),

    });

  } catch (networkError) {

    throw new Error(
      "Could not reach the Error Buddy server. Check your connection and try again."
    );

  }


  let data = null;

  try {

    data = await response.json();

  } catch (jsonError) {

    data = null;

  }


  if (!response.ok) {

    if (data && isNonEmptyText(data.error)) {
      throw new Error(data.error);
    }

    throw new Error(
      "Error Buddy could not process the request. Please try again."
    );

  }


  if (!isValidExplanation(data)) {

    throw new Error(
      "Error Buddy received an unexpected response. Please try again."
    );

  }


  return data;
}


// 7. Form submission

async function handleSubmit(event) {

  event.preventDefault();

  if (isSubmitting) {
    return;
  }


  const language = languageSelect.value;
  const rawMessage = errorMessageInput.value;
  const message = rawMessage.trim();


  // Validate empty input.

  if (message.length === 0) {

    showFormMessage(
      "Please paste an error message before continuing.",
      true
    );

    errorMessageInput.focus();

    return;
  }


  // Validate message length.

  if (rawMessage.length > MAX_MESSAGE_LENGTH) {

    showFormMessage(
      "Error message must be 4,000 characters or fewer.",
      true
    );

    errorMessageInput.focus();

    return;
  }


  // Validate programming language.

  if (!Object.prototype.hasOwnProperty.call(LANGUAGE_NAMES, language)) {

    showFormMessage(
      "Please choose Python or JavaScript.",
      false
    );

    languageSelect.focus();

    return;
  }


  clearFormMessage();

  setLoading(true);


  try {

    const explanation = await requestExplanation(language, message);

    console.log("Error Buddy API response:", explanation);

    renderExplanation(explanation);

    setLoading(false);

  } catch (error) {

    setLoading(false);

    const messageText =
      error instanceof Error && error.message
        ? error.message
        : "Something went wrong while explaining the error. Please try again.";

    showFormMessage(messageText, false);

    explainButton.focus();

    console.error("Error Buddy frontend error:", error);

  }

}


// 8. Event listeners

form.addEventListener("submit", handleSubmit);


errorMessageInput.addEventListener("input", function () {

  updateCharacterCount();

  clearFormMessage();

});


// Initialize character counter.

updateCharacterCount();
