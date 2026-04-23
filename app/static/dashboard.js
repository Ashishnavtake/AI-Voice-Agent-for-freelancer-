const sessionListEl = document.getElementById("sessionList");
const transcriptListEl = document.getElementById("transcriptList");
const healthStatusEl = document.getElementById("healthStatus");
const callResultEl = document.getElementById("callResult");
const selectedSessionLabelEl = document.getElementById("selectedSessionLabel");
const callStatusEl = document.getElementById("callStatus");
const interestLevelEl = document.getElementById("interestLevel");
const budgetValueEl = document.getElementById("budgetValue");
const timelineValueEl = document.getElementById("timelineValue");
const requirementValueEl = document.getElementById("requirementValue");
const leadFormEl = document.getElementById("leadForm");
const submitButtonEl = document.getElementById("submitButton");
const takeoverButtonEl = document.getElementById("takeoverButton");
const phoneTransferButtonEl = document.getElementById("phoneTransferButton");
const takeoverStatusEl = document.getElementById("takeoverStatus");
const transferNumberEl = document.getElementById("transferNumber");
const enableAudioButtonEl = document.getElementById("enableAudioButton");
const hangupBrowserCallButtonEl = document.getElementById("hangupBrowserCallButton");
const softphoneStatusEl = document.getElementById("softphoneStatus");

let selectedCallSid = null;
let sessionsCache = [];
let browserDevice = null;
let activeBrowserCall = null;
let browserIdentity = null;
let browserAudioReady = false;

async function fetchJson(url, options = {}) {
  const response = await fetch(url, options);
  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await response.json() : null;

  if (!response.ok) {
    const detail = data && data.detail ? data.detail : `Request failed with status ${response.status}`;
    throw new Error(detail);
  }

  return data;
}

function formatDate(value) {
  if (!value) {
    return "-";
  }

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }

  return date.toLocaleString();
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function renderSessions(sessions) {
  sessionsCache = sessions;

  if (!sessions.length) {
    selectedCallSid = null;
    sessionListEl.innerHTML = '<div class="empty-state">No calls yet. Start one from the left panel.</div>';
    return;
  }

  if (!selectedCallSid || !sessions.some((session) => session.call_sid === selectedCallSid)) {
    selectedCallSid = sessions[0].call_sid;
  }

  sessionListEl.innerHTML = sessions
    .map((session) => {
      const isActive = session.call_sid === selectedCallSid ? "active" : "";
      const statusClass = (session.call_status || "created").toLowerCase();
      return `
        <article class="session-item ${isActive}" data-call-sid="${escapeHtml(session.call_sid)}">
          <div class="transcript-meta">
            <strong>${escapeHtml(session.lead_name)}</strong>
            <span class="badge ${escapeHtml(statusClass)}">${escapeHtml(session.call_status)}</span>
          </div>
          <h3>${escapeHtml(session.service)}</h3>
          <p>${escapeHtml(session.company || "Independent lead")}</p>
          <p>Interest: ${escapeHtml(session.qualification.interest_level || "-")}</p>
          <p>Updated: ${escapeHtml(formatDate(session.updated_at))}</p>
        </article>
      `;
    })
    .join("");

  sessionListEl.querySelectorAll(".session-item").forEach((item) => {
    item.addEventListener("click", () => {
      selectedCallSid = item.dataset.callSid;
      renderSessions(sessionsCache);
      loadSelectedConversation();
    });
  });
}

function renderConversation(session) {
  selectedSessionLabelEl.textContent = `${session.lead_name} | ${session.service} | ${session.company || "Independent lead"}`;
  callStatusEl.textContent = session.call_status || "-";
  interestLevelEl.textContent = session.qualification.interest_level || "-";
  budgetValueEl.textContent = session.qualification.budget || "-";
  timelineValueEl.textContent = session.qualification.timeline || "-";
  requirementValueEl.textContent = session.qualification.requirement || "-";
  if (!session.browser_client_identity && session.transfer_target) {
    transferNumberEl.value = session.transfer_target;
  }

  if (session.human_takeover_requested) {
    takeoverStatusEl.textContent = session.browser_client_identity
      ? `Browser takeover requested for ${session.browser_client_identity}. Accept it from this laptop.`
      : `Transfer requested to ${session.transfer_target || "configured number"}.`;
  } else if (session.is_completed) {
    takeoverStatusEl.textContent = "This call is already completed, so takeover is no longer available.";
  } else if (!browserAudioReady) {
    takeoverStatusEl.textContent = "Enable browser audio first, then you can take this call on your laptop.";
  } else {
    takeoverStatusEl.textContent = "You can connect this live call to your laptop browser audio right now.";
  }

  takeoverButtonEl.disabled = !selectedCallSid || session.is_completed || session.human_takeover_requested || !browserAudioReady;
  phoneTransferButtonEl.disabled = !selectedCallSid || session.is_completed || session.human_takeover_requested;

  if (!session.turns.length) {
    transcriptListEl.innerHTML = '<div class="empty-state">Call started, but no transcript is available yet.</div>';
    return;
  }

  transcriptListEl.innerHTML = session.turns
    .map((turn) => `
      <article class="transcript-item ${escapeHtml(turn.speaker)}">
        <div class="transcript-meta">
          <strong>${escapeHtml(turn.speaker === "assistant" ? "Ashish AI" : session.lead_name)}</strong>
          <span>${escapeHtml(formatDate(turn.created_at))}</span>
        </div>
        <div>${escapeHtml(turn.text)}</div>
      </article>
    `)
    .join("");
}

async function loadSessions() {
  try {
    const sessions = await fetchJson("/api/conversations");
    renderSessions(sessions);
    if (selectedCallSid) {
      await loadSelectedConversation();
    } else {
      clearConversationView();
    }
  } catch (error) {
    sessionListEl.innerHTML = `<div class="empty-state">Unable to load sessions: ${escapeHtml(error.message)}</div>`;
  }
}

function clearConversationView() {
  selectedSessionLabelEl.textContent = "Select a call to inspect the conversation.";
  callStatusEl.textContent = "-";
  interestLevelEl.textContent = "-";
  budgetValueEl.textContent = "-";
  timelineValueEl.textContent = "-";
  requirementValueEl.textContent = "-";
  takeoverStatusEl.textContent = "Select an active call to connect it to your laptop browser audio.";
  transferNumberEl.value = "";
  takeoverButtonEl.disabled = true;
  phoneTransferButtonEl.disabled = true;
  transcriptListEl.innerHTML = '<div class="empty-state">No transcript loaded yet.</div>';
}

async function loadSelectedConversation() {
  if (!selectedCallSid) {
    clearConversationView();
    return;
  }

  try {
    const session = await fetchJson(`/api/conversations/${encodeURIComponent(selectedCallSid)}`);
    renderConversation(session);
  } catch (error) {
    transcriptListEl.innerHTML = `<div class="empty-state">Unable to load transcript: ${escapeHtml(error.message)}</div>`;
  }
}

async function checkHealth() {
  try {
    const health = await fetchJson("/health");
    healthStatusEl.textContent = `${health.status} | ${health.environment}`;
  } catch (error) {
    healthStatusEl.textContent = "offline";
  }
}

async function enableBrowserAudio() {
  if (!window.Twilio || !window.Twilio.Device) {
    softphoneStatusEl.textContent = "Twilio browser SDK did not load. Refresh and try again.";
    return;
  }

  enableAudioButtonEl.disabled = true;
  softphoneStatusEl.textContent = "Requesting microphone access and registering browser audio...";

  try {
    await navigator.mediaDevices.getUserMedia({ audio: true });
    const tokenResponse = await fetchJson("/api/conversations/browser-token");
    browserIdentity = tokenResponse.identity;
    browserDevice = new window.Twilio.Device(tokenResponse.token, {
      codecPreferences: ["opus", "pcmu"],
      enableRingingState: true,
      fakeLocalDTMF: true,
    });

    browserDevice.on("registered", () => {
      browserAudioReady = true;
      softphoneStatusEl.textContent = `Browser audio ready as ${browserIdentity}.`;
      renderSessions(sessionsCache);
    });

    browserDevice.on("incoming", (call) => {
      activeBrowserCall = call;
      softphoneStatusEl.textContent = "Incoming takeover call received. Connecting from your laptop...";
      hangupBrowserCallButtonEl.disabled = false;
      call.accept();

      call.on("accept", () => {
        softphoneStatusEl.textContent = "You are now connected to the client from your laptop.";
        hangupBrowserCallButtonEl.disabled = false;
      });

      call.on("disconnect", () => {
        activeBrowserCall = null;
        hangupBrowserCallButtonEl.disabled = true;
        softphoneStatusEl.textContent = "Browser call ended. You can take another call when needed.";
        loadSessions();
        loadSelectedConversation();
      });

      call.on("cancel", () => {
        activeBrowserCall = null;
        hangupBrowserCallButtonEl.disabled = true;
        softphoneStatusEl.textContent = "The browser takeover request was canceled.";
      });

      call.on("error", (error) => {
        softphoneStatusEl.textContent = `Browser call error: ${error.message}`;
      });
    });

    browserDevice.on("error", (error) => {
      softphoneStatusEl.textContent = `Browser audio error: ${error.message}`;
    });

    await browserDevice.register();
  } catch (error) {
    softphoneStatusEl.textContent = `Unable to enable browser audio: ${error.message}`;
    browserDevice = null;
    browserAudioReady = false;
    enableAudioButtonEl.disabled = false;
  }
}

leadFormEl.addEventListener("submit", async (event) => {
  event.preventDefault();

  const payload = {
    name: document.getElementById("leadName").value.trim(),
    phone_number: document.getElementById("leadPhone").value.trim(),
    service: document.getElementById("leadService").value.trim(),
    company: document.getElementById("leadCompany").value.trim() || null,
  };

  submitButtonEl.disabled = true;
  callResultEl.className = "call-result muted";
  callResultEl.textContent = "Triggering outbound call...";

  try {
    const result = await fetchJson("/api/leads/call", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });

    callResultEl.className = "call-result success";
    callResultEl.textContent = `Call created successfully. Call SID: ${result.call_sid}`;
    leadFormEl.reset();
    await loadSessions();
  } catch (error) {
    callResultEl.className = "call-result error";
    callResultEl.textContent = error.message;
  } finally {
    submitButtonEl.disabled = false;
  }
});

takeoverButtonEl.addEventListener("click", async () => {
  if (!selectedCallSid || !browserDevice) {
    return;
  }

  takeoverButtonEl.disabled = true;
  takeoverStatusEl.textContent = "Requesting browser takeover...";

  try {
    const payload = {
      mode: "browser",
      client_identity: browserIdentity || null,
    };
    const result = await fetchJson(`/api/conversations/${encodeURIComponent(selectedCallSid)}/takeover`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });

    takeoverStatusEl.textContent = `Browser takeover started for ${result.transfer_to}. Waiting for call connect...`;
    await loadSessions();
    await loadSelectedConversation();
  } catch (error) {
    takeoverStatusEl.textContent = `Takeover failed: ${error.message}`;
    takeoverButtonEl.disabled = false;
  }
});

phoneTransferButtonEl.addEventListener("click", async () => {
  if (!selectedCallSid) {
    return;
  }

  phoneTransferButtonEl.disabled = true;
  takeoverStatusEl.textContent = "Requesting phone transfer...";

  try {
    const payload = {
      mode: "phone",
      transfer_to: transferNumberEl.value.trim() || null,
    };
    const result = await fetchJson(`/api/conversations/${encodeURIComponent(selectedCallSid)}/takeover`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
    takeoverStatusEl.textContent = `Phone transfer started to ${result.transfer_to}.`;
    await loadSessions();
    await loadSelectedConversation();
  } catch (error) {
    takeoverStatusEl.textContent = `Phone transfer failed: ${error.message}`;
    phoneTransferButtonEl.disabled = false;
  }
});

enableAudioButtonEl.addEventListener("click", enableBrowserAudio);

hangupBrowserCallButtonEl.addEventListener("click", () => {
  if (activeBrowserCall) {
    activeBrowserCall.disconnect();
  }
});

checkHealth();
loadSessions();
setInterval(checkHealth, 10000);
setInterval(loadSessions, 3000);
