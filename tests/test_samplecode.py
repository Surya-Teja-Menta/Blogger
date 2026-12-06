import os

from blogwriter import samplecode

GOOD = """# a token bucket: 3 tokens, one back each tick
tokens = 3
for tick in range(5):
    if tokens > 0:
        tokens -= 1
        print(tick, "allowed")
    else:
        print(tick, "refused")
    if tick % 2:
        tokens += 1"""


def test_code_that_could_reach_files_network_or_secrets_is_refused_before_it_runs():
    assert samplecode.unsafe(GOOD) == ""
    assert "os" in samplecode.unsafe("import os\nprint(1)")
    assert "socket" in samplecode.unsafe("from socket import socket")
    assert "open" in samplecode.unsafe("print(open('x').read())")
    assert "__subclasses__" in samplecode.unsafe("print(().__class__.__subclasses__())") or \
        "__class__" in samplecode.unsafe("print(().__class__.__subclasses__())")
    assert "parse" in samplecode.unsafe("def f(:\n  pass")


def test_the_program_runs_without_the_machines_secrets(monkeypatch):
    monkeypatch.setenv("GH_TOKEN", "secret-value")
    status, out, _ = samplecode.run("import os\nprint(os.environ.get('GH_TOKEN'))")      # run() itself, past the check
    assert status == 0 and out.strip() == "None"
    assert samplecode.run("while True:\n    pass", seconds=2)[0] == 1                      # never hangs the pipeline


def test_a_broken_program_goes_back_once_and_only_a_tested_one_is_kept(tmp_path):
    dull = 'print("1 allowed")\nprint("2 allowed")'
    replies = [{"code": "print(1/0)"}, {"code": dull}, {"code": GOOD, "explain": "Requests spend tokens."}]
    verdicts = [{"ok": False, "why": "nothing is refused"}]          # the last try is not judged: it works, it stays
    asks, logs = [], []

    def model(p, **k):
        asks.append(p)
        return verdicts.pop(0) if p.startswith("A learner will run") else replies.pop(0)
    sample = samplecode.make(model, "Rate limiting", [{"claim": "x"}], logs.append)
    assert sample["output"].splitlines()[0] == "0 allowed" and "ZeroDivisionError" in asks[1]
    assert "nothing is refused" in asks[3] and not replies and not verdicts       # a dull output goes back too
    md = samplecode.markdown(sample)
    assert md.startswith("## Sample Code") and "```python\n# a token bucket" in md and "```text\n0 allowed" in md
    assert " 2| tokens = 3" in samplecode.screen_text(sample)
    samplecode.save(str(tmp_path), sample)
    again = samplecode.for_run(str(tmp_path), lambda *a, **k: 1 / 0, "Rate limiting", [])   # reused, not remade
    assert again == sample


def test_a_topic_that_is_not_about_computing_gets_no_code(tmp_path):
    assert samplecode.make(lambda *a, **k: {"code": ""}, "The French Revolution", []) is None
    assert samplecode.for_run(str(tmp_path), lambda *a, **k: {"code": ""}, "Tides", []) is None
    assert os.path.exists(tmp_path / samplecode.FILE)
