"""The plan's next topic after an upload (videoqueue.planned), the viewers' high times (youtube.peak_times)."""
import calendar
import json
import time

from blogwriter import objects3d, videoqueue as q, youtube


def at(stamp: str) -> float:
    return calendar.timegm(time.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ"))


def setup(tmp_path, monkeypatch, done=(), line=()):
    plan = tmp_path / "plan.tsv"
    plan.write_text("track\tsubject\tlevel\ttopic\tlink\n"
                    "Technical\tStatistics\tintermediate\tStatistics: Mean and median\t\n"
                    "Academic\tPhysics\tadvanced\tPhysics: Newton's laws of motion\t\n"
                    "Research\tAI Research\tintermediate\tAI Research Paper: Attention Is All You Need (Vaswani et al., 2017)\thttps://arxiv.org/abs/1706.03762\n",
                    encoding="utf-8")
    monkeypatch.setattr(q, "PLAN", str(plan))
    monkeypatch.setattr(q, "LINE", str(tmp_path / "now.jsonl"))
    monkeypatch.setattr(q, "DONE", str(tmp_path / "done.jsonl"))
    q.write([{"topic": t, "status": s, "added": "2026-12-01T00:00:00Z"} for t, s in done], q.DONE)
    q.write([{"topic": t, "added": "2026-12-01T00:00:00Z", "id": "x"} for t in line], q.LINE)


def test_after_an_upload_the_next_topic_never_made_is_added_once(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch, done=[("statistics: mean and MEDIAN", "made")])
    item = q.planned()
    assert item["topic"] == "Physics: Newton's laws of motion" and item["plan"] and item["level"] == "advanced"
    assert q.planned() == {}                                 # a second click brings no second video while one waits
    q.pop(item["id"], True)
    nxt = q.planned()
    assert nxt["topic"].startswith("AI Research Paper") and nxt["mode"] == "deep" and "arxiv.org/abs/1706.03762" in nxt["notes"]
    q.pop(nxt["id"], True)
    assert q.planned() == {}                                 # the plan is used up: nothing is made twice


def test_planned_skips_waiting_topics_and_retries_a_failed_one_only_once(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch, done=[("Statistics: Mean and median", "failed"), ("Statistics: Mean and median", "failed")],
          line=["Physics: Newton's laws of motion"])
    assert q.planned()["topic"].startswith("AI Research Paper")


def test_only_a_newly_uploaded_long_video_starts_the_next_topic():
    assert youtube.video_uploaded("Uploaded to YouTube:\n\n- Video: [T](https://youtu.be/x) is uploaded, goes **public** by itself")
    assert not youtube.video_uploaded("Uploaded to YouTube:\n\n- Short: [T](https://youtube.com/shorts/x) is uploaded, now **public**")
    assert not youtube.video_uploaded("Nothing new uploaded:\n\n- Video: already on YouTube as [T](https://youtu.be/x), not uploaded again.")


def test_same_topic_in_other_words():
    assert q.same_topic("Maths: sets, their representations and the power set", "maths - sets their representations and the power set")
    assert not q.same_topic("Statistics: Expected value and variance", "Statistics: Covariance and correlation")


def test_a_topic_already_taught_in_other_words_is_skipped(tmp_path, monkeypatch, capsys):
    made = ["Transformers paper - Attention is all you need", "Statistics: Conditional probability", "Statistics: Bayes' theorem",
            "System Design: real-time updates, polling, long polling, WebSockets and server-sent events",
            "System Design: API styles compared, REST vs GraphQL vs gRPC",
            "AI Research Paper: Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks (Lewis et al., 2020), RAG"]
    for t in ("AI Research Paper: Attention Is All You Need (Vaswani et al., 2017), the Transformer",
              "System Design: WebSockets, Server-Sent Events (SSE), polling and long polling",
              "Machine Learning: Conditional Probability and Bayes' Theorem"):            # two videos teach it together
        assert q.covered(t, made), t
    for t in ("Physics: the transformer", "System Design: REST, SOAP, GraphQL, gRPC and RPC", "Statistics: Conditional expectation",
              "System Design: retrieval-augmented generation"):                           # another subject, a new part, only a paper
        assert q.covered(t, made) == [], t
    setup(tmp_path, monkeypatch, done=[("Statistics: Mean and median", "made"), (made[0], "made")], line=["Physics: Newton's laws of motion"])
    assert q.planned() == {} and "already taught: AI Research Paper: Attention" in capsys.readouterr().out


def test_peak_times_follow_the_indian_day():
    ist = lambda t: time.strftime("%a %H:%M", time.gmtime(t + youtube.IST))       # noqa: E731
    got = {k: ist(t) for k, t in youtube.peak_times(at("2026-12-28T06:00:00Z")).items()}     # Monday 11:30 in India
    assert got == {"video": "Mon 18:30", "short": "Mon 21:00", "short2": "Tue 08:30", "short3": "Tue 13:00"}
    got = {k: ist(t) for k, t in youtube.peak_times(at("2026-12-26T03:00:00Z")).items()}     # Saturday morning
    assert got == {"video": "Sat 17:00", "short": "Sat 20:30", "short2": "Sun 09:30", "short3": "Sun 13:00"}
    late = youtube.peak_times(at("2026-12-28T12:45:00Z"))                                    # 18:15: too close to 18:30
    assert ist(late["video"]) == "Tue 18:30"


def test_research_models_are_complete_presets():
    for name in ("neural network", "transformer block", "attention map", "embedding space", "gan", "diffusion steps",
                 "convolutional network", "rag pipeline", "vector search graph"):
        parts = objects3d.PRESETS[name]()
        assert 6 <= len(parts) <= 24 and any(p.get("label") for p in parts)
        assert all(len(p.get("path", [])) <= 30 for p in parts)          # a tube takes at most 10 points


def test_a_repaired_video_sends_its_one_email_from_storage(monkeypatch):
    import io
    from blogwriter import video
    store = {"videos/F/mail.json": json.dumps({"title": "T", "verdict": "ok", "notes": [], "notes_at": "", "names": ["long_video_en.mp4", "youtube.json"]})}

    class C:
        def get_object(self, Bucket, Key):
            return {"Body": io.BytesIO(store[Key].encode())}

        def download_file(self, bucket, key, path):
            open(path, "w").write("{}")

        def delete_object(self, Bucket, Key):
            store.pop(Key)
    sent = []
    monkeypatch.setattr("blogwriter.storage._client", lambda s: C())
    monkeypatch.setattr(video, "link_for", lambda s, k, c=None: "https://x/" + k)
    monkeypatch.setattr(video.email_page, "button_base", lambda: "")
    monkeypatch.setattr(video, "video_mail", lambda *a: sent.append(a))
    s = type("S", (), {"s3_bucket": "b"})()
    assert video.held_mail(s, "videos/F", "FACT CHECK: passed.", True)
    assert sent[0][11] == "Video ready" and "long_video_en.mp4" in sent[0][4]
    assert not video.held_mail(s, "F", "x", True)              # sent once: nothing left to send


def test_look_again_names_the_shots_still_wrong(monkeypatch):
    from blogwriter import patch
    monkeypatch.setattr(patch.watch, "look", lambda *a, **k: {"faults": [{"shot": 3, "at": "1:00", "what": "wrong label"}], "seen": 1})
    monkeypatch.setattr(patch.watch, "listen", lambda *a, **k: {"faults": [], "heard": 1.0})
    text, bad = patch.look_again(None, "", [{"frames": 30}] * 4, [0, 30, 60, 90], [2], "T", print)
    assert bad == [3] and text.startswith("CHECKED AGAIN, STILL WRONG")
    monkeypatch.setattr(patch.watch, "look", lambda *a, **k: {"faults": [], "seen": 1})
    assert patch.look_again(None, "", [{"frames": 30}] * 4, [0, 30, 60, 90], [2], "T", print) == ("Checked again: nothing wrong found.", [])


def test_an_unverified_video_is_made_once_more_then_the_plan_moves_on(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    first = q.planned()
    q.pop(first["id"], False)
    again = q.retry(first["id"])
    assert again["topic"] == first["topic"] and again["plan"] and again["id"] != first["id"]
    q.pop(again["id"], False)
    nxt = q.retry(again["id"])                                   # two failures: dropped, the next planned topic instead
    assert nxt["topic"] == "Physics: Newton's laws of motion"


def test_a_manual_topic_is_retried_once_and_then_left(tmp_path, monkeypatch):
    setup(tmp_path, monkeypatch)
    item = q.push("Geography: monsoons")
    q.pop(item["id"], False)
    again = q.retry(item["id"])
    q.pop(again["id"], False)
    assert again["topic"] == "Geography: monsoons" and q.retry(again["id"]) == {}


def test_a_video_still_wrong_after_its_repair_is_never_emailed(monkeypatch):
    import io
    from blogwriter import video
    store = {"videos/F/mail.json": "{}"}

    class C:
        def get_object(self, Bucket, Key):
            return {"Body": io.BytesIO(store[Key].encode())}

        def delete_object(self, Bucket, Key):
            store.pop(Key)
    sent = []
    monkeypatch.setattr("blogwriter.storage._client", lambda s: C())
    monkeypatch.setattr(video, "video_mail", lambda *a: sent.append(a))
    assert not video.held_mail(type("S", (), {"s3_bucket": "b"})(), "F", "x", False) and not sent and not store


def test_remotion_never_gives_a_flag_twice(monkeypatch):
    """The repair passes --timeout itself; given twice, Remotion refuses to start (every repair failed 24-26 Dec)."""
    from blogwriter import video
    seen = []

    class R:
        returncode, stderr, stdout = 0, "", ""
    monkeypatch.setattr(video.subprocess, "run", lambda cmd, **kw: seen.append(cmd) or R())
    video.remotion(["render", "src/index.jsx", "Long", "x.mp4", "--timeout=240000"], print)
    flags = [a.split("=")[0] for a in seen[0] if a.startswith("--")]
    assert flags.count("--timeout") == 1 and "--gl" in flags and "--log" in flags
