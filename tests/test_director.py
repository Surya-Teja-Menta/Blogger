"""The 3D director (blogwriter/director.py): core ideas become 3D stories, several lines may share one, and everything that
points at shots by number still points at the right one."""
from blogwriter import diagram, director, vizlib

STORY = {"place": "lab", "cast": [{"name": "Asha", "is": "woman", "x": -2}, {"name": "scales", "is": "scales", "x": 1}, {"name": "weight", "is": "weight", "x": -1.4}],
         "beats": [{"do": "lift", "who": "Asha", "what": "weight", "when": "apples"}, {"do": "give", "who": "Asha", "what": "weight", "to": "scales", "when": "scales"}]}


SAID = ("Asha lifts the apples off the table and holds them for a moment. Heavy, but how heavy? She gives them to the scales, and the "
        "needle swings round to the answer.")


def script():
    line = "She lifts the apples and puts them down on the scales to weigh them"
    out = [{"kind": "diagram", "headline": f"h{i}", "narration": f"{line} {'again ' * (i % 3)}".strip()} for i in range(12)]
    out[0]["kind"], out[5]["kind"], out[8]["act"] = "hook", "equation", "Next part"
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
        if len(asked) in (3, 4):                                                                        # the third round: nothing new
            return []
        return [{"from": 1, "to": 3, "narration": "Worse.", "play": STORY},                            # a worse answer is not taken
                {"from": 9, "to": 10, "idea": "better", "narration": SAID + " Done.", "play": {**STORY, "place": "park"}}]
    scenes, logs = script(), []
    before = [s["narration"] for s in scenes]
    where = director.direct(reply, scenes, "Units", lambda a, b: True, logs.append)
    assert len(scenes) == 9 and where[1] == where[2] == where[3] == 1 and where[4] == 2 and where[11] == 8
    assert scenes[1]["narration"] == SAID and scenes[1]["diagram"]["elements"][0]["rule"] == "" and scenes[1]["diagram"]["elements"][0]["type"] == "play"
    assert [s["narration"] for s in scenes] == [before[0], SAID, *before[4:9], SAID + " Done.", before[11]]      # other lines untouched
    assert scenes[7]["diagram"]["elements"][0]["place"] == "park" and "strict teacher" in asked[4]
    assert "marked (keep)" in asked[1] and "start of a part" in asked[1] and "(keep)" in asked[0] and len(asked) == 5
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
    for play, reason in ((peak, "a box may only be a box"), (ghost, "not on the list"), (wire, "needs")):
        why = []
        assert director._scene({"from": 1, "to": 2, "narration": SAID, "play": play}, script(), set(), [], lambda a, b: True, why, strict=True) is None
        assert reason in why[0], why


def test_stories_carry_most_of_the_words():
    lines = [{"kind": "hook" if i == 0 else "diagram", "headline": "h", "narration": "She lifts the apples and puts them down on the scales to weigh them"} for i in range(40)]
    spots = ("lab", "kitchen", "shop", "workshop", "park", "beach", "classroom")

    def reply(prompt, **kw):
        rows = [int(r.split(" | ")[0]) for r in prompt.split("part starts here | line):")[1].split("Almost the whole")[0].splitlines() if r[:1].isdigit() and "(keep)" not in r]
        return [{"from": a, "to": a + 1, "idea": "x", "narration": SAID, "play": {**STORY, "place": spots[a // 2 % 7]}} for a in rows[::3] if a + 1 in rows]
    logs = []
    director.direct(reply, lines, "Units", lambda a, b: True, logs.append)
    told = sum(len(s["narration"].split()) for s in lines if s.get("diagram"))
    assert told / sum(len(s["narration"].split()) for s in lines) > 0.6, logs


def test_a_failed_request_leaves_the_script_alone():
    def broken(*a, **k):
        raise RuntimeError("no model")
    scenes = script()
    assert director.direct(broken, scenes, "Units", lambda a, b: True, lambda m: None) == {i: i for i in range(12)} and scenes == script()


def test_the_reviewer_reads_and_returns_a_story_in_the_words_it_was_written_in():
    sc = {"narration": "She lifts the apples onto the scales", "headline": "h"}
    d = diagram.check({"elements": [{**STORY, "type": "play", "x": 0, "y": 0, "w": 100, "h": 100}]}, sc, lambda a, b: True, lambda t: True)
    ask = diagram.refine_prompt(sc, d, "")
    assert '"who": "Asha"' in ask and "film director" in ask and ('"parts": [{' in ask) is False
    again = diagram.check({"elements": [{"type": "play", **d["elements"][0]["raw"]}]}, sc, lambda a, b: True, lambda t: True)
    assert again["elements"][0]["beats"] == d["elements"][0]["beats"]


def test_the_story_prompt_offers_measuring_tools():
    assert all(w in vizlib.catalogue(["play"]) for w in ("ruler", "clock", "thermometer", "scales", "candle", "card"))
