"""The pipeline finds and mends its own faults: a story is acted out in numbers first (rehearse.py), what the last check finds is repaired once (watch.py, patch.py)."""
import os
import re
import shutil

import pytest

from blogwriter import diagram, patch, rehearse, vizlib, watch

SAY = "Asha takes the box and walks it over to Ben who is waiting for it, and then he looks at it for a long while and thinks about it"
needs_node = pytest.mark.skipif(not shutil.which("node") or not os.path.isdir(os.path.join(rehearse.VIDEO_APP, "node_modules", "esbuild")), reason="needs node and the renderer's packages")


def story(cast, beats, place="park"):
    why = []
    d = diagram.check({"elements": [{"type": "play", "x": 0, "y": 0, "w": 100, "h": 100, "place": place, "cast": cast, "beats": beats}]},
                      {"narration": SAY, "headline": ""}, lambda *a: True, lambda t: True, why)
    return d["elements"][0] if d else None, why


@needs_node
def test_what_cannot_be_is_refused_and_distances_are_put_right():
    el, why = story([{"name": "Asha", "is": "woman", "x": 0}, {"name": "car", "is": "car", "x": 2}], [{"do": "drop", "who": "Asha", "what": "car", "when": "takes"}])
    assert el is None and any("no person can drop" in w for w in why)
    el, why = story([{"name": "Asha", "is": "woman", "x": 0}, {"name": "car", "is": "car", "x": 2}], [{"do": "lift", "who": "Asha", "what": "car", "when": "takes"}])
    assert el and any("does not move" in f for f in el["facts"]), why
    bow = [{"name": "Rama", "is": "prince", "x": 0}, {"name": "bow", "is": "bow", "x": 2, "kg": 500}]
    assert any("only as a wonder" in f for f in story(bow, [{"do": "lift", "who": "Rama", "what": "bow", "power": 10, "when": "takes"}])[0]["facts"])
    far = [{"name": "Asha", "is": "woman", "x": -6}, {"name": "box", "is": "box", "x": -5}, {"name": "Ben", "is": "man", "x": 6}]
    el, why = story(far, [{"do": "give", "who": "Asha", "what": "box", "to": "Ben", "when": "takes"}, {"do": "think", "who": "Ben", "when": "looks"}])
    assert el and not why and any("in the hands of" in f for f in el["facts"])
    assert el["cast"][2]["x"] < 6 and el["raw"]["cast"][2]["x"] == el["cast"][2]["x"]          # moved closer, also in what the Shorts play again


@needs_node
def test_the_real_voice_is_rehearsed_too():
    el, _ = story([{"name": "Asha", "is": "woman", "x": -2}, {"name": "Ben", "is": "man", "x": 2}], [{"do": "walk", "who": "Asha", "to": "Ben", "when": "walks"}, {"do": "think", "who": "Ben", "when": "looks"}])
    el["at"], el["beats"][0]["at"], el["beats"][1]["at"] = 6, 10, 20                                # a third of a second to walk four metres
    assert [f["kind"] for f in rehearse.run(el, [0.13, 0.47], 6)["faults"]] == ["late"]
    assert rehearse.spoken(el, 200, 30)["faults"] == [] and el["cast"][1]["x"] < 2                  # they stand closer now


@needs_node
def test_two_things_let_go_together_are_timed():
    cast = [{"name": "Asha", "is": "woman", "x": 0}, {"name": "iron ball", "is": "bowling ball", "x": 1, "kg": 6}, {"name": "feather", "is": "feather", "x": -1}]
    lands = {}
    for place in ("park", "moon"):
        el, why = story(cast, [{"do": "drop", "who": "Asha", "what": "iron ball", "with": "feather", "when": "takes"}, {"do": "think", "who": "Asha", "when": "looks"}], place)
        assert el, why
        lands[place] = [float(re.search(r"lands at ([\d.]+)", f)[1]) for f in el["facts"] if "lands at" in f]
    assert lands["park"][1] - lands["park"][0] > 0.3 and abs(lands["moon"][1] - lands["moon"][0]) < 0.05      # air slows the feather; on the Moon there is none


@needs_node
def test_a_thing_snaps_in_two():
    el, why = story([{"name": "Rama", "is": "prince", "x": -2}, {"name": "bow", "is": "bow", "x": 0}], [{"do": "break", "who": "Rama", "what": "bow", "when": "takes"}, {"do": "cheer", "who": "Rama", "when": "looks"}], "palace")
    assert el and "breaks in two" in " ".join(el["facts"]), why


def test_a_rehearsal_that_cannot_run_says_so(monkeypatch):
    monkeypatch.setattr(rehearse, "off", "")
    monkeypatch.setattr(rehearse.shutil, "which", lambda n: None)
    el = {"cast": [], "beats": [], "place": "nowhere"}
    assert rehearse.run(el, [], 5) == {"facts": [], "faults": []} and rehearse.off


def test_old_stories_have_their_people_and_places():
    el = {"type": "play", "x": 0, "y": 0, "w": 100, "h": 100}
    assert not vizlib.fill(el, {"place": "palace", "cast": [{"name": "Rama", "is": "prince"}, {"name": "bow", "is": "bow", "x": 2}], "beats": [{"do": "lift", "who": "Rama", "what": "bow"}]}, "", lambda *a: True, [])
    assert el["cast"][0]["wear"] == "prince" and "wear" not in el["cast"][1]


def test_the_last_check_sends_its_faults_to_repair():
    faults = [{"shot": 0, "what": "doubt"}, {"shot": 3, "what": "not said", "sound": True}, {"shot": 5, "what": "7 is wrong"}, {"shot": 5, "what": "cut off"}]
    assert watch.repairs({"faults": faults}, 9) == [{"shot": 3, "respeak": True}, {"shot": 5, "fault": "7 is wrong Also: cut off"}]
    assert watch.repairs({}, 9) == []


def test_a_false_shot_is_corrected_or_goes():
    scene, edit = {"kind": "diagram", "headline": "Speed is 7", "narration": "The speed is five metres a second here."}, {"shot": 5, "fault": "it is 5"}
    cure = lambda reply: patch.cure(scene, dict(edit), lambda *a, **k: reply, lambda m: None)      # noqa: E731
    assert cure({"replace": {"is 7": "is 5"}}) == {"shot": 5, "replace": {"is 7": "is 5"}} and scene["headline"] == "Speed is 7"
    for useless in ({"replace": {"nowhere": "x"}}, {"narration": "word " * 40}, {"cut": True}, [], None):
        assert cure(useless) == {"shot": 5, "cut": True}
