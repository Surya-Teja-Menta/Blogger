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


def test_every_service_belongs_to_the_pipeline_and_failures_never_show_the_key(monkeypatch):
    def refused(*a, **k):
        raise RuntimeError("HTTP 401 for sk-secret at https://x/?key=sk-secret")
    monkeypatch.setattr("blogwriter.llm.requests.post", refused)
    for service in get_keys.SERVICES:
        assert get_keys.test(service, "acc:sk-secret") == "HTTP 401"
