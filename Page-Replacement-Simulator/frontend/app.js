const API = "http://127.0.0.1:8000";
const SIM = `${API}/simulate`;
const COMP = `${API}/compare`;

const algoEl = document.getElementById("algo");
const framesEl = document.getElementById("frames");
const pagesEl = document.getElementById("pages");
const statsEl = document.getElementById("stats");
const theadEl = document.getElementById("thead");
const tbodyEl = document.getElementById("tbody");

let chart = null;

function parsePages(text){
  // allow commas or spaces
  const cleaned = text.replaceAll(",", " ").trim();
  if(!cleaned) return [];
  return cleaned.split(/\s+/).map(Number).filter(x => !Number.isNaN(x));
}

function setStats(data){
  statsEl.innerHTML = `
    <div class="stat"><b>Algorithm</b> ${data.algorithm}</div>
    <div class="stat"><b>Frames</b> ${data.frames}</div>
    <div class="stat"><b>Page Faults</b> ${data.faults}</div>
    <div class="stat"><b>Page Hits</b> ${data.hits}</div>
    <div class="stat"><b>Hit Ratio</b> ${data.hit_ratio}%</div>
    <div class="stat"><b>Fault Rate</b> ${data.fault_rate}%</div>
  `;
}
function buildHeader(frames){
  let th = `<tr><th>Step</th><th>Page</th>`;
  for(let i=1;i<=frames;i++){
    th += `<th>F${i}</th>`;
  }
  th += `<th>Status</th><th>Replaced</th></tr>`;
  theadEl.innerHTML = th;
}

function buildTable(steps, frames){
  tbodyEl.innerHTML = "";
  steps.forEach(s => {
    const status = s.fault ? `<span class="fault">FAULT</span>` : `<span class="hit">HIT</span>`;
    const replaced = (s.replaced === null || s.replaced === undefined) ? "-" : s.replaced;

    const framesCells = s.frame_view.slice(0, frames).map(v => `<td>${v}</td>`).join("");

    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${s.i}</td>
      <td><b>${s.page}</b></td>
      ${framesCells}
      <td>${status}</td>
      <td>${replaced}</td>
    `;
    tbodyEl.appendChild(tr);
  });
}

async function runSimulation(){
  const frames = Number(framesEl.value);
  const pages = parsePages(pagesEl.value);

  if(!frames || frames <= 0) return alert("Enter valid frames (>=1)");
  if(pages.length === 0) return alert("Enter page reference string!");

  const payload = { algorithm: algoEl.value, frames, pages };

  const res = await fetch(SIM, {
    method:"POST",
    headers:{"Content-Type":"application/json"},
    body: JSON.stringify(payload)
  });

  if(!res.ok) throw new Error("Backend error: " + res.status);
  const data = await res.json();

  setStats(data);
  buildHeader(frames);
  buildTable(data.steps, frames);
}

function drawCompareChart(cmp){
  const labels = Object.keys(cmp);
  const faults = labels.map(k => cmp[k].faults);
  const hitRatio = labels.map(k => cmp[k].hit_ratio);

  const ctx = document.getElementById("chart");
  if(chart) chart.destroy();

  chart = new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [
        { label: "Page Faults", data: faults },
        { label: "Hit %", data: hitRatio }
      ]
    },
    options: {
      responsive: true,
      plugins: { legend: { labels: { color: "#e9efff" } } },
      scales: {
        x: { ticks: { color: "#a7b5d8" }, grid: { color: "rgba(255,255,255,0.08)" } },
        y: { ticks: { color: "#a7b5d8" }, grid: { color: "rgba(255,255,255,0.08)" } }
      }
    }
  });
}

async function compareAll(){
  const frames = Number(framesEl.value);
  const pages = parsePages(pagesEl.value);

  if(!frames || frames <= 0) return alert("Enter valid frames (>=1)");
  if(pages.length === 0) return alert("Enter page reference string!");

  const payload = { algorithm: "FIFO", frames, pages }; // algo ignored in compare

  const res = await fetch(COMP, {
    method:"POST",
    headers:{"Content-Type":"application/json"},
    body: JSON.stringify(payload)
  });

  if(!res.ok) throw new Error("Backend error: " + res.status);
  const data = await res.json();
  drawCompareChart(data.comparison);
}

document.getElementById("runBtn").addEventListener("click", async () => {
  try { await runSimulation(); }
  catch(e){ alert("Cannot connect backend.\nStart uvicorn + open frontend via http server.\n\n" + e.message); }
});

document.getElementById("compareBtn").addEventListener("click", async () => {
  try { await compareAll(); }
  catch(e){ alert("Compare failed.\n\n" + e.message); }
});

document.getElementById("demoBtn").addEventListener("click", () => {
  pagesEl.value = "7 0 1 2 0 3 0 4 2 3 0 3 2";
  framesEl.value = "3";
});

document.getElementById("clearBtn").addEventListener("click", () => {
  pagesEl.value = "";
  statsEl.innerHTML = "";
  theadEl.innerHTML = "";
  tbodyEl.innerHTML = "";
  if(chart){ chart.destroy(); chart = null; }
});
