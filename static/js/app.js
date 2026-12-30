"use strict";

// ============================================================================
// Error Buddy - frontend JavaScript (Milestones 3 & 4)
//
// This file handles the complete user journey:
//   1. Keep the character counter up to date.
//   2. Validate the form before sending anything.
//   3. Send the language and error message to POST /api/explain with fetch().
//   4. Show a loading state and prevent double submissions.
//   5. Render the rule-based explanation safely with textContent.
//   6. Show a readable message when the network or server fails.
// ============================================================================

// 1. Find the page elements this script needs to work with -------------------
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

// These values must match the HTML form and the backend validation rules.
const API_URL = "/api/explain";
const MAX_MESSAGE_LENGTH = 4000;

const LANGUAGE_NAMES = {
  python: "Python",
  javascript: "JavaScript",
};

// Tracks whether a request is in progress so it cannot be sent twice.
let isSubmitting = false;

// 2. Small helper functions --------------------------------------------------

/**
 * Update the "0 / 4,000" counter below the error message label.
 */
function updateCharacterCount() {
  const currentLength = errorMessageInput.value.length;
  characterCount.textContent =
    currentLength.toLocaleString("en-US") +
    " / " +
    MAX_MESSAGE_LENGTH.toLocaleString("en-US");
}

/**
 * Show a readable message near the form.
 * markTextarea adds the red invalid style when the pasted text is the problem.
 */
function showFormMessage(message, markTextarea) {
  // Unhide first, then add the text, so screen readers announce the alert.
  formMessage.hidden = false;
  formMessage.textContent = message;

  if (markTextarea) {
    errorMessageInput.setAttribute("aria-invalid", "true");
  }
}

/**
 * Hide the form message and clear the invalid state.
 */
function clearFormMessage() {
  formMessage.hidden = true;
  formMessage.textContent = "";
  errorMessageInput.removeAttribute("aria-invalid");
}

/**
 * Switch the button and status area between idle and loading states.
 */
function setLoading(loading) {
  isSubmitting = loading;

  explainButton.disabled = loading;
  explainButton.setAttribute("aria-busy", loading ? "true" : "false");
  explainSpinner.hidden = !loading;
  // SVG icons do not support the .hidden property, so change the attribute.
  explainButtonIcon.toggleAttribute("hidden", loading);
  explainButtonLabel.textContent = loading ? "Analyzing error..." : "Explain Error";
  requestStatus.textContent = loading ? "Analyzing your error message..." : "";
}

/**
 * Replace a list's items with new text.
 * textContent is used instead of innerHTML so error text can never become HTML.
 */
function fillList(listElement, items) {
  const fragment = document.createDocumentFragment();

  items.forEach(function (item) {
    const listItem = document.createElement("li");
    listItem.textContent = item;
    fragment.appendChild(listItem);
  });

  listElement.replaceChildren(fragment);
}

/**
 * Check that a response contains every field the result panel needs.
 */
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

/**
 * Put a real API explanation into the result panel and update its labels.
 */
function renderExplanation(explanation) {
  const matched = explanation.matched === true;

  resultHeading.textContent = "Your explanation";
  resultTitle.textContent = explanation.title;
  resultLanguage.textContent =
    LANGUAGE_NAMES[explanation.language] || "Selected language";
  resultMeaning.textContent = explanation.meaning;

  fillList(resultCauses, explanation.causes);
  fillList(resultFixes, explanation.fixes);
  fillList(resultPrevention, explanation.prevention);

  // Replace the preview labels with the real result status.
  resultBadgeText.textContent = matched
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
    matched ? "result-badge--matched" : "result-badge--fallback"
  );
  // These two icons are SVG elements, so toggle their hidden attribute directly.
  resultBadgeInfoIcon.toggleAttribute("hidden", matched);
  resultBadgeCheckIcon.toggleAttribute("hidden", !matched);

  // The "Preview only" notice is no longer needed once a real answer arrives.
  previewNote.hidden = true;

  // Move keyboard focus to the result panel so it is easy to find.
  // On smaller screens, scroll the panel to the top of the view so the badge
  // and the explanation are visible straight away.
  resultPanel.focus({ preventScroll: true });
  if (window.matchMedia("(max-width: 960px)").matches) {
    resultPanel.scrollIntoView({ block: "start" });
  }
}

// 3. Talking to the Flask API -------------------------------------------------

/**
 * Send one error message to the backend and return the explanation JSON.
 * Throws an Error with a user-friendly message if anything goes wrong.
 */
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
    // fetch() rejects when the server is stopped or the connection drops.
    throw new Error(
      "Could not reach the Error Buddy server. Check your connection and try again."
    );
  }

  let data = null;
  try {
    data = await response.json();
  } catch (jsonError) {
    // The server may return an HTML error page instead of JSON.
    data = null;
  }

  if (!response.ok) {
    // The backend sends { "error": "readable message" } for 400, 413, etc.
    if (data && isNonEmptyText(data.error)) {
      throw new Error(data.error);
    }
    throw new Error("Error Buddy could not process the request. Please try again.");
  }

  if (!isValidExplanation(data)) {
    throw new Error("Error Buddy received an unexpected response. Please try again.");
  }

  return data;
}

// 4. Form behavior ------------------------------------------------------------

/**
 * Run when the user presses "Explain Error" or submits the form.
 */
async function handleSubmit(event) {
  // Stop the browser from reloading the page.
  event.preventDefault();

  // Ignore clicks or key presses while a request is already running.
  if (isSubmitting) {
    return;
  }

  const language = languageSelect.value;
  const rawMessage = errorMessageInput.value;
  const message = rawMessage.trim();

  // Check the input in the browser first so obvious mistakes get fast feedback.
  if (message.length === 0) {
    showFormMessage("Please paste an error message before continuing.", true);
    errorMessageInput.focus();
    return;
  }

  if (rawMessage.length > MAX_MESSAGE_LENGTH) {
    showFormMessage("Error message must be 4,000 characters or fewer.", true);
    errorMessageInput.focus();
    return;
  }

  if (!Object.prototype.hasOwnProperty.call(LANGUAGE_NAMES, language)) {
    showFormMessage("Please choose Python or JavaScript.", false);
    languageSelect.focus();
    return;
  }

  clearFormMessage();
  setLoading(true);

  try {
    const explanation = await requestExplanation(language, message);
    renderExplanation(explanation);
    setLoading(false);
  } catch (error) {
    // Stop the loading state first so the button can receive keyboard focus.
    setLoading(false);

    const messageText =
      error instanceof Error && error.message
        ? error.message
        : "Something went wrong while explaining the error. Please try again.";
    showFormMessage(messageText, false);
    // Put focus back on the button so pressing Enter retries the request.
    explainButton.focus();
  }
}

// 5. Event listeners and first-time setup ------------------------------------

form.addEventListener("submit", handleSubmit);

errorMessageInput.addEventListener("input", function () {
  updateCharacterCount();
  clearFormMessage();
});

// Set the counter to match any text the browser may have restored on reload.
updateCharacterCount();
