"""The 3D stories (vizlib "play", video/src/stage/acts.mjs): the pipeline writes who does what; the physics must be right."""
import os
import shutil
import subprocess

import pytest

from blogwriter import diagram, objects3d, vizlib

ROOT = os.path.join(os.path.dirname(__file__), "..")
CHECK = """
import {act, moment, spread} from "./video/src/stage/acts.mjs";
import assert from "assert";
const ball = (o) => ({person: false, x: 0, z: 0, y: 0, wide: 0.15, tall: 0.3, mass: 1, bounce: 0.7, grip: 0.02, air: 0, ...o});
const man = (o) => ({person: true, x: 0, z: 0, wide: 0.25, tall: 1.75, mass: 70, ...o});
const none = {what: -1, to: -1, power: 0};
let f = act([man({x: -2}), man({x: 2}), ball({x: -1.5})], [{...none, do: "throw", who: 0, what: 2, to: 1}], [0], 4, "park");
assert.equal(moment(f, 4)[2].by, 1, "a thrown ball is caught by the one it is thrown to");
const push = (mass) => Math.max(...act([man({x: -2}), ball({mass, wide: 0.4, tall: 0.8})], [{...none, do: "push", who: 0, what: 1, power: 4}], [0], 3, "park").map((s) => s[1].vx));
assert(push(20) > 1.5 * push(80), "the same push moves a heavier thing less");
f = act([ball({x: -2, mass: 2, grip: 0}), ball({mass: 1, grip: 0})], [{...none, do: "roll", who: 0, to: 1, power: 3}], [0], 3, "park");
const e = moment(f, 3);
assert(e[1].vx > e[0].vx && Math.abs(2 * e[0].vx + e[1].vx - 6) < 1e-6, "a collision keeps the momentum");
const fall = (place) => {
  const g = act([ball({y: 2}), ball({x: 1, y: 2, air: 5})], [{...none, do: "drop", who: 0}, {...none, do: "drop", who: 1}], [0, 0], 6, place);
  return [0, 1].map((i) => g.findIndex((s) => s[i].y <= 0) / 120);
};
const [earth, feather] = fall("park"), moon = fall("moon");
assert(Math.abs(earth - Math.sqrt(4 / 9.8)) < 0.02 && feather > 1.5 * earth, "on Earth the feather is slowed by the air");
assert(moon[0] === moon[1] && Math.abs(moon[0] - Math.sqrt(4 / 1.62)) < 0.02, "on the moon both land together");
f = act([man({x: -2}), man({x: 2})], [{...none, do: "walk", who: 0, to: 1}], [0], 5, "park");
assert(moment(f, 5)[0].x > 1 && moment(f, 5)[0].x < 1.4, "a walker stops in front of the other");
f = act([man({x: -2}), man({x: 2}), ball({x: 2.5})], [{...none, do: "talk", who: 0, to: 1}], [0], 2, "park");
assert(Math.cos(f[0][1].face) < -0.9, "the one spoken to faces the speaker, not the nearest thing");
f = act([ball({x: -3, y: 1, tall: 0.6, wide: 0.6}), ball({x: 0, y: 1, tall: 0.6, wide: 0.6}), ball({x: -4, y: 1, tall: 0.6, wide: 0.6})],
        [{...none, do: "join", who: 0, to: 1}, {...none, do: "join", who: 2, to: 1}], [0, 3], 7, "studio");
assert(Math.abs(moment(f, 3)[0].x + 1.24) < 0.03 && Math.abs(moment(f, 7)[2].x - 1.24) < 0.03, "joined things stand side by side, one on each side");
const near = spread([ball({wide: 0.5}), ball({x: 0.2, wide: 0.5}), ball({x: 0.1, y: 3}), ball({x: 9, flat: true, wide: 1}), ball({x: 9.3})]);
assert(near[1].x - near[0].x > 1.19 && near[2].x === 0.1 && near[4].x === 9.3, "things never stand inside each other, but may hang above or lie on a table");
f = act([man({x: -2}), ball({x: -1}), ball({x: 1, y: 0.8, holds: true})], [{...none, do: "give", who: 0, what: 1, to: 2}], [0], 6, "lab");
assert(Math.abs(moment(f, 6)[1].x - 1) < 0.02 && Math.abs(moment(f, 6)[1].y - 0.89) < 0.02, "a spoon given to a cup stays in it");
f = act([man({x: -4}), ball({x: 1, holds: 0.2, mass: 5, wide: 0.5, tall: 1}), ball({in: 1}), ball({x: 3, in: 1}), ball({x: -2})], [{...none, do: "push", who: 0, what: 1}, {...none, do: "join", who: 4, to: 1}], [0, 6], 9, "lab");
let q = moment(f, 5);
assert(q[1].x > 1.5 && q[2].x - q[1].x < -0.1 && Math.abs(q[2].y - q[1].y - 0.2) < 0.01 && q[3].x - q[1].x > 0.1, "what is in the cart from the start moves with it, side by side");
assert(Math.abs(moment(f, 9)[4].x - moment(f, 9)[1].x) < 0.01 && Math.abs(moment(f, 9)[4].y - 0.2) < 0.01, "a thing joins the others in the cart");
const scales = {person: false, x: 1, z: 0, y: 0, wide: 0.5, tall: 0.6, mass: 1200, bounce: 0, grip: 1, air: 0, flat: true, gauge: "load"};
const weigh = (mass) => moment(act([man({x: -2}), ball({x: -1, mass}), scales], [{...none, do: "give", who: 0, what: 1, to: 2}], [0], 6, "lab"), 6);
assert(Math.abs(weigh(1)[1].y - 0.6) < 0.01 && Math.abs(weigh(1)[1].x - 1) < 0.05, "a thing given to the scales rests on them");
assert(weigh(1)[2].reads > 0.05 && weigh(10)[2].reads > 3 * weigh(1)[2].reads, "the needle swings further for a heavier thing");
f = act([ball({gauge: "level"})], [{...none, do: "grow", who: 0}], [0], 3, "lab");
assert(moment(f, 3)[0].reads > 0.9 && moment(f, 3)[0].scale === 1, "a thermometer's reading rises, the thermometer does not grow");
f = act([ball({gauge: "heat"}), ball({x: 2, light: true})], [{...none, do: "grow", who: 0}, {...none, do: "send", who: 0, to: 1}], [0, 2], 5, "lab");
assert(moment(f, 5)[0].turn - moment(f, 4)[0].turn > 2.5 && moment(f, 2.5)[1].glow === 0 && moment(f, 5)[1].glow === 1, "heat speeds the particles; a lamp lights when the first packet arrives");
f = act([ball({x: 6, grip: 0, bounce: 0.5})], [{...none, do: "roll", who: 0, power: 8}], [0], 3, "lab");
assert(Math.max(...f.map((s) => s[0].x)) < 8.9 && moment(f, 3)[0].vx < 0, "a wall sends it back");
f = act([ball({x: -3, y: 1}), ball({x: 0, y: 1})], [{...none, do: "join", who: 0, to: 1}], [0], 4, "studio");
const steps = f.slice(1).map((s, k) => Math.abs(s[0].x - f[k][0].x)), top = Math.max(...steps);
assert(steps[0] < 0.2 * top && steps[steps.length - 1] < 0.01 * top, "a gliding thing starts and stops gently, never at full speed");
f = act([man({x: -2}), man({x: 2}), ball({x: -1.5, round: false})], [{...none, do: "throw", who: 0, what: 2, to: 1}], [0], 5, "park");
assert(Math.max(...f.map((s) => Math.abs(s[2].spin))) > 1 && Math.abs(Math.sin(moment(f, 5)[2].spin)) < 0.05, "a thrown thing turns over in the air and comes to rest on its base");
f = act([man({x: -2}), ball({x: -1, tall: 0.8, wide: 0.4, mass: 5})], [{...none, do: "lift", who: 0, what: 1}], [0], 4, "lab");
assert(moment(f, 4)[1].by === 0 && moment(f, 4)[1].y + 0.8 < 1.3 + 0.28 + 0.01, "a big thing is carried low, under the chin");
f = act([man({x: -2}), man({x: 2}), ball({x: -1.5}), ball({x: 0, tall: 1.6, wide: 0.3, mass: 30})], [{...none, do: "throw", who: 0, what: 2, to: 1}], [0], 5, "park");
assert.equal(moment(f, 5)[2].by, 1, "a ball is thrown over what stands between them, and caught");
f = act([man({x: 0}), man({x: 2}), man({x: -2})], [{...none, do: "talk", who: 0, to: 1}, {...none, do: "talk", who: 0, to: 2}], [0, 1], 3, "park");
const turn = f.slice(121).map((s, k) => Math.abs(s[0].face - f[120 + k][0].face));
assert(turn[0] < 0.2 * Math.max(...turn) && Math.abs(Math.cos(moment(f, 3)[0].face) + 1) < 0.01, "a person turns round smoothly and ends facing whoever they speak to");
const card = (o) => ball({is: "card", floats: true, y: 1.05, z: -1.4, wide: 0.42, tall: 0.45, mass: 0.2, ...o});
f = act([man({x: -2}), card({x: 1})], [{...none, do: "write", who: 0, what: 1}], [0], 6, "classroom");
q = moment(f, 6);
assert(f[0][1].scale === 0 && q[1].scale > 0.95 && Math.hypot(q[0].x - q[1].x, q[0].z - q[1].z) < 1 && -Math.sin(q[0].face) > 0, "a card appears as it is written, the writer beside it, face to the viewer");
f = act([man({x: -2}), ball({x: 1, holds: true, wide: 0.5}), ball({in: 1}), ball({in: 1}), ball({in: 1})], [{...none, do: "count", who: 0, what: 1}], [0], 3, "shop");
const counted = [0.3, 1, 1.7].map((t) => moment(f, t)[0].to);
assert(new Set(counted).size === 3 && counted.every((i) => i >= 2) && moment(f, 1.05)[counted[1]].glow > 0.5 && counted.map((i) => moment(f, 3)[i].x).every((x, j, a) => !j || x >= a[j - 1]),
       "each thing in the basket is pointed at and lights up as it is counted, left to right");
f = act([man({x: -2}), man({x: 2}), ball({x: -1})], [{...none, do: "lift", who: 0, what: 2}, {...none, do: "talk", who: 0, to: 1}], [0, 3], 6, "park");
assert(moment(f, 2.9)[2].by === 0 && moment(f, 3.3)[2].lay === 0 && moment(f, 6)[2].by === -1 && moment(f, 6)[2].y < 0.01 && Math.hypot(moment(f, 6)[2].x - moment(f, 6)[0].x, moment(f, 6)[2].z - moment(f, 6)[0].z) < 1.3,
       "what is held is set down in front of them before they do something else");
f = act([man({x: 0}), ball({x: 0.3, z: -2.5})], [{...none, do: "point", who: 0, to: 1}], [0], 3, "park");
assert(-Math.sin(f[0][0].face) > 0 && -Math.sin(moment(f, 3)[0].face) > 0.3 && Math.cos(moment(f, 3)[0].face) > 0.5, "pointing at what is behind them, they open up to the viewer instead of turning their back");
f = act([man({x: -2}), card({x: -1, y: 1.95}), ball({x: 1.5, wide: 0.3, tall: 0.6})], [{...none, do: "give", who: 0, what: 1, to: 2}], [0], 7, "classroom");
assert(Math.abs(moment(f, 7)[1].x - 1.5) < 0.05 && Math.abs(moment(f, 7)[1].y - 0.72) < 0.03 && moment(f, 7)[1].by === -1, "a word card is carried over and hangs just over what it names");
"""


def play(cast, beats, **kw):
    el, why = {"type": "play"}, []
    bad = vizlib.fill(el, {"cast": cast, "beats": beats, **kw}, "", lambda *a: True, why)
    return el, bad, why


def test_the_story_physics():
    node = shutil.which("node") or shutil.which("node.exe")
    if not node:
        pytest.skip("node is not installed")
    r = subprocess.run([node, "--input-type=module", "-e", CHECK], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_names_become_cast_numbers_and_impossible_beats_are_left_out():
    el, bad, why = play([{"name": "Asha", "is": "woman"}, {"name": "ball", "is": "ball", "x": 2}],
                        [{"do": "throw", "who": "asha", "what": "Ball"}, {"do": "walk", "who": "ball"}, {"do": "push", "who": "Asha"},
                         {"do": "send", "who": "ball"}, {"do": "glow", "who": "nobody"}])
    assert not bad and [(b["do"], b["who"], b["what"], b["to"]) for b in el["beats"]] == [("throw", 0, 1, -1)] and len(why) == 4
    assert el["cast"][0]["person"] == "f1" and el["cast"][1]["mass"] == 0.5 and el["cast"][1]["parts"]
    el = play([{"name": "Asha", "is": "woman"}, {"name": "robot", "is": "robot"}, {"name": "ball", "is": "ball"}],
              [{"do": "lift", "who": "robot", "what": "ball"}, {"do": "throw", "who": "Asha", "what": "ball", "to": "ball"}])[0]
    assert [(b["who"], b["what"], b["to"]) for b in el["beats"]] == [(2, -1, -1), (0, 2, -1)]      # slips put right
    el = play([{"name": "Asha", "is": "woman"}, {"name": "salt packet", "is": "box"}, {"name": "scales", "is": "scales"}, {"name": "kg card", "is": "card"}],
              [{"do": "drop", "who": "Asha", "what": "salt packet", "to": "scales"}, {"do": "appear", "who": "kg card"}])[0]
    assert el["cast"][3]["name"] == "kg" and [(b["do"], b["who"], b["to"]) for b in el["beats"]] == [("give", 0, 2), ("appear", 3, -1)]
    assert play([{"name": "a", "is": "box"}, {"name": "A", "is": "ball"}], [{"do": "glow", "who": "a"}])[1]      # two of one name


def test_small_things_stand_on_a_plinth_and_only_what_floats_floats():
    el = play([{"name": "lamp", "is": "lamp", "x": 2, "up": 2}, {"name": "sun", "is": "sun", "x": -2, "up": 3}, {"name": "robot", "is": "robot", "up": 2},
               {"name": "ball", "is": "ball", "x": 4, "up": 2}], [{"do": "glow", "who": "lamp"}, {"do": "drop", "who": "ball"}])[0]
    assert [(c["y"], bool(c.get("stand"))) for c in el["cast"]] == [(vizlib.STAND, True), (3, False), (0, False), (2, False)]
    assert play([{"name": "volcano", "is": "volcano"}], [{"do": "glow", "who": "volcano"}])[1]


def test_every_prop_builds_and_every_action_belongs_to_someone():
    for name, prop in objects3d.PROPS.items():
        model, why = {"type": "model3d"}, []
        assert not vizlib.fill(model, {"parts": prop["parts"](), "view": "still"}, "", lambda *a: True, why) and not why, (name, why)
        assert prop["tall"] > 0 and prop["mass"] > 0
    src = open(os.path.join(ROOT, "video", "src", "stage", "places.js"), encoding="utf-8").read()
    assert all(f"\n  {p}: " in src or f'\n  "{p}": ' in src for p in vizlib.PLAY_PLACES)


def test_story_beats_start_on_their_words():
    d = {"elements": [{"type": "play", "on": "", "beats": [{"do": "push", "when": "pushes"}, {"do": "think", "when": ""}]}]}
    el = diagram.timed(d, [(0.0, 0.5, "Ravi"), (1.0, 1.5, "pushes")], 300, 30, 10)["elements"][0]
    assert [b["at"] for b in el["beats"]] == [40, None]


def test_a_thing_is_moved_by_the_person_in_the_scene():
    """Things gliding about by themselves while people stand by looked lifeless (2026-12-27): a person picks them up instead."""
    cast = [{"name": "Asha", "is": "woman", "x": -2}, {"name": "apple", "is": "apple", "x": 0}, {"name": "basket", "is": "basket", "x": 2},
            {"name": "x", "is": "card", "x": 3}, {"name": "y", "is": "card", "x": 4}]
    el, bad, why = play(cast, [{"do": "join", "who": "apple", "to": "basket"}, {"do": "drop", "who": "apple"}, {"do": "join", "who": "x", "to": "y"},
                               {"do": "join", "who": "x", "to": "basket"}])
    assert not bad and [(b["do"], b["who"], b["what"], b["to"]) for b in el["beats"]] == [("give", 0, 1, 2), ("drop", 0, 1, -1), ("join", 3, -1, 4), ("give", 0, 3, 2)]
    el = play(cast[1:3], [{"do": "join", "who": "apple", "to": "basket"}])[0]      # nobody there: it still moves by itself
    assert [(b["do"], b["who"]) for b in el["beats"]] == [("join", 0)]


def test_what_the_viewer_reads_matches_what_they_see():
    """Bugs seen in the 3D stories of "Maths: sets" (2026-12-27): CamelCase tags, a box called "basket", a shelf that was a table, robes beside
    a shirt, chocolate in yellow paint, cards far off to one side."""
    el, bad, why = play([{"name": "Asha", "is": "woman"}, {"name": "RosterCard", "is": "card", "x": 6}, {"name": "box", "is": "basket", "x": 1},
                         {"name": "Dark", "is": "ball", "x": -1, "color": "dark chocolate"}, {"name": "lamp", "is": "lamp", "x": 2, "color": "red"}, {"name": "ball", "is": "red ball", "x": 3}],
                        [{"do": "write", "who": "Asha", "what": "RosterCard"}, {"do": "give", "who": "Asha", "what": "Dark", "to": "box"}, {"do": "glow", "who": "lamp"}])
    assert not bad, why
    c = el["cast"]
    assert c[1]["name"] == "Roster" and c[1]["y"] == 1.05 and c[1]["x"] == 3.8 and c[2]["is"] == "basket" and c[5]["is"] == "red ball"
    tints = {p["material"]: p.get("tint") for p in c[3]["parts"]}
    assert tints["yellow paint"] == vizlib.COLORS["dark chocolate"] and tints["black plastic"] is None and c[4]["color"] == vizlib.COLORS["red"]
    assert play([{"name": "Ben", "is": "man"}, {"name": "box", "is": "box"}], [{"do": "lift", "who": "Ben", "what": "box"}])[0]["cast"][1]["is"] == "box"
    for name, is_ in (("chocolates", "box"), ("Shelf", "table")):
        el, bad, why = play([{"name": "Ben", "is": "man"}, {"name": name, "is": is_, "x": 2}], [{"do": "point", "who": "Ben", "to": name}])
        assert bad and any("cannot be a" in w for w in why), (name, why)
    robes = lambda people, place: [x.get("wear") for x in play([{"name": n, "is": i, "x": k * 2} for k, (n, i) in enumerate(people)], [{"do": "talk", "who": people[0][0]}], place=place)[0]["cast"]]
    assert robes([("Bolzano", "sage"), ("Cantor", "man in shirt")], "palace") == [None, None] and robes([("Rama", "prince")], "forest") == ["prince"]
    assert robes([("Rama", "prince")], "classroom") == [None]
    assert play([{"name": "Asha", "is": "woman"}], [{"do": "write", "who": "Asha"}])[1]      # writing needs something to write


def test_no_sticker_over_a_3d_story():
    from blogwriter import video
    story = {"diagram": {"elements": [{"type": "play"}]}}
    scenes = [{"tone": "deadpan", "react": "lol", "narration": "So. That happened.", **story}]
    assert video.punchlines([{"frames": 300, **story}], scenes, {}, [0]) == []


def test_a_card_prints_its_word_not_the_word_card():
    """"Card null" was printed on a card (Maths: sets, 2026-12-27)."""
    el, bad, why = play([{"name": "Asha", "is": "woman"}, {"name": "Card null", "is": "card", "x": 1}, {"name": "Sign U", "is": "card", "x": 2}],
                        [{"do": "write", "who": "Asha", "what": "Card null"}])
    assert not bad, why
    assert [c["name"] for c in el["cast"] if c["is"] == "card"] == ["null", "U"]


def test_nothing_is_put_on_a_card_that_hangs_in_the_air():
    """A bottle hovered beside a label card (Maths: sets, 2026-12-27)."""
    el, bad, why = play([{"name": "Asha", "is": "woman"}, {"name": "bottle", "is": "bottle", "x": 1}, {"name": "Outside", "is": "card", "x": 2}],
                        [{"do": "give", "who": "Asha", "what": "bottle", "to": "Outside"}])
    assert any("a card hangs in the air" in w for w in why), why


def test_the_writers_mood_and_effects_reach_the_renderer_as_known_words():
    el, bad, why = play([{"name": "Asha", "is": "woman"}, {"name": "Ben", "is": "man", "x": 2}], [{"do": "talk", "who": "Asha", "to": "Ben"}],
                        mood="night", fx="Fireflies, bloom and sparkles; mist reflections ripples")
    assert not bad, why
    assert el["mood"] == "night" and el["fx"] == ["fireflies", "bloom", "sparkle", "mist", "reflections", "ripples"]      # plurals and unknown words mended


def test_a_bottle_called_honey_is_a_honey_bottle_not_a_refused_story():
    """20 of 24 refused stories in "Maths: sets" (2026-12-29) were a bottle or basket called by what it holds."""
    el, bad, why = play([{"name": "Asha", "is": "woman"}, {"name": "honey", "is": "bottle", "x": 1.5}, {"name": "Set A", "is": "basket", "x": 3}],
                        [{"do": "give", "who": "Asha", "what": "honey", "to": "Set A"}])
    assert not bad, why
    assert [c["name"] for c in el["cast"][1:]] == ["honey bottle", "Set A basket"] and el["beats"][0]["what"] == 1 and el["beats"][0]["to"] == 2
