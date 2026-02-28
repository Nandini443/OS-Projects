const API = "http://127.0.0.1:8000";
const API_HOME = `${API}/`;
const API_SCHEDULE = `${API}/schedule`;
const API_COMPARE = `${API}/compare`;
const API_HISTORY = `${API}/history?limit=20`;

const processes = [];

const pidEl = document.getElementById("pid");
const atEl = document.getElementById("at");
const btEl = document.getElementById("bt");
const prEl = document.getElementById("priority");
const algoEl = document.getElementById("algo");
const qEl = document.getElementById("quantum");

const listEl = document.getElementById("processList");
const tbody = document.getElementById("tbody");
const ganttEl = document.getElementById("gantt");
const statsEl = document.getElementById("stats");
const statusEl = document.getElementById("status");
const historyEl = document.getElementById("history");

let chart = null;

function renderProcessList(){
  listEl.innerHTML = "";
  processes.forEach(p => {
    const div = document.createElement("div");
    div.className = "chip";
    div.textContent = `${p.pid} (AT:${p.at}, BT:${p.bt}, PR:${p.priority})`;
    listEl.appendChild(div);
  });
}

function setStatusOk(msg){
  statusEl.textContent = msg;
  statusEl.style.color = "#35d07f";
}
function setStatusWarn(msg){
  statusEl.textContent = msg;
  statusEl.style.color = "#ffb84f";
}

document.getElementById("checkBtn").addEventListener("click", async () => {
  try{
    statusEl.textContent = "Checking...";
    const res = await fetch(API_HOME);
    if(!res.ok) throw new Error("Not OK");
    const data = await res.json();
    setStatusOk(data.message || "Backend running ✅");
  }catch(e){
    setStatusWarn("Backend not running ❌ (start uvicorn)");
  }
});

document.getElementById("addBtn").addEventListener("click", () => {
  const pid = (pidEl.value || `P${processes.length + 1}`).trim();
  const at = Number(atEl.value);
  const bt = Number(btEl.value);
  const priority = Number(prEl.value || 1);

  if (!pid || Number.isNaN(at) || Number.isNaN(bt) || Number.isNaN(priority) || at < 0 || bt <= 0 || priority <= 0) {
    alert("Enter valid PID, AT(>=0), BT(>0), Priority(>=1)");
    return;
  }
  if (processes.some(x => x.pid === pid)) {
    alert("Duplicate PID not allowed!");
    return;
  }

  processes.push({ pid, at, bt, priority });
  pidEl.value = ""; atEl.value = ""; btEl.value = ""; prEl.value = "1";
  renderProcessList();
});

document.getElementById("clearBtn").addEventListener("click", () => {
  processes.length = 0;
  renderProcessList();
  tbody.innerHTML = "";
  ganttEl.innerHTML = "";
  statsEl.innerHTML = "";
  historyEl.innerHTML = "";
  statusEl.textContent = "Not checked";
  statusEl.style.color = "";
  if(chart){ chart.destroy(); chart = null; }
});

function renderSchedule(data){
  // stats
  statsEl.innerHTML = `
    <div class="stat"><b>Algorithm:</b> ${data.algorithm}</div>
    <div class="stat"><b>Avg WT:</b> ${data.avg_wt}</div>
    <div class="stat"><b>Avg TAT:</b> ${data.avg_tat}</div>
    <div class="stat"><b>CPU Util %:</b> ${data.cpu_utilization}</div>
    <div class="stat"><b>Total Time:</b> ${data.total_time}</div>
    <div class="stat"><b>Idle Time:</b> ${data.idle_time}</div>
  `;

  // table
  tbody.innerHTML = "";
  data.results.forEach(r => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${r.pid}</td><td>${r.at}</td><td>${r.bt}</td><td>${r.priority}</td>
      <td>${r.ct}</td><td>${r.tat}</td><td>${r.wt}</td>
    `;
    tbody.appendChild(tr);
  });

  // gantt
  ganttEl.innerHTML = "";
  data.gantt.forEach(g => {
    const div = document.createElement("div");
    div.className = "block";
    div.innerHTML = `<b>${g.label}</b><small>${g.start} → ${g.end}</small>`;
    ganttEl.appendChild(div);
  });
}

document.getElementById("runBtn").addEventListener("click", async () => {
  if (processes.length === 0) return alert("Add at least 1 process!");

  const payload = {
    algorithm: algoEl.value,
    processes,
    quantum: Number(qEl.value || 2),
    save_history: true
  };

  try{
    const res = await fetch(API_SCHEDULE, {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify(payload)
    });
    if(!res.ok) throw new Error("Backend error " + res.status);
    const data = await res.json();
    renderSchedule(data);
  }catch(e){
    alert("Cannot connect to backend.\nStart backend and open UI via http server.\n\n" + e.message);
  }
});

document.getElementById("compareBtn").addEventListener("click", async () => {
  if (processes.length === 0) return alert("Add at least 1 process!");

  const payload = {
    algorithm: "FCFS", // ignored in /compare but required by model
    processes,
    quantum: Number(qEl.value || 2),
    save_history: false
  };

  try{
    const res = await fetch(API_COMPARE, {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify(payload)
    });
    if(!res.ok) throw new Error("Backend error " + res.status);
    const data = await res.json();

    const cmp = data.comparison;
    const labels = Object.keys(cmp);
    const avgWT = labels.map(a => cmp[a].avg_wt);
    const avgTAT = labels.map(a => cmp[a].avg_tat);

    const ctx = document.getElementById("cmpChart");
    if(chart) chart.destroy();

    chart = new Chart(ctx, {
      type: "bar",
      data: {
        labels,
        datasets: [
          { label: "Avg Waiting Time", data: avgWT },
          { label: "Avg Turnaround Time", data: avgTAT }
        ]
      },
      options: {
        responsive: true,
        plugins: { legend: { labels: { color: "#e8eefc" } } },
        scales: {
          x: { ticks: { color: "#a8b3cf" }, grid: { color: "rgba(255,255,255,0.08)" } },
          y: { ticks: { color: "#a8b3cf" }, grid: { color: "rgba(255,255,255,0.08)" } }
        }
      }
    });

  }catch(e){
    alert("Compare failed.\n\n" + e.message);
  }
});

document.getElementById("loadHistoryBtn").addEventListener("click", async () => {
  try{
    const res = await fetch(API_HISTORY);
    if(!res.ok) throw new Error("History error " + res.status);
    const data = await res.json();

    historyEl.innerHTML = "";
    data.items.forEach(item => {
      const div = document.createElement("div");
      div.className = "history-item";
      div.textContent = `#${item.id} • ${item.created_at} • ${item.algorithm}`;
      historyEl.appendChild(div);
    });
    if(data.items.length === 0){
      historyEl.textContent = "No saved runs yet. Click Run to save.";
    }
  }catch(e){
    historyEl.textContent = "Cannot load history. Start backend first.";
  }
});