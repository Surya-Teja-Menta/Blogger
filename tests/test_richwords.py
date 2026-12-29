"""The words a model may use for light, air, surface and colour, and the pictures behind them, stay one list."""
import os
import re

from blogwriter import design, richwords, vizlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def test_every_story_word_is_drawn():
    js = read("video", "src", "stage", "finish.js")
    for w, (group, _where, _say) in richwords.STORY.items():
        if group in ("light", "grade"):
            assert re.search(rf"^  {w}: \{{", js, re.M), w
        else:
            assert f'fx.has("{w}")' in js, w
    assert set(vizlib.PLAY_FX) == set(richwords.STORY) and all(v in richwords.STORY for v in richwords.ALIKE.values())


def test_every_mood_has_its_light():
    js = read("video", "src", "stage", "finish.js")
    assert all(re.search(rf"^  {m}: \{{", js, re.M) for m in vizlib.PLAY_MOODS)


def test_the_outdoor_places_are_the_renderers():
    js = read("video", "src", "stage", "places.js")
    parts = re.split(r'^  (?:"([^"]+)"|(\w+)): ', js[js.index("export const PLACES"):], flags=re.M)
    out = {a or b for a, b, body in zip(parts[1::3], parts[2::3], parts[3::3]) if "outdoor: true" in body}
    assert out and out == set(vizlib.OUTDOORS)


def test_words_are_found_mended_and_limited():
    assert richwords.story("Volumetric fog, god rays; rim light and teal and orange") == ["mist", "god_rays", "rim_light", "teal_amber"]
    assert richwords.story("stars, rain, honey", outdoor=False) == ["honey"]
    assert len(richwords.story(", ".join(richwords.STORY))) == richwords.KEEP


def test_every_air_word_is_drawn_and_reaches_the_design():
    js = read("video", "src", "air.jsx")
    assert all(re.search(rf"\b{w}: ", js) for w in richwords.AIR)
    assert design.check_fx({"air": ["Gold dust", "nothing", "haze", "embers"]}, "x")["air"] == ["gold_dust", "haze"]
    assert design.check_fx({}, "x")["air"][0] in richwords.AIR and design.check_fx({}, "x", True)["air"][0] in design.AIR_LIGHT


def test_the_writers_are_told_the_words():
    assert all(w in vizlib.TECH["play"]["use"] for w in richwords.STORY)
    assert "{air}" in design.PROMPT
