const API_BASE = window.location.hostname === "" ? "http://localhost:8000/api" : "http://localhost:8000/api";

const state = {
  departments: [],
  employees: [],
  categories: [],
  activeEmployeeId: null,
};

// ---------------------------------------------------------------- helpers
async function api(path, options = {}) {
  showLoading(true);
  try {
    const res = await fetch(`${API_BASE}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    if (!res.ok) {
      let detail = res.statusText;
      try { const j = await res.json(); detail = j.detail || detail; } catch (e) {}
      throw new Error(detail);
    }
    const ct = res.headers.get("content-type") || "";
    if (ct.includes("text/csv")) return res.blob();
    if (res.status === 204) return null;
    return await res.json();
  } finally {
    showLoading(false);
  }
}

function showLoading(v) {
  document.getElementById("loading-bar").classList.toggle("hidden", !v);
}

function toast(message, isError = false) {
  const stack = document.getElementById("toast-stack");
  const el = document.createElement("div");
  el.className = "toast" + (isError ? " error" : "");
  el.textContent = message;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 4200);
}

function fmt(n, d = 1) {
  if (n === null || n === undefined) return "–";
  return Number(n).toLocaleString(undefined, { maximumFractionDigits: d });
}

function esc(s) {
  if (s === null || s === undefined) return "";
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function departmentName(id) {
  const d = state.departments.find((d) => d.id === id);
  return d ? d.name : "—";
}

function employeeName(id) {
  const e = state.employees.find((e) => e.id === id);
  return e ? e.name : `#${id}`;
}

function openModal(title, bodyHtml, onMount) {
  const root = document.getElementById("modal-root");
  root.innerHTML = `
    <div class="modal-overlay" id="modal-overlay">
      <div class="modal">
        <h3>${title}</h3>
        ${bodyHtml}
      </div>
    </div>`;
  document.getElementById("modal-overlay").addEventListener("click", (e) => {
    if (e.target.id === "modal-overlay") closeModal();
  });
  if (onMount) onMount(root);
}
function closeModal() {
  document.getElementById("modal-root").innerHTML = "";
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = filename;
  document.body.appendChild(a); a.click(); a.remove();
  URL.revokeObjectURL(url);
}

// ---------------------------------------------------------------- routing
const routes = {
  dashboard: renderDashboard,
  environmental: renderEnvironmental,
  social: renderSocial,
  governance: renderGovernance,
  gamification: renderGamification,
  reports: renderReports,
  settings: renderSettings,
};

async function navigate(view) {
  document.querySelectorAll(".nav-item").forEach((el) => el.classList.toggle("active", el.dataset.view === view));
  const root = document.getElementById("view-root");
  root.innerHTML = `<div class="empty-state">Loading ${view}…</div>`;
  try {
    await routes[view]();
  } catch (e) {
    root.innerHTML = `<div class="card">Could not load this view: ${esc(e.message)}</div>`;
  }
}

document.getElementById("nav").addEventListener("click", (e) => {
  const item = e.target.closest(".nav-item");
  if (item) navigate(item.dataset.view);
});

// ---------------------------------------------------------------- bootstrap
async function bootstrap() {
  try {
    await api("/departments").then((d) => (state.departments = d));
    await api("/employees").then((e) => (state.employees = e));
    await api("/categories").then((c) => (state.categories = c));
    document.getElementById("api-status").textContent = "online";
    document.getElementById("api-status").style.color = "var(--env)";
  } catch (e) {
    document.getElementById("api-status").textContent = "offline";
    document.getElementById("api-status").style.color = "var(--danger)";
    toast("Cannot reach the EcoSphere API at " + API_BASE + ". Is the backend running?", true);
  }
  navigate("dashboard");
}
bootstrap();

// =========================================================================
// DASHBOARD
// =========================================================================
async function renderDashboard() {
  const summary = await api("/dashboard/summary");
  const root = document.getElementById("view-root");

  const e = summary.department_scores.length ? avg(summary.department_scores.map((d) => d.environmental)) : 0;
  const s = summary.department_scores.length ? avg(summary.department_scores.map((d) => d.social)) : 0;
  const g = summary.department_scores.length ? avg(summary.department_scores.map((d) => d.governance)) : 0;

  root.innerHTML = `
    <div class="view">
      <div class="topbar">
        <div>
          <h1>Organization Dashboard</h1>
          <p>A unified view of Environmental, Social and Governance performance for ${summary.period}, blended with employee sustainability engagement.</p>
        </div>
        <div class="topbar-actions">
          <button class="btn" id="recompute-btn">↻ Recompute Scores</button>
        </div>
      </div>

      <div class="grid cols-2" style="margin-bottom:16px;">
        <div class="card compass-wrap">
          ${compassSVG(summary.overall_esg_score)}
          <div class="compass-legend">
            <div class="row"><span class="swatch" style="background:var(--env)"></span> Environmental — ${fmt(e)}</div>
            <div class="row"><span class="swatch" style="background:var(--social)"></span> Social — ${fmt(s)}</div>
            <div class="row"><span class="swatch" style="background:var(--gov)"></span> Governance — ${fmt(g)}</div>
            <div class="row" style="margin-top:4px; color:var(--text-faint);">Weighted overall ESG score, org-wide.</div>
          </div>
        </div>
        <div class="card">
          <div class="label" style="font-size:.74rem;color:var(--text-dim);text-transform:uppercase;letter-spacing:.06em;">Department ESG Ranking</div>
          <canvas id="rankChart" height="120" style="margin-top:10px;"></canvas>
        </div>
      </div>

      <div class="grid cols-4">
        ${statCard("Total CO2e Emitted", fmt(summary.total_co2_kg) + " kg", "Across all departments")}
        ${statCard("Employees", summary.total_employees, "Active on the platform")}
        ${statCard("Open Compliance Issues", summary.open_compliance_issues, summary.overdue_compliance_issues + " overdue")}
        ${statCard("Badges Awarded", summary.total_badges_awarded, summary.active_challenges + " active challenges")}
      </div>

      <div class="section-title"><h2>Recent Notifications</h2><span class="pill neutral">${summary.unread_notifications} unread</span></div>
      <div class="card" id="notif-card"><div class="empty-state">Loading…</div></div>
    </div>
  `;

  document.getElementById("recompute-btn").addEventListener("click", async () => {
    await api("/scores/recompute", { method: "POST" });
    toast("ESG scores recomputed.");
    navigate("dashboard");
  });

  new Chart(document.getElementById("rankChart"), {
    type: "bar",
    data: {
      labels: summary.department_scores.map((d) => d.department),
      datasets: [{
        label: "Total Score",
        data: summary.department_scores.map((d) => d.total),
        backgroundColor: "#52c98a",
        borderRadius: 6,
      }],
    },
    options: {
      plugins: { legend: { display: false } },
      scales: {
        x: { ticks: { color: "#9fbaac" }, grid: { display: false } },
        y: { ticks: { color: "#9fbaac" }, grid: { color: "#2b4a3c" }, max: 100 },
      },
    },
  });

  const notifs = await api("/notifications?unread_only=false");
  const notifCard = document.getElementById("notif-card");
  if (!notifs.length) {
    notifCard.innerHTML = `<div class="empty-state">No notifications yet.</div>`;
  } else {
    notifCard.innerHTML = notifs.slice(0, 8).map((n) => `
      <div style="display:flex; justify-content:space-between; gap:10px; padding:9px 4px; border-bottom:1px solid var(--border);">
        <div>
          <span class="pill ${notifTypeClass(n.type)}" style="margin-right:8px;">${n.type.replace("_", " ")}</span>
          <span style="color:var(--text-dim); font-size:.85rem;">${esc(n.message)}</span>
        </div>
        <span style="font-size:.72rem; color:var(--text-faint); white-space:nowrap;">${new Date(n.created_at).toLocaleString()}</span>
      </div>
    `).join("");
  }
}

function notifTypeClass(t) {
  if (t === "compliance_issue") return "danger";
  if (t === "badge_unlock") return "game";
  if (t === "approval") return "social";
  return "gov";
}

function avg(arr) { return arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : 0; }

function statCard(label, value, sub) {
  return `<div class="card stat-card"><div class="label">${label}</div><div class="value">${value}</div><div class="sub">${sub}</div></div>`;
}

function compassSVG(score) {
  const r = 54, c = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(100, score)) / 100;
  return `
    <div class="compass">
      <svg viewBox="0 0 132 132">
        <circle cx="66" cy="66" r="${r}" fill="none" stroke="#1e3c30" stroke-width="12"/>
        <circle cx="66" cy="66" r="${r}" fill="none" stroke="url(#g1)" stroke-width="12"
          stroke-dasharray="${c}" stroke-dashoffset="${c * (1 - pct)}" stroke-linecap="round"/>
        <defs>
          <linearGradient id="g1" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#52c98a"/>
            <stop offset="50%" stop-color="#5aa9e0"/>
            <stop offset="100%" stop-color="#d1ab52"/>
          </linearGradient>
        </defs>
      </svg>
      <div class="center"><div class="num">${fmt(score)}</div><div class="lbl">ESG Score</div></div>
    </div>`;
}

// =========================================================================
// ENVIRONMENTAL
// =========================================================================
async function renderEnvironmental() {
  const [dash, factors, goals, transactions] = await Promise.all([
    api("/environmental/dashboard"),
    api("/environmental/emission-factors"),
    api("/environmental/goals"),
    api("/environmental/carbon-transactions"),
  ]);
  const root = document.getElementById("view-root");
  root.innerHTML = `
    <div class="view">
      <div class="topbar">
        <div><h1>Environmental</h1><p>Carbon accounting, emission factors and sustainability goal tracking.</p></div>
        <div class="topbar-actions">
          <button class="btn" id="add-factor-btn">+ Emission Factor</button>
          <button class="btn primary" id="add-tx-btn">+ Carbon Transaction</button>
        </div>
      </div>

      <div class="grid cols-3">
        ${statCard("Total CO2e", fmt(dash.total_co2_kg) + " kg", "All recorded transactions")}
        ${statCard("Emission Factors", factors.length, "Configured across sources")}
        ${statCard("Active Goals", goals.filter(g=>g.status==="Active").length, goals.length + " total goals")}
      </div>

      <div class="grid cols-2" style="margin-top:16px;">
        <div class="card"><div class="label" style="color:var(--text-dim);font-size:.8rem;">CO2e by Department</div><canvas id="deptChart" height="180"></canvas></div>
        <div class="card"><div class="label" style="color:var(--text-dim);font-size:.8rem;">CO2e by Source</div><canvas id="srcChart" height="180"></canvas></div>
      </div>

      <div class="section-title"><h2>Sustainability Goals</h2></div>
      <div class="grid cols-3" id="goals-grid"></div>

      <div class="section-title"><h2>Recent Carbon Transactions</h2></div>
      <div class="card table-wrap">
        <table><thead><tr><th>Date</th><th>Department</th><th>Source</th><th>Quantity</th><th>CO2e (kg)</th><th>Auto</th></tr></thead>
        <tbody>${transactions.slice(0, 25).map((t) => `
          <tr><td>${t.date}</td><td>${departmentName(t.department_id)}</td><td>${t.source_type}</td>
          <td>${fmt(t.quantity)}</td><td>${fmt(t.co2_amount)}</td><td>${t.auto_calculated ? "✓" : "–"}</td></tr>
        `).join("")}</tbody></table>
      </div>

      <div class="section-title"><h2>Emission Factors</h2></div>
      <div class="card table-wrap">
        <table><thead><tr><th>Name</th><th>Source Type</th><th>Unit</th><th>CO2 Factor</th><th>Status</th></tr></thead>
        <tbody>${factors.map((f) => `<tr><td>${esc(f.name)}</td><td>${f.source_type}</td><td>${f.unit}</td><td>${f.co2_factor}</td><td><span class="pill env">${f.status}</span></td></tr>`).join("")}</tbody></table>
      </div>
    </div>
  `;

  document.getElementById("goals-grid").innerHTML = goals.map((g) => {
    const pct = g.target_value ? Math.min(100, (g.current_value / g.target_value) * 100) : 0;
    return `<div class="card">
      <div style="display:flex;justify-content:space-between;"><b>${esc(g.title)}</b><span class="pill ${g.status === 'Active' ? 'env' : 'neutral'}">${g.status}</span></div>
      <div class="sub" style="margin: 8px 0 6px; color:var(--text-dim); font-size:.8rem;">${fmt(g.current_value)} / ${fmt(g.target_value)} kg CO2e</div>
      <div class="progress-track"><div class="fill" style="width:${pct}%; background:${pct > 90 ? 'var(--danger)' : 'var(--env)'};"></div></div>
    </div>`;
  }).join("") || `<div class="empty-state">No goals configured.</div>`;

  new Chart(document.getElementById("deptChart"), {
    type: "doughnut",
    data: { labels: dash.by_department.map((d) => d.department || "Unassigned"), datasets: [{ data: dash.by_department.map((d) => d.co2_kg), backgroundColor: ["#52c98a","#5aa9e0","#d1ab52","#ec8a5b","#8a6fd8","#e2685f"] }] },
    options: { plugins: { legend: { position: "bottom", labels: { color: "#9fbaac", boxWidth: 10, font: {size: 10} } } } },
  });
  new Chart(document.getElementById("srcChart"), {
    type: "doughnut",
    data: { labels: dash.by_source.map((d) => d.source), datasets: [{ data: dash.by_source.map((d) => d.co2_kg), backgroundColor: ["#5aa9e0","#52c98a","#d1ab52","#ec8a5b"] }] },
    options: { plugins: { legend: { position: "bottom", labels: { color: "#9fbaac", boxWidth: 10, font: {size: 10} } } } },
  });

  document.getElementById("add-factor-btn").addEventListener("click", () => {
    openModal("Add Emission Factor", `
      <div class="field"><label>Name</label><input id="f-name"></div>
      <div class="field"><label>Source Type</label>
        <select id="f-source"><option>Purchase</option><option>Manufacturing</option><option>Expenses</option><option>Fleet</option></select></div>
      <div class="form-row">
        <div class="field"><label>Unit</label><input id="f-unit" placeholder="kg / liter / kWh"></div>
        <div class="field"><label>CO2 Factor</label><input id="f-factor" type="number" step="0.01"></div>
      </div>
      <div class="form-actions"><button class="btn primary" id="save-factor">Save</button><button class="btn ghost" onclick="closeModal()">Cancel</button></div>
    `);
    document.getElementById("save-factor").addEventListener("click", async () => {
      await api("/environmental/emission-factors", { method: "POST", body: JSON.stringify({
        name: document.getElementById("f-name").value,
        source_type: document.getElementById("f-source").value,
        unit: document.getElementById("f-unit").value,
        co2_factor: parseFloat(document.getElementById("f-factor").value || 0),
      })});
      closeModal(); toast("Emission factor added."); navigate("environmental");
    });
  });

  document.getElementById("add-tx-btn").addEventListener("click", () => {
    openModal("Add Carbon Transaction", `
      <div class="field"><label>Department</label><select id="t-dept">${state.departments.map(d=>`<option value="${d.id}">${d.name}</option>`).join("")}</select></div>
      <div class="field"><label>Emission Factor</label><select id="t-ef">${factors.map(f=>`<option value="${f.id}">${f.name} (${f.source_type})</option>`).join("")}</select></div>
      <div class="form-row">
        <div class="field"><label>Source Type</label>
          <select id="t-source"><option>Purchase</option><option>Manufacturing</option><option>Expenses</option><option>Fleet</option></select></div>
        <div class="field"><label>Quantity</label><input id="t-qty" type="number" step="0.01"></div>
      </div>
      <div class="field"><label>Reference (optional)</label><input id="t-ref" placeholder="e.g. PO-1029"></div>
      <div class="form-actions"><button class="btn primary" id="save-tx">Save</button><button class="btn ghost" onclick="closeModal()">Cancel</button></div>
    `);
    document.getElementById("save-tx").addEventListener("click", async () => {
      try {
        await api("/environmental/carbon-transactions", { method: "POST", body: JSON.stringify({
          department_id: parseInt(document.getElementById("t-dept").value),
          emission_factor_id: parseInt(document.getElementById("t-ef").value),
          source_type: document.getElementById("t-source").value,
          quantity: parseFloat(document.getElementById("t-qty").value || 0),
          source_ref: document.getElementById("t-ref").value,
        })});
        closeModal(); toast("Carbon transaction recorded — CO2e auto-calculated."); navigate("environmental");
      } catch (e) { toast(e.message, true); }
    });
  });
}

// =========================================================================
// SOCIAL
// =========================================================================
async function renderSocial() {
  const [activities, participations, diversity, training] = await Promise.all([
    api("/social/csr-activities"),
    api("/social/participations"),
    api("/social/diversity-metrics"),
    api("/social/training-completion"),
  ]);
  const root = document.getElementById("view-root");
  const pending = participations.filter((p) => p.approval_status === "Pending");

  root.innerHTML = `
    <div class="view">
      <div class="topbar">
        <div><h1>Social</h1><p>CSR activities, employee participation, diversity metrics and training completion.</p></div>
        <div class="topbar-actions">
          <button class="btn primary" id="add-activity-btn">+ CSR Activity</button>
        </div>
      </div>

      <div class="grid cols-3">
        ${statCard("CSR Activities", activities.length, activities.filter(a=>a.status==="Active").length + " active")}
        ${statCard("Pending Approvals", pending.length, "Awaiting review")}
        ${statCard("Training Completion", training.completion_rate + "%", training.employees_completed + " / " + training.total_employees + " employees")}
      </div>

      <div class="grid cols-2" style="margin-top:16px;">
        <div class="card"><div class="label" style="color:var(--text-dim);font-size:.8rem;">Diversity Breakdown</div><canvas id="divChart" height="180"></canvas></div>
        <div class="card">
          <div class="label" style="color:var(--text-dim);font-size:.8rem;">CSR Activities</div>
          <div class="table-wrap" style="margin-top:10px;">
            <table><thead><tr><th>Title</th><th>Points</th><th>Status</th></tr></thead>
            <tbody>${activities.map((a) => `<tr><td>${esc(a.title)}</td><td>${a.points_value}</td><td><span class="pill social">${a.status}</span></td></tr>`).join("")}</tbody></table>
          </div>
        </div>
      </div>

      <div class="section-title"><h2>Employee Participation — Approvals</h2></div>
      <div class="card table-wrap">
        <table><thead><tr><th>Employee</th><th>Activity</th><th>Proof</th><th>Status</th><th>Points</th><th></th></tr></thead>
        <tbody>${participations.map((p) => `
          <tr>
            <td>${employeeName(p.employee_id)}</td>
            <td>${activities.find(a=>a.id===p.activity_id)?.title || p.activity_id}</td>
            <td>${p.proof_url ? "📎 attached" : "—"}</td>
            <td><span class="pill ${p.approval_status === 'Approved' ? 'env' : p.approval_status === 'Rejected' ? 'danger' : 'neutral'}">${p.approval_status}</span></td>
            <td>${p.points_earned}</td>
            <td>${p.approval_status === "Pending" ? `
              <button class="btn small" data-approve="${p.id}">Approve</button>
              <button class="btn small ghost" data-reject="${p.id}">Reject</button>` : ""}</td>
          </tr>`).join("")}</tbody></table>
      </div>
    </div>
  `;

  new Chart(document.getElementById("divChart"), {
    type: "pie",
    data: { labels: diversity.breakdown.map((b) => b.gender), datasets: [{ data: diversity.breakdown.map((b) => b.count), backgroundColor: ["#5aa9e0","#ec8a5b","#52c98a","#d1ab52"] }] },
    options: { plugins: { legend: { position: "bottom", labels: { color: "#9fbaac" } } } },
  });

  root.querySelectorAll("[data-approve]").forEach((btn) => btn.addEventListener("click", () => decideParticipation(btn.dataset.approve, "Approved")));
  root.querySelectorAll("[data-reject]").forEach((btn) => btn.addEventListener("click", () => decideParticipation(btn.dataset.reject, "Rejected")));

  document.getElementById("add-activity-btn").addEventListener("click", () => {
    const csrCats = state.categories.filter((c) => c.type === "CSR Activity");
    openModal("Add CSR Activity", `
      <div class="field"><label>Title</label><input id="a-title"></div>
      <div class="form-row">
        <div class="field"><label>Category</label><select id="a-cat">${csrCats.map(c=>`<option value="${c.id}">${c.name}</option>`).join("")}</select></div>
        <div class="field"><label>Points Value</label><input id="a-points" type="number" value="10"></div>
      </div>
      <div class="field"><label>Department (optional)</label><select id="a-dept"><option value="">—</option>${state.departments.map(d=>`<option value="${d.id}">${d.name}</option>`).join("")}</select></div>
      <div class="field"><label>Description</label><textarea id="a-desc" rows="3"></textarea></div>
      <div class="form-actions"><button class="btn primary" id="save-activity">Save</button><button class="btn ghost" onclick="closeModal()">Cancel</button></div>
    `);
    document.getElementById("save-activity").addEventListener("click", async () => {
      await api("/social/csr-activities", { method: "POST", body: JSON.stringify({
        title: document.getElementById("a-title").value,
        category_id: parseInt(document.getElementById("a-cat").value),
        department_id: document.getElementById("a-dept").value ? parseInt(document.getElementById("a-dept").value) : null,
        points_value: parseInt(document.getElementById("a-points").value || 10),
        description: document.getElementById("a-desc").value,
      })});
      closeModal(); toast("CSR activity created."); navigate("social");
    });
  });
}

async function decideParticipation(id, decision) {
  try {
    await api(`/social/participations/${id}/approval`, { method: "PUT", body: JSON.stringify({ approval_status: decision }) });
    toast(`Participation ${decision.toLowerCase()}.`);
    navigate("social");
  } catch (e) { toast(e.message, true); }
}

// =========================================================================
// GOVERNANCE
// =========================================================================
async function renderGovernance() {
  const [policies, audits, issues] = await Promise.all([
    api("/governance/policies"),
    api("/governance/audits"),
    api("/governance/compliance-issues"),
  ]);
  const root = document.getElementById("view-root");
  const overdue = issues.filter((i) => i.status === "Overdue");
  const open = issues.filter((i) => i.status === "Open");

  root.innerHTML = `
    <div class="view">
      <div class="topbar">
        <div><h1>Governance</h1><p>ESG policies, acknowledgements, audits and compliance issue tracking.</p></div>
        <div class="topbar-actions">
          <button class="btn" id="add-policy-btn">+ Policy</button>
          <button class="btn primary" id="add-issue-btn">+ Compliance Issue</button>
        </div>
      </div>

      <div class="grid cols-4">
        ${statCard("Policies", policies.length, policies.filter(p=>p.status==="Active").length + " active")}
        ${statCard("Audits", audits.length, audits.filter(a=>a.status==="Completed").length + " completed")}
        ${statCard("Open Issues", open.length, "Awaiting resolution")}
        ${statCard("Overdue Issues", overdue.length, "Past due date")}
      </div>

      <div class="section-title"><h2>Compliance Issues</h2></div>
      <div class="card table-wrap">
        <table><thead><tr><th>Description</th><th>Severity</th><th>Owner</th><th>Due</th><th>Status</th><th></th></tr></thead>
        <tbody>${issues.map((i) => `
          <tr>
            <td>${esc(i.description)}</td>
            <td><span class="pill ${i.severity === 'Critical' || i.severity === 'High' ? 'danger' : 'gov'}">${i.severity}</span></td>
            <td>${i.owner_employee_id ? employeeName(i.owner_employee_id) : "—"}</td>
            <td>${i.due_date}</td>
            <td><span class="pill ${i.status === 'Overdue' ? 'danger' : i.status === 'Resolved' ? 'env' : 'neutral'}">${i.status}</span></td>
            <td>${i.status !== "Resolved" ? `<button class="btn small" data-resolve="${i.id}">Resolve</button>` : ""}</td>
          </tr>`).join("")}</tbody></table>
      </div>

      <div class="grid cols-2" style="margin-top:20px;">
        <div>
          <div class="section-title" style="margin-top:0;"><h2>Policies</h2></div>
          <div class="card table-wrap">
            <table><thead><tr><th>Title</th><th>Version</th><th>Status</th></tr></thead>
            <tbody>${policies.map((p) => `<tr><td>${esc(p.title)}</td><td>${p.version}</td><td><span class="pill gov">${p.status}</span></td></tr>`).join("")}</tbody></table>
          </div>
        </div>
        <div>
          <div class="section-title" style="margin-top:0;"><h2>Audits</h2></div>
          <div class="card table-wrap">
            <table><thead><tr><th>Title</th><th>Department</th><th>Status</th></tr></thead>
            <tbody>${audits.map((a) => `<tr><td>${esc(a.title)}</td><td>${departmentName(a.department_id)}</td><td><span class="pill social">${a.status}</span></td></tr>`).join("")}</tbody></table>
          </div>
        </div>
      </div>
    </div>
  `;

  root.querySelectorAll("[data-resolve]").forEach((btn) => btn.addEventListener("click", async () => {
    await api(`/governance/compliance-issues/${btn.dataset.resolve}/status?status=Resolved`, { method: "PUT" });
    toast("Compliance issue marked resolved."); navigate("governance");
  }));

  document.getElementById("add-policy-btn").addEventListener("click", () => {
    openModal("Add ESG Policy", `
      <div class="field"><label>Title</label><input id="p-title"></div>
      <div class="field"><label>Description</label><textarea id="p-desc" rows="3"></textarea></div>
      <div class="form-actions"><button class="btn primary" id="save-policy">Save</button><button class="btn ghost" onclick="closeModal()">Cancel</button></div>
    `);
    document.getElementById("save-policy").addEventListener("click", async () => {
      await api("/governance/policies", { method: "POST", body: JSON.stringify({
        title: document.getElementById("p-title").value,
        description: document.getElementById("p-desc").value,
      })});
      closeModal(); toast("Policy added."); navigate("governance");
    });
  });

  document.getElementById("add-issue-btn").addEventListener("click", () => {
    openModal("Raise Compliance Issue", `
      <div class="field"><label>Description</label><textarea id="i-desc" rows="3"></textarea></div>
      <div class="form-row">
        <div class="field"><label>Severity</label><select id="i-sev"><option>Low</option><option>Medium</option><option>High</option><option>Critical</option></select></div>
        <div class="field"><label>Due Date</label><input id="i-due" type="date"></div>
      </div>
      <div class="field"><label>Owner</label><select id="i-owner">${state.employees.map(e=>`<option value="${e.id}">${e.name}</option>`).join("")}</select></div>
      <div class="form-actions"><button class="btn primary" id="save-issue">Save</button><button class="btn ghost" onclick="closeModal()">Cancel</button></div>
    `);
    document.getElementById("save-issue").addEventListener("click", async () => {
      try {
        await api("/governance/compliance-issues", { method: "POST", body: JSON.stringify({
          description: document.getElementById("i-desc").value,
          severity: document.getElementById("i-sev").value,
          due_date: document.getElementById("i-due").value,
          owner_employee_id: parseInt(document.getElementById("i-owner").value),
        })});
        closeModal(); toast("Compliance issue raised and owner notified."); navigate("governance");
      } catch (e) { toast(e.message, true); }
    });
  });
}

// =========================================================================
// GAMIFICATION
// =========================================================================
async function renderGamification() {
  const [challenges, badges, rewards, leaderboard] = await Promise.all([
    api("/gamification/challenges"),
    api("/gamification/badges"),
    api("/gamification/rewards"),
    api("/gamification/leaderboard?limit=8"),
  ]);
  const root = document.getElementById("view-root");
  const stages = ["Draft", "Active", "Under Review", "Completed", "Archived"];

  root.innerHTML = `
    <div class="view">
      <div class="topbar">
        <div><h1>Gamification</h1><p>Challenges, XP, badges, rewards and leaderboards that keep sustainability engaging.</p></div>
        <div class="topbar-actions"><button class="btn primary" id="add-challenge-btn">+ Challenge</button></div>
      </div>

      <div class="section-title"><h2>Challenge Lifecycle</h2></div>
      <div class="grid" style="grid-template-columns: repeat(5, 1fr); gap:12px;">
        ${stages.map((stage) => `
          <div>
            <div style="font-size:.72rem; color:var(--text-faint); text-transform:uppercase; letter-spacing:.06em; margin-bottom:8px;">${stage} (${challenges.filter(c=>c.status===stage).length})</div>
            ${challenges.filter((c) => c.status === stage).map((c) => `
              <div class="card tight challenge-card" style="margin-bottom:10px;">
                <div style="display:flex;justify-content:space-between;"><b style="font-size:.85rem;">${esc(c.title)}</b><span class="pill game">${c.xp} XP</span></div>
                <div style="font-size:.72rem; color:var(--text-faint);">${c.difficulty} · deadline ${c.deadline || "—"}</div>
                <select data-challenge-status="${c.id}" style="font-size:.72rem; padding:5px 8px;">
                  ${stages.map((s) => `<option ${s === c.status ? "selected" : ""}>${s}</option>`).join("")}
                </select>
              </div>
            `).join("") || `<div class="empty-state" style="padding:8px 0;">—</div>`}
          </div>
        `).join("")}
      </div>

      <div class="grid cols-2" style="margin-top:22px;">
        <div>
          <div class="section-title" style="margin-top:0;"><h2>Leaderboard</h2></div>
          <div class="card">
            ${leaderboard.map((l) => `
              <div class="leaderboard-row">
                <div class="rank-badge ${l.rank <= 3 ? 'top' : ''}">${l.rank}</div>
                <div style="flex:1;">
                  <div style="font-size:.88rem;">${esc(l.name)}</div>
                  <div style="font-size:.72rem; color:var(--text-faint);">${esc(l.department || "")}</div>
                </div>
                <div class="mono" style="font-size:.85rem; color:var(--game);">${l.xp} XP</div>
              </div>
            `).join("") || `<div class="empty-state">No employees yet.</div>`}
          </div>

          <div class="section-title"><h2>Badge Catalog</h2></div>
          <div class="card">
            <div class="tag-list">
              ${badges.map((b) => `<div class="badge-chip" title="${esc(b.description || '')}"><div class="icon">${b.icon}</div><span>${esc(b.name)}</span></div>`).join("")}
            </div>
          </div>
        </div>

        <div>
          <div class="section-title" style="margin-top:0;"><h2>Reward Catalog</h2></div>
          <div class="grid cols-2" id="rewards-grid"></div>
          <div class="card tight" style="margin-top:14px;">
            <div class="field" style="margin-bottom:8px;"><label>Redeem as employee</label>
              <select id="redeem-emp">${state.employees.map(e=>`<option value="${e.id}">${e.name} — ${e.points} pts</option>`).join("")}</select>
            </div>
            <div style="font-size:.75rem; color:var(--text-faint);">Select a reward card's "Redeem" button to spend this employee's points.</div>
          </div>
        </div>
      </div>
    </div>
  `;

  document.getElementById("rewards-grid").innerHTML = rewards.map((r) => `
    <div class="card tight reward-card">
      <div class="top-row"><b style="font-size:.88rem;">${esc(r.name)}</b><span class="pill game">${r.points_required} pts</span></div>
      <div style="font-size:.78rem; color:var(--text-dim);">${esc(r.description || "")}</div>
      <div style="font-size:.72rem; color:var(--text-faint);">Stock: ${r.stock}</div>
      <button class="btn small" data-redeem="${r.id}" ${r.stock <= 0 ? "disabled" : ""}>Redeem</button>
    </div>
  `).join("") || `<div class="empty-state">No rewards configured.</div>`;

  root.querySelectorAll("[data-challenge-status]").forEach((sel) => sel.addEventListener("change", async () => {
    await api(`/gamification/challenges/${sel.dataset.challengeStatus}/status?status=${encodeURIComponent(sel.value)}`, { method: "PUT" });
    toast("Challenge stage updated."); navigate("gamification");
  }));

  root.querySelectorAll("[data-redeem]").forEach((btn) => btn.addEventListener("click", async () => {
    const empId = parseInt(document.getElementById("redeem-emp").value);
    try {
      await api("/gamification/rewards/redeem", { method: "POST", body: JSON.stringify({ employee_id: empId, reward_id: parseInt(btn.dataset.redeem) }) });
      toast("Reward redeemed!"); 
      await api("/employees").then((e) => (state.employees = e));
      navigate("gamification");
    } catch (e) { toast(e.message, true); }
  }));

  document.getElementById("add-challenge-btn").addEventListener("click", () => {
    const cats = state.categories.filter((c) => c.type === "Challenge");
    openModal("Add Challenge", `
      <div class="field"><label>Title</label><input id="c-title"></div>
      <div class="field"><label>Category</label><select id="c-cat">${cats.map(c=>`<option value="${c.id}">${c.name}</option>`).join("")}</select></div>
      <div class="form-row">
        <div class="field"><label>XP</label><input id="c-xp" type="number" value="50"></div>
        <div class="field"><label>Difficulty</label><select id="c-diff"><option>Easy</option><option>Medium</option><option>Hard</option></select></div>
      </div>
      <div class="field"><label>Deadline</label><input id="c-deadline" type="date"></div>
      <div class="field"><label>Description</label><textarea id="c-desc" rows="3"></textarea></div>
      <div class="form-actions"><button class="btn primary" id="save-challenge">Save as Draft</button><button class="btn ghost" onclick="closeModal()">Cancel</button></div>
    `);
    document.getElementById("save-challenge").addEventListener("click", async () => {
      await api("/gamification/challenges", { method: "POST", body: JSON.stringify({
        title: document.getElementById("c-title").value,
        category_id: parseInt(document.getElementById("c-cat").value),
        xp: parseInt(document.getElementById("c-xp").value || 50),
        difficulty: document.getElementById("c-diff").value,
        deadline: document.getElementById("c-deadline").value || null,
        description: document.getElementById("c-desc").value,
        status: "Draft",
      })});
      closeModal(); toast("Challenge created as Draft."); navigate("gamification");
    });
  });
}

// =========================================================================
// REPORTS
// =========================================================================
async function renderReports() {
  const root = document.getElementById("view-root");
  root.innerHTML = `
    <div class="view">
      <div class="topbar"><div><h1>Reports</h1><p>Generate standard ESG reports or build a custom filtered export.</p></div></div>

      <div class="grid cols-4">
        <div class="card"><h4>Environmental Report</h4><p class="sub" style="margin:8px 0 12px; color:var(--text-dim); font-size:.8rem;">Emissions by department and source.</p><button class="btn small" id="rep-env">View</button></div>
        <div class="card"><h4>Social Report</h4><p class="sub" style="margin:8px 0 12px; color:var(--text-dim); font-size:.8rem;">CSR participation and points.</p><button class="btn small" id="rep-social">View</button></div>
        <div class="card"><h4>Governance Report</h4><p class="sub" style="margin:8px 0 12px; color:var(--text-dim); font-size:.8rem;">Audits and compliance issues.</p><button class="btn small" id="rep-gov">View</button></div>
        <div class="card"><h4>ESG Summary</h4><p class="sub" style="margin:8px 0 12px; color:var(--text-dim); font-size:.8rem;">Department + overall scores.</p><button class="btn small" id="rep-summary">View</button></div>
      </div>

      <div class="section-title"><h2>Custom Report Builder</h2></div>
      <div class="card">
        <div class="form-row">
          <div class="field"><label>Module</label><select id="cr-module"><option value="environmental">Environmental</option><option value="social">Social</option><option value="governance">Governance</option><option value="gamification">Gamification</option></select></div>
          <div class="field"><label>Department</label><select id="cr-dept"><option value="">All</option>${state.departments.map(d=>`<option value="${d.id}">${d.name}</option>`).join("")}</select></div>
        </div>
        <div class="form-row">
          <div class="field"><label>Start Date</label><input id="cr-start" type="date"></div>
          <div class="field"><label>End Date</label><input id="cr-end" type="date"></div>
        </div>
        <div class="field"><label>Employee (optional, for Social/Gamification)</label><select id="cr-emp"><option value="">All</option>${state.employees.map(e=>`<option value="${e.id}">${e.name}</option>`).join("")}</select></div>
        <div class="form-actions">
          <button class="btn primary" id="cr-run">Preview</button>
          <button class="btn" id="cr-export">Export CSV</button>
        </div>
      </div>
      <div id="cr-results" style="margin-top:14px;"></div>
    </div>
  `;

  document.getElementById("rep-env").addEventListener("click", async () => showReportModal("Environmental Report", await api("/reports/environmental")));
  document.getElementById("rep-social").addEventListener("click", async () => showReportModal("Social Report", await api("/reports/social")));
  document.getElementById("rep-gov").addEventListener("click", async () => showReportModal("Governance Report", await api("/reports/governance")));
  document.getElementById("rep-summary").addEventListener("click", async () => showReportModal("ESG Summary", await api("/reports/esg-summary")));

  function buildQuery(extra = {}) {
    const params = new URLSearchParams({
      module: document.getElementById("cr-module").value,
      ...(document.getElementById("cr-dept").value ? { department_id: document.getElementById("cr-dept").value } : {}),
      ...(document.getElementById("cr-start").value ? { start_date: document.getElementById("cr-start").value } : {}),
      ...(document.getElementById("cr-end").value ? { end_date: document.getElementById("cr-end").value } : {}),
      ...(document.getElementById("cr-emp").value ? { employee_id: document.getElementById("cr-emp").value } : {}),
      ...extra,
    });
    return params.toString();
  }

  document.getElementById("cr-run").addEventListener("click", async () => {
    const data = await api("/reports/custom?" + buildQuery());
    const el = document.getElementById("cr-results");
    if (!data.rows.length) { el.innerHTML = `<div class="empty-state">No rows match these filters.</div>`; return; }
    const cols = Object.keys(data.rows[0]);
    el.innerHTML = `<div class="card table-wrap"><table><thead><tr>${cols.map(c=>`<th>${c}</th>`).join("")}</tr></thead>
      <tbody>${data.rows.map(r => `<tr>${cols.map(c=>`<td>${esc(r[c])}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  });

  document.getElementById("cr-export").addEventListener("click", async () => {
    const blob = await api("/reports/custom?" + buildQuery({ export: "csv" }));
    downloadBlob(blob, `${document.getElementById("cr-module").value}_report.csv`);
    toast("CSV downloaded.");
  });
}

function showReportModal(title, data) {
  openModal(title, `<pre style="white-space:pre-wrap; font-size:.78rem; max-height:60vh; overflow:auto; background:var(--bg-2); padding:12px; border-radius:8px;">${esc(JSON.stringify(data, null, 2))}</pre>
    <div class="form-actions"><button class="btn" onclick="closeModal()">Close</button></div>`);
}

// =========================================================================
// SETTINGS
// =========================================================================
async function renderSettings() {
  const cfg = await api("/config");
  const root = document.getElementById("view-root");
  root.innerHTML = `
    <div class="view">
      <div class="topbar"><div><h1>Settings & Administration</h1><p>Departments, categories and core ESG configuration / business rules.</p></div></div>

      <div class="section-title"><h2>ESG Configuration</h2></div>
      <div class="card">
        <div class="form-row">
          <div class="field"><label>Environmental Weight (%)</label><input id="w-env" type="number" value="${cfg.env_weight}"></div>
          <div class="field"><label>Social Weight (%)</label><input id="w-social" type="number" value="${cfg.social_weight}"></div>
        </div>
        <div class="field"><label>Governance Weight (%)</label><input id="w-gov" type="number" value="${cfg.governance_weight}"></div>
        <div class="grid cols-2" style="margin-top:6px;">
          ${toggleRow("auto_emission_calc", "Auto Emission Calculation", cfg.auto_emission_calc)}
          ${toggleRow("evidence_requirement", "Evidence Requirement for Approvals", cfg.evidence_requirement)}
          ${toggleRow("badge_auto_award", "Badge Auto-Award", cfg.badge_auto_award)}
          ${toggleRow("notify_compliance_issue", "Notify: New Compliance Issue", cfg.notify_compliance_issue)}
          ${toggleRow("notify_approval_decisions", "Notify: Approval Decisions", cfg.notify_approval_decisions)}
          ${toggleRow("notify_policy_reminders", "Notify: Policy Reminders", cfg.notify_policy_reminders)}
          ${toggleRow("notify_badge_unlocks", "Notify: Badge Unlocks", cfg.notify_badge_unlocks)}
        </div>
        <div class="form-actions"><button class="btn primary" id="save-config">Save Configuration</button></div>
      </div>

      <div class="section-title"><h2>Departments</h2><button class="btn small" id="add-dept-btn">+ Department</button></div>
      <div class="card table-wrap">
        <table><thead><tr><th>Name</th><th>Code</th><th>Head</th><th>Employees</th><th>Status</th></tr></thead>
        <tbody>${state.departments.map((d) => `<tr><td>${esc(d.name)}</td><td>${d.code}</td><td>${esc(d.head||"")}</td><td>${d.employee_count}</td><td><span class="pill env">${d.status}</span></td></tr>`).join("")}</tbody></table>
      </div>

      <div class="section-title"><h2>Categories</h2><button class="btn small" id="add-cat-btn">+ Category</button></div>
      <div class="card table-wrap">
        <table><thead><tr><th>Name</th><th>Type</th><th>Status</th></tr></thead>
        <tbody>${state.categories.map((c) => `<tr><td>${esc(c.name)}</td><td>${c.type}</td><td><span class="pill social">${c.status}</span></td></tr>`).join("")}</tbody></table>
      </div>
    </div>
  `;

  document.getElementById("save-config").addEventListener("click", async () => {
    const payload = { env_weight: parseFloat(document.getElementById("w-env").value), social_weight: parseFloat(document.getElementById("w-social").value), governance_weight: parseFloat(document.getElementById("w-gov").value) };
    ["auto_emission_calc","evidence_requirement","badge_auto_award","notify_compliance_issue","notify_approval_decisions","notify_policy_reminders","notify_badge_unlocks"].forEach((k) => {
      payload[k] = document.getElementById("t-" + k).checked;
    });
    await api("/config", { method: "PUT", body: JSON.stringify(payload) });
    toast("Configuration saved.");
  });

  document.getElementById("add-dept-btn").addEventListener("click", () => {
    openModal("Add Department", `
      <div class="field"><label>Name</label><input id="d-name"></div>
      <div class="form-row">
        <div class="field"><label>Code</label><input id="d-code"></div>
        <div class="field"><label>Head</label><input id="d-head"></div>
      </div>
      <div class="form-actions"><button class="btn primary" id="save-dept">Save</button><button class="btn ghost" onclick="closeModal()">Cancel</button></div>
    `);
    document.getElementById("save-dept").addEventListener("click", async () => {
      await api("/departments", { method: "POST", body: JSON.stringify({ name: document.getElementById("d-name").value, code: document.getElementById("d-code").value, head: document.getElementById("d-head").value }) });
      closeModal(); toast("Department added.");
      state.departments = await api("/departments");
      navigate("settings");
    });
  });

  document.getElementById("add-cat-btn").addEventListener("click", () => {
    openModal("Add Category", `
      <div class="field"><label>Name</label><input id="cat-name"></div>
      <div class="field"><label>Type</label><select id="cat-type"><option>CSR Activity</option><option>Challenge</option></select></div>
      <div class="form-actions"><button class="btn primary" id="save-cat">Save</button><button class="btn ghost" onclick="closeModal()">Cancel</button></div>
    `);
    document.getElementById("save-cat").addEventListener("click", async () => {
      await api("/categories", { method: "POST", body: JSON.stringify({ name: document.getElementById("cat-name").value, type: document.getElementById("cat-type").value }) });
      closeModal(); toast("Category added.");
      state.categories = await api("/categories");
      navigate("settings");
    });
  });
}

function toggleRow(key, label, value) {
  return `<label style="display:flex; align-items:center; gap:8px; font-size:.85rem; color:var(--text-dim); padding:8px 0;">
    <input type="checkbox" id="t-${key}" ${value ? "checked" : ""}> ${label}
  </label>`;
}
