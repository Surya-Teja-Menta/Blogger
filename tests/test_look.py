"""The look before the render, the repair job of the same run, and the chart of a 3D story."""
import json
import os

import pytest

from blogwriter import director, patch, rehearse, truth, video, vizlib, watch
from blogwriter.config import Settings

BOX = {"type": "play", "x": 0, "y": 0, "w": 100, "h": 100}
FLIPS = {"place": "studio", "rule": "", "cast": [{"name": "Asha", "is": "woman"}, {"name": "coin", "is": "coin", "x": 1.2},
         {"name": "Heads in two flips", "is": "chart", "x": 4, "bars": [{"name": "none", "value": 1}, ["one", 2], {"label": "two", "height": 1}]}],
         "beats": [{"do": "toss", "who": "Asha", "what": "coin", "say": "She tosses", "when": "tosses"}, {"do": "grow", "who": "Heads in two flips", "say": "One head is likeliest", "when": "bars"}]}
SAID = "Asha tosses her coin up and catches it, twice, again and again, and writes down the heads. Now look at the bars: none, one or two heads, and one is the likeliest."


def filled(play):
    el, why = dict(BOX), []
    return el, vizlib.fill(el, json.loads(json.dumps(play)), SAID, lambda *a: True, why), why


def test_a_chart_keeps_its_values_and_a_corrected_one_is_written_back():
    el, bad, why = filled(FLIPS)
    assert not bad, why
    assert el["cast"][2]["items"] == [{"text": "none", "value": 1}, {"text": "one", "value": 2}, {"text": "two", "value": 1}] and "items" not in el["cast"][0]
    assert "bars" not in el["raw"]["cast"][0] and el["raw"]["cast"][2]["bars"][1] == {"name": "one", "value": 2}
    spot = next(s for s in truth._spots([{"narration": SAID, "diagram": {"elements": [el]}}], []) if s.kind == "chart")
    spot.put("none = 1; one = 3; two = 1")
    assert vizlib.as_written(el)["cast"][2]["bars"][1] == {"name": "one", "value": 3}


@pytest.mark.parametrize("bars", [["a", "b"], {"a": 1}, {"a": 0, "b": 0}, {"a": -1, "b": 2}])
def test_a_chart_without_true_bars_is_refused(bars):
    play = json.loads(json.dumps(FLIPS))
    play["cast"][2].update(bars=bars)
    assert filled(play)[1] and "chart" in filled(play)[2][-1]


def test_the_rehearsal_says_what_the_chart_shows():
    el, _, _ = filled(FLIPS)
    facts = rehearse.story(el, SAID)["facts"]
    if rehearse.off:
        pytest.skip(rehearse.off)
    assert any("none = 1, one = 2, two = 1" in f for f in facts), facts


def test_everyday_names_of_the_same_object_are_true_names():
    assert director._true_name("timer", "clock") and director._true_name("shop counter", "table") and director._true_name("pizza", "pizza")
    assert not director._true_name("mars", "wheel") and not director._true_name("counter", "clock")


def test_a_gesture_that_cuts_an_action_short_is_left_out(monkeypatch):
    monkeypatch.setattr(rehearse, "settle", lambda el, at, total: {"facts": [], "faults": [{"kind": "late", "beat": 0, "what": "late"}] if len(el["beats"]) == 3 else []})
    el = {"beats": [{"do": "give"}, {"do": "think"}, {"do": "lift"}], "raw": {"beats": [1, 2, 3]}}
    assert rehearse.story(el, "a b c") == {"facts": [], "faults": []} and [b["do"] for b in el["beats"]] == ["give", "lift"] and el["raw"]["beats"] == [1, 3]


class Bucket:
    def __init__(self):
        self.kept = {}

    def put_object(self, Bucket, Key, Body, **kw):
        self.kept[Key] = Body


def test_repairs_go_to_the_repair_job_of_the_same_run(monkeypatch, tmp_path):
    bucket, out = Bucket(), tmp_path / "out"
    monkeypatch.setattr(watch.storage, "_client", lambda s: bucket)
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    assert watch.send_repairs(Settings(), [{"shot": 3, "fault": "wrong"}], "2026_x", print)
    assert json.loads(bucket.kept["videos/2026_x/repairs.json"]) == [{"shot": 3, "fault": "wrong"}] and out.read_text() == "repair=true\n"
    monkeypatch.delenv("GITHUB_OUTPUT")
    assert not watch.send_repairs(Settings(), [], "2026_x", print)
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows")
    make, fix = (open(os.path.join(here, n), encoding="utf-8").read() for n in ("make.yml", "fix-video.yml"))
    assert "uses: ./.github/workflows/fix-video.yml" in make and "edits: checked" in make and "workflow_call:" in fix


def test_every_shot_is_read_and_put_right_before_the_render(monkeypatch, tmp_path):
    """Shot 2 has a wrong word (corrected), shot 3 a wrong picture that stays wrong (its picture goes), shot 1 is fine."""
    maker, logs, rounds = video.VideoMaker.__new__(video.VideoMaker), [], []
    maker.s, maker.log = Settings(), logs.append
    scenes = [{"kind": "list", "headline": h, "narration": "Words are spoken here.", "diagram": None} for h in ("Fine", "Total 42", "Curve")]
    scenes[2]["diagram"] = {"elements": [{"type": "label", "text": "peak 1.0"}]}
    views = [{**s, "frames": 90} for s in scenes]

    def stills(shots, job):
        rounds.append([k for k, _, _ in shots])
        for k, _, _ in shots:
            (tmp_path / f"{k}.jpg").write_bytes(b"x")
        return {k: str(tmp_path / f"{k}.jpg") for k, _, _ in shots}

    def look(s, path, rows, title, log, drawn=None):
        wrong = [i for i in drawn if i == 2 or (i == 1 and views[1]["headline"] == "Total 42")]
        return {"faults": [{"shot": i + 1, "what": "false"} for i in wrong if scenes[i].get("diagram") or i == 1], "seen": len(drawn)}
    maker.stills = stills
    maker.second_json = lambda prompt, **kw: {"replace": {"Total 42": "Total 4"}} if "Total 42" in prompt else {"cut": True}
    monkeypatch.setattr(watch, "look", look)
    monkeypatch.setattr(video, "gemini_json", lambda *a, **kw: None)
    maker.look_first(scenes, views, {}, {}, str(tmp_path), "T")
    assert rounds[0] == ["see0", "see1", "see2"] and rounds[1] == ["see1", "see2"] and len(rounds) == 2
    assert views[1]["headline"] == scenes[1]["headline"] == "Total 4"
    assert "diagram" not in scenes[2] and views[2]["diagram"] is None and views[2]["graphic"]["type"] == "kinetic"
    assert "2 shot(s) put right" in logs[-1] and patch.cure
