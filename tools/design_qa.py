"""The negative critic for a design-only run (DESIGN_ONLY=1 python main.py ... --video): reads run_dir/design.json and
reports what a hostile viewer would find wrong BEFORE any voice or render is spent. Exit 1 when anything is a fault.
    python tools/design_qa.py output/<run folder> [--stills]
Checks are generic (no topic is named here): every number comes from the file, every rule is one the pipeline already holds."""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from blogwriter import rehearse, variety, video  # noqa: E402

PACE_WPS = 2.3                          # words a second, the rehearsal's own guess for unspoken narration
SITE = re.compile(r"\b(\w+ dot (?:org|com|net|edu|io)|wikipedia|geeksforgeeks|britannica|investopedia|w3schools|stack ?overflow|quora|reddit|medium)\b", re.I)
AI = re.compile(r"\b(as an ai|language model|delve|tapestry|in conclusion|let's dive|buckle up|unleash)\b", re.I)


def words(t):
    return len(re.findall(r"[\w'-]+", t or ""))


def load(run):
    with open(os.path.join(run, "design.json"), encoding="utf-8") as f:
        return json.load(f)


def plays(sc):
    return [el for el in (sc.get("diagram") or {}).get("elements", []) if el.get("type") == "play"]


def audit(d):
    scenes, faults, notes = d["scenes"], [], []
    total = sum(words(s.get("narration")) for s in scenes) or 1
    spoken3d = sum(words(s.get("narration")) for s in scenes if plays(s))
    kinds = [s.get("kind") for s in scenes]
    secs = total / PACE_WPS
    notes.append(f"{len(scenes)} scenes, {total} words (~{secs / 60:.1f} min), 3D carries {round(100 * spoken3d / total)}% of the words")
    if not 8 * 60 <= secs <= 20 * 60:
        faults.append(f"length: about {secs / 60:.1f} min is outside the 8-20 min a lesson holds")
    for i, s in enumerate(scenes):
        n, text = words(s.get("narration")), s.get("narration", "")
        text = video.speakable(text, voice=False)               # the voice step says maths in words: judge what is spoken
        where = f"scene {i} ({s.get('kind')}, '{(s.get('headline') or '')[:40]}')"
        if n > 140:
            faults.append(f"{where}: {n} words spoken over one picture is a wall of talk")
        if n < 6 and s.get("kind") not in ("title", "outro"):
            faults.append(f"{where}: only {n} words, a scene with nothing to say")
        if SITE.search(text):
            faults.append(f"{where}: names a website as the source ('{SITE.search(text)[0]}')")
        if re.search(r"[\\^{}$]|\w_\w", text):
            faults.append(f"{where}: raw maths symbols in the spoken words ('{re.search(r'.{0,12}[\\^{}$]|\w_\w.{0,6}', text)[0]}')")
        if AI.search(text):
            faults.append(f"{where}: reads like a machine ('{AI.search(text)[0]}')")
        for el in plays(s):
            fa = rehearse.spoken(el, max(60, int(n / PACE_WPS * 30)), 30)
            for f in fa["faults"]:
                faults.append(f"{where}: story fault: {f['what']}")
            for line in (el.get("facts") or [])[:6]:
                notes.append(f"{where}: fact: {line}")
            who = {c.get("name") for c in el.get("cast", [])}
            for b in el.get("beats", []):
                if b.get("who") not in who and not isinstance(b.get("who"), int):
                    faults.append(f"{where}: a beat names {b.get('who')!r} who is not in the cast")
    bare = [i for i, s in enumerate(scenes) if i and variety.words_only(s)]
    notes.append(f"{len(bare)} of {len(scenes)} shots have no picture yet (the pipeline asks the art director again above 15%): {bare[:30]}")
    moods = [e.get("mood") for s in scenes for e in plays(s)]
    for md in set(moods) - {"day", None}:
        if moods.count(md) > max(2, len(moods) // 3):
            faults.append(f"{moods.count(md)} of {len(moods)} 3D stories use the mood '{md}'")
    places = [e.get("place") for s in scenes for e in plays(s)]
    for pl in set(places):
        if places.count(pl) > max(3, len(places) // 2):
            faults.append(f"{places.count(pl)} of {len(places)} 3D stories are set in the same place '{pl}'")
    for i in range(len(scenes) - 3):
        if len({tuple(sorted(e.get("type", "") for e in (s.get("diagram") or {}).get("elements", []))) for s in scenes[i:i + 4]}) == 1 \
                and (scenes[i].get("diagram") or {}).get("elements"):
            faults.append(f"scenes {i}-{i + 3} are drawn with the same pictures")
            break
    heads = [(s.get("headline") or "").strip().lower() for s in scenes]
    for h in {h for h in heads if h and heads.count(h) > 1}:
        notes.append(f"headline {h!r} used {heads.count(h)} times")
    fc = d.get("fact_check") or {}
    for k in ("faults", "wrong", "removed", "unchecked"):
        if fc.get(k):
            notes.append(f"truth check {k}: {str(fc[k])[:300]}")
    return faults, notes


def stills(run, d):
    jobs, out = [], os.path.abspath(os.path.join(run, "qa_stills"))
    os.makedirs(out, exist_ok=True)
    for i, s in enumerate(d["scenes"]):
        if plays(s) and (not os.environ.get("QA_ONLY") or str(i) in os.environ["QA_ONLY"].split(",")):
            frames = max(120, int(words(s.get("narration")) / PACE_WPS * 30))
            props = {"scenes": [{"frames": frames, "kind": "diagram", "headline": s.get("headline", ""), "diagram": s["diagram"]}], "captions": [], "channel": ""}
            jobs += [{"props": props, "frame": int(frames * q), "out": os.path.join(out, f"s{i}_{int(q * 100)}.jpg").replace("\\", "/"), "scale": 0.5} for q in (0.25, 0.55, 0.85)]
    if jobs:
        with open(os.path.join(out, "jobs.json"), "w", encoding="utf-8") as f:
            json.dump(jobs, f)
        subprocess.run(["node", "stills.mjs", os.path.join(out, "jobs.json")], cwd=os.path.join(ROOT, "video"), check=False, stdout=subprocess.DEVNULL)
    return out


if __name__ == "__main__":
    run = sys.argv[1]
    d = load(run)
    faults, notes = audit(d)
    print("\n".join(["NOTES"] + [" - " + n for n in notes] + ["FAULTS (%d)" % len(faults)] + [" ! " + f for f in faults]))
    if "--stills" in sys.argv:
        print("stills:", stills(run, d))
    sys.exit(1 if faults else 0)
