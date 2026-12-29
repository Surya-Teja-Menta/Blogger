"""What a lesson must not leave out. A writer covers what comes to mind; an examiner asks about the rest (a lesson on caching without expiry
times). So the points are listed first, by one AI model and then completed by another, and the outline is checked against them."""
import re
from typing import Callable, List

LIST = """A lesson is being planned on exactly this subject: "{title}". The viewer: {audience} Level: {level}.
List the {n} points this viewer must be able to use after it, most important first: the ideas themselves, the conditions under which they hold, the
standard results, what examiners or interviewers always ask about it, and what goes wrong in practice with its cure (for "caching" that would include
expiry times, clearing stale data, and many users missing the cache at once). Only points that belong to this very subject, none from its neighbours;
each one a concrete statement of 6 to 20 words, true by standard textbooks, in plain words without LaTeX.
Reply with JSON: {{"points": ["..."]}}"""
PAPER = """A lesson is being planned on this research paper: "{title}". The viewer: {audience} Level: {level}.
List the {n} points a viewer must carry away about THIS paper itself, in the order the paper makes them: the problem it attacks and why earlier
work fell short; the core idea; each component or model of its method by name (what it is, what it takes in and puts out); its key equation
or objective in words; the data, sizes and settings it was tested on (the exact datasets, passage counts, model sizes it names); its headline
results with numbers; what it admits does not work; and what it changed afterwards. Never material from later papers that the paper does not
contain (name nothing newer than the paper), nothing from neighbouring subjects. Each a concrete statement of 6 to 20 words, true to the paper,
in plain words without LaTeX.
Reply with JSON: {{"points": ["..."]}}"""
PAPER_MISSED = """You are a reviewer who has read the paper "{title}". The viewer: {audience} Level: {level}.
A teacher will cover these points:
{points}
Which of the paper's OWN central ingredients are missing (its named components, its datasets and sizes, its main results)? At most 4; nothing newer
than the paper, nothing from other papers; an empty list is a good answer.
Reply with JSON: {{"points": ["a concrete statement of 6 to 20 words, true to the paper"]}}"""
MISSED = """You set the exam, or lead the interviews, on exactly this subject: "{title}". The viewer: {audience} Level: {level}.
A teacher will cover these points:
{points}
Which points that you ask about most are missing? At most 4, only from this very subject, never one that is there in other words; an empty list is a good answer.
Reply with JSON: {{"points": ["a concrete statement of 6 to 20 words, true by standard textbooks"]}}"""
CHECK = """The outline of a lesson on "{title}", part by part:
{outline}

The points it must teach:
{points}

Which points does NO beat teach (naming the word is not teaching)? For each one write the beat that is missing, in the style of the others: its shot
kind ("diagram", "steps", "equation" or "compare") and what exactly the viewer sees and learns, and the number of the part it fits best (never part {last}, the revision).
Reply with JSON: {{"missing": [{{"point": number, "part": number, "beat": "kind: what it shows and teaches"}}]}} (an empty list when all are taught)"""


def _points(reply) -> List[str]:
    return [" ".join(p.split()[:28]) for p in (reply.get("points") if isinstance(reply, dict) else None) or [] if isinstance(p, str) and len(p.split()) > 3]


def points(complete_json: Callable, second: Callable, title: str, brief: dict, log: Callable[[str], None]) -> List[str]:
    """The must-cover list of a lesson, [] when none could be made (the lesson goes on without)."""
    who = {"title": title, "audience": brief["audience"], "level": brief["level"]}
    found: List[str] = []
    try:
        paper = bool(re.search(r"research paper", title, re.I))              # a paper is taught for what it says, not for its field
        LIST_, MISSED_ = (PAPER, PAPER_MISSED) if paper else (LIST, MISSED)
        found = _points(complete_json(LIST_.format(n="10 to 14" if brief["level"] == "advanced" else "8 to 10", **who), temperature=0.4))[:14]
        more = _points(second(MISSED_.format(points="\n".join(f"- {p}" for p in found), **who), max_tokens=2500, temperature=0.2))[:4] if found else []
        log(f"[cover] {len(found)} points this lesson must teach" + (", added by the second examiner: " + "; ".join(more) if more else ""))
        found += more
    except Exception as exc:
        log(f"[cover] the list was not completed: {str(exc)[:100]}")
    return found


def text(found: List[str]) -> str:
    return "" if not found else "\n\nTHIS LESSON MUST TEACH every one of these points, each in the part where it fits, in at least one beat of its own:" + "".join(f"\n- {p}" for p in found)


def fill(second: Callable, parts: List[dict], found: List[str], title: str, log: Callable[[str], None]) -> int:
    """Add a beat for every point the outline forgot, before the practice of its part; returns how many."""
    if not found or len(parts) < 2:
        return 0
    done = 0
    try:
        rows = "\n".join(f"PART {k}: {p.get('title', '')}: " + " | ".join(str(b) for b in p["beats"]) for k, p in enumerate(parts, 1))
        reply = second(CHECK.format(title=title, outline=rows, last=len(parts), points="\n".join(f"{n}. {p}" for n, p in enumerate(found, 1))), max_tokens=2500, temperature=0.1)
        for m in reply.get("missing") or []:
            beat, k = " ".join(str(m.get("beat") or "").split()), min(max(1, int(m.get("part") or 1)), len(parts) - 1) - 1
            if len(beat.split()) < 5:
                continue
            beats = parts[k]["beats"]
            at = next((i for i, b in enumerate(beats) if "problem" in str(b).lower()), len(beats))
            beats.insert(at, beat)
            done += 1
            log(f"[cover] was missing, now in part {k + 1}: {beat[:140]}")
    except Exception as exc:
        log(f"[cover] the outline could not be checked: {str(exc)[:100]}")
    return done


STRAY = """The shots of a lesson on exactly "{title}", one per line (number | headline | first words):
{rows}

Which shots teach something this subject does not name: a neighbouring protocol, theory or product, a side story, a tour of the wider field? A real-life
example or analogy that serves the subject is NOT a stray; the opening, the practice and the ending are not either. An empty list is a good answer.
Reply with JSON: {{"strays": [shot numbers]}}"""
DROPPABLE, MOST_DROPPED = ("diagram", "photo", "steps", "list"), 0.08


def strays(judges: List[Callable], scenes: List[dict], title: str, log: Callable[[str], None]) -> dict:
    """Drift is a RUN: a lesson on HTTP and QUIC spent 24 shots on MQTT and post-quantum keys, a paper's lesson 18 on other papers, while a single
    shot named by one model alone was often right (a joke before the ending, a security aside that belonged). So only runs of three or more
    neighbouring shots that ANY judge (two different models are asked) names are cut: at most 12% of the video, never the opening, the last three
    shots, a shot that begins a part, or a formula/graph shot. Returns old index -> new index for everything that points at a shot."""
    where = {i: i for i in range(len(scenes))}
    named = set()
    try:
        rows = "\n".join(f"{i} | {s.get('headline', '')} | {' '.join(str(s.get('narration', '')).split()[:14])}" for i, s in enumerate(scenes))
        for judge in judges:
            reply = judge(STRAY.format(title=title, rows=rows), max_tokens=800, temperature=0.1)
            named |= {int(n) for n in (reply.get("strays") if isinstance(reply, dict) else None) or [] if str(n).lstrip("-").isdigit()}
    except Exception as exc:
        log(f"[cover] the shots were not checked for strays: {str(exc)[:100]}")
        return where
    ok = lambda i: 0 < i < len(scenes) - 3 and scenes[i].get("kind") in DROPPABLE and not (scenes[i].get("act") or scenes[i].get("chapter") or scenes[i].get("partStart"))      # noqa: E731
    runs, run = [], []
    for i in sorted(named | {-9}):
        if run and i == run[-1] + 1:
            run.append(i)
            continue
        if len(run) >= 3 and all(ok(k) for k in run):
            runs.append(run)
        run = [i]
    budget, cut = int(len(scenes) * 0.12), []
    for run in sorted(runs, key=len, reverse=True):
        if len(cut) + len(run) <= budget:
            cut += run
    if cut:
        log("[cover] cut as off the subject (runs of 3 or more): " + "; ".join(f"{i} {scenes[i].get('headline', '')}" for i in sorted(cut)))
    keep = []
    for i, s in enumerate(scenes):
        where[i] = len(keep) - 1 if i in cut else len(keep)
        if i not in cut:
            keep.append(s)
    scenes[:] = keep
    return where
