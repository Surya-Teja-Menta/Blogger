"""Several design runs at once (they wait on AI models, not on this PC): python tools/design_batch.py JOBS "topic|style|level" ...
Only the design half runs here, so there is no render to collide; the free models rate-limit, so 3 at a time is about the most that pays."""
import concurrent.futures as cf
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def one(spec):
    topic, style, level = (spec.split("|") + ["education", "advanced"])[:3]
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "design_run.py"), topic, "--style", style, "--level", level], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return topic, r.returncode


if __name__ == "__main__":
    with cf.ThreadPoolExecutor(int(sys.argv[1])) as pool:
        for topic, code in pool.map(one, sys.argv[2:]):
            print(f"done: {topic} -> {code}", flush=True)
