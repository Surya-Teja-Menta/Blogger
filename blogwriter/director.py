"""The 3D director: once a script is written, the lesson's core ideas are turned into 3D stories before anything else is
drawn. It works through the script part by part and turns the ideas that are clearer when SEEN happening (only where a story
is needed, no share to reach) into scenes that ACT the idea OUT: one to four lines in a row make one scene, written as a "play" (vizlib): a place, a cast and actions, with the narration of
those lines rewritten to walk through the example while it happens. The other shots get their diagrams as before."""
import json
import re
from typing import Callable, Dict, List, Optional

from . import diagram, objects3d, plainwords, vizlib
from .writer import strip_site_credits

LINES = 4                              # narration lines one scene may cover
LOW, HIGH = 25, 65                     # words spoken over one scene (10 to 27 seconds)
SAME_PLACE = 3                         # scenes per place for every 60 lines of script, unless nothing else works
LOOKS = 3                              # judgements of each scene by another model: two corrections, then a false one is left out
NARROW = 0.6                           # a Short is tall: its cast stands this much closer together
ROUNDS = 3                             # requests per stretch of script: the first, then again only for scenes the checks refused
ORDER = re.compile(r"(show|demonstrate|illustrate|depict|explain|visuali[sz]e|combine)\b", re.I)
STRETCH = 13                           # script lines per request: a few scenes at a time are written with care
BOXES = vizlib.BOXES
_true_name = vizlib.true_name


DONE_BY = [(re.compile(r"\b(writ(e|es|ing|ten)|wrote)\b"), ("write",)), (re.compile(r"\bcount(s|ed|ing)?\b"), ("count",)),
           (re.compile(r"\b(sort|arrange|stack)(s|ed|ing)?\b|\bputs? (it|them|\w+) (in|into|on)\b"), ("give", "join", "drop"))]      # said, so it must be seen
IDLE = {"point", "talk", "think", "cheer", "worry", "glow", "appear"}      # a scene of nothing but these shows labels, not an idea
SKIP = {"hook", "derive", "graph", "surface", "check", "plot"}       # shots that must stay what they are

PROMPT = """You direct the 3D scenes of an animated lesson: "{title}". Viewers complain when a lesson only talks and shows labels:
they want to SEE each idea happen, with real objects and people, in an example that truly fits it.

The script, line by line (number | part starts here | line):
{lines}

The lesson's running example: {example}
Come back to it in every scene where it can truly PROVE the idea, with the same people (same name, same kind of person) and things, so that the viewer follows
one story and not a new comparison each time; only an idea it cannot prove gets another example.

Act out as "play" scenes ONLY the ideas a viewer understands much better by SEEING them happen; at most {n} scenes here, and fewer, even none,
is right when these lines are definitions, formulas, lists or reasoning that a diagram shows as well. Main ideas first. You also rewrite the words of those lines, because a narrator who only describes gives nothing to show: "narration" walks
the viewer through the example WHILE it happens. The viewer meets this for the first time: simple words, but never less depth than the lines have. Rules:
- Each core concept gets its own scene (for units of measurement: a length really measured, a mass really weighed, a time really
  counted, a current lighting a lamp, a drink really heated). For an idea too small, too big or too abstract to see, find the everyday thing
  that behaves the same way (a dozen eggs for the mole, marbles in a jar for atoms, a queue of customers for a server), and say that it stands for it.
- A worked problem is a story too: its situation is acted out with the real things and its given values as cards; only the lines that read
  the formula or the arithmetic stay as they are. A mistake is acted out as well: the wrong way, what it leads to, then the right way.
- A line marked (formula ...) can be part of a scene too: that formula then hangs in the scene beside the action that shows what it means, from the word
  you name in "formulas": {{"line number": "a word of your narration, where it is explained"}}. The narration still explains every symbol the line explains.
- Leave out what a diagram shows as well: a definition, a bare list, a symbol, a link between two parts, a line marked (keep).
- "from" and "to": the one to {most} lines in a row the scene covers. Scenes never
  overlap, never use a line already used, never cross the start of a part, and never use a line marked (keep).
- "narration": {low} to {high} words replacing those lines: spoken, simple words, short sentences, the script's light humour. It names what
  is on screen and what happens to it ("Two boxes, one push each..."), then says the concept it proves. Now and then it asks
  the viewer to guess before the result is shown ("Which one lands first?"). It keeps every
  fact those lines teach that the example shows; a long constant is told by what it does, its digits are not read out; no new facts and no numbers the lines do not have. If a line is plainly wrong, say it right.
- The example must PROVE the idea, not decorate it: a test a viewer could do or has lived through. Cause, then effect; or a wrong way,
  then the right way; or small, then big. A label that appears next to an object proves nothing.
- One idea per scene. A line about something else stays out of "from" and "to".
- 3 to 5 beats, in the order the narration says things; every beat's "when" is a word copied from your narration, at the moment
  it is said. Something moves in every beat, and it is what the words say.
- A set, a list or a count is shown COMPLETE and right: all its members are in the cast (the odd numbers under ten are 1, 3, 5, 7 and 9), else choose a smaller one.
- In most scenes a PERSON does it with their hands: lifts, gives, drops, throws, pushes, walks the distance, writes a card, counts what is in a basket, reacts to the result.
  What the narration says someone does (writes, counts, sorts, stacks, puts in) is a beat, at that word.
- Things behave as in life: scales never shrink, a clock never flies, a thing is only what it is called (no moon named Mars, no box named
  "mountain"). Whatever the narration mentions as being there IS in the cast, from the list; what is not on the list is not mentioned.
- The place is where this really happens: cooking in the kitchen, a race on the sports track, shopping in the shop, repairs in the workshop,
  a patient with a doctor in the hospital, a chef in the kitchen. The studio only for what has no place of its own.
- "rule" is the lesson in one short plain sentence for the viewer ("Same mass everywhere, different weight"), never an instruction.
- A chance, a distribution, an average, a share, a count over groups or a curve is PROVED on a "chart": first the thing really happens with real objects (a coin is
  tossed, letters are sorted, pizzas are timed), then the chart grows and its bars show the true result for every outcome (all of them, worked out: two coin
  flips give 0, 1 and 2 heads the chances 0.25, 0.5, 0.25). A continuous value (a time, a length) gets a "smooth" chart: the curve with its area; a cumulative one climbs to 1. Without the chart such an idea is only people beside labels.
- Use the true object for each thing (a clock for time, scales for weighing, a thermometer for temperature). An abstract
  thing (a unit, a symbol, a variable, a class, a message) is a "card": its name is printed on it in 3D. Cards "join" to show
  things combining (a "m" card joins a "s" card to make speed), and "appear" for a result.
- A myth, an epic or history is told as it is told in its best-known traditional text, event by event: the people of that time (prince, princess, king, queen, warrior,
  sage), their things (bow, sword, arrow, crown, throne, chariot) and places (palace, forest, battlefield), nothing modern beside them. Those costumes are for
  nothing else: a mathematician or a scientist of the last 500 years is a man or a woman. What the text calls a wonder is
  said to be told so ("the poem says..."); hands, weights and falls still behave as in life. It is told with respect, never as a joke about a faith.
- Different light: each story's "mood" and "fx" fit ITS feeling and differ from the story before it; no mood except day is used for more than two stories
  (neon only for screens, networks and night-time technology, never for a classroom or a kitchen).
- Different scenes: never the same place twice in a row, no place more than {same} times in the whole video (so far: {places}); change the actions and what is at stake too.
- "say" is a full short sentence, max 9 words; numbers only when the narration says them.

The "play" and its fields:
{play}

Reply with JSON: [{{"from": line number, "to": line number, "idea": "the concept in 3 to 6 words", "narration": "...", "formulas": {{}}, "play": {{"place": ..., "rule": ..., "cast": [...],
"beats": [...]}}}}]"""

JUDGE = """You are a strict examiner and film critic. These 3D scenes were written by someone else for the lesson "{title}", as data: a place, a cast (each thing with
the name shown on it and the object it "is"), and beats (who does what, and the caption "say"):
{scenes}

For each scene:
- "false": is a statement in "narration", "say" or "rule" false by standard textbooks (a myth or an epic: against its best-known traditional text)? Work out every number yourself, and every set, list or count in full
  ("odd numbers under ten" shown as only 3, 5 and 7 is false: 1 and 9 are missing). Is a thing in the cast not what its name says, or does it do the opposite of the words?
  Do the words say something is there or happens that no thing in the cast and no beat shows ("he puts three items in the cart", and no item is in the cast)?
  "measured" is what the computed physics really does in the scene (masses, distances, speeds, times): words that say something else happens, or that it
  happens faster, slower, further or together when it does not, are false. The order of two falls, speeds or distances must be the measured one.
  The measured values themselves are computed and right for that place, and the viewer never sees them: never call a measured value wrong or missing.
  A "chart" shows its "bars" as names and relative heights, no numbers: right when the RATIOS are right, rounding is no error (0.16 or 0.17 for a sixth; counts 1, 2, 1 and chances 0.25, 0.5, 0.25 are the same picture);
  with "smooth" it is a real continuous curve through these heights with the filled area under it, never call it discrete. A chart that grows after the thing was really done proves the idea.
  A myth or an epic: a wonder of the traditional telling (a hero lifts what no man can) is not false when the words say that the story tells it so.
  Say what is false, in one sentence; "" when nothing is.
- "proves": with the sound off, does what HAPPENS show the idea? false when people only point, talk or walk beside labels, or when the things
  could be swapped for any others and nothing would change.
- "fix": one sentence on what should happen instead, "" when the scene is right and proves its idea.
Reply with JSON: {{"scenes": [{{"scene": number, "false": "...", "proves": true or false, "fix": "..."}}]}}"""

CHECK = """

You wrote these scenes for it:
{scenes}
{notes}

Now read them as a strict teacher and film director who has to put their name on them. For each scene ask: with the sound off, would a viewer
still see the idea proven? Is every statement (narration, say, rule) true? Is every object the true one, used as in real life? Is every thing
the words mention in the cast, and does the scene happen where it would in life? Would a ten-year-old get it? Does each
beat do exactly what its words say, at that word? Are actors 1.5 metres or more apart, and near what they use? Is there a person, or a
good reason for none? Rewrite every scene that fails with a better example; keep the good ones as they are. Reply with ALL the scenes in the same
JSON form, with the same "from" and "to"."""


def _tex(scene: dict) -> str:
    return " ".join(p["tex"] for p in scene.get("parts") or [] if p.get("tex")) if scene["kind"] == "equation" else ""


def _board(item: dict, scenes: List[dict], rows: range, old: str, text: str) -> List[dict]:
    """The formulas of the lines a scene covers, each with the word it appears on: the one the director named, else the word
    as far into the new narration as the formula's line was into the old one."""
    out, said, spoken = [], 0, text.split()
    words = [re.sub(r"[^\w'-]", "", w).lower() for w in spoken]
    named = item.get("formulas") if isinstance(item.get("formulas"), dict) else {}
    for i in rows:
        if _tex(scenes[i]):
            on = re.sub(r"[^\w'-]", "", str(named.get(str(i)) or "")).lower()
            out.append({"tex": _tex(scenes[i]), "when": on if on in words else words[min(len(words) - 1, said * len(words) // max(1, len(old.split())))]})
        said += len(str(scenes[i].get("narration", "")).split())
    return out


def _lines(scenes: List[dict], rows: range) -> str:
    return "\n".join(f"{i} | {'PART' if scenes[i].get('act') or scenes[i].get('chapter') else '-'} | "
                     f"{'(keep) ' if scenes[i]['kind'] in SKIP else f'(formula {_tex(scenes[i])}) ' if _tex(scenes[i]) else ''}{scenes[i].get('narration', '')}" for i in rows)


def _most(scenes: List[dict], made: Optional[int] = None) -> int:
    """How many stories one place may hold; once `made` stories exist, never more than a third of them (and never under 3), even in the last round."""
    most = SAME_PLACE * max(1, round(len(scenes) / 60))
    return most if made is None else min(most, max(3, -(-(made + 1) // 3)))


def _scene(item, scenes: List[dict], taken: set, places: List[str], verified: Callable, why: List[str], strict: bool = False) -> Optional[dict]:
    """One proposed scene, checked: {"from", "to", "diagram", "idea"} or None with the reason.
    strict: a beat that cannot work refuses the scene; else that beat is left out."""
    try:
        a, b = int(item["from"]), int(item["to"])
        play = json.loads(json.dumps(item["play"]))
        vizlib.label_untrue_names(play)
        cards = {str(c.get("name")) for c in play["cast"] if c.get("is") == "card"}
        for d, k in [(c, "name") for c in play["cast"]] + [(b, k) for b in play["beats"] for k in ("who", "what", "to", "with")]:      # "apple 2": a number nobody says
            if d.get(k) and str(d[k]) not in cards:
                d[k] = re.sub(r"(?<=[a-z])[ _]?([1-9])$", lambda m: " " + "ABCDEFGHI"[int(m[1]) - 1], str(d[k]))
        used = {str(b.get(k, "")).lower() for b in play["beats"] for k in ("who", "what", "to", "with")}      # a thing nobody touches only puzzles
        play["cast"] = [c for c in play["cast"] if c.get("is") in vizlib.PEOPLE or c.get("is") in ("table", "scales") or str(c.get("name", "")).lower() in used]
        cast = [(str(c.get("name", "")).lower(), str(c.get("is", "")).lower()) for c in play["cast"]]
    except (TypeError, KeyError, ValueError, AttributeError):
        why.append("a scene needs from, to and play")
        return None
    rows = range(a, b + 1)
    if not (0 < a <= b < len(scenes)) or len(rows) > LINES:
        why.append(f"lines {a}-{b}: one to {LINES} lines in a row, inside the script")
    elif any(i in taken or scenes[i]["kind"] in SKIP for i in rows):
        why.append(f"lines {a}-{b}: already used or marked (keep)")
    elif any(scenes[i].get("act") or scenes[i].get("chapter") for i in rows if i > a):
        why.append(f"lines {a}-{b}: a scene cannot cross the start of a part")
    elif places.count(str(play.get("place"))) >= _most(scenes, len(places)):
        why.append(f"lines {a}-{b}: the {play.get('place')} is used {places.count(str(play.get('place')))} times already; another place")
    elif any(is_ in ("box", "heavy box") and not BOXES.search(name) for name, is_ in cast):
        why.append(f"lines {a}-{b}: a box may only be a box or a parcel; use the true object from the list or another example")
    elif not all(_true_name(name, is_) for name, is_ in cast):
        why.append(f"lines {a}-{b}: a thing is only what it is called: " + ", ".join(f'"{name}" cannot be a {is_}' for name, is_ in cast if not _true_name(name, is_)) + "; put its true name in, take the true object from the list, or choose another example")
    else:
        old, text = " ".join(str(scenes[i].get("narration", "")).strip() for i in rows), plainwords.plainer(strip_site_credits(" ".join(str(item.get("narration") or "").split()), []))
        if not LOW <= len(text.split()) <= HIGH or not verified(text, old):
            why.append(f"lines {a}-{b}: the narration needs {LOW} to {HIGH} words and only numbers those lines have")
            return None
        problems: List[str] = []
        if ORDER.match(str(play.get("rule") or "")):          # "Show how mass..." is a note to the crew, not a caption
            play["rule"] = ""
        d = diagram.check({"elements": [{**play, "type": "play", "x": 0, "y": 0, "w": 100, "h": 100}]},
                          {"narration": text, "headline": scenes[a].get("headline", "")}, verified, lambda t: True, problems)
        el = d["elements"][0] if d else {}
        said = set(re.findall(r"[\w-]+", text.lower()))
        lost = [b["when"] for b in el.get("beats", []) if not set(re.findall(r"[\w-]+", str(b.get("when", "")).lower())) & said]
        if strict and d and all(b["do"] in IDLE for b in el["beats"]):
            why.append(f"lines {a}-{b}: nothing happens, people only point and talk; let someone DO the thing (put in, take out, drop, weigh, push, send) and show the result")
            return None
        if d and all(c.get("person") or c["is"] == "card" for c in el["cast"]):
            why.append(f"lines {a}-{b}: only people and cards; show the real thing it is about, or choose another idea")
            return None
        if len(lost) > 1:
            why.append(f"lines {a}-{b}: \"when\" words your narration does not say: {', '.join(map(str, lost))}")
            return None
        undone = [m[0] for rx, acts in DONE_BY for m in [rx.search(text.lower())] if m and not any(x["do"] in acts for x in el.get("beats", []))]
        if strict and d and undone:
            why.append(f"lines {a}-{b}: the narration says \"{undone[0]}\" but no beat does it; let someone do it on that word, or say what happens")
            return None
        if strict and problems:
            why.append(f"lines {a}-{b}: {'; '.join(problems[:3])}")
            return None
        if d and len(el["beats"]) > 1:
            return {"from": a, "to": b, "diagram": d, "text": text, "board": _board(item, scenes, rows, old, text), "item": item, "place": d["elements"][0]["place"], "idea": " ".join(str(item.get("idea", "")).split()[:6])}
        why.append(f"lines {a}-{b}: {'; '.join(problems[:3]) or 'too few beats that work'}")
    return None


def _judged(second: Callable, found: List[dict], ks: List[int], title: str, log: Callable[[str], None]) -> Dict[int, dict]:
    """What another AI model finds wrong with the scenes `ks`: {index: {"false": text, "note": text}}, the good ones left out."""
    try:
        shown = [{"scene": k, "idea": found[k]["idea"], "narration": found[k]["text"], "play": found[k]["diagram"]["elements"][0].get("raw") or found[k]["item"]["play"],
                  "measured": found[k]["diagram"]["elements"][0].get("facts") or []} for k in ks]
        reply = second(JUDGE.format(title=title, scenes=json.dumps(shown, ensure_ascii=False)), max_tokens=2500, temperature=0.1)
        bad = {}
        for v in reply["scenes"]:
            false = " ".join(str(v.get("false") or "").split())
            if int(v["scene"]) in ks and (false or v.get("proves") is False):
                bad[int(v["scene"])] = {"false": false, "note": f"{'FALSE: ' + false + '. ' if false else 'It only decorates the idea. '}{v.get('fix') or ''}"[:400]}
        return bad
    except Exception as exc:
        log(f"[3d] the scenes were not judged: {str(exc)[:100]}")
        return {}


def spread_moods(found: List[dict]) -> None:
    """The prompt asks for different light per story but models repeat 'neon': past a third of the stories (at least 2), a mood
    is swapped, from the latest story on, for the least used of the others. Day is never swapped."""
    els = [s["diagram"]["elements"][0] for s in sorted(found, key=lambda s: s["from"])]
    cap = max(2, -(-len(els) // 3))
    use = lambda m: sum(1 for e in els if e.get("mood", "day") == m)           # noqa: E731
    for e in reversed(els):
        m = e.get("mood", "day")
        if m != "day" and use(m) > cap:
            e["mood"] = min((x for x in vizlib.PLAY_MOODS if x not in (m, "neon")), key=use)


def direct(complete_json: Callable, second: Callable, scenes: List[dict], title: str, verified: Callable[[str, str], bool],
           log: Callable[[str], None], example: str = "") -> Dict[int, int]:
    """Turn the core ideas of `scenes` into 3D stories, in place: the lines of one story become one longer shot. Returns
    where each old shot went (old index -> new index), for whatever points at shots by number.
    second: another AI model, which judges the scenes; example: the situation that runs through the lesson."""
    words = lambda t: len(str(t).split())                                          # noqa: E731
    halves = [range(a, min(len(scenes), a + STRETCH)) for a in range(0, len(scenes), STRETCH)]
    if len(halves) > 1 and len(halves[-1]) < STRETCH // 2:
        halves[-2:] = [range(halves[-2].start, len(scenes))]
    found: List[dict] = []
    taken: set = set()

    def share(rows: range) -> float:
        """How much of what is said over these lines is now said over a 3D story."""
        told = sum(words(s["text"]) for s in found if s["from"] in rows)
        rest = sum(words(scenes[i].get("narration", "")) for i in rows if i not in taken)
        return told / max(1, told + rest)

    def places() -> List[str]:
        return [s["place"] for s in sorted(found, key=lambda s: s["from"])]

    whole = range(len(scenes))
    for rows in halves:                          # no share to reach: a story only where the model finds one is needed
        first, note, why = len(found), "", ["first"]
        for attempt in range(ROUNDS):            # what the checks refuse is asked for once more, with the reason
            left = [i for i in rows if i not in taken and scenes[i]["kind"] not in SKIP]
            if not left or not why:
                break
            want = max(1, round(len(left) / 2.6))
            ask = PROMPT.format(title=title, example=example or "choose one everyday situation and keep it", lines=_lines(scenes, rows), n=want, most=LINES, low=LOW, high=HIGH,
                                same=_most(scenes), places=", ".join(places()) or "none", play=vizlib.catalogue(["play"]))
            try:
                reply = complete_json(ask + note, max_tokens=8000, temperature=0.7)
            except Exception as exc:             # an upgrade: without it the shots get their diagrams as before
                log(f"[3d] no scenes directed for lines {rows.start}-{rows.stop - 1}: {str(exc)[:100]}")
                break
            why = []
            for item in reply if isinstance(reply, list) else [reply]:
                s = _scene(item, scenes, taken, places(), verified, why, strict=attempt < ROUNDS - 1)
                if s and s["from"] in rows:
                    found.append(s)
                    taken.update(range(s["from"], s["to"] + 1))
            if why:
                log(f"[3d] refused: {' | '.join(why[:4])[:400]}")
            note = (f"\n\nStill needed: more scenes for the other lines. Lines already used: {sorted(taken & set(rows))}. Your earlier scenes had these "
                    f"problems, avoid them:\n" + "\n".join(why[:6]))
        ks = list(range(first, len(found)))      # a second look: weak examples are replaced, a worse answer is not taken
        for look in range(LOOKS):
            bad = _judged(second, found, ks, title, log) if ks else {}
            for k, v in bad.items():
                log(f"[3d] {found[k]['idea'] or 'scene'}: {v['note'][:200]}")
            if look == LOOKS - 1:                # still false after its corrections: the lines get an ordinary picture
                for k in sorted((k for k, v in bad.items() if v["false"]), reverse=True):
                    log(f"[3d] left out, still false: {found[k]['idea']}")
                    taken.difference_update(range(found[k]["from"], found[k]["to"] + 1))
                    del found[k]
            ks = list(bad) if look else ks       # the first look goes over all of them, the next ones over what was refused
            if not ks or look == LOOKS - 1:
                break
            try:
                reply = complete_json(ask + CHECK.format(scenes=json.dumps([found[k]["item"] for k in ks], ensure_ascii=False), notes="".join(
                    f"\nA reviewer refused the scene from line {found[k]['from']}: {v['note']}" for k, v in bad.items())),
                                      max_tokens=8000, temperature=0.4)
            except Exception as exc:
                log(f"[3d] the second look failed: {str(exc)[:100]}")
                break
            for item in reply if isinstance(reply, list) else []:
                k = next((k for k in ks if isinstance(item, dict)
                          and (item.get("from"), item.get("to")) == (found[k]["from"], found[k]["to"])), None)
                if k is not None:
                    others = [s["place"] for n_, s in enumerate(found) if n_ != k]
                    found[k] = _scene(item, scenes, taken - set(range(found[k]["from"], found[k]["to"] + 1)), others, verified, [], strict=True) or found[k]
    spread_moods(found)
    part = share(whole)
    where, kept = {}, []
    starts = {s["from"]: s for s in found}
    for i, sc in enumerate(scenes):
        if i in taken and i not in starts:
            where[i] = len(kept) - 1
            continue
        where[i] = len(kept)
        kept.append(sc)
        if i in starts:
            s = starts[i]
            for key in ("graphic", "video", "footage", "subjects", "want", "picture", "parts"):
                sc.pop(key, None)
            if s["board"]:                       # kept on the shot: a scene corrected later gets it back (diagram.check)
                sc["board"] = s["diagram"]["elements"][0]["board"] = s["board"]
            sc.update(kind="diagram", narration=s["text"], diagram=s["diagram"], picture=f"a 3D story: {s['idea']}")
    scenes[:] = kept
    log(f"[3d] {len(found)} 3D scene(s) directed, {round(100 * part)}% of the spoken words: " + "; ".join(f"{s['idea'] or 'scene'} ({s['diagram']['elements'][0]['place']})"
                                                                 for s in sorted(found, key=lambda s: s["from"])))
    return where


SHORT_WORDS = (100, 145)              # a Short of 40 to 55 seconds: always more than 30, always under a minute
SHORT = """These are the finished 3D scenes of the lesson "{title}": number | what is said | what happens, action by action.
{scenes}

Write ONE vertical Short of 40 to 50 seconds that {job}. It is a 3D story from the first second to the last: 3 or 4 beats, and each beat replays one of these
scenes, all of its actions in their order, with NEW words. A viewer who has seen nothing else understands it, and wants to see the end:
- the first words stop the scroll: a question or a surprising result, at most 12 words, about what is seen at that moment; no greeting, no "in this video";
- then the idea itself, seen happening, in plain words; then why it works; the last beat answers the opening and says what to remember.
- "narration": 28 to 40 words per beat, 110 to 130 in all, simple spoken words, short sentences. It says what the action MEANS, in the order of the
  actions, as a storyteller would ("the note is gone, the ledger still knows"), never as stage directions: nobody "points", "glows", "thinks to" or "appears" in the
  words. It only mentions things that ARE in that scene. Only facts and numbers the scenes state; nothing false.
- "when": for each action of that scene, in order, the one word of your narration at which it happens, copied exactly.
- The beats make one story: the same people where possible, each beat follows from the one before. Never the same scene twice.{used}
Reply with JSON: {{"question": "the Short's title: a question people type into YouTube about this, at most 80 characters", "beats": [{{"scene": number, "narration": "...", "when": ["word", "..."]}}]}}"""
JOBS = ("explains the WHOLE topic in miniature: what it is, how it works and why it matters", "answers ONE question a curious person would type into YouTube search about this topic",
        "answers ONE question about the mistake or surprise most people meet in this topic")


def _short_beat(item, scenes: List[dict], verified: Callable, why: List[str]) -> Optional[dict]:
    """One beat of a Short: a scene of the lesson played again to other words, brought closer together for the tall frame."""
    try:
        i, text = int(item["scene"]), plainwords.plainer(strip_site_credits(" ".join(str(item["narration"]).split()), []))
        el = scenes[i]["diagram"]["elements"][0]
        play, when = vizlib.as_written(el), [str(w) for w in item.get("when") or []]
    except (TypeError, KeyError, ValueError, IndexError):
        why.append("each beat needs the number of a 3D scene, its narration and its when words")
        return None
    if not 20 <= len(text.split()) <= 50 or not verified(text, str(scenes[i].get("narration", ""))):
        why.append(f"scene {i}: 28 to 40 words, and only numbers that scene states")
        return None
    play["rule"] = ""                                             # the words are short enough: one caption at a time
    for b, w in zip(play["beats"], when + [""] * len(play["beats"])):
        b["when"] = w
    for c in play["cast"]:
        c["x"] = round(float(c.get("x") or 0) * NARROW, 2)
    d = diagram.check({"elements": [{**play, "type": "play", "x": 0, "y": 0, "w": 100, "h": 100}]}, {"narration": text, "headline": ""}, verified, lambda t: True, why)
    return {"scene": i, "narration": text, "diagram": d} if d else None


def shorts(complete_json: Callable, scenes: List[dict], title: str, verified: Callable[[str, str], bool], log: Callable[[str], None], n: int = 3) -> List[dict]:
    """The Shorts of a lesson as 3D stories: [{"title", "beats": [{"scene", "narration", "diagram"}]}]; fewer when the model's replies cannot be used."""
    told = {i: s["diagram"]["elements"][0] for i, s in enumerate(scenes)
            if i < len(scenes) - 1 and s.get("diagram") and s["diagram"]["elements"][0]["type"] == "play" and s["diagram"]["elements"][0].get("raw")}
    out: List[dict] = []
    if len(told) < 3:
        return out
    rows = "\n".join(f"{i} | {scenes[i]['narration']} | " + "; ".join(" ".join(filter(None, (b.get("who"), b["do"], b.get("what"), b.get("to") and "to " + b["to"]))) for b in el["raw"]["beats"])
                     for i, el in told.items())
    for job in JOBS[:n]:
        used = sorted({b["scene"] for s in out for b in s["beats"]})
        ask = SHORT.format(title=title, scenes=rows, job=job, used=f" Other Shorts of this lesson use the scenes {used} and answer: {'; '.join(s['title'] for s in out)}. Take another question, and other scenes where you can."
                           if out else "")
        note = ""
        for _ in range(3):
            why: List[str] = []
            try:
                reply = complete_json(ask + note, max_tokens=3000, temperature=0.7)
                beats = [b for b in (_short_beat(x, scenes, verified, why) for x in reply["beats"][:4]) if b]
                question = " ".join(str(reply.get("question") or title).split())[:90]
            except Exception as exc:
                log(f"[short] no usable reply: {str(exc)[:100]}")
                continue
            total = sum(len(b["narration"].split()) for b in beats)
            if len(beats) > 2 and len({b["scene"] for b in beats}) == len(beats) and SHORT_WORDS[0] <= total <= SHORT_WORDS[1]:
                out.append({"title": question, "beats": beats})
                log(f"[short] {question}: {len(beats)} 3D scenes, {total} words")
                break
            note = f"\n\nYour last version had {len(beats)} usable beats and {total} words ({'; '.join(why[:3]) or 'wrong length'}): write 3 or 4 beats, 110 to 130 words in all."
    return out
