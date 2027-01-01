import json
import os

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
        {"folder": "r", "item": "short3", "file": "c.mp4", "title": "C", "description": "", "due": 99999, "tries": 0},
        {"folder": "r", "item": "short4", "file": "d.mp4", "title": "D", "description": "", "due": 10, "tries": 0},
        {"folder": "r", "item": "short5", "file": "e.mp4", "title": "E", "description": "", "due": 10, "tries": 0}])
    bucket.files["uploads/r/ig-short5.json"] = "{}"                              # already out: never posted twice
    monkeypatch.setenv("IG_ACCESS_TOKEN", "tok")
    monkeypatch.setattr(instagram, "access_token", lambda s, log=print: "tok")
    monkeypatch.setattr(instagram, "ig_account", lambda token: {"id": "42", "username": "adyora"})
    monkeypatch.setattr(instagram, "for_reels", lambda src, out: None)
    monkeypatch.setattr(instagram, "cover", lambda src, out, title: None)

    class Client:
        def download_file(self, bucket_name, key, path):
            if key.endswith("b.mp4"):
                raise OSError("gone")
            if key.endswith("d.mp4"):
                exc = Exception("Not Found")
                exc.response = {"Error": {"Code": "404"}}
                raise exc

        def upload_file(self, *a, **k):
            pass
    from blogwriter import storage
    monkeypatch.setattr(storage, "_client", lambda s: Client())
    monkeypatch.setattr(storage, "link_for", lambda s, key: "https://signed/" + key)
    posted, covers = [], []
    monkeypatch.setattr(instagram, "publish_reel", lambda token, user, url, text, log=print, **k: (
        posted.append((user, url, text)), covers.append(k["cover_url"]), {"id": "m1", "url": "https://instagram.com/reel/m1"})[2])
    lines = instagram.publish_due(print, now=50)
    assert posted == [("42", "https://signed/instagram/tmp/r_short.mp4", "A")]
    assert covers == ["https://signed/instagram/tmp/r_short.jpg"]
    assert "on Instagram" in lines[0] and "gave up after 3 tries" in lines[1]
    assert "no longer in storage" in lines[2] and len(lines) == 3                 # a deleted file is not tried three times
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


def test_publish_now_queues_only_shorts_already_on_youtube_and_skips_the_wait(bucket, monkeypatch):
    bucket.files["uploads/r/short.json"] = "{}"           # on YouTube
    bucket.files["uploads/r/short2.json"] = "{}"          # on YouTube
    # "short3" is not on YouTube yet: must not be queued or published

    def fake_fetch(folder, names, dest, log):
        import tempfile
        meta = {"short_title": "Main #Shorts", "short_description": "d1",
                "shorts": [{"file": "short_en_2.mp4", "title": "Extra 2", "description": "d2"},
                          {"file": "short_en_3.mp4", "title": "Extra 3", "description": "d3"}]}
        tmp = tempfile.mkdtemp()
        path = os.path.join(tmp, "youtube.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(meta, f)
        return {"youtube.json": path}
    import blogwriter.youtube as yt
    monkeypatch.setattr(yt, "fetch", fake_fetch)
    monkeypatch.setattr(instagram, "access_token", lambda s, log=print: "tok")
    monkeypatch.setattr(instagram, "ig_account", lambda token: {"id": "42", "username": "adyora"})
    monkeypatch.setattr(instagram, "for_reels", lambda src, out: None)
    monkeypatch.setattr(instagram, "cover", lambda src, out, title: None)

    class Client:
        def download_file(self, bucket_name, key, path):
            pass

        def upload_file(self, *a, **k):
            pass
    from blogwriter import storage
    monkeypatch.setattr(storage, "_client", lambda s: Client())
    monkeypatch.setattr(storage, "link_for", lambda s, key: "https://signed/" + key)
    posted = []
    monkeypatch.setattr(instagram, "publish_reel", lambda token, user, url, text, log=print, **k: (
        posted.append(text), {"id": "m1", "url": "https://instagram.com/reel/m1"})[1])
    lines = instagram.publish_now("r", print)
    assert len(lines) == 2 and all("on Instagram" in x for x in lines)
    assert posted == ["Main\n\nd1", "Extra 2\n\nd2"]        # never "short3": not on YouTube


def test_the_instagram_account_is_found_through_the_linked_facebook_page(monkeypatch):
    pages = {"data": [{"id": "p1", "name": "No IG here"},
                      {"id": "p2", "name": "The Page", "instagram_business_account": {"id": "17", "username": "adyoraai"}}]}
    monkeypatch.setattr(instagram, "_call", lambda m, path, token, **k: pages)
    assert instagram.ig_account("tok") == {"id": "17", "username": "adyoraai"}

    monkeypatch.setattr(instagram, "_call", lambda m, path, token, **k: {"data": [{"id": "p1", "name": "No IG"}]})
    with pytest.raises(RuntimeError, match="No IG"):
        instagram.ig_account("tok")


def test_the_cover_shows_the_field_and_the_topic_or_the_whole_question():
    assert instagram.cover_words("Statistics: Random Variables, PMF - What Nobody Tells You #Shorts") == (
        "Statistics", "Random Variables, PMF")
    assert instagram.cover_words("Physics: units and the SI system #Shorts") == ("Physics", "Units and the SI system")
    assert instagram.cover_words("Why is a one-way door safe? #Shorts") == ("", "Why is a one-way door safe?")


def test_a_cover_is_drawn_from_the_short(tmp_path):
    import subprocess
    from PIL import Image
    from blogwriter.footage import ffmpeg_exe
    src, out = str(tmp_path / "s.mp4"), str(tmp_path / "c.jpg")
    subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=270x480:r=5:d=5", src], check=True)
    instagram.cover(src, out, "Why can't you add up continuous probabilities like dice rolls? #Shorts")
    im = Image.open(out)
    assert im.size == (1080, 1920) and im.format == "JPEG"
    assert im.crop((0, 280, 1080, 800)).convert("L").getextrema()[1] > 200       # the title is there


def test_the_cover_goes_to_instagram_with_the_video(monkeypatch):
    sent = []

    def call(method, path, token, **p):
        sent.append((path, p))
        return {"id": "1", "status_code": "FINISHED", "permalink": "u"}
    monkeypatch.setattr(instagram, "_call", call)
    instagram.publish_reel("t", "42", "v", "c", print, cover_url="https://x/c.jpg")
    assert sent[0][0] == "42/media" and sent[0][1]["cover_url"] == "https://x/c.jpg"
