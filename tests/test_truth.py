"""The truth check (blogwriter/truth.py): a false line is put right only when a second, blind look agrees."""
import json
import re

from blogwriter import truth

WRONG = "Speed is just length times time, nothing more."
RIGHT = "Speed is just length divided by time, nothing more."


def model(side):
    def reply(prompt, **kw):
        if "strict university examiner" in prompt:
            n = int(re.search(rf"^(\d+)\. {re.escape(WRONG)}", prompt, re.M).group(1))
            return {"errors": [{"line": n, "wrong": "times", "old": "times time", "new": "divided by time"},
                               {"line": 0, "old": "words not there", "new": "x"}, {"line": 99, "old": "a", "new": "b"}]}
        pairs = json.loads(prompt[prompt.index("["):prompt.rindex("]\nReply") + 1])
        assert len(pairs) == 1                                   # the unusable ones never get this far
        return {"answers": [{"pair": 0, "true": "A" if pairs[0]["A"] == side else "B"}]}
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
    for old, new, want in (("= 6", "= 5", r"v = \frac{20}{4} = 5"), (r"\frac{20}{4}", "20/4", step)):
        def reply(prompt, **kw):
            if "strict university examiner" in prompt:
                n = next(int(ln.split(".")[0]) for ln in prompt.split("\n") if ln.endswith(step))
                return {"errors": [{"line": n, "wrong": "20/4", "old": old, "new": new}]}
            pairs = json.loads(prompt[prompt.index("["):prompt.rindex("]\nReply") + 1])
            return {"answers": [{"pair": 0, "true": "A" if pairs[0]["A"] != step else "B"}]}
        scenes = [{"headline": "", "narration": "", "steps": [{"tex": step, "note": ""}]}]
        truth.correct(reply, reply, scenes, [], "Speed", lambda m: None)
        assert scenes[0]["steps"][0]["tex"] == want


def test_what_one_model_misses_the_other_one_finds():
    blind = lambda prompt, **kw: {"errors": []} if "strict university examiner" in prompt else model(RIGHT)(prompt)      # noqa: E731
    scenes, beats = script()
    assert truth.correct(blind, model(RIGHT), scenes, beats, "Speed", lambda m: None) == 1 and beats[0]["narration"] == RIGHT
    assert "three, five and seven" in truth.FIND                 # lists are worked out in full
