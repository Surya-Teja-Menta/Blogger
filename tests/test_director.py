"""The 3D director (blogwriter/director.py): core ideas become 3D stories, several lines may share one, and everything that
points at shots by number still points at the right one."""
from blogwriter import diagram, director, vizlib

STORY = {"place": "lab", "cast": [{"name": "Asha", "is": "woman", "x": -2}, {"name": "scales", "is": "scales", "x": 1}, {"name": "weight", "is": "weight", "x": -1.4}],
         "beats": [{"do": "lift", "who": "Asha", "what": "weight", "when": "apples"}, {"do": "give", "who": "Asha", "what": "weight", "to": "scales", "when": "scales"}]}


SAID = ("Asha lifts the apples off the table and holds them for a moment. Heavy, but how heavy? She gives them to the scales, and the "
        "needle swings round to the answer.")


def FINE(prompt, **kw):                                   # the other model has nothing against any scene
    return {"scenes": []}


def script():
    line = "She lifts the apples and puts them down on the scales to weigh them"
    out = [{"kind": "diagram", "headline": f"h{i}", "narration": f"{line} {'again ' * (i % 3)}".strip()} for i in range(12)]
    out[0]["kind"], out[5]["kind"], out[8]["act"] = "hook", "derive", "Next part"
    return out


def test_lines_become_one_scene_and_shot_numbers_are_mapped():
    asked = []

    def reply(prompt, **kw):
        asked.append(prompt)
        if len(asked) == 1:
            return [{"from": 1, "to": 3, "idea": "weighing", "narration": SAID, "play": {**STORY, "rule": "Show how scales work"}},
                    {"from": 4, "to": 5, "play": STORY}, {"from": 7, "to": 8, "play": STORY}, {"from": 9, "to": 10, "narration": "Too short.", "play": STORY}]
        if len(asked) == 2:
            return [{"from": 9, "to": 10, "idea": "more", "narration": SAID, "play": STORY}]
    scenes, logs = script(), []
    before = [s["narration"] for s in scenes]
    where = director.direct(reply, FINE, scenes, "Units", lambda a, b: True, logs.append)
    assert len(scenes) == 9 and where[1] == where[2] == where[3] == 1 and where[4] == 2 and where[11] == 8
    assert scenes[1]["narration"] == SAID and scenes[1]["diagram"]["elements"][0]["rule"] == "" and scenes[1]["diagram"]["elements"][0]["type"] == "play"
    assert [s["narration"] for s in scenes] == [before[0], SAID, *before[4:9], SAID, before[11]]      # other lines untouched
    assert "marked (keep)" in asked[1] and "start of a part" in asked[1] and "(keep)" in asked[0]
    assert sum("Reply with ALL the scenes" not in a for a in asked) == 2      # asked again only for what was refused; no share to reach
    assert "3D scene(s) directed, " in logs[-1] and "Lines already used: [1, 2, 3]" in asked[1]


def test_scenes_of_cards_only_and_words_never_said_are_refused():
    cards = {"place": "lab", "cast": [{"name": "Asha", "is": "woman"}, {"name": "m", "is": "card", "x": 2}],
             "beats": [{"do": "point", "who": "Asha", "to": "m", "when": "Asha"}, {"do": "glow", "who": "m", "when": "answer"}]}
    unsaid = {**STORY, "beats": [{**b, "when": "nowhere"} for b in STORY["beats"]]}
    for play, reason in ((cards, "only people and cards"), (unsaid, "does not say")):
        why = []
        assert director._scene({"from": 1, "to": 2, "narration": SAID, "play": play}, script(), set(), [], lambda a, b: True, why) is None
        assert reason in why[0]


def test_objects_that_are_not_what_they_are_called_are_refused():
    peak = {**STORY, "cast": STORY["cast"] + [{"name": "mountain peak", "is": "box", "x": 4}], "beats": STORY["beats"] + [{"do": "point", "who": "Asha", "to": "mountain peak", "when": "needle"}]}
    ghost = {**STORY, "cast": STORY["cast"] + [{"name": "volcano", "is": "volcano", "x": 4}], "beats": STORY["beats"] + [{"do": "point", "who": "Asha", "to": "volcano", "when": "needle"}]}
    wire = {**STORY, "beats": STORY["beats"] + [{"do": "give", "who": "Asha", "what": "wire", "to": "scales", "when": "needle"}]}
    weed = {**STORY, "cast": STORY["cast"] + [{"name": "weed", "is": "feather", "x": 4}], "beats": STORY["beats"] + [{"do": "point", "who": "Asha", "to": "weed", "when": "needle"}]}
    for play, reason in ((weed, '"weed" cannot be a feather'), (peak, "a box may only be a box"), (ghost, "not on the list"), (wire, "needs")):
        why = []
        assert director._scene({"from": 1, "to": 2, "narration": SAID, "play": play}, script(), set(), [], lambda a, b: True, why, strict=True) is None
        assert reason in why[0], why


def test_a_story_only_where_it_is_needed():
    """No share of the words to reach (the owner, 2026-12-27): what the model leaves as diagrams stays so, and it is not asked again."""
    lines = [{"kind": "hook" if i == 0 else "diagram", "headline": "h", "narration": "She lifts the apples and puts them down on the scales to weigh them"} for i in range(12)]
    asked = []

    def reply(prompt, **kw):
        asked.append(prompt)
        return [{"from": 2, "to": 3, "idea": "x", "narration": SAID, "play": STORY}]
    director.direct(reply, FINE, lines, "Units", lambda a, b: True, lambda m: None)
    assert sum("Reply with ALL the scenes" not in a for a in asked) == 1 and "ONLY the ideas" in asked[0] and "%" not in asked[0].split("ONLY the ideas")[1][:200]
    assert len(lines) == 11 and sum(1 for s in lines if s.get("diagram")) == 1


def test_a_failed_request_leaves_the_script_alone():
    def broken(*a, **k):
        raise RuntimeError("no model")
    scenes = script()
    assert director.direct(broken, FINE, scenes, "Units", lambda a, b: True, lambda m: None) == {i: i for i in range(12)} and scenes == script()


def test_the_reviewer_reads_and_returns_a_story_in_the_words_it_was_written_in():
    sc = {"narration": "She lifts the apples onto the scales", "headline": "h"}
    d = diagram.check({"elements": [{**STORY, "type": "play", "x": 0, "y": 0, "w": 100, "h": 100}]}, sc, lambda a, b: True, lambda t: True)
    ask = diagram.refine_prompt(sc, d, "")
    assert '"who": "Asha"' in ask and "film director" in ask and ('"parts": [{' in ask) is False
    again = diagram.check({"elements": [{"type": "play", **d["elements"][0]["raw"]}]}, sc, lambda a, b: True, lambda t: True)
    assert again["elements"][0]["beats"] == d["elements"][0]["beats"]


def test_the_story_prompt_offers_measuring_tools():
    assert all(w in vizlib.catalogue(["play"]) for w in ("ruler", "clock", "thermometer", "scales", "candle", "card"))


def test_a_formula_line_becomes_part_of_the_scene_and_stays_when_the_scene_is_corrected():
    scenes = script()[:4]
    scenes[2].update(kind="equation", parts=[{"tex": "W", "label": ""}, {"tex": "= mg", "label": "weight"}])
    s = {"from": 1, "to": 2, "idea": "weight", "narration": SAID, "formulas": {"2": "needle"}, "play": STORY}
    director.direct(lambda *a, **k: [s], FINE, scenes, "Weight", lambda a, b: True, lambda m: None)
    el = scenes[1]["diagram"]["elements"][0]
    assert el["board"] == [{"tex": "W = mg", "when": "needle"}] and "parts" not in scenes[1]
    again = diagram.check({"elements": [{**STORY, "type": "play", "x": 0, "y": 0, "w": 100, "h": 100}]}, scenes[1], lambda a, b: True, lambda t: True)
    said = [(k * 0.4, k * 0.4 + 0.3, w) for k, w in enumerate(SAID.split())]
    assert diagram.timed(again, said, 500, 30, 10)["elements"][0]["board"][0]["at"] > 100
    s["formulas"] = {}                                                     # not named: as far in as its line was
    assert director._board(s, script()[:1] + [{"kind": "x", "narration": "a b"}, {"kind": "equation", "parts": [{"tex": "x"}], "narration": "c d"}],
                           range(1, 3), "a b c d", "one two three four")[0]["when"] == "three"


def test_numbered_objects_get_letters_so_no_unsaid_number_is_shown():
    two = {"place": "lab", "cast": STORY["cast"][:2] + [{"name": "weight1", "is": "weight", "x": -1.4}, {"name": "weight 2", "is": "weight", "x": 3}],
           "beats": [{**STORY["beats"][0], "what": "weight1"}, {**STORY["beats"][1], "what": "weight 2"}]}
    s = director._scene({"from": 1, "to": 2, "narration": SAID, "play": two}, script(), set(), [], lambda a, b: not any(c.isdigit() for c in a), [], strict=True)
    assert [c["name"] for c in s["diagram"]["elements"][0]["cast"]][2:] == ["weight A", "weight B"]


def test_a_false_scene_is_corrected_or_left_out_and_a_scene_where_nothing_happens_is_refused():
    s = {"from": 1, "to": 2, "idea": "odd numbers", "narration": SAID, "play": STORY}
    asked = []

    def judge(says):
        return lambda prompt, **kw: {"scenes": [{"scene": 0, "false": "one and nine are missing", "proves": True, "fix": "show all five"}] if says(prompt) else []}

    def reply(prompt, **kw):
        asked.append(prompt)
        return [{**s, "narration": SAID + " All five."} if "one and nine are missing" in prompt else s]
    scenes, logs = script()[:4], []
    director.direct(reply, judge(lambda p: "All five" not in p), scenes, "Sets", lambda a, b: True, logs.append, "Asha at the shop")
    assert scenes[1]["narration"].endswith("All five.") and "Asha at the shop" in asked[0]
    scenes = script()[:4]
    director.direct(reply, judge(lambda p: True), scenes, "Sets", lambda a, b: True, logs.append)
    assert scenes == script()[:4] and any("left out, still false" in x for x in logs)
    idle = {**STORY, "beats": [{"do": "point", "who": "Asha", "to": "scales", "when": "scales"}, {"do": "glow", "who": "weight", "when": "answer"}]}
    why = []
    assert director._scene({"from": 1, "to": 2, "narration": SAID, "play": idle}, script(), set(), [], lambda a, b: True, why, strict=True) is None and "nothing happens" in why[0]


def test_shorts_are_3d_stories_of_their_own_words_and_long_enough():
    scenes = [{"kind": "diagram", "headline": "h", "narration": SAID, "diagram": diagram.check({"elements": [{**STORY, "type": "play", "x": 0, "y": 0, "w": 100, "h": 100}]},
               {"narration": SAID, "headline": "h"}, lambda a, b: True, lambda t: True)} for _ in range(4)] + [{"kind": "outro", "narration": "Bye."}]
    line = "Asha lifts the weight off the ground and it feels heavy, but how heavy is it really? She sets it down on the scales, the needle swings, and now a guess becomes a number."
    asked = []

    def reply(prompt, **kw):
        asked.append(prompt)
        beats = [{"scene": i, "narration": line, "when": ["lifts", "scales"]} for i in (0, 1, 2, 3)]
        return {"question": "How heavy is it?", "beats": beats[:2] if len(asked) == 1 else beats + [{"scene": 4, "narration": line}]}
    got = director.shorts(reply, scenes, "Weight", lambda a, b: True, lambda m: None, 2)
    assert len(got) == 2 and "2 usable beats" in asked[1] and "Take another question" in asked[2]
    el = got[0]["beats"][0]["diagram"]["elements"][0]
    assert el["type"] == "play" and [b["when"] for b in el["beats"]] == ["lifts", "scales"] and el["cast"][0]["x"] == -1.2      # closer together
    assert scenes[0]["diagram"]["elements"][0]["cast"][0]["x"] == -2                                   # the lesson's own scene is untouched
    assert director.shorts(reply, scenes[3:], "Weight", lambda a, b: True, lambda m: None) == []


def test_a_short_that_could_not_be_written_still_shows_the_3d_scenes(monkeypatch):
    from blogwriter import video
    d = {"elements": [{"type": "play", "beats": []}]}
    plan = {"title": "T", "scenes": [{"diagram": d}, {}], "short": [{"scene": 0, "narration": "a"}, {"scene": 1, "narration": "end"}], "more_shorts": [{"title": "q", "beats": [{"scene": 0, "narration": "b"}, {"scene": 1, "narration": "end"}]}]}
    maker = video.VideoMaker.__new__(video.VideoMaker)
    maker.log = lambda m: None
    monkeypatch.setattr(director, "shorts", lambda *a: [{"title": "new", "beats": [{"scene": 0, "narration": "c", "diagram": d}]}])
    monkeypatch.setattr(video.truth, "correct", lambda *a: 0)
    maker.story_shorts(plan, None)
    assert plan["short"][-1]["narration"] == "c end" and plan["more_shorts"][0]["beats"][0]["diagram"] is d


def test_what_the_words_say_someone_does_is_done():
    """"She counts them" over a scene where nobody counts (Maths: sets, 2026-12-27): the words promised what the picture never showed."""
    said = SAID.replace("holds them for a moment", "counts them one by one")
    why = []
    assert director._scene({"from": 1, "to": 2, "narration": said, "play": STORY}, script(), set(), [], lambda a, b: True, why, strict=True) is None
    assert '"count' in why[0], why
    counted = {**STORY, "beats": STORY["beats"][:1] + [{"do": "count", "who": "Asha", "what": "weight", "when": "counts"}] + STORY["beats"][1:]}
    assert director._scene({"from": 1, "to": 2, "narration": said, "play": counted}, script(), set(), [], lambda a, b: True, [], strict=True)


def test_one_place_never_holds_more_than_a_third_of_the_stories():
    """Eight of twelve stories in one kitchen (Maths: sets, 2026-12-27): the last round no longer lets a place repeat."""
    place = STORY.get("place")
    why = []
    assert director._scene({"from": 1, "to": 2, "narration": SAID, "play": STORY}, script(), set(), [place] * 4 + ["shop"] * 7, lambda a, b: True, why) is None
    assert "used 4 times already" in why[0], why
    assert director._scene({"from": 1, "to": 2, "narration": SAID, "play": STORY}, script(), set(), [place] * 2 + ["shop"] * 9, lambda a, b: True, [])


def test_spread_moods_caps_repeats():
    found = [{"from": i, "diagram": {"elements": [{"mood": "neon"}]}} for i in range(6)]
    director.spread_moods(found)
    moods = [s["diagram"]["elements"][0]["mood"] for s in found]
    assert moods.count("neon") == 2 and "neon" in moods[:2] and all(m in director.vizlib.PLAY_MOODS for m in moods)
