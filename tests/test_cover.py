"""The must-cover list of a lesson (blogwriter/cover.py)."""
from blogwriter import cover

BRIEF = {"audience": "Engineers.", "level": "advanced"}


def test_the_second_examiner_completes_the_list():
    first = lambda prompt, **kw: {"points": ["A cache keeps copies of data close by", 7, "short"]}      # noqa: E731
    other = lambda prompt, **kw: {"points": ["Every entry needs an expiry time to stay fresh"]}          # noqa: E731
    found = cover.points(first, other, "Caching", BRIEF, lambda m: None)
    assert len(found) == 2 and "expiry" in cover.text(found) and cover.text([]) == ""
    assert cover.points(first, lambda *a, **k: 1 / 0, "Caching", BRIEF, lambda m: None) == found[:1]


def test_a_forgotten_point_gets_a_beat_before_the_practice_and_never_in_the_revision():
    parts = [{"beats": ["diagram: a", "PROBLEM 1"]}, {"beats": ["revision"]}]
    reply = lambda prompt, **kw: {"missing": [{"point": 1, "part": 9, "beat": "diagram: milk with a use-by date is thrown out"}, {"part": 1, "beat": "x"}]}      # noqa: E731
    assert cover.fill(reply, parts, ["p"], "Caching", lambda m: None) == 1
    assert parts[0]["beats"][1].startswith("diagram: milk") and parts[1]["beats"] == ["revision"]
    assert cover.fill(lambda *a, **k: None, parts, ["p"], "Caching", lambda m: None) == 0


def test_a_paper_is_asked_for_its_own_contents():
    seen = []
    first = lambda prompt, **kw: seen.append(prompt) or {"points": ["The retriever fetches passages from 21 million Wikipedia chunks"]}   # noqa: E731
    cover.points(first, first, "AI Research Paper: Retrieval-Augmented Generation (Lewis et al., 2020)", BRIEF, lambda m: None)
    cover.points(first, first, "Caching", BRIEF, lambda m: None)
    assert "THIS paper itself" in seen[0] and "OWN central ingredients" in seen[1] and "THIS paper" not in seen[2]
