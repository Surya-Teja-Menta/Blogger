import json

import pytest

from blogwriter import instagram


class Bucket:
    """The private bucket, in memory."""
    def __init__(self):
        self.files = {}

    def get(self, s, key, s3=None):
        return self.files.get(key, "")

    def put(self, s, key, text, mime="", s3=None):
        self.files[key] = text
        return True

    def remove(self, s, key, s3=None):
        self.files.pop(key, None)


@pytest.fixture
def bucket(monkeypatch):
    b = Bucket()
    from blogwriter import storage
    monkeypatch.setattr(storage, "get_text", b.get)
    monkeypatch.setattr(storage, "put_text", b.put)
    monkeypatch.setattr(storage, "remove", b.remove)
    return b


def test_the_caption_drops_links_and_the_shorts_tag():
    text = instagram.caption("Why rate limits exist #Shorts",
                             "A bucket of tokens.\nWatch the full lesson: https://youtu.be/x\n#systemdesign #Shorts")
    assert text == "Why rate limits exist\n\nA bucket of tokens.\n#systemdesign"


def test_a_short_is_queued_once_and_never_after_it_is_on_instagram(bucket):
    e = {"item": "short", "file": "short_en.mp4", "title": "t", "description": "d", "due": 100}
    assert len(instagram.enqueue(None, "run1", [e], print)) == 1
    assert instagram.enqueue(None, "run1", [e], print) == []                   # a second click adds nothing
    bucket.files["uploads/run1/ig-short2.json"] = "{}"
    assert instagram.enqueue(None, "run1", [{**e, "item": "short2"}], print) == []
    assert [q["item"] for q in json.loads(bucket.files[instagram.QUEUE])] == ["short"]


def test_only_due_reels_are_published_and_a_failing_one_is_retried_then_dropped(bucket, monkeypatch):
    bucket.files[instagram.QUEUE] = json.dumps([
        {"folder": "r", "item": "short", "file": "a.mp4", "title": "A", "description": "", "due": 10, "tries": 0},
        {"folder": "r", "item": "short2", "file": "b.mp4", "title": "B", "description": "", "due": 10, "tries": 2},
        {"folder": "r", "item": "short3", "file": "c.mp4", "title": "C", "description": "", "due": 999, "tries": 0}])
    monkeypatch.setenv("IG_ACCESS_TOKEN", "tok")
    monkeypatch.setattr(instagram, "access_token", lambda s, log=print: "tok")
    monkeypatch.setattr(instagram, "ig_account", lambda token: {"id": "42", "username": "adyora"})
    monkeypatch.setattr(instagram, "for_reels", lambda src, out: None)

    class Client:
        def download_file(self, bucket_name, key, path):
            if key.endswith("b.mp4"):
                raise OSError("gone")

        def upload_file(self, *a, **k):
            pass
    from blogwriter import storage
    monkeypatch.setattr(storage, "_client", lambda s: Client())
    monkeypatch.setattr(storage, "link_for", lambda s, key: "https://signed/" + key)
    posted = []
    monkeypatch.setattr(instagram, "publish_reel", lambda token, user, url, text, log=print: (
        posted.append((user, url, text)), {"id": "m1", "url": "https://instagram.com/reel/m1"})[1])
    lines = instagram.publish_due(print, now=50)
    assert posted == [("42", "https://signed/instagram/tmp/r_short.mp4", "A")]
    assert "on Instagram" in lines[0] and "gave up after 3 tries" in lines[1]
    assert [q["item"] for q in json.loads(bucket.files[instagram.QUEUE])] == ["short3"]      # not due yet: waits
    assert json.loads(bucket.files["uploads/r/ig-short.json"])["id"] == "m1"
    assert not any(k.startswith("instagram/tmp/") for k in bucket.files)


def test_an_error_never_carries_the_token(monkeypatch):
    import requests

    def boom(*a, **k):
        raise requests.ConnectionError("Max retries exceeded with url: /me?access_token=SECRET123")
    monkeypatch.setattr(requests, "request", boom)
    with pytest.raises(RuntimeError) as err:
        instagram._call("GET", "me", "SECRET123")
    assert "SECRET123" not in str(err.value) and err.value.__cause__ is None


def test_the_instagram_account_is_found_through_the_linked_facebook_page(monkeypatch):
    pages = {"data": [{"id": "p1", "name": "No IG here"},
                      {"id": "p2", "name": "The Page", "instagram_business_account": {"id": "17", "username": "adyoraai"}}]}
    monkeypatch.setattr(instagram, "_call", lambda m, path, token, **k: pages)
    assert instagram.ig_account("tok") == {"id": "17", "username": "adyoraai"}

    monkeypatch.setattr(instagram, "_call", lambda m, path, token, **k: {"data": [{"id": "p1", "name": "No IG"}]})
    with pytest.raises(RuntimeError, match="No IG"):
        instagram.ig_account("tok")
