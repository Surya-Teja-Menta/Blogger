"""One local design run: research, script, 3D stories and fact checks exactly as the pipeline does them, stopped before the
voice and the render (DESIGN_ONLY), then judged by tools/design_qa.py. The voice is the owner's clone and the render is
farmed out on GitHub, so this is the part that can be checked on this PC.
    python tools/design_run.py "Physics: Newton's third law" [--style education] [--level advanced] [--stills]
Writes qa/runs/<slug>.log and qa/runs/<slug>.report.txt; exit 0 = no fault found."""
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
topic = sys.argv[1]
opt = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d  # noqa: E731
slug = re.sub(r"[^a-z0-9]+", "_", topic.lower()).strip("_")[:50]
runs = os.path.join(ROOT, "qa", "runs")
os.makedirs(runs, exist_ok=True)
env = {**os.environ, "DESIGN_ONLY": "1", "PYTHONIOENCODING": "utf-8"}
with open(os.path.join(runs, slug + ".log"), "w", encoding="utf-8") as log:
    subprocess.run([sys.executable, "-u", "main.py", topic, "--source", "topic", "--style", opt("--style", "education"),
                    "--level", opt("--level", "advanced"), "--mode", opt("--mode", "standard"), "--no-email", "--no-publish", "--video"],
                   cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
with open(os.path.join(runs, slug + ".log"), encoding="utf-8", errors="replace") as f:      # its own folder, read from its own log: runs may go side by side
    found = re.findall(r"saved to (\S+)/design\.json", f.read())
run = os.path.join(ROOT, found[-1]) if found else ""
if not run:
    print("NO DESIGN: see", os.path.join(runs, slug + ".log"))
    sys.exit(2)
out = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "design_qa.py"), run] + (["--stills"] if "--stills" in sys.argv else []),
                     capture_output=True, text=True, encoding="utf-8")
report = f"RUN {run}\n{out.stdout}{out.stderr}"
with open(os.path.join(runs, slug + ".report.txt"), "w", encoding="utf-8") as f:
    f.write(report)
print(report)
sys.exit(out.returncode)
