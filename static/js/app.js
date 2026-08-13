"use strict";

const samples = {
  delivery: "I ordered a laptop five days ago but it has not arrived yet. Please check the delivery status.",
  refund: "I returned the product last week but I haven't received my refund. Please let me know when I will receive it.",
  payment: "I was charged twice for the same order. Please check and help me get the duplicate payment refunded.",
  technical: "The application crashes every time I try to upload a file. Please help me resolve this issue.",
  account: "I cannot log into my account even though I am using the correct password.",
};

const labels = {
  customer_name: "Customer name",
  order_id: "Order ID",
  product: "Product",
  issue: "Issue",
  date: "Date",
  amount: "Amount",
  requested_action: "Requested action",
};

const state = { analysis: null, toastTimer: null };
const maxChars = Number(document.body.dataset.maxEmailChars || 10000);

const elements = {
  emailInput: document.querySelector("#email-input"),
  characterCount: document.querySelector("#character-count"),
  sampleSelect: document.querySelector("#sample-select"),
  analyzeButton: document.querySelector("#analyze-button"),
  clearButton: document.querySelector("#clear-button"),
  regenerateButton: document.querySelector("#regenerate-button"),
  copyButton: document.querySelector("#copy-button"),
  emptyState: document.querySelector("#empty-state"),
  loadingState: document.querySelector("#loading-state"),
  analysisContent: document.querySelector("#analysis-content"),
  results: document.querySelector(".results"),
  errorBanner: document.querySelector("#error-banner"),
  errorMessage: document.querySelector("#error-message"),
  responseOutput: document.querySelector("#response-output"),
  toast: document.querySelector("#toast"),
};

function setText(selector, value) {
  document.querySelector(selector).textContent = value;
}

function updateCharacterCount() {
  elements.characterCount.textContent = `${elements.emailInput.value.length.toLocaleString()} / ${maxChars.toLocaleString()}`;
}

function showError(message) {
  elements.errorMessage.textContent = message;
  elements.errorBanner.hidden = false;
  elements.errorBanner.focus?.();
}

function hideError() {
  elements.errorBanner.hidden = true;
  elements.errorMessage.textContent = "";
}

function setBusy(isBusy, label = "Analyzing email…") {
  elements.results.setAttribute("aria-busy", String(isBusy));
  elements.analyzeButton.disabled = isBusy;
  elements.regenerateButton.disabled = isBusy;
  elements.clearButton.disabled = isBusy;
  elements.sampleSelect.disabled = isBusy;
  elements.analyzeButton.querySelector("span").textContent = isBusy ? label : "Analyze email";
}

function showLoading(label) {
  hideError();
  elements.emptyState.hidden = true;
  elements.analysisContent.hidden = true;
  elements.loadingState.hidden = false;
  elements.loadingState.querySelector("span:last-child").textContent = label;
  setBusy(true, label);
}

function showEmpty() {
  elements.loadingState.hidden = true;
  elements.analysisContent.hidden = true;
  elements.emptyState.hidden = false;
  elements.results.setAttribute("aria-busy", "false");
}

function showToast(message) {
  window.clearTimeout(state.toastTimer);
  elements.toast.textContent = message;
  elements.toast.hidden = false;
  state.toastTimer = window.setTimeout(() => {
    elements.toast.hidden = true;
  }, 2600);
}

async function requestJson(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error("The server returned an unreadable response. Please try again.");
  }

  if (!response.ok || data.success === false) {
    throw new Error(data?.error?.message || "The request could not be completed. Please try again.");
  }
  return data;
}

function setBadge(element, value) {
  const normalized = value.toLowerCase().replaceAll(" ", "-").replaceAll("/", "-");
  element.className = `badge badge-${normalized}`;
  element.textContent = value;
}

function renderInformation(information) {
  const list = document.querySelector("#information-list");
  list.replaceChildren();

  Object.entries(labels).forEach(([key, label]) => {
    const wrapper = document.createElement("div");
    const term = document.createElement("dt");
    const value = document.createElement("dd");
    term.textContent = label;
    value.textContent = information[key] || "Not provided";
    if (!information[key]) value.classList.add("not-provided");
    wrapper.append(term, value);
    list.append(wrapper);
  });
}

function renderAnalysis(analysis) {
  state.analysis = analysis;
  setText("#intent-value", analysis.intent);
  setText("#category-value", analysis.category);
  setBadge(document.querySelector("#sentiment-value"), analysis.sentiment);
  setBadge(document.querySelector("#priority-value"), analysis.priority);
  setText("#summary-value", analysis.summary);
  setText("#action-value", analysis.recommended_action);
  renderInformation(analysis.key_information);
  elements.responseOutput.value = analysis.response;

  elements.loadingState.hidden = true;
  elements.emptyState.hidden = true;
  elements.analysisContent.hidden = false;
  elements.results.setAttribute("aria-busy", "false");
}

function validateEmail() {
  const email = elements.emailInput.value.trim();
  if (!email) {
    showError("Please enter a customer email before analyzing.");
    elements.emailInput.focus();
    return null;
  }
  if (email.length > maxChars) {
    showError(`The customer email is too long. Please keep it under ${maxChars.toLocaleString()} characters.`);
    elements.emailInput.focus();
    return null;
  }
  return email;
}

async function analyzeEmail() {
  hideError();
  const email = validateEmail();
  if (!email) return;

  showLoading("Analyzing email…");
  try {
    const data = await requestJson("/api/analyze", { email });
    renderAnalysis(data.analysis);
    showToast("Analysis ready for review");
  } catch (error) {
    state.analysis = null;
    showEmpty();
    showError(error.message);
  } finally {
    setBusy(false);
  }
}

async function regenerateResponse() {
  hideError();
  const email = validateEmail();
  if (!email || !state.analysis) return;

  const { response: _response, ...analysisContext } = state.analysis;
  elements.regenerateButton.disabled = true;
  elements.regenerateButton.querySelector("span").textContent = "Regenerating…";
  elements.copyButton.disabled = true;

  try {
    const data = await requestJson("/api/regenerate", { email, analysis: analysisContext });
    elements.responseOutput.value = data.result.response;
    state.analysis.response = data.result.response;
    showToast("A new response draft is ready");
  } catch (error) {
    showError(error.message);
  } finally {
    elements.regenerateButton.disabled = false;
    elements.regenerateButton.querySelector("span").textContent = "Regenerate";
    elements.copyButton.disabled = false;
  }
}

async function copyResponse() {
  const response = elements.responseOutput.value.trim();
  if (!response) {
    showError("There is no response to copy.");
    return;
  }
  try {
    await navigator.clipboard.writeText(response);
    showToast("Response copied!");
  } catch {
    elements.responseOutput.select();
    showError("Clipboard access was unavailable. The response has been selected for manual copying.");
  }
}

function clearWorkspace() {
  state.analysis = null;
  elements.emailInput.value = "";
  elements.responseOutput.value = "";
  elements.sampleSelect.value = "";
  hideError();
  showEmpty();
  updateCharacterCount();
  elements.emailInput.focus();
}

elements.emailInput.addEventListener("input", updateCharacterCount);
elements.sampleSelect.addEventListener("change", (event) => {
  if (!event.target.value) return;
  elements.emailInput.value = samples[event.target.value];
  updateCharacterCount();
  hideError();
  elements.emailInput.focus();
});
elements.analyzeButton.addEventListener("click", analyzeEmail);
elements.clearButton.addEventListener("click", clearWorkspace);
elements.regenerateButton.addEventListener("click", regenerateResponse);
elements.copyButton.addEventListener("click", copyResponse);
elements.emailInput.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") analyzeEmail();
});

updateCharacterCount();
