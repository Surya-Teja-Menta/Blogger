"""Let the pipeline's AI write a 3D story for each sentence and draw three stills of it.
    python .claude/skills/story3d/preview.py OUT_DIR "Physics: a cricketer pulls the hands back while catching" [story.json ...]"""
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
from blogwriter import diagram, vizlib  # noqa: E402
from blogwriter.config import Settings  # noqa: E402
from blogwriter.llm import LLMClient  # noqa: E402
from blogwriter.video import _verified  # noqa: E402

out = os.path.abspath(sys.argv[1])
os.makedirs(out, exist_ok=True)
jobs = []
for n, given in enumerate(sys.argv[2:]):
    if given.endswith(".json"):
        el, why = {"type": "play", "x": 0, "y": 0, "w": 100, "h": 100, "at": 0}, []
        with open(given, encoding="utf-8") as f:
            print(given, "refused" if vizlib.fill(el, json.load(f), "", lambda *a: True, why) else "ok", why)
        made = {"elements": [el]}
    else:
        title, _, line = given.partition(": ")
        scenes = [{"headline": title, "narration": line or title, "want": "play", "picture": 'a "play" part'}]
        diagram.design(LLMClient(Settings.from_env(), print).complete_json, scenes, [0], title, "", _verified, lambda t: True, print)
        made = scenes[0].get("diagram")
        if not made:
            print("no story for:", given)
            continue
        words = [(1 + k * 0.4, 1.3 + k * 0.4, w) for k, w in enumerate(line.split())]
        made = diagram.timed(made, words, 360, 30, 5)
    with open(os.path.join(out, f"story{n}.json"), "w", encoding="utf-8") as f:
        json.dump([{k: v for k, v in el.items() if k != "cast"} | {"cast": [{k: v for k, v in c.items() if k != "parts"} for c in el.get("cast", [])]}
                   for el in made["elements"]], f, indent=1)
    props = {"scenes": [{"frames": 360, "kind": "diagram", "headline": given[:40], "diagram": made}], "captions": [], "channel": ""}
    jobs += [{"props": props, "frame": f, "out": os.path.join(out, f"story{n}_{f}.jpg").replace("\\", "/"), "scale": 0.5} for f in (70, 190, 320)]
listed = os.path.join(out, "jobs.json")
with open(listed, "w", encoding="utf-8") as f:
    json.dump(jobs, f)
if jobs:
    subprocess.run(["node", "stills.mjs", listed], cwd=os.path.join(ROOT, "video"), check=True, stdout=subprocess.DEVNULL)
print("stills in", out)
