"""A sample program for a programming topic (algorithms, system design, data, networks ...): the model writes a short
Python program that shows the idea working, and it is RUN before anyone sees it, so only code that works, with its real
output, reaches the study notes and the video. The code is untrusted (a model wrote it, from researched web text): it is
checked first (allowed modules only, no file, network, eval or dunder tricks) and then run in an isolated interpreter
with an empty environment (no secrets in reach), in a scratch folder, under a time limit."""
import ast
import json
import os
import subprocess
import sys
import tempfile
from typing import Callable, List, Optional

SAFE = {"collections", "heapq", "math", "random", "itertools", "functools", "dataclasses", "typing", "bisect", "hashlib",
        "string", "re", "statistics", "enum", "abc", "queue", "json", "decimal",
        "fractions", "operator", "copy", "textwrap", "array", "zlib", "struct", "contextlib"}
BANNED = {"open", "eval", "exec", "compile", "__import__", "input", "globals", "locals", "vars", "breakpoint", "getattr",
          "setattr", "delattr", "help", "exit", "quit", "memoryview", "__builtins__"}
SCREEN = 44                      # characters per line the video's code panel shows
FILE = "sample_code.json"

PROMPT = """TOPIC: {title}
KEY FACTS:
{facts}

Is this topic about programming, software, algorithms, data structures, system design, networks, databases, security,
AI or computing? If NOT, reply {{"code": ""}}.
If it is, write ONE short sample program in Python 3 that a learner can run to SEE the idea work: a small, faithful
implementation or simulation of the core mechanism (for example a token-bucket rate limiter letting some requests
through and refusing the rest), printing a few lines that show it working. The output must show the idea DOING its job, both ways where it has two
(some requests allowed AND some refused; a cache hit AND a miss; a lock taken AND waited for), not only the easy case.
Time is a number the program advances itself (a simulated clock), never the real clock, sleep or threads.
Rules: 15 to 60 lines; every line at most {screen} characters (the code is also shown on screen); only these modules:
{safe}; no input(), files, network, eval, exec or getattr; the same output every run (seed any randomness); finishes in
under 2 seconds; short comments in simple words that say what each step does; names a learner reads easily.
Reply JSON: {{"code": "the whole program", "explain": "2 to 4 plain sentences: what it shows and how to read its output"}}"""

TRIES = 3
JUDGE = """A learner will run this program to SEE "{title}" work.
Program:
{code}
Its real output:
{out}
Does the output show the idea doing its job, including the case that makes it interesting (a rate limiter: some
requests refused; a cache: a miss and then a hit; a load balancer: requests spread over servers)? Reply JSON
{{"ok": true or false, "why": "if not, what the output fails to show, in one line"}}"""

FIX = """

Your program could not be used: {why}
Send the corrected whole program in the same JSON format."""


def unsafe(code: str) -> str:
    """Why this code may not run here ('' when it may)."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return f"it does not parse: {exc.msg} on line {exc.lineno}"
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            bad = [n for n in names if n.split(".")[0] not in SAFE]
            if bad:
                return f"it imports {', '.join(bad)}, which is not allowed"
        elif isinstance(node, ast.Name) and node.id in BANNED:
            return f"it uses {node.id}, which is not allowed"
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__") and node.attr not in ("__init__", "__name__"):
            return f"it uses {node.attr}, which is not allowed"
    return ""


def run(code: str, seconds: int = 10) -> tuple:
    """(exit code, what it printed, the error's last lines) of the code run in isolation."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "sample.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(code)
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "PATH") if k in os.environ}     # Windows needs these two; no secrets
        try:
            r = subprocess.run([sys.executable, "-I", "-S", path], cwd=tmp, env=env, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=seconds)
        except subprocess.TimeoutExpired:
            return 1, "", f"it ran longer than {seconds} seconds"
        return r.returncode, r.stdout, "\n".join((r.stderr or "").strip().splitlines()[-4:])


def shows_nothing(complete_json: Callable, title: str, code: str, out: str) -> str:
    """Why the output does not show the idea working ('' when it does, or when no verdict came)."""
    try:
        v = complete_json(JUDGE.format(title=title, code=code, out=out[:1500]), max_tokens=300)
    except Exception:
        return ""
    if isinstance(v, dict) and v.get("ok") is False:
        return f"its output does not show the idea working: {str(v.get('why') or '')[:200]}"
    return ""


def make(complete_json: Callable, title: str, facts: List[dict], log: Callable[[str], None] = print) -> Optional[dict]:
    """{"lang", "code", "output", "explain"} for a programming topic, tested; None for other topics or when no
    working program came back in three tries."""
    ask = PROMPT.format(title=title, facts="\n".join(f"- {f.get('claim', '')}" for f in facts[:25]), screen=SCREEN,
                        safe=", ".join(sorted(SAFE)))
    for attempt in range(TRIES):
        try:
            reply = complete_json(ask, max_tokens=3000)
        except Exception as exc:          # a sample is an extra: the notes and the video go on without it
            log(f"[code] no sample program: {str(exc)[:100]}")
            return None
        code = str((reply or {}).get("code") or "").strip("\n") if isinstance(reply, dict) else ""
        if not code:
            return None                   # not a programming topic
        why = unsafe(code)
        if not why:
            status, out, err = run(code)
            long = [i + 1 for i, line in enumerate(code.splitlines()) if len(line) > SCREEN]
            if status:
                why = f"it failed when run: {err or 'exit code ' + str(status)}"
            elif not out.strip():
                why = "it printed nothing: it must print lines that show the idea working"
            elif run(code)[1] != out:
                why = "it printed something different on a second run: make it the same every run (simulated time, seeded randomness)"
            elif long and attempt < TRIES - 1:
                why = f"lines {long[:6]} are longer than {SCREEN} characters"
            elif attempt < TRIES - 1:
                why = shows_nothing(complete_json, title, code, out)
            if not why:
                log(f"[code] sample program tested: {len(code.splitlines())} lines, it runs")
                return {"lang": "python", "code": code, "output": "\n".join(out.strip().splitlines()[:30])[:2000],
                        "explain": str(reply.get("explain") or "").strip()[:600]}
        log(f"[code] sample program refused ({why[:120]})" + ("; asking again" if attempt < TRIES - 1 else ""))
        ask += FIX.format(why=why)
    return None


def markdown(sample: dict) -> str:
    """The study notes' section for it."""
    return (f"## Sample Code\n\n{sample['explain']}\n\n```{sample['lang']}\n{sample['code']}\n```\n\n"
            f"**What it prints when you run it:**\n\n```text\n{sample['output']}\n```")


def screen_text(sample: dict) -> str:
    """The program numbered line by line, for the script writer and the picture designer."""
    lines = "\n".join(f"{i:>2}{'*' if len(line) > SCREEN else '|'} {line}"
                      for i, line in enumerate(sample["code"].splitlines(), 1))
    return (f'\nTESTED SAMPLE PROGRAM ({sample["lang"]}; it runs, and this is its real output). Show code ONLY from it, '
            f'line for line (a "code" part takes up to 10 consecutive lines; copy them exactly, without the numbers; '
            f'a line numbered with * is too long for the screen: never show it):\n'
            f'{lines}\nOutput:\n{sample["output"]}\n')


def save(run_dir: str, sample: Optional[dict]) -> None:
    with open(os.path.join(run_dir, FILE), "w", encoding="utf-8") as f:
        json.dump(sample or {}, f, ensure_ascii=False, indent=1)


def for_run(run_dir: str, complete_json: Callable, title: str, facts: List[dict], log=print) -> Optional[dict]:
    """The run's sample program: the one the study notes were written with, or a new one (a video-only run)."""
    path = os.path.join(run_dir, FILE)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f) or None
    sample = make(complete_json, title, facts, log)
    save(run_dir, sample)
    return sample
