"""Fixing one thing in a finished video (blogwriter/patch.py)."""
import pytest

from blogwriter import patch


def test_an_edit_finds_its_shot_by_number_or_by_time():
    starts, frames = [0, 100, 200, 300], [115, 115, 115, 100]
    assert patch.locate(starts, frames, {"shot": 3}) == 2
    assert patch.locate(starts, frames, {"at": "0:07"}) == 2            # 210 frames: inside shot 3
    assert patch.locate(starts, frames, {"at": "10"}) == 3
    with pytest.raises(ValueError):
        patch.locate(starts, frames, {"shot": 9})
    with pytest.raises(ValueError):
        patch.locate(starts, frames, {})


def test_text_edits_change_the_screen_words_and_never_the_narration():
    scene = {"kind": "diagram", "headline": "Colour map", "narration": "The colour is red.", "kicker": "A",
             "diagram": {"elements": [{"type": "text", "text": "colour"}, {"type": "box", "label": "no colour here"}]}}
    assert patch.apply_text_edit(scene, {"replace": {"colour": "color"}, "label": "New"})
    assert scene["headline"] == "Color map" and scene["narration"] == "The colour is red." and scene["label"] == "New"
    assert scene["diagram"]["elements"][0]["text"] == "color" and scene["diagram"]["elements"][0]["type"] == "text"
    assert not patch.apply_text_edit(scene, {"replace": {"zzz": "y"}})


def test_only_the_changed_shots_are_drawn_again_and_neighbours_merge():
    starts, frames = [0, 100, 200, 300, 400], [115] * 5
    assert patch.ranges([1], starts, frames) == [(100, 214)]
    assert patch.ranges([3, 1], starts, frames) == [(100, 214), (300, 414)]
    assert patch.ranges([1, 2], starts, frames) == [(100, 314)]          # shots 2 and 3 overlap: one range
    g = patch.splice_filter([(100, 214), (300, 414)], 515)
    assert "trim=start_frame=0:end_frame=100" in g and "[1:v]" in g and "[2:v]" in g and "concat=n=5" in g
    assert "trim=start_frame=415" in g
    assert "concat=n=1" in patch.splice_filter([(0, 514)], 515)          # the whole video drawn again


def test_plain_feedback_becomes_shot_edits(monkeypatch):
    scenes = [{"kind": "hook", "narration": "What is a cache?"},
              {"kind": "diagram", "narration": "A cache is a fast store."},
              {"kind": "list", "narration": "A cache is a fast store."}]      # shot 3 repeats shot 2
    seen = {}

    class FakeLLM:
        def __init__(self, s, log): pass
        def complete_json(self, prompt, **kw):
            seen["prompt"] = prompt
            return {"edits": [{"shot": 3, "narration": "So caches also go stale, and that is its own headache."},
                              {"foo": "bar"}]}                                 # the junk edit is dropped

    monkeypatch.setattr(patch, "LLMClient", FakeLLM)
    edits = patch.feedback_edits(scenes, "it keeps repeating the same point", None, lambda *a: None)
    assert edits == [{"shot": 3, "narration": "So caches also go stale, and that is its own headache."}]
    assert "it keeps repeating the same point" in seen["prompt"] and "3. [list]" in seen["prompt"]


def test_feedback_with_no_usable_edits_returns_empty(monkeypatch):
    class FakeLLM:
        def __init__(self, s, log): pass
        def complete_json(self, prompt, **kw):
            raise patch.LLMError("no provider")

    monkeypatch.setattr(patch, "LLMClient", FakeLLM)
    assert patch.feedback_edits([{"kind": "hook", "narration": "x"}], "fix it", None, lambda *a: None) == []


def test_a_cut_shot_leaves_every_kept_frame_in_place():
    T = patch.video.TRANSITION
    frames = [100, 100, 100, 100, 100]
    starts = [sum(frames[:i]) - i * T for i in range(5)]                 # 0, 85, 170, 255, 340
    old_total = sum(frames) - T * 4
    kept, new_starts, shift = patch.cut_timeline([{"frames": f} for f in frames], starts, [2])
    assert [s["frames"] for s in kept] == [100, 100 - T, 100, 100]      # the shot before the cut loses its transition
    removed = patch.cut_frames([2], starts)
    assert removed == [(170, 255 + T)]
    new_total = sum(s["frames"] for s in kept) - T * 3
    assert old_total - new_total == removed[0][1] - removed[0][0]       # the video is shorter by exactly what was cut
    assert shift == [0, 0, None, removed[0][1] - removed[0][0], removed[0][1] - removed[0][0]]
    # shot 4 shows its frame T at the cut, in the cut video and in the saved script alike
    assert new_starts[2] + T == removed[0][0]
    assert patch.cut_runs([3, 1, 2, 6]) == [(1, 3), (6, 6)]
    assert patch.moved(starts[3] + 20, starts, shift) == new_starts[2] + 20
    assert patch.moved(starts[2] + 20, starts, shift) is None           # a cut shot's caption goes with it


def test_the_splice_leaves_cut_frames_out():
    g = patch.splice_filter([], 515, [(100, 215)])
    assert "trim=start_frame=0:end_frame=100" in g and "trim=start_frame=215:end_frame=515" in g and "concat=n=2" in g
    g = patch.splice_filter([(50, 149)], 515, [(100, 215)])             # a redrawn shot running into a cut
    assert "[1:v]trim=start_frame=0:end_frame=50" in g and "concat=n=3" in g


def test_repeats_are_found_by_their_words():
    scenes = [{"narration": "A token bucket refills tokens at a steady rate and spends one per request."},
              {"narration": "Sliding windows count requests over the last minute."},
              {"narration": "Remember, the token bucket refills tokens at a steady rate, one spent per request."}]
    assert patch.alike(scenes) == [(1, 3)]


def test_new_captions_and_subtitles_replace_only_their_shot():
    words = [(0.0, 0.4, "Fixed"), (0.5, 0.9, "line")]
    caps = [{"from": 10, "to": 40, "text": "before"}, {"from": 110, "to": 140, "text": "old"}, {"from": 210, "to": 240, "text": "after"}]
    new = patch.recaption(caps, 100, 100, words)
    assert [c["text"] for c in new] == ["before", "Fixed line", "after"] and new[1]["from"] == 106
    srt = "1\n00:00:00,300 --> 00:00:01,300\nbefore\n\n2\n00:00:03,700 --> 00:00:04,500\nold\n\n3\n00:00:07,000 --> 00:00:08,000\nafter\n"
    out = patch.patch_srt(srt, 100, 100, words)
    assert "old" not in out and "before" in out and "after" in out and "Fixed line" in out


def test_a_video_still_rendering_is_never_picked_to_fix():
    class Client:
        def list_objects_v2(self, **kw):
            return {"Contents": [{"Key": "videos/a/state.zip", "LastModified": 1}, {"Key": "videos/a/long_video_en.mp4", "LastModified": 1},
                                 {"Key": "videos/b/state.zip", "LastModified": 2}]}      # b: saved, still rendering
    assert patch.pick_folder(Client(), "bucket") == "videos/a"
    with pytest.raises(RuntimeError):
        patch.pick_folder(Client(), "bucket", "b")
