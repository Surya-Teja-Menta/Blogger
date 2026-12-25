"""The last read of a finished script: is what it says TRUE? The research facts can be right and the script still slip while it
is made simple and funny ("a mole is six hundred twenty-two sextillion", "speed is length times time"). One request looks for
such errors; a second one, by another AI model that is not told which wording is the
correction, has to pick the same side before a line changes. Then the two models change places: each misses what the other sees."""
import random
from typing import Callable, Dict, List, NamedTuple, Optional, Sequence, Set, Tuple

from . import algebra

FIND = """You are a strict university examiner in this subject. Below is everything a lesson called "{title}" says and shows, one numbered line each.
Find statements that are plainly FALSE by standard textbooks: a wrong number, formula, unit, definition, name, date, cause or
direction. Lines in LaTeX are the working of a problem, step by step: work each one out again from the given values. Check every number, every formula said in words, every "is called" and every "comes from".
A list, a set, a count or an example is checked by working it out in full yourself: "the odd numbers under ten are three, five and seven" is FALSE
(one and nine are missing), and so is an example that breaks the rule it is given for. Lines about the same thing must agree with each other.
A myth, an epic or a legend is checked against its best-known traditional text: who did what to whom, names, order of events; its wonders are no errors.
Not errors: jokes, exaggeration that is clearly a joke, simplifications a good teacher would use, style.
{rows}

First, "numbers": every number, constant and formula the lines state (also those said in words, digit by digit), with the textbook value
you know for it. Where the two differ it is an error. "lists": every set, list, range or counted group the lines state, with
the complete one you worked out. Where a member is missing or too much it is an error.
Look at the pictures too: "chart" lines are the values the viewer sees while the words above them are spoken. A chart must agree with every
number, average, peak, order or total the narration gives for it, there and in the lines after it (what is worked out in brackets is exact and no part of the
line). Where the words are a sound example and the chart shows another one, correct the chart's values so that every number said about it comes out.
For each error give the smallest correction that makes the whole script true. ONE error often sits in several lines (a wrong area, the sum of the areas, the
result, the sentence that says it, the chart): list every one of those lines under it, worked out anew, so that nothing of it is left. In each edit "old" = the false
words, copied exactly from that line (a few words, never the whole line when less will do), "new" = the words to put there, so that the
sentence reads well; numbers written the way the line writes them (words stay words); a chart keeps its form "name = value; name = value".
Reply with JSON: {{"numbers": [{{"line": n, "said": "...", "textbook": "..."}}],
"lists": [{{"line": n, "said": "...", "complete": "..."}}], "errors": [{{"wrong": "what is false, in a few words",
"edits": [{{"line": n, "old": "...", "new": "..."}}]}}]}} (an empty "errors" list when all is true)"""
JUDGE = """For each pair: the same passage of a lesson in two versions; the lines that differ start with ">>". Which version is true by standard textbooks (a myth or an epic: by its best-known traditional text) and
agrees with itself? Work every number and formula out yourself from the given values before you answer; "neither" if both or none are.
{pairs}
Reply with JSON: {{"answers": [{{"pair": n, "working": "short", "true": "A" or "B" or "neither"}}]}}"""
KNOWN = """\n\nThe worked problems of this lesson, each solved twice by different examiners: these answers are RIGHT, also where a line leaves out what is given here.
A line that disagrees with them is false; a line that agrees with them is never "corrected":\n"""
PROVED = "\n\nA computer algebra system worked these lines out. They ARE false; correct each one and every line that follows from it:\n"
PROVED_IN_PAIR = "\n\nWorked out by a computer algebra system, so certain:\n"
AGAIN = "\n\nThese lines were called false before and are not put right yet; work them out anew and correct all that belongs to them:\n"
MOST = 0.2                       # at most this share of the shots may be left out


class Spot(NamedTuple):
    """One line a viewer hears or sees: shot number (None: a Short's beat), where it is kept, and what it is."""
    shot: Optional[int]
    home: dict
    key: str
    kind: str = "words"          # words, tex, chart

    def text(self) -> str:
        if self.kind == "chart":
            return "; ".join(f"{x.get('text') or x.get('label')} = {x['value']:g}" for x in self.home[self.key])
        return str(self.home.get(self.key) or "")

    def row(self) -> str:
        return f"chart: {self.text()}{self._sums()}" if self.kind == "chart" else self.text()

    def _sums(self) -> str:
        """What the chart really says, worked out here: a model reads a tallest bar well and an average badly."""
        items = self.home[self.key]
        names, values = [str(x.get("text") or x.get("label")) for x in items], [x["value"] for x in items]
        out = f"   [worked out: highest at {names[values.index(max(values))]}, total {sum(values):g}"
        try:
            return out + f", average of the names weighted by the bars {sum(float(n) * v for n, v in zip(names, values)) / sum(values):.3g}]"
        except (ValueError, ZeroDivisionError):
            return out + "]"

    def fits(self, new: str) -> bool:
        """May the line become this? A formula must still typeset, a chart must keep its bars."""
        if self.kind == "tex":
            depth = 0
            for c in new.replace("\\{", "").replace("\\}", ""):
                depth += (c == "{") - (c == "}")
                if depth < 0:
                    return False
            return depth == 0 and new.count("&") == self.text().count("&")
        if self.key == "headline":
            return len(new.split()) <= max(6, len(self.text().split()) + 1)      # it has one line on the screen
        return self.kind == "words" or self._values(new) is not None

    def _values(self, new: str) -> Optional[List[float]]:
        names = [str(x.get("text") or x.get("label")) for x in self.home[self.key]]
        pairs = [p.rsplit("=", 1) for p in new.split(";")]
        try:
            return [float(v) for _, v in pairs] if [n.strip() for n, _ in pairs] == [n.strip() for n in names] else None
        except ValueError:
            return None

    def put(self, new: str) -> None:
        if self.kind == "chart":
            old, values = sum(x["value"] for x in self.home[self.key]), self._values(new)
            for x, v in zip(self.home[self.key], values):
                x["value"] = v
            if isinstance(self.home.get("to"), list) and old:            # the values the bars move to stay on the same scale
                self.home["to"] = [round(v * sum(values) / old, 4) for v in self.home["to"]]
        else:
            self.home[self.key] = new


def _spots(scenes: List[dict], beats: List[dict]) -> List[Spot]:
    """Every place that holds words, formulas or values a viewer hears or reads."""
    out: List[Spot] = []
    for n, sc in enumerate(scenes):
        out += [Spot(n, sc, "headline"), Spot(n, sc, "narration")] + [Spot(n, st, "tex", "tex") for st in sc.get("steps") or [] if st.get("tex")]
        for el in ((sc.get("diagram") or {}).get("elements") or []) + ([sc["graphic"]] if sc.get("graphic") else []):
            if el.get("type") == "play":
                out += [Spot(n, el, "rule")] + [Spot(n, b, "say") for b in el["beats"]] + [Spot(n, c, "items", "chart") for c in el["cast"] if c.get("items")]
            elif el.get("type") == "tex":
                out.append(Spot(n, el, "tex", "tex"))
            elif el.get("type") == "label":
                out.append(Spot(n, el, "text"))
            items = el.get("items")
            if isinstance(items, list) and len(items) > 1 and all(isinstance(x, dict) and isinstance(x.get("value"), (int, float)) and (x.get("text") or x.get("label")) for x in items):
                out.append(Spot(n, el, "items", "chart"))
    out += [Spot(None, b, "narration") for b in beats]
    return [s for s in out if s.kind != "words" or len(s.text().split()) > 2]


def _proved(spots: List[Spot]) -> Dict[int, str]:
    """The formula lines a computer algebra system finds false."""
    at = [i for i, s in enumerate(spots) if s.kind == "tex"]
    return {at[k]: why for k, why in algebra.false_lines([spots[i].text() for i in at]).items()}


def _passage(spots: List[Spot], new: Dict[int, str], fixed: bool) -> str:
    """The lines around the changed ones, in one of the two versions: a line such as "k = 1" can only be judged with its working."""
    near = sorted({j for i in new for j in range(max(0, i - 4), min(len(spots), i + 5))})
    return "\n".join((">> " if j in new else "") + (("chart: " if spots[j].kind == "chart" else "") + new[j] if fixed and j in new else spots[j].row()) for j in near)


def _joined(fixes: List[tuple]) -> List[tuple]:
    """Corrections of neighbouring lines become one: half of a linked correction is false in both versions, and no judge can choose."""
    out: List[tuple] = []
    for new, first, wrong in sorted(fixes, key=lambda f: min(f[0])):
        near = next((k for k, o in enumerate(out) if any(abs(i - j) <= 3 for i in new for j in o[0])), None)
        if near is None:
            out.append((new, first, wrong))
        else:
            out[near] = ({**out[near][0], **new}, out[near][1], f"{out[near][2]}; {wrong}")
    return out


def correct(complete_json: Callable, second: Callable, scenes: List[dict], beats: List[dict], title: str, log: Callable[[str], None]) -> int:
    """Both models read the script; what one calls false the other has to confirm. Returns how many errors were put right."""
    return sum(_read(a, b, _spots(scenes, beats), title, log)[0] for a, b in ((complete_json, second), (second, complete_json)))


def _read(find: Callable, judge: Callable, spots: List[Spot], title: str, log: Callable[[str], None], note: str = "",
          proved: Optional[Dict[int, str]] = None, typeset: Callable = lambda texs: set(), known: str = "") -> Tuple[int, Set[int], bool]:
    """Put false statements right, in place: (how many errors, the lines called false but not put right, did the check run?).
    Any failure leaves the script as it was."""
    proved = proved or {}
    try:
        rows = "\n".join(f"{i}. {s.row()}" for i, s in enumerate(spots))
        reply = find(FIND.format(title=title, rows=rows) + (PROVED + "\n".join(f"line {i}: {why}" for i, why in proved.items()) if proved else "") + known + note, temperature=0.2)
        if not isinstance(reply, dict) or not isinstance(reply.get("errors"), list):
            raise ValueError("no usable answer")
        fixes, left, taken = [], set(), set()
        for e in reply["errors"]:
            new: Dict[int, str] = {}
            whole = True
            for x in e["edits"] if isinstance(e.get("edits"), list) else [e]:
                i, old, put = int(x["line"]), str(x.get("old") or "").strip(), " ".join(str(x.get("new") or "").split())
                if not 0 <= i < len(spots):
                    whole = False
                    continue
                was = new.get(i, spots[i].text())
                text = was.replace(old, put) if old and put and was.count(old) == 1 and len(put.split()) <= 2 * len(old.split()) + 8 else ""
                if not text or not spots[i].fits(text):
                    whole = False                                        # an error put right in half its lines is a new error
                    left.add(i)
                elif text != was:
                    new[i] = text
            if whole and new and not taken & set(new):                   # one change per line: each is judged on its own
                taken |= set(new)
                fixes.append((new, random.random() < 0.5, str(e.get("wrong", ""))[:80]))
            else:
                left |= set(new)
        if not fixes:
            log("[truth] no false statement found" if not left else f"[truth] {len(left)} line(s) called false, without a usable correction")
            return 0, left, True
        fixes = _joined(fixes)
        wrong_lines = algebra.false_lines([t for new, _, _ in fixes for i, x in new.items() if spots[i].kind == "tex" for t in (spots[i].text(), x)])
        pairs = "\n\n".join(f"PAIR {n}\nA:\n{_passage(spots, new, first)}\nB:\n{_passage(spots, new, not first)}" for n, (new, first, _) in enumerate(fixes))
        if wrong_lines:
            pairs += PROVED_IN_PAIR + "\n".join(dict.fromkeys(wrong_lines.values()))
        votes = []                       # two blind votes: a weak judge that agrees with everything would turn a true line false
        for ask, kw in ((judge, {"max_tokens": 6000}), (find, {})):
            votes.append({int(a["pair"]): a.get("true") for a in ask(JUDGE.format(pairs=pairs) + known, temperature=0.1, **kw)["answers"]})
        texs = [(n, i) for n, (new, _, _) in enumerate(fixes) for i in new if spots[i].kind == "tex"]
        new_texs = [fixes[n][0][i] for n, i in texs]
        broken = typeset(new_texs)
        still = {texs[k][0] for k in algebra.false_lines(new_texs)} | {n for (n, _), t in zip(texs, new_texs) if t in broken}      # a correction that is itself false
    except Exception as exc:
        log(f"[truth] the script could not be checked: {str(exc)[:100]}")
        return 0, set(), False
    done = 0
    for n, (new, first, wrong) in enumerate(fixes):
        agreed = all(v.get(n) == ("A" if first else "B") for v in votes) and n not in still
        shown = " // ".join(spots[i].text()[:120] + (f" -> {text[:120]}" if agreed else "") for i, text in new.items())
        log(f"[truth] {'corrected' if agreed else 'left, the second look disagreed'}: {wrong} | {shown[:700]}")
        if agreed:
            for i, text in new.items():
                spots[i].put(text)
            done += 1
        else:
            left |= set(new)
    return done, left, True


def before(complete_json: Callable, second: Callable, scenes: List[dict], beats: List[dict], title: str, log: Callable[[str], None],
           typeset: Callable = lambda texs: set(), solved: Sequence[dict] = ()) -> dict:
    """THE CHECK BEFORE THE VOICE: the finished script with its charts and formulas, read by two models and worked out by a computer algebra
    system. What stays false (proved so, or called so by both models) is left out: a shot fewer is better than a false one.
    Returns {"corrected": n, "cut": [headlines], "doubts": [text], "ran": bool}; "map" says where each shot went (None: left out)."""
    done, ran, called = 0, 0, []
    known = KNOWN + "\n".join(f"- {p['statement']} ANSWER: {p['answer']}" for p in solved) if solved else ""
    spots = _spots(scenes, beats)                # the same numbering all the way through
    for a, b in ((complete_json, second), (second, complete_json)):
        n, left, ok = _read(a, b, spots, title, log, proved=_proved(spots), typeset=typeset, known=known)
        done, ran = done + n, ran + ok
        called.append(left)
    near = lambda i, s: any(abs(i - j) <= 3 for j in s)                                     # noqa: E731
    proved = _proved(spots)
    bad = {i for i in called[0] if near(i, called[1])} | {i for i in called[1] if near(i, called[0])} | set(proved)
    if bad:
        n, left, _ = _read(complete_json, second, spots, title, log, AGAIN + "\n".join(f"line {i}" for i in sorted(bad)), proved, typeset, known)
        done += n
        if n:                                    # else nothing changed: what both called false stays false
            bad = {i for i in bad if near(i, left)} | set(_proved(spots))
    shots = {spots[i].shot for i in bad if spots[i].shot is not None}
    drop: Set[int] = set()
    for k in sorted(shots):
        run = {k}
        if scenes[k].get("kind") in ("derive", "steps"):                                    # a worked problem goes as a whole
            for step in (-1, 1):
                j = k + step
                while 0 <= j < len(scenes) and scenes[j].get("kind") in ("derive", "steps"):
                    run.add(j)
                    j += step
        if 0 not in run and len(scenes) - 1 not in run and len(drop | run) <= MOST * len(scenes):
            drop |= run
    doubts = [f"{scenes[k].get('headline', '')}: {str(scenes[k].get('narration', ''))[:160]}" for k in sorted(shots - drop)]
    doubts += [f"Short: {spots[i].text()[:160]}" for i in sorted(bad) if spots[i].shot is None]
    cut = [str(scenes[k].get("headline", "")) for k in sorted(drop)]
    where, kept = [], 0
    for k, sc in enumerate(scenes):
        where.append(None if k in drop else kept)
        kept += k not in drop
        if k in drop and k + 1 < len(scenes):                                               # a part that began on it begins on the next one
            for key in ("chapter", "partStart"):
                if sc.get(key) and not scenes[k + 1].get(key):
                    scenes[k + 1][key] = sc[key]
    scenes[:] = [sc for k, sc in enumerate(scenes) if k not in drop]
    log(f"[truth] check before the voice: {done} error(s) corrected, {len(cut)} shot(s) left out" + (f" ({'; '.join(cut)})" if cut else "")
        + f", {len(doubts)} doubt(s) for the owner" + ("" if ran == 2 else f"; only {ran} of 2 readers answered"))
    return {"corrected": done, "cut": cut, "doubts": doubts, "ran": ran == 2, "map": where}
