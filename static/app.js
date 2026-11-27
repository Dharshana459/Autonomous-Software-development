let pollInterval = null;
let currentOutputs = {};

const AGENT_KEYS = ["requirement", "ui_designer", "backend", "database", "tester", "documentation"];
const TAB_LABELS  = { requirement: "requirement_output.json", ui_designer: "ui_designer_output.json", backend: "backend_output.json", database: "database_output.json", tester: "tester_output.json", documentation: "documentation_output.json" };
const DONE_COUNT  = () => AGENT_KEYS.filter(k => document.getElementById("card-" + k)?.classList.contains("done")).length;

function runAgents() {
  const idea = document.getElementById("ideaInput").value.trim();
  if (!idea) { showError("Please enter your software idea first."); return; }

  resetCards();
  document.getElementById("statusSection").style.display = "block";
  document.getElementById("resultSection").style.display  = "none";
  document.getElementById("errorBanner").style.display    = "none";
  setStatus("Starting pipeline...");

  const btn = document.getElementById("runBtn");
  btn.disabled = true;
  document.getElementById("btnIcon").outerHTML = '<span id="btnIcon" class="btn-spinner"></span>';
  document.getElementById("btnText").textContent = "Running...";

  fetch("/api/run", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ idea })
  })
    .then(r => r.json())
    .then(data => {
      if (data.error) { showError(data.error); resetBtn(); return; }
      pollInterval = setInterval(pollStatus, 1500);
    })
    .catch(err => { showError("Failed to connect: " + err.message); resetBtn(); });
}

function pollStatus() {
  fetch("/api/status")
    .then(r => r.json())
    .then(data => {
      if (data.status === "running") {
        updateCards(data.agents || {});
        const done = DONE_COUNT();
        setStatus(`Running · ${done}/${AGENT_KEYS.length} agents complete`);
      } else if (data.status === "done") {
        clearInterval(pollInterval);
        updateCards(data.agents || {});
        currentOutputs = data.outputs || {};
        showResult(data);
        resetBtn();
        setStatus("All agents complete ✅");
      } else if (data.status === "error") {
        clearInterval(pollInterval);
        updateCards(data.agents || {});
        showError(data.error || "An error occurred.");
        resetBtn();
        setStatus("Pipeline failed ❌");
      }
    })
    .catch(() => {});
}

function updateCards(agents) {
  for (const key of AGENT_KEYS) {
    const agentData = agents[key];
    if (!agentData) continue;
    const status = agentData.status;
    const card   = document.getElementById("card-" + key);
    const badge  = document.getElementById("badge-" + key);
    if (!card || !badge) continue;

    card.className = "agent-card " + status;
    badge.textContent = status.charAt(0).toUpperCase() + status.slice(1);
    badge.className   = "badge " + status;
  }
}

function showResult(data) {
  document.getElementById("resultSection").style.display = "block";
  document.getElementById("projectTitle").textContent = (data.project_name || "Project") + " — Ready";

  const score = data.score || 0;
  document.getElementById("scoreNum").textContent = score;

  // animate score ring
  const circle = document.getElementById("scoreCircle");
  const circumference = 2 * Math.PI * 18; // r=18
  const offset = circumference - (score / 100) * circumference;
  circle.style.transition = "stroke-dashoffset 1s ease, stroke 0.5s";
  circle.style.strokeDasharray  = circumference;
  circle.style.strokeDashoffset = offset;
  circle.style.stroke = score >= 80 ? "#22c55e" : score >= 60 ? "#f59e0b" : "#ef4444";

  showTab("requirement");
}

function showTab(key) {
  document.querySelectorAll(".tab").forEach(t => {
    t.classList.toggle("active", t.dataset.key === key);
  });

  document.getElementById("viewerLabel").textContent = TAB_LABELS[key] || key;

  const output = currentOutputs[key];
  const pre    = document.getElementById("outputContent");

  if (!output) { pre.textContent = "No output available yet."; return; }
  pre.textContent = JSON.stringify(output, null, 2);
  pre.scrollTop = 0;
}

function copyOutput() {
  const text = document.getElementById("outputContent").textContent;
  navigator.clipboard.writeText(text).then(() => {
    const btn = document.querySelector(".copy-btn");
    btn.textContent = "✅ Copied!";
    setTimeout(() => { btn.textContent = "📋 Copy"; }, 1800);
  });
}

function showError(msg) {
  const banner = document.getElementById("errorBanner");
  document.getElementById("errorMsg").textContent = msg;
  banner.style.display = "flex";
}

function resetAndRetry() {
  fetch("/api/reset", { method: "POST" })
    .then(() => {
      document.getElementById("errorBanner").style.display = "none";
      document.getElementById("statusSection").style.display = "none";
      document.getElementById("resultSection").style.display = "none";
      resetCards();
      resetBtn();
    })
    .catch(() => {
      // even if reset fails, re-enable the button
      resetBtn();
    });
}

function setStatus(msg) {
  const el = document.getElementById("pipelineStatus");
  if (el) el.textContent = msg;
}

function resetCards() {
  currentOutputs = {};
  for (const key of AGENT_KEYS) {
    const card  = document.getElementById("card-" + key);
    const badge = document.getElementById("badge-" + key);
    if (card)  card.className = "agent-card";
    if (badge) { badge.textContent = "Pending"; badge.className = "badge pending"; }
  }
}

function resetBtn() {
  const btn = document.getElementById("runBtn");
  btn.disabled = false;
  const spinner = document.getElementById("btnIcon");
  if (spinner) spinner.outerHTML = '<span id="btnIcon">🚀</span>';
  document.getElementById("btnText").textContent = "Run Agents";
}
