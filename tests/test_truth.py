"""The truth check (blogwriter/truth.py): a false line is put right only when a second, blind look agrees."""
import functools
import re

import pytest

from blogwriter import algebra, truth

REAL = algebra.false_lines
one = functools.lru_cache(None)(algebra.false_line)


@pytest.fixture(autouse=True)
def here(monkeypatch):
    """The algebra in this process: starting it anew for every reading takes most of a minute in all."""
    monkeypatch.setattr(algebra, "false_lines", lambda texs: {n: one(t) for n, t in enumerate(texs) if one(t)})

WRONG = "Speed is just length times time, nothing more."
RIGHT = "Speed is just length divided by time, nothing more."


def version(prompt, n=0):
    """The two versions of a passage as the judge sees them."""
    part = prompt.split(f"PAIR {n}\n")[1].split("\n\n")[0]
    return part.split("\nB:\n")


def model(side):
    def reply(prompt, **kw):
        if "strict university examiner" in prompt:
            n = int(re.search(rf"^(\d+)\. {re.escape(WRONG)}", prompt, re.M).group(1))
            return {"errors": [{"line": n, "wrong": "times", "old": "times time", "new": "divided by time"},
                               {"line": 0, "old": "words not there", "new": "x"}, {"line": 99, "old": "a", "new": "b"}]}
        assert "PAIR 1" not in prompt                            # the unusable ones never get this far
        return {"answers": [{"pair": 0, "true": "A" if side in version(prompt)[0] else "B"}]}
    return reply


def script():
    return [{"headline": "What speed really is in physics", "narration": "Hello there, this is a lesson."}], [{"narration": WRONG}]


def test_a_false_line_is_corrected_only_when_both_looks_agree():
    for _ in range(6):                                           # whichever side the correction is shown on
        scenes, beats = script()
        assert truth.correct(model(RIGHT), model(RIGHT), scenes, beats, "Speed", lambda m: None) == 1 and beats[0]["narration"] == RIGHT
        scenes, beats = script()
        assert truth.correct(model(WRONG), model(WRONG), scenes, beats, "Speed", lambda m: None) == 0 and beats[0]["narration"] == WRONG


def test_a_broken_reply_changes_nothing():
    for bad in (None, [], {"errors": [{"line": "x"}]}, {"errors": "no"}):
        scenes, beats = script()
        assert truth.correct(lambda *a, **k: bad, lambda *a, **k: bad, scenes, beats, "Speed", lambda m: None) == 0 and (scenes, beats) == script()


def test_a_wrong_step_in_a_worked_problem_is_corrected_but_its_formula_must_still_typeset():
    step = r"v = \frac{20}{4} = 6"
    for old, new, want in (("= 6", "= 5", r"v = \frac{20}{4} = 5"), (r"\frac{20}{4}", r"\frac{20}{4", step), ("= 6", "= 7", step)):
        def reply(prompt, **kw):
            if "strict university examiner" in prompt:
                n = next(int(ln.split(".")[0]) for ln in prompt.split("\n") if ln.endswith(step))
                return {"errors": [{"line": n, "wrong": "20/4", "old": old, "new": new}]}
            return {"answers": [{"pair": 0, "true": "A" if f">> {step}" not in version(prompt)[0] else "B"}]}
        scenes = [{"headline": "", "narration": "", "steps": [{"tex": step, "note": ""}]}]
        truth.correct(reply, reply, scenes, [], "Speed", lambda m: None)
        assert scenes[0]["steps"][0]["tex"] == want


def test_what_one_model_misses_the_other_one_finds():
    blind = lambda prompt, **kw: {"errors": []} if "strict university examiner" in prompt else model(RIGHT)(prompt)      # noqa: E731
    scenes, beats = script()
    assert truth.correct(blind, model(RIGHT), scenes, beats, "Speed", lambda m: None) == 1 and beats[0]["narration"] == RIGHT
    assert "three, five and seven" in truth.FIND                 # lists are worked out in full


AREA, SUM, LINE = r"\int_1^3 k(3-x)\,dx = \frac{k}{2}", r"\frac{k}{2} + \frac{k}{2} = k", "The second area is k over two, so k is one."


def lesson():
    """The Statistics lesson of 2026-12-24: a wrong area, its sum and its result, in three lines that belong together, and a chart the words do not fit."""
    sc = lambda kind, say, **kw: {"kind": kind, "headline": "", "narration": say, **kw}         # noqa: E731
    return [sc("hook", "Welcome to this lesson."), sc("diagram", "The most likely count is two.", diagram={"elements": [
                {"type": "bars", "items": [{"text": "1", "value": 30.0}, {"text": "2", "value": 20.0}]}]}),
            sc("steps", "Let us find the constant.", chapter={"title": "k"}), sc("derive", LINE, steps=[{"tex": AREA}, {"tex": SUM}]),
            sc("diagram", "So the shape is a real density."), sc("photo", "One more thing to see."), sc("photo", "And another one to see."),
            sc("photo", "And one before the end."), sc("photo", "Nearly there now, my friend."), sc("outro", "Goodbye and see you soon.")]


def examiner(errors):
    """A model that reports `errors` ([[(old line, false words, new words), ...], ...]) as long as those lines stand, and always sides with them."""
    def reply(prompt, **kw):
        if "strict university examiner" not in prompt:
            return {"answers": [{"pair": n, "true": "A" if any(new in ln for e in errors for _, _, new in e for ln in version(prompt, n)[0].split("\n") if ln.startswith(">>")) else "B"}
                                for n in range(prompt.count("PAIR "))]}
        at = {ln.split(". ", 1)[1].split("   [")[0]: int(ln.split(".")[0]) for ln in prompt.split("\n") if re.match(r"\d+\. ", ln)}
        return {"errors": [{"wrong": "x", "edits": [{"line": at[line], "old": old, "new": new} for line, old, new in e]} for e in errors if e[0][0] in at]}
    return reply


FIXED = [[(AREA, r"\frac{k}{2}", "2k"), (SUM, r"+ \frac{k}{2} = k", r"+ 2k = \frac{5k}{2}"), (LINE, "k over two, so k is one", "two k, so k is two fifths")],
         [("chart: 1 = 30; 2 = 20", "1 = 30; 2 = 20", "1 = 20; 2 = 30")]]


def test_an_error_in_several_lines_and_a_chart_is_corrected_as_one():
    scenes = lesson()
    out = truth.before(examiner(FIXED), examiner(FIXED), scenes, [], "PDF", lambda m: None)
    assert out["corrected"] == 1 and out["cut"] == out["doubts"] == [] and out["ran"] and out["map"] == list(range(10))
    assert [s["tex"] for s in scenes[3]["steps"]] == [r"\int_1^3 k(3-x)\,dx = 2k", r"\frac{k}{2} + 2k = \frac{5k}{2}"] and "two fifths" in scenes[3]["narration"]
    assert [x["value"] for x in scenes[1]["diagram"]["elements"][0]["items"]] == [20, 30]


def test_a_judge_that_agrees_with_everything_changes_nothing_alone():
    finder, says_yes = examiner(FIXED), examiner(FIXED)
    doubtful = lambda prompt, **kw: finder(prompt, **kw) if "strict university examiner" in prompt else {"answers": []}      # noqa: E731
    scenes = lesson()
    assert truth.correct(doubtful, says_yes, scenes, [], "PDF", lambda m: None) == 0 and scenes == lesson()


def test_corrections_of_neighbouring_lines_are_judged_together():
    apart = [[e] for e in FIXED[0]]
    scenes, prompts = lesson(), []
    model = examiner(apart)
    judge = lambda prompt, **kw: prompts.append(prompt) or model(prompt, **kw)      # noqa: E731
    truth._read(model, judge, truth._spots(scenes, []), "PDF", lambda m: None)
    assert "PAIR 1" not in prompts[0] and "two fifths" in scenes[3]["narration"]
    out = truth.before(examiner([]), lambda p, **kw: prompts.append(p) or {"errors": []}, lesson()[4:], [], "PDF", lambda m: None, solved=[{"statement": "S?", "answer": "seven"}])
    assert "S? ANSWER: seven" in prompts[-1] and out["ran"]


def test_what_is_proved_false_and_not_put_right_is_left_out_as_a_whole_problem():
    scenes, nothing = lesson(), examiner([])
    out = truth.before(nothing, nothing, scenes, [], "PDF", lambda m: None)            # both models miss it; the algebra does not
    assert len(out["cut"]) == 2 and out["map"] == [0, 1, None, None, 2, 3, 4, 5, 6, 7] and not any(s.get("steps") for s in scenes)
    assert scenes[2]["chapter"] == {"title": "k"}                                      # its part now begins on the next shot
    down = lambda *a, **k: None                                                          # noqa: E731
    assert truth.before(down, down, lesson()[4:], [], "PDF", lambda m: None)["ran"] is False      # never a silent pass


def test_the_algebra_judges_results_not_equations_to_solve():
    lines = [AREA, r"\int_1^3 k(3-x)\,dx = 2k", r"\int_0^3 kx\,dx = 1", "a^3 = 0.5", r"\frac{20}{4} = 6", r"\int_0^3 f(x)\,dx = 1",
             r"2\pi = 6.28", r"\int_0^{\pi} \sin(x)\,dx = 3", r"\text{answer: } 7", r"\sin(30) = 0.5", "x + 1 = 2x"]
    found = REAL(lines)                                # in a process of its own, as in a real run
    assert sorted(found) == [0, 4, 7] and "2 k" in found[0]
