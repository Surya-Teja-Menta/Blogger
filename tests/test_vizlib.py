"""The visual-technique library (blogwriter/vizlib.py, video/src/viz/): every technique declared, checked and drawn,
offered to the script writer, the art director and the diagram designer, and never repeated within a video."""
import os
import re

from blogwriter import diagram, graphics, research, video, vizlib

ROOT = os.path.join(os.path.dirname(__file__), "..")
ok = lambda text, allowed: True          # noqa: E731


def exported(rel: str) -> set:
    src = open(os.path.join(ROOT, "video", "src", rel), encoding="utf-8").read()
    return {n for block in re.findall(r"export const [A-Z0-9]+ = \{([^}]*)\}", src) for n in re.findall(r"(\w+):\s*\w+", block)}


def drawn_names() -> set:
    names = set()
    for f in os.listdir(os.path.join(ROOT, "video", "src", "viz")):
        if f.endswith(".jsx") and f not in ("kit.jsx", "graphic.jsx"):
            names |= exported(os.path.join("viz", f))
    names |= exported(os.path.join("stage", "Stage.jsx"))
    names |= exported(os.path.join("stage", "Play.jsx"))
    return names


def test_every_technique_is_declared_drawn_and_its_example_passes_its_checks(monkeypatch):
    from blogwriter import llmprobe              # the real-model picture needs torch: its data is stood in for here
    monkeypatch.setattr(llmprobe, "probe", lambda text, **k: {"tokens": ["The", " cat", " sat", " on", " the"], "layer": 5, "head": 7,
                        "attn": [[1, 0, 0, 0, 0], [0.5, 0.5, 0, 0, 0], [0.3, 0.3, 0.4, 0, 0], [0.2, 0.2, 0.3, 0.3, 0], [0.1, 0.4, 0.1, 0.1, 0.3]],
                        "next": [[" mat", 0.3], [" floor", 0.1], [" couch", 0.05], [" ground", 0.04], [" table", 0.03]]})
    assert len(vizlib.TECH) == 247
    assert drawn_names() == set(vizlib.TECH)              # no technique without a component, no stray component
    for name, t in vizlib.TECH.items():
        el, why = {"type": name}, []
        assert not vizlib.fill(el, dict(t["sample"]), "", ok, why), (name, why)
        assert t["use"] and t["fields"] and not set(t["fields"]) & vizlib.RESERVED
    assert not set(vizlib.TECH) & set(diagram.TYPES[:len(diagram.TYPES) - len(vizlib.TECH)])


def test_the_library_gives_100_plus_shot_kinds_20_plot_types_and_35_motion_graphics():
    assert len(video.KINDS) + len(vizlib.SHOT_KINDS) == 221
    assert len(video.PLOTS) + len(vizlib.PLOT_TYPES) == 20
    assert len(graphics.TYPES) + len(vizlib.GRAPHIC_TYPES) == 38
    roles = set(vizlib.SHOT_KINDS) | set(vizlib.PLOT_TYPES) | set(vizlib.GRAPHIC_TYPES)
    assert roles == set(vizlib.TECH) and len(vizlib.SHOT_KINDS + vizlib.PLOT_TYPES + vizlib.GRAPHIC_TYPES) == 247
    fams = {t["fam"] for t in vizlib.TECH.values()}
    assert {"system", "chart", "ml", "dl", "llm", "genai", "k8s", "ops", "pattern", "paper", "data", "explain", "physics", "chem", "mind",
            "history", "maths"} <= fams


def test_numbers_are_printed_only_when_the_narration_says_them():
    from blogwriter.video import _verified
    el = {"type": "waffle"}
    assert not vizlib.fill(el, {"items": [{"text": "mobile", "value": 62}, {"text": "desktop", "value": 38}]},
                           "most traffic is mobile", _verified, [])
    assert el["show"] is False                              # the shares only shape the picture
    el = {"type": "waffle"}
    vizlib.fill(el, {"items": [{"text": "mobile", "value": 62}, {"text": "desktop", "value": 38}]},
                "62 percent mobile and 38 desktop", _verified, [])
    assert el["show"] is True
    # a label with an unspoken number is dropped; too few left refuses the technique, with the reason
    why = []
    assert vizlib.fill({"type": "staircase"}, {"steps": ["v1", "v2 in 2019", "v3"]}, "three versions", _verified, why)
    assert any("staircase needs at least 3" in w for w in why)


def test_references_resolve_by_index_or_by_text():
    el = {"type": "sequence"}
    assert not vizlib.fill(el, {"actors": ["client", "server"], "messages": [
        {"from": "client", "to": "server", "text": "GET"}, {"from": 1, "to": 0, "text": "200"}, {"from": "x", "to": 0}]},
        "", ok, [])
    assert [(m["from"], m["to"]) for m in el["messages"]] == [(0, 1), (1, 0)]       # the unknown "x" is dropped


def test_each_video_gets_its_own_topic_first_selection():
    sd = vizlib.pick("System Design: consistent hashing and sharding", 20, pool=vizlib.SHOT_KINDS)
    ml = vizlib.pick("LLM: how RLHF aligns a language model", 20, pool=vizlib.SHOT_KINDS)
    k8 = vizlib.pick("Kubernetes: rolling updates and autoscaling", 10)
    assert "hashring" in sd[:8] and "shards" in sd[:8]
    assert "rlhf" in ml[:6] and set(sd) != set(ml)
    assert {"rollout", "hpa"} <= set(k8[:6])
    assert vizlib.pick("x", 28, used={"architecture"}).count("architecture") == 0
    assert vizlib.pick("Same title", 10) == vizlib.pick("Same title", 10)        # repeatable for one video


def test_pictures_follow_the_context_across_the_whole_library_not_the_subject_family():
    from collections import Counter
    facts = ("The Transformer replaces recurrence with self-attention; ablations removed attention heads; dropout; "
             "beam search decoding; training loss fell over steps")
    picked = vizlib.match(facts, 24, title="Research paper: Attention Is All You Need")
    fams = Counter(vizlib.TECH[n]["fam"] for n in picked)
    assert {"attention", "transformer", "ablation", "beam"} <= set(picked)
    assert len(fams) >= 4 and fams["paper"] <= 2              # a paper video is not limited to the 2 paper parts
    # one shot's words decide its candidates, whatever the video's title
    assert {"shards", "hashring"} <= set(vizlib.match("Netflix splits users across shards with consistent hashing", 6,
                                                      title="Statistics: types of data"))
    scenes = [{"headline": "Hot keys", "narration": "consistent hashing spreads keys over a ring of servers"},
              {"headline": "The long tail", "narration": "most requests are fast but the p99 latency tail is slow"}]
    p = diagram.prompt(scenes, [0, 1], "Statistics: averages", "calm")
    assert '"hashring"' in p and '"latency"' in p
    menu = video.technique_text("Research paper: Attention Is All You Need", facts)
    assert all(f"{n}" in menu for n in vizlib.SHOT_KINDS) and "Any other technique" in menu


def test_a_technique_kind_from_the_script_becomes_a_diagram_that_wants_it():
    sc = video.check_scene({"kind": "raft", "headline": "A leader falls", "narration": "The leader fails and a vote",
                            "picture": "five servers elect a new leader"}, "", "", {})
    assert sc["kind"] == "diagram" and sc["want"] == "raft" and '"raft" part' in sc["picture"]
    sc = video.check_scene({"kind": "plot", "plot": "ridgeline", "headline": "Shifts", "narration": "n"}, "", "", {})
    assert sc["kind"] == "diagram" and sc["want"] == "ridgeline"
    sc = video.check_scene({"kind": "plot", "plot": "fit", "headline": "Fit", "narration": "n"}, "", "", {})
    assert sc["kind"] == "plot" and "want" not in sc
    text = video.technique_text("System Design: replication")
    assert "TECHNIQUE SHOTS" in text and '"replication"' in text and "More \"plot\" types" in text


def test_the_designer_is_held_to_the_wanted_part_and_never_repeats_one():
    scenes = [{"headline": "Keys on a ring", "narration": "consistent hashing puts every key on a ring",
               "picture": 'a "hashring" part', "want": "hashring"},
              {"headline": "Again", "narration": "keys move when a node joins", "picture": ""}]
    ring = {"type": "hashring", "x": 5, "y": 5, "w": 90, "h": 88, "nodes": ["A", "B", "C"], "keys": 8}
    other = {"type": "waffle", "x": 5, "y": 5, "w": 90, "h": 88,
             "items": [{"text": "a", "value": 1}, {"text": "b", "value": 2}]}
    replies = [[{"scene": 0, "elements": [other]}, {"scene": 1, "elements": [dict(ring)]}],
               [{"scene": 0, "elements": [dict(ring)]}]]
    asked = []

    def fake(prompt, **kw):
        asked.append(prompt)
        return replies[len(asked) - 1]
    made = diagram.design(fake, scenes, [0, 1], "System Design", "calm", ok, lambda t: True, lambda *a: None)
    assert scenes[0]["diagram"]["elements"][0]["type"] == "hashring"        # retried: the writer asked for it
    assert scenes[1]["diagram"]["elements"][0]["type"] == "hashring" and made == 2
    assert 'asked for a "hashring" part' in asked[1]
    assert "MORE MOVING PARTS" in asked[0] and '"hashring"' in asked[0]


def test_library_motion_graphics_are_checked_timed_and_used_once():
    sc = {"kind": "photo", "headline": "Speed or safety", "narration": "speed against safety"}
    g = graphics.check({"type": "tug", "left": "speed", "right": "safety"}, sc, ok)
    assert g["type"] == "tug" and graphics.timed(g, "h", [], 120, 30, 8)["at"] == 14 and graphics.labels(g) == []
    assert graphics.check({"type": "tug"}, sc, ok) is None                   # its required sides are missing
    scenes = [dict(sc) for _ in range(3)]
    reply = [{"scene": k, "type": "tug", "left": "a", "right": "b"} for k in range(3)]
    reply[1] = {"scene": 1, "type": "flow", "nodes": [{"icon": "server", "label": "a"}, {"icon": "database", "label": "b"}]}
    graphics.assign(scenes, reply, ok, lambda *a: None)
    assert [s.get("graphic", {}).get("type") for s in scenes] == ["tug", "flow", None]
    assert "More graphics" in graphics.prompt(scenes)


def test_lessons_research_real_cases_and_references_early():
    names = [n for n, _ in research.STUDY_PERSPECTIVES]
    assert names.index("Case studies") < 4 and "References" in names          # even the fast mode asks for cases
    assert "REAL-WORLD DEPTH" in video.REAL_WORLD and "never websites" in video.REAL_WORLD


def test_a_lone_moving_part_named_nodes_and_a_stray_stamp_keep_the_picture():
    # run 43496592054: ~15 diagrams were refused as "only 1-2 elements", "S1"/"DB 1" read as unspoken figures, and a
    # stamp on top of a box threw away the whole picture
    from blogwriter.video import _verified
    shot = {"narration": "the primary copies every write to its replicas", "headline": "Replicas"}
    net = {"type": "network", "x": 5, "y": 5, "w": 90, "h": 88, "nodes": [{"id": "a", "text": "S1"},
           {"id": "b", "text": "DB 2"}, {"id": "c", "text": "replica"}], "edges": [["a", "b"], ["a", "c"]]}
    d = diagram.check({"elements": [net]}, shot, _verified, lambda t: True, [])
    assert d and [n["text"] for n in d["elements"][0]["nodes"]] == ["S1", "DB 2", "replica"]
    why = []
    box = {"type": "box", "x": 10, "y": 10, "w": 40, "h": 30, "text": "primary"}
    d = diagram.check({"elements": [box, {**box, "x": 55, "text": "replicas"}, {"type": "arrow", "x1": 50, "y1": 25,
                       "x2": 55, "y2": 25}, {"type": "stamp", "x": 30, "y": 25, "text": "copied"}]}, shot, _verified,
                      lambda t: True, why)
    assert d and "stamp" not in [el["type"] for el in d["elements"]] and any("stamp" in w for w in why)


def test_a_graphic_keeps_its_usable_players():
    # one over-long label threw the whole hub away (shots 35, 55, 59 of run 43496592054)
    sc = {"kind": "photo", "headline": "Who is involved", "narration": "clients, servers and a cache"}
    g = graphics.check({"type": "hub", "center": {"icon": "server", "label": "servers"}, "nodes": [
        {"icon": "user", "label": "clients"}, {"icon": "database", "label": "cache"}, {"icon": "cog", "label": "every single guiding principle"},
        {"icon": "x", "label": "servers"}]}, sc, ok)
    assert g and [n["label"] for n in g["nodes"]] == ["clients", "cache", "servers"]


def test_a_box_never_runs_off_the_canvas():
    d = diagram.check({"elements": [{"type": "box", "x": 80, "y": 85, "w": 40, "h": 30, "text": "auth"},
                                    {"type": "network", "x": 5, "y": 5, "w": 60, "h": 60, "nodes": [{"id": "a"}, {"id": "b"},
                                     {"id": "c"}], "edges": [["a", "b"]]}]}, {"narration": "auth", "headline": "h"}, ok,
                      lambda t: True, [])
    box = d["elements"][0]
    assert box["x"] + box["w"] <= 97 and box["y"] + box["h"] <= 97


def test_a_3d_model_is_made_consistent_and_its_parts_light_on_their_words():
    el, why = {"type": "model3d"}, []
    raw = {"view": "exploded", "parts": [
        {"kind": "cylinder", "size": [0.5, 0.3], "motion": "none"},                                  # 0: a crank that does not turn
        {"kind": "lathe", "label": "piston", "on": "piston", "size": [0.6], "path": [0.5, -0.4], "pos": [0, 1.5],
         "motion": "crank", "drive": 0, "amount": 0.5, "parent": 3},                                 # parent later than itself
        {"kind": "gear", "size": [0.5, 0.1], "count": 4, "rot": [10, 0, 0], "motion": "spin"},     # 2: too few teeth
        {"kind": "gear", "size": [0.3], "count": 12, "rot": [0, 0, 0], "motion": "mesh", "drive": 2},
        {"kind": "box", "motion": "mesh", "drive": 2},                                               # a box cannot mesh
        {"kind": "sphere", "motion": "flow", "drive": 0},                                            # no pipe to flow along
        {"kind": "box", "size": [99, -2], "pos": [50, 0, 0, 7], "drive": 6}]}                        # drive to itself
    assert not vizlib.fill(el, raw, "the piston moves", ok, why), why
    p = el["parts"]
    assert p[0]["motion"] == "spin" and p[1]["parent"] == -1 and p[1]["path"] == [0.5, 0.4]       # a crank needs a turning driver
    assert p[2]["count"] == 8 and p[3]["rot"] == p[2]["rot"]                                    # meshing gears share a plane
    assert p[4]["motion"] == "none" and p[5]["motion"] == "none"
    assert p[6]["size"] == [30, 2.0, 30] and p[6]["pos"] == [30, 0, 0] and p[6]["drive"] == -1
    timed = diagram.timed({"elements": [{**el, "on": "", "x": 5, "y": 5, "w": 90, "h": 90}]},
                          [(0.0, 0.3, "the"), (0.4, 0.9, "piston"), (1.0, 1.4, "moves")], 120, 30, 6)
    parts = timed["elements"][0]["parts"]
    assert parts[1]["at"] == 18 and parts[0]["at"] is None                                      # lit when "piston" is said
    assert "model3d" in vizlib.LIVE and vizlib.MAX_3D == 4


def test_the_3d_model_is_always_on_offer_and_capped_per_video():
    scenes = [{"headline": "Interest", "narration": "Compound interest grows on itself."} for _ in range(6)]
    assert '"model3d"' in diagram.prompt(scenes, [0], "Money basics", "calm")
    for s in scenes[:4]:
        s["diagram"] = {"elements": [{"type": "model3d"}]}
    item = {"scene": 5, "elements": [{"type": "model3d", "x": 5, "y": 5, "w": 90, "h": 90, "view": "orbit",
                                      "parts": [{"kind": "sphere", "size": [1]}]}]}
    logs = []
    made = diagram.design(lambda *a, **k: [item], scenes, [5], "Planets", "calm", ok, lambda t: True, logs.append)
    assert made == 0 and not scenes[5].get("diagram") and any("3D models" in m for m in logs)


def test_a_crude_3d_model_is_sent_back_once_and_a_pipe_without_a_path_stays_a_pipe():
    scenes = [{"headline": "The heart", "narration": "Four chambers pump blood."}]
    crude = {"scene": 0, "elements": [{"type": "model3d", "x": 5, "y": 5, "w": 90, "h": 90, "view": "orbit",
                                       "parts": [{"kind": "sphere", "size": [1]}, {"kind": "tube", "size": [0.2, 3]}]}]}
    full = {"scene": 0, "elements": [{**crude["elements"][0], "parts": crude["elements"][0]["parts"] * 3}]}
    replies, logs = [[crude], [full]], []
    made = diagram.design(lambda *a, **k: replies.pop(0), scenes, [0], "Heart", "calm", ok, lambda t: True, logs.append)
    parts = scenes[0]["diagram"]["elements"][0]["parts"]
    assert made == 1 and len(parts) == 6 and any("too crude" in m for m in logs)
    assert parts[1]["kind"] == "cylinder" and parts[1]["size"][1] == 3                         # a tube with no path: a pipe


def test_the_critic_judges_a_3d_model_for_realism_and_knows_its_fields():
    scene = {"headline": "The heart", "narration": "Four chambers pump blood."}
    flat = diagram.refine_prompt(scene, {"elements": [{"type": "label", "text": "heart"}]}, "")
    real = diagram.refine_prompt(scene, {"elements": [{"type": "model3d", "parts": []}]}, "")
    assert "toy" not in flat and "toy" in real and '"material"' in real and "muscle" in real


def test_every_ready_made_3d_object_is_a_checked_labelled_model():
    from blogwriter import objects3d
    for name in objects3d.PRESETS:
        el, why = {"type": "object3d"}, []
        assert not vizlib.fill(el, {"object": name}, "", ok, why), (name, why)
        assert el["type"] == "model3d" and vizlib.MIN_3D_PARTS <= len(el["parts"]) <= 24
        assert any(p["label"] for p in el["parts"]) and all(len(p["path"]) <= 30 for p in el["parts"])
    planets = [p for p in objects3d.solar() if p.get("motion") == "orbit"]          # Kepler: speed falls as r^-1.5
    assert all(a["speed"] > b["speed"] for a, b in zip(planets, planets[1:]))
