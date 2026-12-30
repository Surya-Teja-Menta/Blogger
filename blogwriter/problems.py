"""The worked problems (or, for a subject without exact answers, the cases) of a lesson. A script writer asked for "a hard problem" on the way writes a vague one, so the
problems are made first, on their own. Each one is solved again by a request that sees only its statement, and a problem whose two
answers differ is thrown away (another AI service solves them, so that one's blind spot is not agreed on twice): a wrong solution would cost the students' trust. They go into the outline in full, each once."""
import json
import re
from typing import Callable, List

WANT, HARD = 4, 4                      # how many; the level (of 5) that the two hardest should have
WORDS = ("zero", "one", "two", "three", "four")
MAKE = """You set the practice for a lesson on exactly this subject: "{title}". The viewer: {audience} Level: {level}.
Write {n} ORIGINAL {kind}, in rising difficulty: 1 as a typical exam or interview asks it, 2 the same with a twist, 3 and 4 at the level of
the HARDEST exam or interview this viewer can sit (JEE Advanced for a JEE student): two or more ideas must be combined, the situation is unfamiliar, no
single formula gives the answer, and whoever only memorised falls into the trap. Together they cover the main types of question asked on it. Each one:
- happens to real things a camera could film (objects, people, a place), is complete (everything needed to answer is given), and has ONE {answer};
- is solvable with this subject and its basics alone; any numbers small and friendly; never "from a past paper".
- the setting is something a student of this syllabus has met (a block, a wire, a gas, a flask, a spring, a lamp, a shop, a queue): the difficulty is in the thinking, never in an exotic setting (no research devices, crystals, graphene, superconductors, quantum experiments).{running}
Facts of the lesson:
{facts}

Solve each one completely before you write it down. Reply with JSON: {{"problems": [{{"statement": "the whole problem, 25 to 60 words, plain text",
"idea": "which idea unlocks it, and how a student can tell", "steps": ["{steps}"],
"answer": "the final answer", "check": "how to see the answer is sensible",
"trap": "the tempting wrong step and what it gives"}}]}} (JSON: every backslash in LaTeX is written twice)"""
SOLVE = """Solve each problem carefully, step by step, on your own. If one is unclear, lacks a value or has no single answer, its answer is "unsound".
"level": 1 = one formula or definition gives it, 3 = a typical exam question, 5 = as hard as the hardest competitive exam or senior interview on it.
{rows}
Reply with JSON: {{"answers": [{{"problem": n, "working": "short", "answer": "the final answer with its unit", "level": 1 to 5}}]}}"""
SAME = """For each problem two people gave an answer. Do both answers mean the same (same value and choice for what the problem asks; the form, the rounding, a unit written out or not, and extra values given along the way do not matter)?
{rows}
Reply with JSON: {{"same": [{{"problem": n, "same": true or false}}]}}"""
KINDS = {
    "problems": {"kind": "problems", "answer": "exact answer, with its unit", "steps": "3 to 5 lines of working, each one KaTeX line with a relation in it"},
    "cases": {"kind": "situations to reason through (which design, which cause, which explanation, what happens next)",
              "answer": "best answer that the facts and sound reasoning lead to, whoever works it out", "steps": "3 to 5 short sentences of reasoning, no LaTeX"},
}
FIELDS = ("statement", "idea", "answer", "check", "trap")


def twin(a: dict, b: dict) -> bool:
    """The same problem told again (the same answer in other words, or nearly the same words): a lesson that solves one twice repeats itself."""
    words = lambda p: set(re.findall(r"[a-z0-9]+", str(p.get("statement", "")).lower()))      # noqa: E731
    x, y = words(a), words(b)
    near = len(x & y) / max(1, min(len(x), len(y)))
    answer = lambda p: " ".join(re.findall(r"\d+(?:\.\d+)?", str(p.get("answer", "")).replace(",", ""))) or re.sub(r"[^a-z]", "", str(p.get("answer", "")).lower())      # noqa: E731    "L = 3072" and "3072 tokens" agree
    if answer(a) and answer(b) and answer(a) != answer(b):      # the same set-up asking another question is another problem
        return False
    return near >= 0.9 or (answer(a) != "" and answer(a) == answer(b) and near >= 0.45)


def make(complete_json: Callable, second: Callable, title: str, facts: List[dict], brief: dict, log: Callable[[str], None]) -> List[dict]:
    """The problems whose answer a blind solution by another model (`second`) agrees on; [] when none could be made (the lesson goes on without)."""
    good: List[dict] = []
    note = ""
    for _ in range(4):
        try:
            reply = complete_json(MAKE.format(running=(f"\n- where it fits, set each problem inside the lesson's own running situation: {brief['examples']} (one situation for the whole video, never a new one per problem)." if brief.get("examples") else ""), title=title, audience=brief["audience"], level=brief["level"], n=WANT, **KINDS[brief["practice"]], facts="\n".join(f"- {f['claim'][:200]}" for f in facts[:40])) + note, temperature=0.7)
            found = [p for p in reply["problems"] if all(str(p.get(k) or "").strip() for k in FIELDS)
                     and isinstance(p.get("steps"), list) and len(p["steps"]) > 1][:WANT]
            answers, same = {}, set()
            for _try in range(2):                      # a slip of the solver must not cost a good hard problem: it solves those once more
                left = [n for n in range(len(found)) if n not in same]
                if not left:
                    break
                for a in second(SOLVE.format(rows="\n".join(f"{n}. {found[n]['statement']}" for n in left)), max_tokens=5000, temperature=0.2)["answers"]:
                    answers[int(a["problem"])] = str(a["answer"])
                    if 0 <= int(a["problem"]) < len(found):
                        found[int(a["problem"])]["level"] = int(a.get("level") or 3)
                rows = json.dumps([{"problem": n, "text": found[n]["statement"], "first": found[n]["answer"], "second": answers.get(n, "none")}
                                   for n in left], ensure_ascii=False)
                same |= {int(a["problem"]) for a in complete_json(SAME.format(rows=rows), temperature=0.1)["same"] if a.get("same") is True} & set(left)
        except Exception as exc:
            log(f"[problems] none this time: {str(exc)[:100]}")
            continue
        for n, p in enumerate(found):
            log(f"[problems] {'kept' if n in same else 'thrown away, two solutions differ'} (level {p.get('level', '?')} of 5): {p['statement'][:110]} -> {p['answer']} / {answers.get(n, 'none')}"[:340])
        for n, p in enumerate(found):
            if n in same and not any(twin(p, g) for g in good):
                good.append({"level": 3, **p})
        good.sort(key=lambda p: p["level"])
        if len(good) >= WANT and good[-2]["level"] >= HARD:
            break
        note = ("\n\nThese are there already; make none like them:" + "".join(f"\n- level {p['level']} of 5: {p['statement'][:160]}" for p in good) +
                "\nAn examiner rated them as shown: not hard enough. Now ALL of yours must be level 4 or 5 of 5: three or more linked steps, an unknown that has to be "
                "found first, a condition that splits into cases, or two ideas of the subject that only together give the answer. Check every answer twice.")
    return good if len(good) <= WANT else good[len(good) // 3:][:1] + good[1 - WANT:]      # one to warm up, then the hardest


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
