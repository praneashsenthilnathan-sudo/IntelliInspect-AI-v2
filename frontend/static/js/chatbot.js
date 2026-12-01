document.addEventListener("DOMContentLoaded", () => {
  // 1. Inject Styles for No-Values Mode & Floating Chatbot
  const style = document.createElement("style");
  style.textContent = `
    .mode-tabs { display: flex; gap: 10px; margin: 14px 0 18px; flex-wrap: wrap; }
    .mode-tab {
      padding: 10px 16px; border-radius: 10px; border: 1px solid var(--border-subtle);
      background: var(--bg-input); color: var(--text-secondary); cursor: pointer; font-weight: 600;
    }
    .mode-tab.active { background: var(--accent-primary); color: #fff; border-color: var(--accent-primary); }

    .symptom-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin: 14px 0; }
    .symptom-chip {
      padding: 14px; border-radius: 12px; border: 2px solid var(--border-subtle);
      background: var(--bg-input); color: var(--text-primary); cursor: pointer;
      text-align: center; font-weight: 600; font-size: 14px; transition: 0.2s;
    }
    .symptom-chip.selected { border-color: #f59e0b; background: rgba(245, 158, 11, 0.16); }
    .symptom-chip.healthy.selected { border-color: #10b981; background: rgba(16, 185, 129, 0.16); }

    /* Floating Chatbot */
    .chat-fab {
      position: fixed; bottom: 24px; right: 24px; z-index: 999;
      background: var(--hero-gradient); color: #fff; border: none;
      padding: 14px 20px; border-radius: 999px; font-weight: 700; font-size: 14px;
      box-shadow: 0 10px 28px rgba(79, 110, 247, 0.45); cursor: pointer;
    }
    .chat-box {
      position: fixed; bottom: 84px; right: 24px; width: 350px; max-width: calc(100vw - 32px);
      height: 460px; background: var(--bg-card); border: 1px solid var(--border-subtle);
      border-radius: 16px; box-shadow: 0 18px 45px rgba(0,0,0,0.55);
      display: none; flex-direction: column; overflow: hidden; z-index: 999;
    }
    .chat-box.open { display: flex; }
    .chat-head {
      background: var(--hero-gradient); color: #fff; padding: 14px 16px;
      display: flex; justify-content: space-between; align-items: center; font-weight: 700;
    }
    .chat-messages { flex: 1; padding: 14px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; font-size: 13px; }
    .msg-bot, .msg-user { padding: 10px 13px; border-radius: 12px; max-width: 85%; line-height: 1.45; white-space: pre-line; }
    .msg-bot { background: var(--bg-input); color: var(--text-primary); align-self: flex-start; border: 1px solid var(--border-subtle); }
    .msg-user { background: var(--accent-primary); color: #fff; align-self: flex-end; }
    .chat-chips { display: flex; gap: 6px; flex-wrap: wrap; padding: 6px 12px; }
    .chat-chip {
      background: rgba(79, 110, 247, 0.16); color: var(--accent-hover);
      border: 1px solid var(--accent-primary); border-radius: 999px;
      padding: 5px 11px; font-size: 12px; cursor: pointer;
    }
    .chat-input-row { display: flex; border-top: 1px solid var(--border-subtle); padding: 8px; gap: 6px; }
    .chat-input-row input {
      flex: 1; background: var(--bg-input); border: 1px solid var(--border-subtle);
      border-radius: 8px; padding: 9px 11px; color: var(--text-primary); outline: none;
    }
  `;
  document.head.appendChild(style);

  // 2. Add "No-Numbers Symptom Mode" inside New Inspection Card
  const inspectionForm = document.getElementById("inspectionForm");
  if (inspectionForm) {
    const modeWrapper = document.createElement("div");
    modeWrapper.innerHTML = `
      <div class="mode-tabs">
        <button type="button" class="mode-tab active" id="tabEasyMode">🗣️ Easy Mode (No Numbers Needed)</button>
        <button type="button" class="mode-tab" id="tabSensorMode">🔢 Sensor Values Mode (Temp, RPM, Torque)</button>
      </div>

      <div id="easySymptomPanel">
        <p class="muted"><strong>Tap what you see, hear, or feel</strong> (No meter or numbers required):</p>
        <div class="symptom-grid" id="symptomGrid">
          <div class="symptom-chip" data-val="overheating">🔥 Too Hot / Overheating</div>
          <div class="symptom-chip" data-val="vibration">📳 Heavy Shaking</div>
          <div class="symptom-chip" data-val="noise">🔊 Loud / Grinding Noise</div>
          <div class="symptom-chip" data-val="burning_smell">💨 Burning Smell / Smoke</div>
          <div class="symptom-chip" data-val="slow_speed">⚡ Slow Start / Tripping</div>
          <div class="symptom-chip healthy" data-val="healthy">✅ Looks & Sounds Normal</div>
        </div>
        <div class="form-grid" style="margin-top:10px;">
          <div class="form-group">
            <label>Machine Type</label>
            <select id="easy_device" class="input">
              <option value="electric_motor">⚡ Electric Motor</option>
              <option value="engine">⚙️ Industrial Engine</option>
              <option value="electronics">🔌 Electronics / PCB</option>
            </select>
          </div>
          <div class="form-group">
            <label>Machine Name / ID</label>
            <input type="text" id="easy_id" class="input" value="MOTOR-EASY-01" />
          </div>
          <div class="form-group">
            <label>Checkup Budget (₹)</label>
            <input type="number" id="easy_budget" class="input" value="100" />
          </div>
        </div>
        <button type="button" class="btn-primary" id="runEasyCheckBtn" style="margin-top:14px; font-size:15px;">
          ✨ Find Fault Without Values →
        </button>
      </div>
    `;

    inspectionForm.parentNode.insertBefore(modeWrapper, inspectionForm);
    inspectionForm.style.display = "none"; // Default to Easy Mode for beginners!

    const selectedSymptoms = new Set();
    document.querySelectorAll(".symptom-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        const val = chip.dataset.val;
        if (val === "healthy") {
          selectedSymptoms.clear();
          document.querySelectorAll(".symptom-chip").forEach((c) => c.classList.remove("selected"));
          selectedSymptoms.add("healthy");
          chip.classList.add("selected");
        } else {
          selectedSymptoms.delete("healthy");
          document.querySelector('.symptom-chip[data-val="healthy"]').classList.remove("selected");
          if (selectedSymptoms.has(val)) {
            selectedSymptoms.delete(val);
            chip.classList.remove("selected");
          } else {
            selectedSymptoms.add(val);
            chip.classList.add("selected");
          }
        }
      });
    });

    document.getElementById("tabEasyMode").addEventListener("click", () => {
      document.getElementById("tabEasyMode").classList.add("active");
      document.getElementById("tabSensorMode").classList.remove("active");
      document.getElementById("easySymptomPanel").style.display = "block";
      inspectionForm.style.display = "none";
    });

    document.getElementById("tabSensorMode").addEventListener("click", () => {
      document.getElementById("tabSensorMode").classList.add("active");
      document.getElementById("tabEasyMode").classList.remove("active");
      document.getElementById("easySymptomPanel").style.display = "none";
      inspectionForm.style.display = "grid";
    });

    document.getElementById("runEasyCheckBtn").addEventListener("click", async () => {
      const res = await fetch("/api/symptom-predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          device_category: document.getElementById("easy_device").value,
          product_id: document.getElementById("easy_id").value,
          symptoms: Array.from(selectedSymptoms),
          budget: document.getElementById("easy_budget").value,
        }),
      });
      const data = await res.json();
      const isFault = data.prediction === "Potential Failure";
      const topMethod = data.evidence_plan.recommended_methods[0]?.name || "Visual Inspection";
      const voiceSummary = isFault
        ? `Alert! ${data.product_id} shows ${data.fault_label} with ${data.probability_pct} percent risk. Next step: do a ${topMethod}.`
        : `Good news! ${data.product_id} looks healthy and safe to run.`;

      const box = document.getElementById("predictionResult");
      box.style.display = "block";
      box.innerHTML = `
        <div style="padding:18px; border-radius:12px; margin-bottom:16px;
                    background:${isFault ? "rgba(239,68,68,0.16)" : "rgba(16,185,129,0.16)"};
                    border:2px solid ${isFault ? "#ef4444" : "#10b981"};">
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
            <div>
              <h2 style="color:${isFault ? "#ef4444" : "#10b981"};">
                ${isFault ? "🚨 " + data.fault_label.toUpperCase() : "✅ MACHINE IS SAFE TO RUN"}
              </h2>
              <p style="margin-top:6px; font-size:15px;">
                <strong>${data.product_id}</strong> · Risk: <strong>${data.probability_pct}%</strong> (Detected without sensor numbers)
              </p>
            </div>
            <button type="button" class="btn-primary" onclick="speakResult('${voiceSummary.replace(/'/g, "")}')">
              🔊 Read Aloud
            </button>
          </div>
        </div>
        ${typeof renderEvidencePlan === "function" ? renderEvidencePlan(data.evidence_plan) : ""}
      `;
      if (typeof loadHistory === "function") loadHistory();
      if (typeof loadNotifications === "function") loadNotifications();
    });
  }

  // 3. Inject Floating Chatbot Widget
  const chatContainer = document.createElement("div");
  chatContainer.innerHTML = `
    <button class="chat-fab" id="chatToggleBtn">💬 IntelliBot AI</button>
    <div class="chat-box" id="chatBox">
      <div class="chat-head">
        <span>🤖 IntelliBot — AI Assistant</span>
        <button type="button" id="chatCloseBtn" style="background:none;border:none;color:#fff;font-size:18px;cursor:pointer;">✕</button>
      </div>
      <div class="chat-messages" id="chatMessages">
        <div class="msg-bot">👋 Vanakkam! Need to check a motor <strong>without sensor values</strong>? Tap a button below or ask me anything!</div>
      </div>
      <div class="chat-chips" id="chatChips">
        <button type="button" class="chat-chip" data-msg="Check motor without values">🔍 Check Motor Without Values</button>
        <button type="button" class="chat-chip" data-msg="How evidence AI works?">🧠 How Evidence AI Works?</button>
        <button type="button" class="chat-chip" data-msg="Test costs">💰 Test Costs</button>
      </div>
      <form class="chat-input-row" id="chatForm">
        <input type="text" id="chatInput" placeholder="Ask IntelliBot..." autocomplete="off" />
        <button type="submit" class="btn-primary" style="padding:8px 14px;">Send</button>
      </form>
    </div>
  `;
  document.body.appendChild(chatContainer);

  let chatState = { step: 0, symptoms: [] };
  const chatBox = document.getElementById("chatBox");
  const messagesDiv = document.getElementById("chatMessages");
  const chipsDiv = document.getElementById("chatChips");

  document.getElementById("chatToggleBtn").addEventListener("click", () => chatBox.classList.toggle("open"));
  document.getElementById("chatCloseBtn").addEventListener("click", () => chatBox.classList.remove("open"));

  async function sendChatMessage(text) {
    if (!text.trim()) return;
    messagesDiv.innerHTML += `<div class="msg-user">${text}</div>`;
    messagesDiv.scrollTop = messagesDiv.scrollHeight;

    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, state: chatState }),
    });
    const data = await res.json();
    chatState = data.state || { step: 0, symptoms: [] };

    messagesDiv.innerHTML += `<div class="msg-bot">${data.reply.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")}</div>`;
    messagesDiv.scrollTop = messagesDiv.scrollHeight;

    if (data.quick_replies) {
      chipsDiv.innerHTML = data.quick_replies
        .map((q) => `<button type="button" class="chat-chip" data-msg="${q}">${q}</button>`)
        .join("");
      bindChips();
    }
  }

  function bindChips() {
    chipsDiv.querySelectorAll(".chat-chip").forEach((btn) => {
      btn.addEventListener("click", () => sendChatMessage(btn.dataset.msg));
    });
  }
  bindChips();

  document.getElementById("chatForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const input = document.getElementById("chatInput");
    const val = input.value;
    input.value = "";
    sendChatMessage(val);
  });
});