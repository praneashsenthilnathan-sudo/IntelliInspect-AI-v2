// 1. Theme Switcher (Dark / Light / Midnight Cyber)
function changeTheme(themeName) {
  document.documentElement.setAttribute("data-theme", themeName);
  localStorage.setItem("intelliinspect_theme", themeName);
}

function initTheme() {
  const savedTheme = localStorage.getItem("intelliinspect_theme") || "dark";
  document.documentElement.setAttribute("data-theme", savedTheme);
  const select = document.getElementById("themeSelect");
  if (select) select.value = savedTheme;
}

// 2. Sidebar Navigation
function switchSection(sectionId) {
  document.querySelectorAll(".nav-item").forEach((b) => {
    b.classList.toggle("active", b.dataset.section === sectionId);
  });
  document.querySelectorAll(".section").forEach((sec) => {
    sec.classList.toggle("active", sec.id === sectionId);
  });
  const activeBtn = document.querySelector(`.nav-item[data-section="${sectionId}"]`);
  if (activeBtn) {
    document.getElementById("page-title").textContent = activeBtn.textContent.replace(/[0-9]+$/, "").trim();
  }
}

// 3. Dashboard Equipment Card Shortcut
function startDeviceInspection(category, defaultId) {
  document.getElementById("device_category").value = category;
  document.getElementById("product_id").value = defaultId;
  switchSection("new-inspection");
}

// 4. 1-Click Beginner Presets
function fillPreset(type) {
  if (type === "healthy") {
    document.getElementById("product_id").value = "MOTOR-SAFE-01";
    document.getElementById("air_temp").value = 298.1;
    document.getElementById("process_temp").value = 308.5;
    document.getElementById("rpm").value = 1520;
    document.getElementById("torque").value = 38;
    document.getElementById("tool_wear").value = 60;
    document.getElementById("budget").value = 100;
  } else if (type === "warning") {
    document.getElementById("product_id").value = "MOTOR-HEAT-02";
    document.getElementById("air_temp").value = 302.5;
    document.getElementById("process_temp").value = 313.8;
    document.getElementById("rpm").value = 1320;
    document.getElementById("torque").value = 54;
    document.getElementById("tool_wear").value = 175;
    document.getElementById("budget").value = 120;
  } else {
    document.getElementById("product_id").value = "MOTOR-FAULT-03";
    document.getElementById("air_temp").value = 304.0;
    document.getElementById("process_temp").value = 315.5;
    document.getElementById("rpm").value = 1150;
    document.getElementById("torque").value = 68;
    document.getElementById("tool_wear").value = 230;
    document.getElementById("budget").value = 150;
  }
}

// 5. Voice Read-Aloud for User-Friendly Accessibility
function speakResult(text) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const speech = new SpeechSynthesisUtterance(text);
  speech.lang = "en-IN";
  speech.rate = 0.95;
  window.speechSynthesis.speak(speech);
}

// 6. Load Inspection History & Dashboard Stats
async function loadHistory() {
  const res = await fetch("/api/history");
  if (!res.ok) return;
  const rows = await res.json();

  document.getElementById("stat-total").textContent = rows.length;
  document.getElementById("stat-failures").textContent = rows.filter(
    (r) => r.prediction === "Potential Failure"
  ).length;

  const tbody = document.getElementById("historyTableBody");
  if (!rows.length) {
    tbody.innerHTML = `<tr><td colspan="6" class="muted">No inspections found.</td></tr>`;
    return;
  }

  tbody.innerHTML = rows
    .map(
      (r) => `
      <tr>
        <td><strong>${r.product_id}</strong></td>
        <td>${r.device_category.replace("_", " ")}</td>
        <td><span class="${r.prediction === "Potential Failure" ? "pill-danger" : "pill-safe"}">${r.prediction}</span></td>
        <td>${r.probability}%</td>
        <td>${r.recommended_evidence}</td>
        <td class="muted">${r.created_at}</td>
      </tr>`
    )
    .join("");
}

// 7. Load Notifications
async function loadNotifications() {
  const res = await fetch("/api/notifications");
  if (!res.ok) return;
  const items = await res.json();
  const unread = items.filter((n) => !n.is_read).length;

  document.getElementById("notif-badge").textContent = unread;
  document.getElementById("stat-alerts").textContent = unread;

  const list = document.getElementById("notificationsList");
  list.innerHTML = items.length
    ? items
        .map(
          (n) => `
        <div class="notif-item" style="opacity:${n.is_read ? 0.65 : 1}">
          <div>${n.message}</div>
          <div class="muted">${n.created_at}</div>
        </div>`
        )
        .join("")
    : `<p class="muted">No notifications yet.</p>`;
}

async function markAllRead() {
  await fetch("/api/notifications/read", { method: "POST" });
  loadNotifications();
}

// 8. Render AI Evidence Selection Plan
function renderEvidencePlan(plan) {
  const methodsHtml = plan.recommended_methods.length
    ? plan.recommended_methods
        .map(
          (m) => `
        <div class="notif-item">
          <strong>${m.name}</strong> — ₹${m.cost}
          <span class="pill-safe" style="margin-left:8px;">Info Gain: ${(m.expected_info_gain * 100).toFixed(1)}%</span>
          <div class="muted">${m.description}</div>
        </div>`
        )
        .join("")
    : `<p class="muted">Budget too low for additional measurements.</p>`;

  return `
    <div style="margin-top:14px;">
      <h4>🧠 AI Recommended Evidence Plan (Cost: ₹${plan.total_cost} / ₹${plan.budget})</h4>
      <p class="muted" style="margin-bottom:12px;">
        Uncertainty Score: ${plan.uncertainty_score} · Expected Confidence Boost: <strong>+${plan.expected_confidence_gain_pct}%</strong>
      </p>
      ${methodsHtml}
    </div>`;
}

// 9. Settings & Profile
function saveDefaultBudget() {
  const val = document.getElementById("default_budget_input").value;
  localStorage.setItem("default_budget", val);
  document.getElementById("budget").value = val;
  document.getElementById("ev_budget").value = val;
  document.getElementById("settingsMsg").textContent = "Saved!";
}

async function updateProfile() {
  const full_name = document.getElementById("profile_name").value.trim();
  const res = await fetch("/api/profile", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ full_name }),
  });
  const data = await res.json();
  if (res.ok) {
    document.getElementById("sidebar-user-name").textContent = data.full_name;
    document.getElementById("profileMsg").textContent = data.message;
  }
}

// 10. Initialize App Events
document.addEventListener("DOMContentLoaded", () => {
  initTheme();

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchSection(btn.dataset.section));
  });

  const savedBudget = localStorage.getItem("default_budget");
  if (savedBudget) {
    document.getElementById("budget").value = savedBudget;
    document.getElementById("ev_budget").value = savedBudget;
    document.getElementById("default_budget_input").value = savedBudget;
  }

  // New Inspection Form Submit
  document.getElementById("inspectionForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      device_category: document.getElementById("device_category").value,
      product_id: document.getElementById("product_id").value,
      machine_type: document.getElementById("machine_type").value,
      air_temp: document.getElementById("air_temp").value,
      process_temp: document.getElementById("process_temp").value,
      rpm: document.getElementById("rpm").value,
      torque: document.getElementById("torque").value,
      tool_wear: document.getElementById("tool_wear").value,
      budget: document.getElementById("budget").value,
    };

    const res = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();

    const isFault = data.prediction === "Potential Failure";
    const topMethod = data.evidence_plan.recommended_methods[0]?.name || "Visual Inspection";
    const voiceSummary = isFault
      ? `Alert! ${data.product_id} has a ${data.probability_pct} percent fault risk. Please stop and do a ${topMethod} next.`
      : `Good news! ${data.product_id} is healthy with only ${data.probability_pct} percent risk. Safe to continue running.`;

    const box = document.getElementById("predictionResult");
    box.style.display = "block";
    box.innerHTML = `
      <div style="padding:18px; border-radius:12px; margin-bottom:16px;
                  background:${isFault ? "rgba(239,68,68,0.16)" : "rgba(16,185,129,0.16)"};
                  border:2px solid ${isFault ? "#ef4444" : "#10b981"};">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
          <div>
            <h2 style="color:${isFault ? "#ef4444" : "#10b981"};">
              ${isFault ? "🚨 FAULT DETECTED — CHECK NEEDED" : "✅ MACHINE IS SAFE TO RUN"}
            </h2>
            <p style="margin-top:6px; font-size:15px;">
              <strong>${data.product_id}</strong> · Risk Level: <strong>${data.probability_pct}%</strong>
              (${isFault ? "Do not ignore — follow the AI check below." : "Everything looks normal."})
            </p>
          </div>
          <button type="button" class="btn-primary" onclick="speakResult('${voiceSummary.replace(/'/g, "")}')">
            🔊 Read Aloud
          </button>
        </div>
      </div>
      ${renderEvidencePlan(data.evidence_plan)}
    `;

    loadHistory();
    loadNotifications();
  });

  // Standalone Evidence Planner Form Submit
  document.getElementById("evidenceForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const res = await fetch("/api/evidence-plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        device_type: document.getElementById("ev_device").value,
        budget: document.getElementById("ev_budget").value,
        failure_probability: document.getElementById("ev_prob").value,
      }),
    });
    const plan = await res.json();
    document.getElementById("evidencePlanOutput").innerHTML = renderEvidencePlan(plan);
  });

  loadHistory();
  loadNotifications();
});