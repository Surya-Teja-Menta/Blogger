"""THE REHEARSAL: every 3D story ("play") is acted out in numbers before it is spoken or drawn (video/rehearse.mjs, the same physics
as the picture). What cannot be (a person lifting a car, two bodies in one place), does not get done in time, misses its target or
happens out of the picture is a fault. Distances are put right here; what is left goes back to the AI that wrote the story, and a
story that still cannot work is not shown. The measured facts go to the examiner, so that the words say what really happens."""
import json
import os
import re
import shutil
import subprocess
from typing import Callable, Dict, List, Optional

VIDEO_APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "video")
PACE = 2.3                      # words a second, for a story that is not spoken yet
IDLE = ("point", "talk", "think", "cheer", "worry")
CLOSER, TRIES = 0.8, 4          # a cast that is too far apart stands this much closer, so many times
_known: Dict[str, dict] = {}
off = ""                        # why there is no rehearsal on this machine ("" while there is one)


def cues(beats: List[dict], narration: str) -> List[Optional[float]]:
    """When each beat starts, in seconds, guessed from the place of its word in the narration."""
    words, out, k = [re.sub(r"[^\w'-]", "", w).lower() for w in narration.split()], [], 0
    for b in beats:
        want = re.sub(r"[^\w'-]", "", str(b.get("when") or "")).lower()
        hit = next((i for i in range(k, len(words)) if want and words[i] == want), None)
        out.append(None if hit is None else round(hit / PACE, 2))
        k = k if hit is None else hit + 1
    return out


def run(el: dict, at: List[Optional[float]], total: float) -> dict:
    """{"facts": [...], "faults": [{"kind", "what", ...}]}; both empty when the rehearsal cannot run."""
    global off
    job = json.dumps([{"cast": el["cast"], "beats": el["beats"], "place": el["place"], "at": at, "total": max(2.0, total)}])
    if job in _known:
        return _known[job]
    node, none = shutil.which("node") or shutil.which("node.exe"), {"facts": [], "faults": []}
    if off or not node or not os.path.isdir(os.path.join(VIDEO_APP, "node_modules")):
        off = off or "node or the renderer's packages are missing"
        return none
    try:
        r = subprocess.run([node, "rehearse.mjs"], cwd=VIDEO_APP, input=job, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        said = json.loads(r.stdout.strip().splitlines()[-1])[0]
        if "facts" not in said:
            raise ValueError(said.get("error"))
    except (OSError, subprocess.SubprocessError, ValueError, IndexError) as exc:
        print(f"[rehearsal] did not run: {type(exc).__name__}: {str(exc)[:160]}", flush=True)      # said aloud: a check that did not run is no pass
        return none
    _known[job] = said
    return said


def _move(el: dict, k: int, x: float, z: float) -> None:
    for c in (el["cast"][k], (el.get("raw") or {"cast": {}})["cast"][k] if el.get("raw") else {}):      # raw: as written; the Shorts play it again
        c.update(x=round(max(-6, min(6, x)), 2), z=round(max(-2.5, min(2.5, z)), 2))


def settle(el: dict, at: List[Optional[float]], total: float) -> dict:
    """Rehearse; stand the cast closer together or further apart (in place) until nothing is late or in the same spot. -> the last rehearsal."""
    best = run(el, at, total)
    for _ in range(TRIES):
        far = any(f.get("left") and f["kind"] in ("late", "undone") for f in best["faults"])
        jam = [f for f in best["faults"] if f["kind"] == "through"]
        if not far and not jam:
            break
        was = [(c["x"], c["z"]) for c in el["cast"]]
        if far:
            for k, (x, z) in enumerate(was):
                _move(el, k, x * CLOSER, z if el["cast"][k].get("is") == "card" else z * CLOSER)
        for f in jam:
            a, b = f["who"], f["to"]
            front = 1 if el["cast"][a]["z"] >= el["cast"][b]["z"] else -1
            for k, s in ((a, front), (b, -front)):
                _move(el, k, el["cast"][k]["x"], el["cast"][k]["z"] + s * (f["left"] / 2 + 0.1))
        now = run(el, at, total)
        if len(now["faults"]) > len(best["faults"]):          # worse: back to where they stood
            for k, (x, z) in enumerate(was):
                _move(el, k, x, z)
            break
        best = now
    return best


def story(el: dict, narration: str) -> dict:
    """A story that is not spoken yet. A look or a gesture that would cut an action short is left out: the action matters more."""
    total = len(narration.split()) / PACE + 0.6
    best = settle(el, cues(el["beats"], narration), total)
    for k in sorted({f["beat"] + 1 for f in best["faults"] if f["kind"] == "late"}, reverse=True):
        raw = (el.get("raw") or {}).get("beats")
        if k < len(el["beats"]) > 2 and el["beats"][k]["do"] in IDLE and (raw is None or len(raw) == len(el["beats"])):
            for beats in (el["beats"], raw or []):
                del beats[k:k + 1]
            best = settle(el, cues(el["beats"], narration), total)
    return best


def spoken(el: dict, frames: int, fps: int) -> dict:
    """A story with its real voice: its beats carry the frames they start on."""
    t0 = el.get("at") or 0
    return settle(el, [None if b.get("at") is None else (b["at"] - t0) / fps for b in el["beats"]], (frames - t0) / fps)
