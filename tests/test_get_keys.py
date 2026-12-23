"""tools/get_keys.py: storing a key must never lose another line or another key."""
import importlib.util
import os

import pytest

pytest.importorskip("tkinter")
spec = importlib.util.spec_from_file_location("get_keys", os.path.join(os.path.dirname(__file__), "..", "tools", "get_keys.py"))
get_keys = importlib.util.module_from_spec(spec)
spec.loader.exec_module(get_keys)


def test_only_the_named_line_of_env_changes():
    text = "A=1\r\n# ZAI_API_KEYS=old\r\nZAI_API_KEYS=x\r\nB=2"
    assert get_keys.with_line(text, "ZAI_API_KEYS", "x,y\\1") == "A=1\r\n# ZAI_API_KEYS=old\r\nZAI_API_KEYS=x,y\\1\r\nB=2"
    assert get_keys.with_line("A=1", "B", "2") == "A=1\nB=2\n"


def test_the_whole_way_of_a_key_and_none_of_it_in_the_log(monkeypatch, tmp_path, capsys):
    key, sent = "sk-" + "a1" * 12, []
    (tmp_path / ".env").write_text("A=1\n", encoding="utf-8")
    monkeypatch.setattr(get_keys, "ROOT", tmp_path)
    monkeypatch.setattr(get_keys, "LOG", tmp_path / "output" / "log")
    monkeypatch.setattr(get_keys.webbrowser, "open", lambda url: True)
    monkeypatch.setattr(get_keys, "clipboard", lambda clear=False: key)
    monkeypatch.setattr(get_keys, "test", lambda s, k: "OK")
    monkeypatch.setattr("builtins.input", lambda q: "")
    monkeypatch.setattr(get_keys.subprocess, "run", lambda cmd, **kw: sent.append((cmd, kw["input"])) or type("R", (), {"returncode": 0}))
    get_keys.collect("mistral", ["old"], set())
    assert (tmp_path / ".env").read_text(encoding="utf-8") == f"A=1\nMISTRAL_API_KEYS=old,{key}\n"
    assert sent == [(["gh", "secret", "set", "MISTRAL_API_KEYS"], f"old,{key}")]                      # by stdin, never on the command line
    assert key not in (tmp_path / "output" / "log").read_text(encoding="utf-8") + capsys.readouterr().out


def test_every_service_belongs_to_the_pipeline_and_failures_never_show_the_key(monkeypatch):
    def refused(*a, **k):
        raise RuntimeError("HTTP 401 for sk-secret at https://x/?key=sk-secret")
    monkeypatch.setattr("blogwriter.llm.requests.post", refused)
    for service in get_keys.SERVICES:
        assert get_keys.test(service, "acc:sk-secret") == "HTTP 401"
