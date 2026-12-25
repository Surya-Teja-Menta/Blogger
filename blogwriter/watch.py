"""THE CHECK AFTER THE RENDER: the finished video is watched and listened to, the way a viewer gets it. The script was checked before the
voice (truth.py), but pictures are drawn, corrected and cut in after that. So one frame of every shot is read by a vision model beside
the words spoken over it, and the sound is written down by a speech model and compared with the script. A fault counts only when a second look at the same
frame, told only the claim, agrees. Nothing is changed here: the email says what is wrong, and repairs() goes to the repair job of the same run (patch.py) once, which reads its new shots again."""
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from typing import Callable, Dict, List, Optional

import requests

from . import storage
from .config import Settings
from .footage import ffmpeg_exe, frame_jpeg, gemini_json

BATCH = 4                        # frames per request
HEAR = "https://api.groq.com/openai/v1/audio/transcriptions"
REPAIRS = "repairs.json"         # what the repair job has to put right, beside the stored video
MISSING = 0.5                    # a shot of which less than this share is heard has a sound fault
LOOK = """You are the last examiner of a finished lesson called "{title}" before students see it. The images are frames of it, in this order:
{rows}
The words around them, for context:
{around}

For every frame read ALL that is on screen (titles, labels, values, formulas, axes, charts) and look at what the picture shows. Report only what is plainly wrong:
- a number, formula, label, unit or result that is false by standard textbooks, worked out by yourself;
- a picture that contradicts the words spoken over it (a chart whose tallest bar is not the one named, a curve of another shape, arrows the wrong way);
- something that cannot be in the real world and is no joke or symbol: a body or a hand inside another thing, a thing hanging in the air with nothing
  holding or throwing it, a thing standing in the ground, a limb bent the wrong way (labels, cards and things in space may float);
- text that is cut off, garbled or raw code (backslashes, "undefined", "NaN").
Not faults: style, simple drawings, comic scenes, a formula still being written, captions along the bottom that show part of a sentence, anything you are not sure of.
Reply with JSON: {{"faults": [{{"shot": the shot's number, "on_screen": "what exactly is there", "wrong": "why it is false, with the right value, one sentence"}}]}} (an empty list when all is right)"""
AGREE = """A frame of a lesson called "{title}". While it is on screen the voice says: "{say}"
The words before it: "{before}"
Someone says about this frame: "{wrong}" (on screen: "{on_screen}"). People who say such things are wrong about half of the time.
Read the frame and work it out yourself. Is there really a mistake that would teach a student something false, or that they would see as broken?
Reply with JSON: {{"working": "short", "mistake": true or false}}"""


def clock(seconds: float) -> str:
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def _words(text: str) -> List[str]:
    return re.findall(r"[a-z]+", text.lower())


def look(s: Settings, video: str, shots: List[dict], title: str, log: Callable[[str], None], only: Optional[List[int]] = None,
         drawn: Optional[Dict[int, bytes]] = None) -> dict:
    """{"faults": [{"shot", "at", "what"}], "seen": how many shots were read}. only: just these shots (from 0). drawn: their pictures, when there is no video yet."""
    def grab(k):                 # late in the shot, when all of it has been drawn
        return frame_jpeg(video, shots[k]["at"] + 0.85 * shots[k]["seconds"], 1280)

    frames = drawn
    if frames is None:
        with ThreadPoolExecutor(max_workers=4) as pool:
            wanted = range(len(shots)) if only is None else only
            frames = dict(zip(wanted, pool.map(grab, wanted)))
    ready = [k for k in frames if frames[k]]

    def ask(group):
        around = "\n".join(f"{k + 1}. {shots[k]['say']}" for k in range(max(0, group[0] - 6), min(len(shots), group[-1] + 4)))
        reply = gemini_json(s, LOOK.format(title=title, around=around, rows="\n".join(f'shot {k + 1}, spoken: "{shots[k]["say"]}"' for k in group)),
                            [frames[k] for k in group], effort="medium", temperature=0.2, log=log)
        if not isinstance(reply, dict) or not isinstance(reply.get("faults"), list):
            return 0, []
        found = []
        for f in reply["faults"]:
            try:
                k = int(f["shot"]) - 1
            except (KeyError, TypeError, ValueError):
                continue
            if k in group and str(f.get("wrong") or "").strip():
                found.append((k, str(f["wrong"]).strip()[:300], str(f.get("on_screen") or "")[:200]))
        return len(group), found

    def confirm(claim):
        k, wrong, on_screen = claim
        reply = gemini_json(s, AGREE.format(title=title, say=shots[k]["say"], before=" ".join(x["say"] for x in shots[max(0, k - 3):k]), wrong=wrong, on_screen=on_screen),
                            [frames[k]], effort="medium", temperature=0.2, log=log)
        return isinstance(reply, dict) and reply.get("mistake") is True

    groups = [ready[a:a + BATCH] for a in range(0, len(ready), BATCH)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        answers = list(pool.map(ask, groups))
        claims = [c for _, found in answers for c in found]
        sure = list(pool.map(confirm, claims))
    faults = []
    for (k, wrong, on_screen), yes in zip(claims, sure):
        log(f"[watch] shot {k + 1} at {clock(shots[k]['at'])}: {'FAULT' if yes else 'not confirmed'}: {wrong[:200]}")
        if yes:
            faults.append({"shot": k + 1, "at": clock(shots[k]["at"]), "what": f"{wrong} (on screen: {on_screen})" if on_screen else wrong})
    return {"faults": faults, "seen": sum(n for n, _ in answers)}


def listen(s: Settings, video: str, shots: List[dict], log: Callable[[str], None]) -> dict:
    """{"faults": [...], "heard": share of the script's words that can be heard, None when no speech model answered}."""
    small = video + ".hear.mp3"
    try:
        subprocess.run([ffmpeg_exe(), "-y", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", "-b:a", "32k", small], check=True, timeout=900)
        text = ""
        for key in s.groq_keys[:6]:
            try:
                with open(small, "rb") as f:
                    r = requests.post(HEAR, headers={"Authorization": f"Bearer {key}"}, files={"file": ("sound.mp3", f, "audio/mpeg")},
                                      data={"model": "whisper-large-v3-turbo", "language": "en", "response_format": "json", "temperature": "0"}, timeout=300)
                if r.ok:
                    text = r.json().get("text") or ""
                    break
                log(f"[watch] speech model: {r.status_code}")
            except (requests.RequestException, ValueError) as exc:
                log(f"[watch] speech model: {type(exc).__name__}")
    except (OSError, subprocess.SubprocessError) as exc:
        log(f"[watch] the sound could not be taken out: {type(exc).__name__}")
        return {"faults": [], "heard": None}
    finally:
        if os.path.exists(small):
            os.remove(small)
    if not text:
        return {"faults": [], "heard": None}
    return compare(shots, text)


def compare(shots: List[dict], text: str) -> dict:
    """What was heard beside what should be: every shot's words found, in order, in the whole transcript."""
    want = [(w, k) for k, sh in enumerate(shots) for w in _words(sh["say"])]
    got: Dict[int, int] = {}
    for block in SequenceMatcher(None, [w for w, _ in want], _words(text), autojunk=False).get_matching_blocks():
        for _, k in want[block.a:block.a + block.size]:
            got[k] = got.get(k, 0) + 1
    faults = []
    for k, sh in enumerate(shots):
        n = len(_words(sh["say"]))
        if n >= 6 and got.get(k, 0) < MISSING * n:
            faults.append({"shot": k + 1, "at": clock(sh["at"]), "sound": True, "what": f"the voice does not say its line (heard {got.get(k, 0)} of {n} words): {sh['say'][:120]}"})
    return {"faults": faults, "heard": round(sum(got.values()) / max(1, len(want)), 3)}


def check(s: Settings, video: str, shots: List[dict], title: str, before: dict, log: Callable[[str], None]) -> dict:
    """The whole report: what the check before the voice left open, what is seen and what is heard in the finished file."""
    seen, heard = look(s, video, shots, title, log), listen(s, video, shots, log)
    faults = [{"shot": 0, "at": "", "what": f"could not be settled before the voice was made: {d}"} for d in before.get("doubts", [])]
    faults += sorted(seen["faults"] + heard["faults"], key=lambda f: f["shot"])
    report = {"faults": faults, "seen": seen["seen"], "shots": len(shots), "heard": heard["heard"], "before": before}
    log("[watch] " + text(report).replace("\n", "\n[watch] "))
    return report


def repairs(report: dict, n: int) -> List[dict]:
    """The faults as edits for patch.py: a line that is not heard is spoken again; for a false picture patch.py decides with the shot in hand."""
    out: Dict[int, dict] = {}
    for f in report.get("faults", []):
        if 0 < f["shot"] <= n:
            e = out.setdefault(f["shot"], {"shot": f["shot"]})
            if f.get("sound"):
                e["respeak"] = True
            else:
                e["fault"] = f"{e['fault']} Also: {f['what']}" if e.get("fault") else f["what"]
    return list(out.values())


def send_repairs(s: Settings, edits: List[dict], folder: str, log: Callable[[str], None]) -> bool:
    """Leave the repairs beside the stored video and tell this run's own repair job (make.yml) to start. It is a job of the same run
    because GitHub holds a workflow that a workflow starts until somebody approves it: that way the repair never ran."""
    try:
        storage._client(s).put_object(Bucket=s.s3_bucket, Key=f"videos/{folder}/{REPAIRS}", Body=json.dumps(edits, ensure_ascii=False).encode("utf-8"), ContentType="application/json")
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write("repair=true\n")
        log(f"[watch] {len(edits)} repair(s) handed to the repair job of this run")
        return True
    except Exception as exc:                 # the video is delivered already: a repair that cannot start must not fail it
        log(f"[watch] the repairs could not be handed over: {type(exc).__name__}")
        return False


def complete(report: dict) -> bool:
    """Did every part of the check really run? A check that did not run is never shown as a pass."""
    return report["seen"] >= report["shots"] and report["heard"] is not None and bool(report["before"].get("ran"))


def text(report: dict) -> str:
    """The report as the email and the posting guide show it."""
    if not report:
        return "FACT CHECK: did not run. Watch the video before you upload it."
    b = report["before"]
    n = len(report["faults"])
    head = f"FACT CHECK: {n} FAULT(S) FOUND. Fix before you upload." if n else \
        "FACT CHECK: passed." if complete(report) else "FACT CHECK: nothing false found, but a part of the check did not run."
    lines = [head] + [f"  - {'at ' + f['at'] + ' (shot ' + str(f['shot']) + '): ' if f['at'] else ''}{f['what']}" for f in report["faults"]]
    lines.append("  Script, before the voice: " + (f"{b['corrected']} error(s) corrected, {len(b['cut'])} shot(s) left out" + (f" ({'; '.join(b['cut'])})" if b["cut"] else "")
                                                   + ("" if b["ran"] else "; ONE OF THE TWO READERS DID NOT ANSWER") if b else "NOT CHECKED"))
    lines.append(f"  Finished picture: {report['seen']} of {report['shots']} shots read")
    lines.append("  Finished sound: " + ("NOT CHECKED" if report["heard"] is None else f"{100 * report['heard']:.0f}% of the script's words heard"))
    return "\n".join(lines)
