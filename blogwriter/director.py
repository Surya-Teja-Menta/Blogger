"""The 3D director: once a script is written, the lesson's core ideas are turned into 3D stories before anything else is
drawn. It reads the whole script, picks the lines whose idea can be ACTED OUT (one to three lines in a row make one
scene), and writes each as a "play" (vizlib): a place, a cast and actions, with the narration of those lines rewritten to
walk through the example while it happens. The other shots
get their diagrams as before."""
import json
import re
from typing import Callable, Dict, List, Optional

from . import diagram, plainwords, vizlib
from .writer import strip_site_credits

MIN_SCENES, MAX_SCENES = 4, 8          # 3D scenes per video: each adds minutes to the render
LINES = 3                              # narration lines one scene may cover
LOW, HIGH = 25, 65                     # words spoken over one scene (10 to 27 seconds)
SAME_PLACE = 2                         # scenes per place in one video
ORDER = re.compile(r"(show|demonstrate|illustrate|depict|explain|visuali[sz]e|combine)\b", re.I)
HALF = 40                              # script lines per request
SKIP = {"hook", "equation", "derive", "graph", "surface", "check", "plot"}       # shots that must stay what they are

PROMPT = """You direct the 3D scenes of an animated lesson: "{title}". Viewers complain when a lesson only talks and shows labels:
they want to SEE each idea happen, with real objects and people, in an example that truly fits it.

The script, line by line (number | part starts here | line):
{lines}

Choose the {n} most important IDEAS of this script and act each one out as a "play". You also rewrite the words of those lines, because a
narrator who only describes gives nothing to show: "narration" walks the viewer through the example WHILE it happens. Rules:
- Cover the topic: each core concept the lesson teaches gets a scene before any side remark does (for units of measurement:
  a length really measured, a mass really weighed, a time really counted, a current lighting a lamp, a drink really heated).
  Ideas that can be seen or felt come first; one that could only be told with cards comes last.
- "from" and "to": the one to {most} lines in a row the scene covers. Scenes never
  overlap, never cross the start of a part, and never use a line marked (keep).
- "narration": {low} to {high} words replacing those lines: spoken, simple words, short sentences, the script's light humour. It names what
  is on screen and what happens to it ("Two boxes, one push each..."), then says the concept it proves. It keeps every
  fact those lines teach that the example shows; no new facts and no numbers the lines do not have. If a line is plainly wrong, say it right.
- The example must PROVE the idea, not decorate it: a test a viewer could do or has lived through. Cause, then effect; or a wrong way,
  then the right way; or small, then big. A label that appears next to an object proves nothing.
- One idea per scene. A line about something else stays out of "from" and "to".
- 3 to 5 beats, in the order the narration says things; every beat's "when" is a word copied from your narration, at the moment
  it is said. Something moves in every beat, and it is what the words say.
- In most scenes a PERSON does it with their hands: lifts, gives, drops, throws, pushes, walks the distance, reacts to the result.
- Things behave as in life: scales never shrink, a clock never flies, a thing is only what it is called (no moon named Mars).
- "rule" is the lesson in one short plain sentence for the viewer ("Same mass everywhere, different weight"), never an instruction.
- Use the true object for each thing (a clock for time, scales for weighing, a thermometer for temperature). An abstract
  thing (a unit, a symbol, a variable, a class, a message) is a "card": its name is printed on it in 3D. Cards "join" to show
  things combining (a "m" card joins a "s" card to make speed), and "appear" for a result.
- Different scenes: no place more than {same} times in the whole video (so far: {places}); change the people and the actions too.
- "say" is a full short sentence, max 9 words; numbers only when the narration says them.

The "play" and its fields:
{play}

Reply with JSON: [{{"from": line number, "to": line number, "idea": "the concept in 3 to 6 words", "narration": "...", "play": {{"place": ..., "rule": ..., "cast": [...],
"beats": [...]}}}}]"""

CHECK = """

You wrote these scenes for it:
{scenes}

Now read them as a strict teacher and film director who has to put their name on them. For each scene ask: with the sound off, would a viewer
still see the idea proven? Is every statement (narration, say, rule) true? Is every object the true one, used as in real life? Does each
beat do exactly what its words say, at that word? Are actors 1.5 metres or more apart, and near what they use? Is there a person, or a
good reason for none? Rewrite every scene that fails with a better example; keep the good ones as they are. Reply with ALL the scenes in the same
JSON form, with the same "from" and "to"."""


def _lines(scenes: List[dict], rows: range) -> str:
    return "\n".join(f"{i} | {'PART' if scenes[i].get('act') or scenes[i].get('chapter') else '-'} | "
                     f"{'(keep) ' if scenes[i]['kind'] in SKIP else ''}{scenes[i].get('narration', '')}" for i in rows)


def _scene(item, scenes: List[dict], taken: set, places: List[str], verified: Callable, why: List[str]) -> Optional[dict]:
    """One proposed scene, checked: {"from", "to", "diagram", "idea"} or None with the reason."""
    try:
        a, b = int(item["from"]), int(item["to"])
        play = dict(item["play"])
    except (TypeError, KeyError, ValueError):
        why.append("a scene needs from, to and play")
        return None
    rows = range(a, b + 1)
    if not (0 < a <= b < len(scenes)) or len(rows) > LINES:
        why.append(f"lines {a}-{b}: one to {LINES} lines in a row, inside the script")
    elif any(i in taken or scenes[i]["kind"] in SKIP for i in rows):
        why.append(f"lines {a}-{b}: already used or marked (keep)")
    elif any(scenes[i].get("act") or scenes[i].get("chapter") for i in rows if i > a):
        why.append(f"lines {a}-{b}: a scene cannot cross the start of a part")
    elif places.count(str(play.get("place"))) >= SAME_PLACE:
        why.append(f"lines {a}-{b}: the {play.get('place')} is used {SAME_PLACE} times already; another place")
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
        if d and all(c.get("person") or c["is"] == "card" for c in el["cast"]):
            why.append(f"lines {a}-{b}: only people and cards; show the real thing it is about, or choose another idea")
            return None
        if len(lost) > 1:
            why.append(f"lines {a}-{b}: \"when\" words your narration does not say: {', '.join(map(str, lost))}")
            return None
        if d and len(el["beats"]) > 1:
            return {"from": a, "to": b, "diagram": d, "text": text, "item": item, "place": d["elements"][0]["place"], "idea": " ".join(str(item.get("idea", "")).split()[:6])}
        why.append(f"lines {a}-{b}: {'; '.join(problems[:3]) or 'too few beats that work'}")
    return None


def direct(complete_json: Callable, scenes: List[dict], title: str, verified: Callable[[str, str], bool],
           log: Callable[[str], None]) -> Dict[int, int]:
    """Turn the core ideas of `scenes` into 3D stories, in place: the lines of one story become one longer shot. Returns
    where each old shot went (old index -> new index), for whatever points at shots by number."""
    n = max(MIN_SCENES, min(MAX_SCENES, round(len(scenes) / 8)))
    halves = [range(a, min(len(scenes), a + HALF)) for a in range(0, len(scenes), HALF)]
    if len(halves) > 1 and len(halves[-1]) < HALF // 4:
        halves[-2:] = [range(halves[-2].start, len(scenes))]
    found: List[dict] = []
    taken: set = set()
    for rows in halves:
        want = max(1, round(n * len(rows) / len(scenes)))
        note, first = "", len(found)
        for _ in range(2):                       # what the checks refuse is asked for once more, with the reason
            ask = PROMPT.format(title=title, lines=_lines(scenes, rows), n=want, most=LINES, low=LOW, high=HIGH,
                                same=SAME_PLACE, places=", ".join(s["place"] for s in found) or "none", play=vizlib.catalogue(["play"]))
            try:
                reply = complete_json(ask + note, max_tokens=8000, temperature=0.7)
            except Exception as exc:             # an upgrade: without it the shots get their diagrams as before
                log(f"[3d] no scenes directed for lines {rows.start}-{rows.stop - 1}: {str(exc)[:100]}")
                break
            why: List[str] = []
            for item in reply if isinstance(reply, list) else [reply]:
                s = _scene(item, scenes, taken, [f["place"] for f in found], verified, why) if want else None
                if s:
                    found.append(s)
                    taken.update(range(s["from"], s["to"] + 1))
                    want -= 1
            if why:
                log(f"[3d] refused: {' | '.join(why[:3])[:240]}")
            if not want:
                break
            note = (f"\n\nStill needed: {want} scene(s). Lines already used: {sorted(taken)}. Your earlier scenes had these problems, avoid "
                    f"them:\n" + "\n".join(why[:6]))
        if len(found) > first:                   # a second look: weak examples are replaced, a worse answer is not taken
            try:
                reply = complete_json(ask + CHECK.format(scenes=json.dumps([s["item"] for s in found[first:]], ensure_ascii=False)),
                                      max_tokens=8000, temperature=0.4)
            except Exception as exc:
                log(f"[3d] the second look failed: {str(exc)[:100]}")
                continue
            for item in reply if isinstance(reply, list) else []:
                k = next((k for k in range(first, len(found)) if isinstance(item, dict)
                          and (item.get("from"), item.get("to")) == (found[k]["from"], found[k]["to"])), None)
                if k is not None:
                    others = [s["place"] for n_, s in enumerate(found) if n_ != k]
                    found[k] = _scene(item, scenes, taken - set(range(found[k]["from"], found[k]["to"] + 1)), others, verified, []) or found[k]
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
            for key in ("graphic", "video", "footage", "subjects", "want", "picture"):
                sc.pop(key, None)
            sc.update(kind="diagram", narration=s["text"], diagram=s["diagram"], picture=f"a 3D story: {s['idea']}")
    scenes[:] = kept
    log(f"[3d] {len(found)} 3D scene(s) directed: " + "; ".join(f"{s['idea'] or 'scene'} ({s['diagram']['elements'][0]['place']})"
                                                                 for s in sorted(found, key=lambda s: s["from"])))
    return where
