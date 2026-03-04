from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Literal, Dict, Any

app = FastAPI(title="Page Replacement API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # local dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Algo = Literal["FIFO", "LRU", "OPT"]

class SimRequest(BaseModel):
    algorithm: Algo
    pages: List[int] = Field(min_length=1)
    frames: int = Field(gt=0, le=20)

def sim_fifo(pages: List[int], frames: int) -> Dict[str, Any]:
    frame = []
    queue = []
    steps = []
    faults = 0
    hits = 0

    for i, p in enumerate(pages):
        before = frame.copy()
        fault = False
        replaced = None

        if p in frame:
            hits += 1
        else:
            faults += 1
            fault = True
            if len(frame) < frames:
                frame.append(p)
                queue.append(p)
            else:
                victim = queue.pop(0)
                idx = frame.index(victim)
                replaced = victim
                frame[idx] = p
                queue.append(p)

        steps.append({
            "i": i+1,
            "page": p,
            "before": before,
            "after": frame.copy(),
            "fault": fault,
            "replaced": replaced
        })

    total = len(pages)
    return _pack("FIFO", pages, frames, steps, faults, hits, total)

def sim_lru(pages: List[int], frames: int) -> Dict[str, Any]:
    frame = []
    last_used = {}  # page -> last index
    steps = []
    faults = 0
    hits = 0

    for i, p in enumerate(pages):
        before = frame.copy()
        fault = False
        replaced = None

        if p in frame:
            hits += 1
            last_used[p] = i
        else:
            faults += 1
            fault = True
            if len(frame) < frames:
                frame.append(p)
                last_used[p] = i
            else:
                # victim = least recently used
                victim = min(frame, key=lambda x: last_used.get(x, -1))
                idx = frame.index(victim)
                replaced = victim
                frame[idx] = p
                last_used.pop(victim, None)
                last_used[p] = i

        steps.append({
            "i": i+1,
            "page": p,
            "before": before,
            "after": frame.copy(),
            "fault": fault,
            "replaced": replaced
        })

    total = len(pages)
    return _pack("LRU", pages, frames, steps, faults, hits, total)

def sim_opt(pages: List[int], frames: int) -> Dict[str, Any]:
    frame = []
    steps = []
    faults = 0
    hits = 0

    for i, p in enumerate(pages):
        before = frame.copy()
        fault = False
        replaced = None

        if p in frame:
            hits += 1
        else:
            faults += 1
            fault = True
            if len(frame) < frames:
                frame.append(p)
            else:
                # victim = page with farthest next use (or never used again)
                future = pages[i+1:]
                next_use = {}
                for f in frame:
                    if f in future:
                        next_use[f] = future.index(f)
                    else:
                        next_use[f] = 10**9  # never used again
                victim = max(frame, key=lambda x: next_use[x])
                idx = frame.index(victim)
                replaced = victim
                frame[idx] = p

        steps.append({
            "i": i+1,
            "page": p,
            "before": before,
            "after": frame.copy(),
            "fault": fault,
            "replaced": replaced
        })

    total = len(pages)
    return _pack("OPT", pages, frames, steps, faults, hits, total)

def _pack(algo: str, pages: List[int], frames: int, steps: List[Dict[str, Any]], faults: int, hits: int, total: int):
    hit_ratio = round((hits / total) * 100, 2)
    fault_rate = round((faults / total) * 100, 2)

    # pad frames for UI table
    for s in steps:
        after = s["after"]
        padded = after + ["-"] * (frames - len(after))
        s["frame_view"] = padded

    return {
        "algorithm": algo,
        "frames": frames,
        "pages": pages,
        "faults": faults,
        "hits": hits,
        "hit_ratio": hit_ratio,
        "fault_rate": fault_rate,
        "steps": steps
    }

@app.get("/")
def home():
    return {"message": "Page Replacement Backend Running ✅", "endpoints": ["/simulate", "/compare"]}

@app.post("/simulate")
def simulate(req: SimRequest):
    if req.algorithm == "FIFO":
        return sim_fifo(req.pages, req.frames)
    if req.algorithm == "LRU":
        return sim_lru(req.pages, req.frames)
    return sim_opt(req.pages, req.frames)

@app.post("/compare")
def compare(req: SimRequest):
    # algorithm ignored here; compare all
    a = sim_fifo(req.pages, req.frames)
    b = sim_lru(req.pages, req.frames)
    c = sim_opt(req.pages, req.frames)
    return {
        "frames": req.frames,
        "pages": req.pages,
        "comparison": {
            "FIFO": {"faults": a["faults"], "hit_ratio": a["hit_ratio"], "fault_rate": a["fault_rate"]},
            "LRU": {"faults": b["faults"], "hit_ratio": b["hit_ratio"], "fault_rate": b["fault_rate"]},
            "OPT": {"faults": c["faults"], "hit_ratio": c["hit_ratio"], "fault_rate": c["fault_rate"]},
        }
    }



"""cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
Backend runs: http://127.0.0.1:8000"""