"""The plan's next topic after an upload (videoqueue.planned), the viewers' high times (youtube.peak_times)."""
import calendar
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
