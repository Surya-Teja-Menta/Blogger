"""Colour worlds, backdrops and shapes (blogwriter/palettes.py, video/src/backdrops.jsx, gen.jsx): every one is
readable, every one is drawn, and videos do not all land on the same look."""
import colorsys
import os
import re

from blogwriter import design, palettes

SRC = os.path.join(os.path.dirname(__file__), "..", "video", "src")
read = lambda f: open(os.path.join(SRC, f), encoding="utf-8").read()      # noqa: E731


def test_every_colour_world_is_readable_and_the_accents_spread_over_the_wheel():
    hues = set()
    for name in palettes.WORLDS:
        pal = palettes.world(name, "t")
        for key, need in design.NEEDS.items():
            assert design.contrast(design.fit(pal[key], pal["bg"], need), pal["bg"]) >= need - 0.05, (name, key)
        assert design.contrast(pal["panel"], pal["bg"]) <= 2.2, name
        h = colorsys.rgb_to_hls(*palettes._rgb(pal["accent"]))[0]
        hues.add(int(h * 12))
    assert len(hues) >= 4          # a luxury house: golds, a green, a red, a blue and a platinum, not one orange-red


def test_a_video_gets_colours_and_a_backdrop_that_suit_its_subject_but_not_always_the_same_ones():
    stats = {design.design(lambda *a, **k: {}, f"Statistics {k}: the average", "education", "calm", lambda m: None)["world"]
             for k in range(40)}
    assert len(stats) >= 5                                  # the daily Statistics videos do not share a palette
    same = [design.design(lambda *a, **k: {}, "Same title", "education", "calm", lambda m: None) for _ in range(2)]
    assert same[0]["bg"] == same[1]["bg"] and same[0]["back"] == same[1]["back"]      # one video, one look
    for k in range(60):
        d = design.design(lambda *a, **k: {}, f"Space {k}: stars and night sky", "education", "", lambda m: None)
        assert d["back"] in design.BACKGROUNDS
        assert not (d["light"] and d["back"] in design.DARK_ONLY) and not (not d["light"] and d["back"] == "paper")
    # the subject ranks the choices: space videos are offered the starfield, maps the contour lines
    assert "stars" in palettes.rank(palettes.BACKDROPS, "the universe and night sky", "x", 3)
    assert "contour" in palettes.rank(palettes.BACKDROPS, "map terrain geography", "x", 3)


def test_every_backdrop_and_every_shape_is_drawn():
    fx, gen, back = read("fx.jsx"), read("gen.jsx"), read("backdrops.jsx")
    new = set(re.findall(r"(\w+): \w+(?:,|\})", back.split("export const BACKS = {")[1]))
    new |= set(re.findall(r"(\w+): \w+(?:,|\})", read("backdrops2.jsx").split("export const BACKS2 = {")[1]))
    new |= set(re.findall(r"(\w+): \w+(?:,|\})", read("backdrops3.jsx").split("export const BACKS3 = {")[1]))
    old = set(re.findall(r'C\.back === "(\w+)"', fx))
    assert (new | old | {"aurora"}) >= set(palettes.BACKDROPS)         # aurora is the plain branch
    assert not set(design.BACKGROUNDS) - (new | old | {"aurora"})
    for shape in design.SHAPES + tuple(design.OBJECTS):
        assert f'"{shape}"' in gen or f"{shape}:" in gen or shape in ("circle", "dot"), shape
    assert "...BACKS3" in back
    assert "{layer" in fx                                   # the chosen backdrop is on screen, not just computed


def test_the_models_shortlist_decides_and_the_last_videos_are_not_repeated(monkeypatch):
    monkeypatch.delenv("FILM_LOOK", raising=False)
    asked = []

    def model(prompt, **kw):
        asked.append(prompt)
        return {"worlds": ["aubergine-rose", "obsidian-gold", "nonsense", "ink-platinum"], "backdrops": ["waves", "mesh", "bogus"]}
    worlds, backs = palettes.shortlist(model, "T", "education", "calm")
    assert worlds == ["aubergine-rose", "obsidian-gold", "ink-platinum"] and backs == ["waves", "mesh"] and "claret-cream" in asked[0]
    assert palettes.shortlist(lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x")), "T", "e", "") == ([], [])
    # a model that always names the same three still varies from title to title, and skips what was just used
    picks = [palettes.pick("x", f"title {k}", worlds)["world"] for k in range(120)]
    assert {"aubergine-rose", "obsidian-gold", "ink-platinum"} <= set(picks)                       # its three are used, with two keyword matches
    assert sum(w in worlds for w in picks) >= 0.45 * len(picks)         # ...and are the most common picks
    for k in range(30):
        assert palettes.pick("x", f"title {k}", worlds, avoid=["aubergine-rose"])["world"] != "aubergine-rose"
        assert palettes.backdrops("x", f"t{k}", (), backs, ["waves"]) != "waves"
    assert palettes.pick("x", "t", ["aubergine-rose"], avoid=["aubergine-rose"])["world"] in palettes.WORLDS   # all used: still a world
    d = design.design(model, "A title", "education", "calm", lambda m: None, {"worlds": ["aubergine-rose"], "backs": ["waves"]})
    assert d["world"] != "aubergine-rose" and d["back"] != "waves"      # the recent ones are avoided


def test_the_history_remembers_the_last_videos_and_no_two_film_looks_run_together(monkeypatch):
    store = {}
    from blogwriter import storage
    monkeypatch.setattr(storage, "get_text", lambda s, key, **k: store.get(key, ""))
    monkeypatch.setattr(storage, "put_text", lambda s, key, text, mime="", **k: store.update({key: text}) or True)
    h = palettes.load_history(None)
    assert h == {"worlds": [], "backs": [], "looks": [], "captions": [], "layouts": [], "fonts": [], "techs": []}
    for k in range(12):
        palettes.save_history(None, h, {"world": f"w{k}", "back": f"b{k}"})
        h = palettes.load_history(None)
    assert h["worlds"] == [f"w{k}" for k in range(4, 12)] and h["backs"][-1] == "b11" and len(h["backs"]) == 5
    palettes.save_history(None, h, {"look": {"slug": "chalkboard"}})            # a film look has no world of the library
    h = palettes.load_history(None)
    assert h["looks"][-1] == "chalkboard" and h["worlds"][-1] == "w11"
    assert not design.film_look_wanted("any title", "", h["looks"][-1:])            # the next one is a design of its own
    assert any(design.film_look_wanted(f"t{k}", "", [""]) for k in range(40))       # and after that, films come back
    # the same style is not used twice in a few videos: the model's pick is refused, the design is its own
    monkeypatch.setenv("FILM_LOOK", "auto")
    pick = lambda *a, **k: {"look": "chalkboard", "accent": "pink", "why": "x"}
    assert "look" not in design.design(pick, "Topic", "education", "", lambda m: None, {"looks": ["chalkboard", "", ""]})


def test_every_cut_shape_is_drawn():
    gen = open(os.path.join(os.path.dirname(__file__), "..", "video", "src", "gen.jsx"), encoding="utf-8").read()
    for shape in design.CLIPS:                       # "diagonal" is the fall-through branch of clipFor
        assert shape == "diagonal" or f'"{shape}"' in gen or f"{shape}:" in gen, shape


def test_a_lesson_gets_its_own_subject_objects_and_backdrop_and_other_lessons_keep_theirs():
    assert design.subject_objects("Newton laws of motion")[:1] == ["pendulum"]       # not a Roman column for "laws"
    assert "flask" in design.subject_objects("Acid base titration chemistry")
    assert "brain" in design.subject_objects("How memory works: psychology")
    assert "column" in design.subject_objects("Fall of the Roman Empire")
    assert design.subject_objects("Kafka consumer groups") == []
    fx = design.check_fx(None, "seed")
    design.dress(fx, "Fall of the Roman Empire history", "seed")
    objs = [L for L in fx["layers"] if L.get("objects")]
    assert len(objs) == 1 and objs[0]["shape"] in design.OBJECTS and objs[0]["stroke"] and len(fx["layers"]) <= 3
    design.dress(fx, "Fall of the Roman Empire history", "seed")                     # once is enough
    assert len([L for L in fx["layers"] if L.get("objects")]) == 1
    for words, back in (("magnetism and induction", "fieldlines"), ("organic chemistry bonds", "molecules"),
                        ("memory and the brain", "neurons"), ("age of exploration trade routes", "atlas"),
                        ("euclid geometry proof", "geometry"), ("einstein relativity gravity", "spacetime")):
        assert back in palettes.rank(palettes.BACKDROPS, words, "x", 3), (words, back)
