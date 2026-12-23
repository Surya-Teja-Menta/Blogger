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
        assert truth.correct(model(RIGHT), scenes, beats, "Speed", lambda m: None) == 1 and beats[0]["narration"] == RIGHT
        scenes, beats = script()
        assert truth.correct(model(WRONG), scenes, beats, "Speed", lambda m: None) == 0 and beats[0]["narration"] == WRONG


def test_a_broken_reply_changes_nothing():
    for bad in (None, [], {"errors": [{"line": "x"}]}, {"errors": "no"}):
        scenes, beats = script()
        assert truth.correct(lambda *a, **k: bad, scenes, beats, "Speed", lambda m: None) == 0 and (scenes, beats) == script()
