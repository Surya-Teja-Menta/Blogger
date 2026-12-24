"""The last read of a finished script: is what it says TRUE? The research facts can be right and the script still slip while it
is made simple and funny ("a mole is six hundred twenty-two sextillion", "speed is length times time"). One request looks for
such errors; a second one, by another AI model that is not told which wording is the
correction, has to pick the same side before a line changes. Then the two models change places: each misses what the other sees."""
import json
import random
from typing import Callable, List, Tuple

FIND = """You are a strict university examiner in this subject. Below is everything a lesson called "{title}" says and shows, one numbered line each.
Find statements that are plainly FALSE by standard textbooks: a wrong number, formula, unit, definition, name, date, cause or
direction. Lines in LaTeX are the working of a problem, step by step: work each one out again from the given values. Check every number, every formula said in words, every "is called" and every "comes from".
A list, a set, a count or an example is checked by working it out in full yourself: "the odd numbers under ten are three, five and seven" is FALSE
(one and nine are missing), and so is an example that breaks the rule it is given for. Lines about the same thing must agree with each other.
Not errors: jokes, exaggeration that is clearly a joke, simplifications a good teacher would use, style.
{rows}

First, "numbers": every number, constant and formula the lines state (also those said in words, digit by digit), with the textbook value
you know for it. Where the two differ it is an error. "lists": every set, list, range or counted group the lines state, with
the complete one you worked out. Where a member is missing or too much it is an error.
For each error give the smallest replacement: "old" = the false words, copied exactly from that line (a few words, never the whole line when
less will do), "new" = the words to put there, so that the sentence reads well; numbers written the way the line writes them (words stay words).
Reply with JSON: {{"numbers": [{{"line": n, "said": "...", "textbook": "..."}}],
"lists": [{{"line": n, "said": "...", "complete": "..."}}], "errors": [{{"line": n, "wrong": "what is false, in a few words",
"old": "...", "new": "..."}}]}} (an empty "errors" list when all is true)"""
JUDGE = """For each pair, which statement is true by standard textbooks? Work it out yourself for each one; "neither" if both or none are.
{pairs}
Reply with JSON: {{"answers": [{{"pair": n, "true": "A" or "B" or "neither"}}]}}"""


def _spots(scenes: List[dict], beats: List[dict]) -> List[Tuple[dict, str]]:
    """Every place that holds words a viewer hears or reads, as (dict, key)."""
    out = []
    for sc in scenes:
        out += [(sc, "headline"), (sc, "narration")] + [(st, "tex") for st in sc.get("steps", []) if st.get("tex")]
        for el in (sc.get("diagram") or {}).get("elements", []):
            if el.get("type") == "play":
                out += [(el, "rule")] + [(b, "say") for b in el["beats"]]
    out += [(b, "narration") for b in beats]
    return [(d, k) for d, k in out if k == "tex" or len(str(d.get(k) or "").split()) > 2]


def correct(complete_json: Callable, second: Callable, scenes: List[dict], beats: List[dict], title: str, log: Callable[[str], None]) -> int:
    """Both models read the script; what one calls false the other has to confirm. Returns how many statements were put right."""
    return sum(_read(a, b, scenes, beats, title, log) for a, b in ((complete_json, second), (second, complete_json)))


def _read(find: Callable, judge: Callable, scenes: List[dict], beats: List[dict], title: str, log: Callable[[str], None]) -> int:
    """Put false statements right, in place; returns how many. Any failure leaves the script as it was."""
    spots = _spots(scenes, beats)
    text = lambda i: str(spots[i][0][spots[i][1]])                      # noqa: E731
    try:
        reply = find(FIND.format(title=title, rows="\n".join(f"{i}. {text(i)}" for i in range(len(spots)))), temperature=0.2)
        fixes = []
        for e in (reply.get("errors") if isinstance(reply, dict) else None) or []:
            i, old, put = int(e["line"]), str(e.get("old") or "").strip(), " ".join(str(e.get("new") or "").split())
            if not 0 <= i < len(spots) or not old or not put or text(i).count(old) != 1 or len(put.split()) > 2 * len(old.split()) + 8:
                continue                                                 # only the false words change: the rest of the line is safe
            new = text(i).replace(old, put)
            if spots[i][1] == "tex" and any(new.count(c) != text(i).count(c) for c in "{}\\&"):
                continue                                                 # the formula must still typeset
            if new != text(i) and i not in [f[0] for f in fixes]:        # one change per line: each is judged on its own
                fixes.append((i, new, random.random() < 0.5, str(e.get("wrong", ""))[:80]))
        if not fixes:
            log("[truth] no false statement found")
            return 0
        pairs = json.dumps([{"pair": n, "A": new if first else text(i), "B": text(i) if first else new} for n, (i, new, first, _) in enumerate(fixes)],
                           ensure_ascii=False, indent=1)
        votes = {int(a["pair"]): a.get("true") for a in judge(JUDGE.format(pairs=pairs), max_tokens=2500, temperature=0.1)["answers"]}
    except Exception as exc:
        log(f"[truth] the script could not be checked: {str(exc)[:100]}")
        return 0
    done = 0
    for n, (i, new, first, wrong) in enumerate(fixes):
        agreed = votes.get(n) == ("A" if first else "B")
        log(f"[truth] {'corrected' if agreed else 'left, the second look disagreed'}: {wrong} | {text(i)[:160]}" + (f" -> {new[:160]}" if agreed else ""))
        if agreed:
            spots[i][0][spots[i][1]] = new
            done += 1
    return done
