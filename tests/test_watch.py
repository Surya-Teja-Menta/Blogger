"""The check of the finished video (blogwriter/watch.py): a fault needs two looks, and a check that did not run is never a pass."""
from blogwriter import email_page, watch

SHOTS = [{"at": 0.0, "seconds": 10.0, "say": "Welcome to this short lesson about areas under a curve."},
         {"at": 70.0, "seconds": 10.0, "say": "The most likely number of parcels for Rohan is two."}]
BEFORE = {"corrected": 1, "cut": [], "doubts": [], "ran": True}


def run(monkeypatch, looks, transcript, before=BEFORE):
    monkeypatch.setattr(watch, "frame_jpeg", lambda *a: b"jpg")
    monkeypatch.setattr(watch, "gemini_json", lambda s, prompt, *a, **k: looks[1] if "Someone says" in prompt else looks[0])
    monkeypatch.setattr(watch, "listen", lambda s, v, shots, log: watch.compare(shots, transcript) if transcript else {"faults": [], "heard": None})
    return watch.check(None, "x.mp4", SHOTS, "T", before, lambda m: None)


FOUND = {"faults": [{"shot": 2, "on_screen": "tallest bar is 1", "wrong": "the tallest bar is one, not two"}, {"shot": 9, "wrong": "no such shot"}]}
ALL = " ".join(s["say"] for s in SHOTS)


def test_a_fault_counts_only_when_the_second_look_agrees(monkeypatch):
    r = run(monkeypatch, (FOUND, {"mistake": True}), ALL)
    assert [(f["shot"], f["at"]) for f in r["faults"]] == [(2, "1:10")] and "1 FAULT(S)" in watch.text(r)
    r = run(monkeypatch, (FOUND, {"mistake": False}), ALL)
    assert not r["faults"] and watch.text(r).startswith("FACT CHECK: passed") and r["heard"] == 1


def test_a_check_that_did_not_run_is_not_a_pass(monkeypatch):
    for looks, said, before in ((({"faults": []}, None), "", BEFORE), ((None, None), ALL, BEFORE), (({"faults": []}, None), ALL, {**BEFORE, "ran": False})):
        r = run(monkeypatch, looks, said, before)
        assert not r["faults"] and "passed" not in watch.text(r)
    assert "did not run" in watch.text({})


def test_a_line_that_is_not_heard_and_an_open_doubt_are_faults(monkeypatch):
    r = run(monkeypatch, ({"faults": []}, None), SHOTS[0]["say"], {**BEFORE, "doubts": ["k is one"]})
    assert [f["shot"] for f in r["faults"]] == [0, 2]


def test_the_email_puts_the_check_above_the_buttons():
    links = {"long_video_en.mp4": "https://x/v"}
    page, text = email_page.build("T", links, None, "", [], "o/r", "run", 4, "", "FACT CHECK: 1 FAULT(S) FOUND. <b>")
    assert page.index("FACT CHECK") < page.index("Upload video") and "#c62828" in page and "&lt;b&gt;" in page and "FACT CHECK" in text
