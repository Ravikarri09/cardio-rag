const API_BASE = "http://localhost:8000";

const statusEl = document.querySelector("#status");
const summaryEl = document.querySelector("#caseSummary");
const topKEl = document.querySelector("#topK");
const answerEl = document.querySelector("#answer");
const casesEl = document.querySelector("#cases");
const askButton = document.querySelector("#askButton");
const voiceButton = document.querySelector("#voiceButton");
const speakButton = document.querySelector("#speakButton");

let lastAnswer = "";

async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE}/health`);
    if (!res.ok) throw new Error("API failed");
    statusEl.textContent = "API ready";
  } catch {
    statusEl.textContent = "Start FastAPI on port 8000";
  }
}

function renderCases(cases) {
  casesEl.innerHTML = "";
  for (const item of cases) {
    const card = document.createElement("div");
    card.className = "case-card";
    card.innerHTML = `
      <strong>${item.case_id} · score ${item.score}</strong>
      <p>${item.age}/${item.sex} · ${item.diagnosis}</p>
      <p>${item.treatment}</p>
    `;
    casesEl.appendChild(card);
  }
}

async function ask() {
  answerEl.textContent = "Retrieving similar cases...";
  casesEl.innerHTML = "";
  askButton.disabled = true;
  try {
    const res = await fetch(`${API_BASE}/query`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        case_summary: summaryEl.value,
        top_k: Number(topKEl.value),
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Query failed");
    lastAnswer = `${data.answer}\n\n${data.safety_note}`;
    answerEl.textContent = lastAnswer;
    renderCases(data.retrieved_cases);
  } catch (err) {
    answerEl.innerHTML = `<span class="warning">${err.message}</span>`;
  } finally {
    askButton.disabled = false;
  }
}

function startVoiceInput() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    answerEl.textContent = "Voice input is not supported in this browser.";
    return;
  }
  const recognition = new SpeechRecognition();
  recognition.lang = "en-US";
  recognition.interimResults = false;
  recognition.onresult = (event) => {
    const transcript = event.results[0][0].transcript;
    summaryEl.value = `${summaryEl.value.trim()}\n${transcript}`.trim();
  };
  recognition.start();
}

function speakAnswer() {
  if (!("speechSynthesis" in window)) {
    answerEl.textContent = "Speech output is not supported in this browser.";
    return;
  }
  const utterance = new SpeechSynthesisUtterance(lastAnswer || answerEl.textContent);
  utterance.rate = 0.95;
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(utterance);
}

askButton.addEventListener("click", ask);
voiceButton.addEventListener("click", startVoiceInput);
speakButton.addEventListener("click", speakAnswer);
checkHealth();
