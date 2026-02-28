from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Literal, Optional, Dict, Any
import sqlite3
from datetime import datetime

app = FastAPI(title="CPU Scheduling API - Pro")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # local dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------- DB (SQLite) --------------------
DB_PATH = "history.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT,
        algorithm TEXT,
        input_json TEXT,
        output_json TEXT
    )
    """)
    conn.commit()
    conn.close()

def save_run(algorithm: str, input_json: str, output_json: str):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO runs (created_at, algorithm, input_json, output_json) VALUES (?, ?, ?, ?)",
        (datetime.now().isoformat(timespec="seconds"), algorithm, input_json, output_json)
    )
    conn.commit()
    conn.close()

def fetch_history(limit: int = 20):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id, created_at, algorithm FROM runs ORDER BY id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    return [{"id": r[0], "created_at": r[1], "algorithm": r[2]} for r in rows]

init_db()

# -------------------- Models --------------------
Algorithm = Literal["FCFS", "SJF", "PRIORITY", "RR"]

class Process(BaseModel):
    pid: str
    at: int = Field(ge=0)       # arrival time
    bt: int = Field(gt=0)       # burst time
    priority: int = Field(default=1, ge=1, le=999)  # for PRIORITY scheduling

class ScheduleRequest(BaseModel):
    algorithm: Algorithm
    processes: List[Process]
    quantum: Optional[int] = Field(default=2, gt=0)  # for RR only
    save_history: bool = True

# -------------------- Helpers --------------------
def compute_metrics(results: List[Dict[str, Any]], gantt: List[Dict[str, Any]]):
    total_wt = sum(r["wt"] for r in results)
    total_tat = sum(r["tat"] for r in results)
    n = len(results) if results else 1

    # CPU utilization
    total_bt = sum(r["bt"] for r in results)
    start_time = gantt[0]["start"] if gantt else 0
    end_time = gantt[-1]["end"] if gantt else 0
    total_time = max(0, end_time - start_time)
    idle_time = sum((b["end"] - b["start"]) for b in gantt if b["label"] == "IDLE")
    cpu_util = (total_bt / total_time * 100) if total_time > 0 else 0.0

    return {
        "avg_wt": round(total_wt / n, 2),
        "avg_tat": round(total_tat / n, 2),
        "total_time": total_time,
        "idle_time": idle_time,
        "cpu_utilization": round(cpu_util, 2),
    }

def normalize_processes(processes: List[Process]):
    # Make sure unique PIDs
    seen = set()
    for p in processes:
        if p.pid in seen:
            raise ValueError(f"Duplicate PID found: {p.pid}")
        seen.add(p.pid)

def sort_ready(queue: List[Dict[str, Any]], rule: str):
    # queue elements contain: pid, at, bt, priority, remaining, index
    if rule == "SJF":
        queue.sort(key=lambda x: (x["bt"], x["at"], x["index"]))
    elif rule == "PRIORITY":
        queue.sort(key=lambda x: (x["priority"], x["at"], x["index"]))
    else:
        queue.sort(key=lambda x: (x["at"], x["index"]))

# -------------------- Algorithms --------------------
def fcfs(processes: List[Process]):
    ps = sorted(processes, key=lambda p: (p.at, p.pid))
    t = 0
    gantt = []
    results = []

    for p in ps:
        if t < p.at:
            gantt.append({"label": "IDLE", "start": t, "end": p.at})
            t = p.at
        start = t
        end = t + p.bt
        ct = end
        tat = ct - p.at
        wt = tat - p.bt
        gantt.append({"label": p.pid, "start": start, "end": end})
        results.append({"pid": p.pid, "at": p.at, "bt": p.bt, "priority": p.priority,
                        "ct": ct, "tat": tat, "wt": wt})
        t = end

    metrics = compute_metrics(results, gantt)
    return {"algorithm": "FCFS", "results": results, "gantt": gantt, **metrics}

def sjf_non_preemptive(processes: List[Process]):
    # SJF non-preemptive considering arrival times
    indexed = [{"pid": p.pid, "at": p.at, "bt": p.bt, "priority": p.priority, "index": i}
               for i, p in enumerate(processes)]
    indexed.sort(key=lambda x: (x["at"], x["index"]))

    t = 0
    i = 0
    n = len(indexed)
    ready = []
    gantt = []
    results_map = {}

    while i < n or ready:
        if not ready and i < n and t < indexed[i]["at"]:
            gantt.append({"label": "IDLE", "start": t, "end": indexed[i]["at"]})
            t = indexed[i]["at"]

        while i < n and indexed[i]["at"] <= t:
            ready.append(indexed[i])
            i += 1

        if not ready:
            continue

        # pick shortest job
        ready.sort(key=lambda x: (x["bt"], x["at"], x["index"]))
        cur = ready.pop(0)

        start = t
        end = t + cur["bt"]
        gantt.append({"label": cur["pid"], "start": start, "end": end})
        ct = end
        tat = ct - cur["at"]
        wt = tat - cur["bt"]

        results_map[cur["pid"]] = {"pid": cur["pid"], "at": cur["at"], "bt": cur["bt"],
                                   "priority": cur["priority"], "ct": ct, "tat": tat, "wt": wt}
        t = end

    results = list(results_map.values())
    results.sort(key=lambda x: x["pid"])
    metrics = compute_metrics(results, gantt)
    return {"algorithm": "SJF", "results": results, "gantt": gantt, **metrics}

def priority_non_preemptive(processes: List[Process]):
    # lower priority number = higher priority
    indexed = [{"pid": p.pid, "at": p.at, "bt": p.bt, "priority": p.priority, "index": i}
               for i, p in enumerate(processes)]
    indexed.sort(key=lambda x: (x["at"], x["index"]))

    t = 0
    i = 0
    n = len(indexed)
    ready = []
    gantt = []
    results_map = {}

    while i < n or ready:
        if not ready and i < n and t < indexed[i]["at"]:
            gantt.append({"label": "IDLE", "start": t, "end": indexed[i]["at"]})
            t = indexed[i]["at"]

        while i < n and indexed[i]["at"] <= t:
            ready.append(indexed[i])
            i += 1

        if not ready:
            continue

        ready.sort(key=lambda x: (x["priority"], x["at"], x["index"]))
        cur = ready.pop(0)

        start = t
        end = t + cur["bt"]
        gantt.append({"label": cur["pid"], "start": start, "end": end})
        ct = end
        tat = ct - cur["at"]
        wt = tat - cur["bt"]

        results_map[cur["pid"]] = {"pid": cur["pid"], "at": cur["at"], "bt": cur["bt"],
                                   "priority": cur["priority"], "ct": ct, "tat": tat, "wt": wt}
        t = end

    results = list(results_map.values())
    results.sort(key=lambda x: x["pid"])
    metrics = compute_metrics(results, gantt)
    return {"algorithm": "PRIORITY", "results": results, "gantt": gantt, **metrics}

def round_robin(processes: List[Process], quantum: int):
    # RR with arrival times
    indexed = [{"pid": p.pid, "at": p.at, "bt": p.bt, "priority": p.priority,
                "remaining": p.bt, "index": i}
               for i, p in enumerate(processes)]
    indexed.sort(key=lambda x: (x["at"], x["index"]))

    t = 0
    i = 0
    n = len(indexed)
    q = []
    gantt = []
    completion = {}

    def push_arrivals(current_time):
        nonlocal i
        while i < n and indexed[i]["at"] <= current_time:
            q.append(indexed[i])
            i += 1

    # start
    if n > 0 and t < indexed[0]["at"]:
        gantt.append({"label": "IDLE", "start": t, "end": indexed[0]["at"]})
        t = indexed[0]["at"]

    push_arrivals(t)

    while q or i < n:
        if not q:
            # idle until next arrival
            nxt = indexed[i]["at"]
            if t < nxt:
                gantt.append({"label": "IDLE", "start": t, "end": nxt})
                t = nxt
            push_arrivals(t)
            continue

        cur = q.pop(0)
        run = min(quantum, cur["remaining"])
        start = t
        end = t + run
        gantt.append({"label": cur["pid"], "start": start, "end": end})

        t = end
        cur["remaining"] -= run

        push_arrivals(t)

        if cur["remaining"] > 0:
            q.append(cur)
        else:
            completion[cur["pid"]] = t

    # results
    results = []
    for p in indexed:
        ct = completion[p["pid"]]
        tat = ct - p["at"]
        wt = tat - p["bt"]
        results.append({"pid": p["pid"], "at": p["at"], "bt": p["bt"], "priority": p["priority"],
                        "ct": ct, "tat": tat, "wt": wt})

    results.sort(key=lambda x: x["pid"])
    metrics = compute_metrics(results, gantt)
    return {"algorithm": "RR", "quantum": quantum, "results": results, "gantt": gantt, **metrics}

# -------------------- API --------------------
@app.get("/")
def home():
    return {"message": "Backend running ✅", "endpoints": ["/schedule", "/compare", "/history"]}

@app.post("/schedule")
def schedule(req: ScheduleRequest):
    normalize_processes(req.processes)

    if req.algorithm == "FCFS":
        out = fcfs(req.processes)
    elif req.algorithm == "SJF":
        out = sjf_non_preemptive(req.processes)
    elif req.algorithm == "PRIORITY":
        out = priority_non_preemptive(req.processes)
    else:
        out = round_robin(req.processes, quantum=req.quantum or 2)

    if req.save_history:
        import json
        save_run(req.algorithm, json.dumps(req.model_dump()), json.dumps(out))

    return out

@app.post("/compare")
def compare(req: ScheduleRequest):
    # Compare all algorithms using same input
    normalize_processes(req.processes)
    out_fcfs = fcfs(req.processes)
    out_sjf = sjf_non_preemptive(req.processes)
    out_pr = priority_non_preemptive(req.processes)
    out_rr = round_robin(req.processes, quantum=req.quantum or 2)

    comparison = {
        "FCFS": {"avg_wt": out_fcfs["avg_wt"], "avg_tat": out_fcfs["avg_tat"], "cpu_utilization": out_fcfs["cpu_utilization"]},
        "SJF": {"avg_wt": out_sjf["avg_wt"], "avg_tat": out_sjf["avg_tat"], "cpu_utilization": out_sjf["cpu_utilization"]},
        "PRIORITY": {"avg_wt": out_pr["avg_wt"], "avg_tat": out_pr["avg_tat"], "cpu_utilization": out_pr["cpu_utilization"]},
        "RR": {"avg_wt": out_rr["avg_wt"], "avg_tat": out_rr["avg_tat"], "cpu_utilization": out_rr["cpu_utilization"]},
    }
    return {"quantum": req.quantum or 2, "comparison": comparison}

@app.get("/history")
def history(limit: int = 20):
    return {"items": fetch_history(limit)}