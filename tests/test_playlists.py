"""The three playlists (blogwriter/playlists.py): which one a lesson goes to, and that nothing is added twice."""
from blogwriter import playlists, youtube
from blogwriter.playlists import DESIGN, ML, STATS, classify


def test_every_lesson_goes_to_its_own_playlist():
    for topic, name in {
        "20261214_161840_Machine_Learning_Bias_Variance_Trade_off": ML,      # "variance" alone would say Statistics
        "20261202_124102_Transformers_paper_Attention_is_all_you_": ML,
        "20261120_091609_What_is_Machine_Learning": ML,
        "How does quantum physics improve reinforcement learning": ML,
        "20261204_061342_Probability_basics_and_Fundamentals": STATS,
        "Statistics: Sampling methods and bias": STATS,
        "20261126_114634_System_Design_cache_invalidation_cache_s": DESIGN,
        "Kafka vs RabbitMQ message queues": DESIGN,
        "The history of tea": "",
    }.items():
        assert classify(topic) == name, topic
    assert classify("20261201_000000_x", "The mistake almost everyone makes", ["Bayes theorem", "probability"]) == STATS


class Channel:
    """Enough of the YouTube API for playlists."""
    def __init__(self, lists):
        self.lists, self.made = {k: list(v) for k, v in lists.items()}, 0

    def api(self, token, method, path, params, body=None):
        if path == "channels":
            return {"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "up"}}}]}
        if path == "videos":
            def video(vid, title, length, day):
                return {"id": vid, "snippet": {"title": title, "publishedAt": day}, "contentDetails": {"duration": length}}
            return {"items": [video("new", "Z-scores", "PT9M", "2026-12-02"), video("old", "Databases explained", "PT1H2M", "2026-12-01"),
                              video("s", "Median #Shorts", "PT40S", "2026-12-03"), video("tea", "Tea", "PT9M", "2026-12-04")]}
        if method == "GET" and path == "playlists":
            return {"items": [{"id": k, "snippet": {"title": k}} for k in self.lists if k != "up"]}
        if method == "GET":
            return {"items": [{"contentDetails": {"videoId": v}} for v in self.lists[params["playlistId"]]]}
        if path == "playlists":
            self.made += 1
            self.lists[body["snippet"]["title"]] = []
            return {"id": body["snippet"]["title"]}
        self.lists[body["snippet"]["playlistId"]].append(body["snippet"]["resourceId"]["videoId"])
        return {}


def test_playlists_are_created_once_and_a_video_is_never_added_twice(monkeypatch):
    ch = Channel({"up": ["new", "old", "s", "tea"], "statistics": []})       # the owner's own spelling is reused
    monkeypatch.setattr(playlists, "api", ch.api)
    monkeypatch.setattr(playlists, "topics", lambda log=print: {})
    monkeypatch.setattr(youtube, "access_token", lambda: "tok")
    quiet = lambda *_: None
    assert playlists.organize(preview=True, log=quiet) == 2 and ch.lists["statistics"] == [] and not ch.made
    assert playlists.organize(log=quiet) == 2
    assert ch.lists["statistics"] == ["new"] and ch.lists[DESIGN] == ["old"] and ch.made == 1     # no Short, no tea
    assert playlists.organize(log=quiet) == 0
    assert "already in Statistics" in playlists.file_video("tok", "new", "Statistics: Z-scores", log=quiet)
    assert "added to Machine" in playlists.file_video("tok", "m", "Machine Learning: Features", log=quiet) and ch.lists[ML] == ["m"]


def test_a_playlist_problem_never_costs_the_upload_report(monkeypatch):
    def broken(*a, **k):
        raise RuntimeError("YouTube playlists 403")
    monkeypatch.setattr(playlists, "api", broken)
    assert "not added to Statistics" in playlists.file_video("tok", "v", "Statistics: Mean", log=lambda *_: None)
    assert playlists.seconds("PT1H2M3S") == 3723 and playlists.seconds("PT40S") == 40
