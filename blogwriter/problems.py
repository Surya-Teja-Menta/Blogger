"""The worked problems (or, for a subject without exact answers, the cases) of a lesson. A script writer asked for "a hard problem" on the way writes a vague one, so the
problems are made first, on their own. Each one is solved again by a request that sees only its statement, and a problem whose two
answers differ is thrown away: a wrong solution would cost the students' trust. They go into the outline in full, each once."""
import json
import re
from typing import Callable, List

WANT = 4
WORDS = ("zero", "one", "two", "three", "four")
MAKE = """You set the practice for a lesson on exactly this subject: "{title}". The viewer: {audience} Level: {level}.
Write {n} ORIGINAL {kind}, in rising difficulty: 1 direct, 2 with a twist, 3 as hard as what this viewer must face, 4 combining
several ideas of this subject in one situation. Together they cover the main types of question asked on it. Each one:
- happens to real things a camera could film (objects, people, a place), is complete (everything needed to answer is given), and has ONE {answer};
- is solvable with this subject and its basics alone; any numbers small and friendly; never "from a past paper".
Facts of the lesson:
{facts}

Solve each one completely before you write it down. Reply with JSON: {{"problems": [{{"statement": "the whole problem, 25 to 60 words, plain text",
"idea": "which idea unlocks it, and how a student can tell", "steps": ["{steps}"],
"answer": "the final answer", "check": "how to see the answer is sensible",
"trap": "the tempting wrong step and what it gives"}}]}} (JSON: every backslash in LaTeX is written twice)"""
SOLVE = """Solve each problem carefully, step by step, on your own. If one is unclear, lacks a value or has no single answer, its answer is "unsound".
{rows}
Reply with JSON: {{"answers": [{{"problem": n, "working": "short", "answer": "the final answer with its unit"}}]}}"""
SAME = """For each problem two people gave an answer. Do both answers mean the same (same value, unit and choice; the form may differ)?
{rows}
Reply with JSON: {{"same": [{{"problem": n, "same": true or false}}]}}"""
KINDS = {
    "problems": {"kind": "problems", "answer": "exact answer, with its unit", "steps": "3 to 5 lines of working, each one KaTeX line with a relation in it"},
    "cases": {"kind": "situations to reason through (which design, which cause, which explanation, what happens next)",
              "answer": "best answer that the facts and sound reasoning lead to, whoever works it out", "steps": "3 to 5 short sentences of reasoning, no LaTeX"},
}
FIELDS = ("statement", "idea", "answer", "check", "trap")


def make(complete_json: Callable, title: str, facts: List[dict], brief: dict, log: Callable[[str], None]) -> List[dict]:
    """The problems whose answer two separate solutions agree on; [] when none could be made (the lesson goes on without)."""
    good: List[dict] = []
    for _ in range(2):
        try:
            reply = complete_json(MAKE.format(title=title, audience=brief["audience"], level=brief["level"], n=WANT, **KINDS[brief["practice"]], facts="\n".join(f"- {f['claim'][:200]}" for f in facts[:40])), temperature=0.7)
            found = [p for p in reply["problems"] if all(str(p.get(k) or "").strip() for k in FIELDS)
                     and isinstance(p.get("steps"), list) and len(p["steps"]) > 1][:WANT]
            solved = complete_json(SOLVE.format(rows="\n".join(f"{n}. {p['statement']}" for n, p in enumerate(found))), temperature=0.1)
            second = {int(a["problem"]): str(a["answer"]) for a in solved["answers"]}
            rows = json.dumps([{"problem": n, "text": p["statement"], "first": p["answer"], "second": second.get(n, "none")}
                               for n, p in enumerate(found)], ensure_ascii=False)
            same = {int(a["problem"]) for a in complete_json(SAME.format(rows=rows), temperature=0.1)["same"] if a.get("same") is True}
        except Exception as exc:
            log(f"[problems] none this time: {str(exc)[:100]}")
            continue
        for n, p in enumerate(found):
            log(f"[problems] {'kept' if n in same else 'thrown away, two solutions differ'}: {p['statement'][:110]} -> {p['answer']} / {second.get(n, 'none')}"[:330])
        right = [p for n, p in enumerate(found) if n in same]
        good = right if len(right) > len(good) else good
        if len(good) >= 3:
            break
    return good


def text(problems: List[dict]) -> str:
    """Everything the problems say, for the checks that only let known numbers through."""
    return " ".join(" ".join([str(p[k]) for k in FIELDS] + [str(s) for s in p["steps"]]) for p in problems)


def outline(problems: List[dict]) -> str:
    """What the outline's writer is told: where each one belongs, never its working."""
    return "" if not problems else (
        '\n\nTHE PRACTICE of this video is ready. Choose where each belongs: only after EVERY idea its solution needs has been '
        'taught, close to the last of them, in any order, never in the first or the last part. Write there '
        'exactly one beat holding only its name, "PROBLEM 1" and so on; no other beat works on one:' + "".join(f"\nPROBLEM {n}: {p['statement']}" for n, p in enumerate(problems, 1)))


def beats(n: int, p: dict) -> List[str]:
    work = "derive" if any("=" in str(s) or "\\" in str(s) for s in p["steps"]) else "steps"
    return [f"diagram: problem {n}, the situation as a real scene, every given value on screen, and what is asked: {p['statement']}",
            f"diagram: problem {n}, how to think: {p['idea']}",
            f"{work}: problem {n}, the working, exactly these lines with the reason for each step: " + " ; ".join(map(str, p["steps"])) + f" ; answer: {p['answer']}",
            f"diagram: problem {n}, the check ({p['check']}) and the trap to avoid ({p['trap']})"]


def place(parts: List[dict], problems: List[dict]) -> None:
    """Put each problem into the outline in full, once: where the outline named it ("PROBLEM 2"), else at the end of the last part
    before the revision, where every idea has been taught. They are numbered in the order the viewer meets them."""
    named = [re.compile(rf"\bproblem\s*#?({n}|{WORDS[n]})\b", re.I) for n in range(1, len(problems) + 1)]
    which = lambda b: next((k for k, r in enumerate(named) if r.search(str(b))), None)      # noqa: E731
    order = list(dict.fromkeys(k for part in parts for k in map(which, part["beats"]) if k is not None))
    late = [k for k in range(len(problems)) if k not in order]
    order += late
    placed = set()
    for part in parts:
        kept: List[str] = []
        for b in part["beats"]:
            k = which(b)
            if k is None:
                kept.append(b)
            elif k not in placed:
                placed.add(k)
                kept += beats(order.index(k) + 1, problems[k])
        part["beats"] = kept
    for k in late:
        parts[max(0, len(parts) - 2)]["beats"] += beats(order.index(k) + 1, problems[k])
