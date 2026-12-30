"""Fix one thing in a finished video, and get the whole video back in minutes instead of three hours.

The make job saves the video's working folder (the picture script long.json, every shot's narration clip, the music) next
to the finished video in the storage bucket (videos/<run>/state.zip). This tool takes the newest video (or the one named),
changes only what you ask, redraws only the shots that changed, and puts them back into the finished video:

  edits (JSON, one object per change):  [{"shot": 12, "narration": "new text"},
                                        {"at": "3:12", "headline": "Fixed title", "replace": {"colour": "color"}}]
  shot       the shot number (1 = the first shot); or  at  a time like "3:12" inside that shot
  narration  the new spoken text of the shot (spoken again in the owner's voice, fitted into the same time)
  respeak    true: speak the shot's existing narration again, unchanged (e.g. after a SPEECH_FIXES pronunciation fix)
  headline / kicker / label   the shot's on-screen words
  replace    {"old": "new"} in every on-screen word of the shot (a typo in a diagram label, a formula)

Only the changed shots are rendered again; the rest of the picture is cut from the old video, so the length of every shot
stays the same (a new narration is fitted into its shot: shorter is padded, up to 30% longer is sped up). The sound is mixed
again (it takes about two minutes) when a narration changed. The Short and the thumbnail are not touched.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from typing import List, Optional, Tuple

from . import sfx, storage, video, watch
from .config import Settings
from .llm import LLMClient, LLMError

FPS, LEAD = video.FPS, video.LEAD
JOB = os.path.join(video.VIDEO_APP, "public", "job")

FEEDBACK_PROMPT = """The owner watched this finished video and wrote a note on what to fix:
"[feedback]"

Here is the whole script, one line per shot ([n] shots): shot number, [kind] and the spoken narration.
[rows]
[hints]
Work out the SMALLEST set of shot changes that answers the note, and return JSON:
{"edits": [{"shot": <shot number, 1 = the first>, "narration": "<the new spoken line>"}, {"shot": <n>, "cut": true}]}
Rules:
- Touch only the shots the note is about; leave every other shot out. If nothing clearly needs fixing, return no edits.
- Repetition: a shot that only says again what an earlier shot already said is CUT ({"shot": n, "cut": true}): the
  video simply skips it. A repeat that also carries something the video needs is rewritten to say only the new part.
  Check the story still flows across a cut (the shot after it must not lean on the cut one). Never cut the first or
  the last shot, and cut at most a quarter of the shots.
- Each new narration stays within a few words of the length of the line it replaces (the shot's picture lasts a fixed time).
- Keep the narrator's voice and every fact; invent no new numbers.
- Instead of (or as well as) narration you may set "headline", "kicker" or "label" (a shot's on-screen words), or
  "replace": {"old wording": "new wording"} to change a word everywhere in a shot."""
FAULT_PROMPT = """One shot of a finished lesson has a mistake that two examiners saw: "{fault}"
The words spoken over it: "{say}"
Everything written in the shot, as data: {scene}

Say how to put it right with the smallest change, as JSON, one of:
{{"replace": {{"wrong text exactly as in the data": "right text"}}}}    the mistake is in written words, numbers or a formula (up to 4 pairs; each "old" long enough to hit only what is wrong)
{{"narration": "..."}}    the spoken words are false and the picture is right: the whole new line, at most {n} words, no new numbers
{{"cut": true}}    the picture itself is wrong (its shape, a body, things in the wrong place), or you are not sure
A shot fewer is better than a false one."""
# no note given: the reviewer looks for what a viewer would mind most, repeats above all
AUTO_NOTE = ("No note was given: review it yourself as a demanding viewer who hears it once, start to end, and fix only "
             "clear problems of these kinds (repeats first):\n" + video.STORY_PROBLEMS)


# ------------------------------------------------------------------------------------------ finding and changing shots
def locate(starts: List[int], frames: List[int], edit: dict) -> int:
    """The index (from 0) of the shot an edit names: `shot` (1-based) or `at` ("3:12" or seconds)."""
    n = len(starts)
    if edit.get("shot") is not None:
        k = int(edit["shot"]) - 1
    elif edit.get("at") is not None:
        raw = str(edit["at"]).strip()
        secs = sum(float(p) * 60 ** i for i, p in enumerate(reversed(raw.split(":"))))
        f = int(secs * FPS)
        k = max((i for i in range(n) if starts[i] <= f), default=0)
    else:
        raise ValueError(f"an edit needs a shot or an at: {edit}")
    if not 0 <= k < n:
        raise ValueError(f"there is no shot {k + 1} (the video has {n})")
    return k


def _swap(value, old: str, new: str):
    """`old` replaced by `new` in every string inside the value (lists and dicts included)."""
    if isinstance(value, str):      # any case; a capital stays a capital
        return re.sub(re.escape(old), lambda m: new[:1].upper() + new[1:] if m.group()[:1].isupper() else new, value, flags=re.I)
    if isinstance(value, list):
        return [_swap(v, old, new) for v in value]
    if isinstance(value, dict):
        return {k: (v if k in ("narration", "kind", "type", "src", "image", "images") else _swap(v, old, new)) for k, v in value.items()}
    return value


def apply_text_edit(scene: dict, edit: dict) -> bool:
    """headline, kicker, label and replace of one edit applied to the scene (changed in place); True if anything changed."""
    before = json.dumps(scene, sort_keys=True)
    for key in ("headline", "kicker", "label"):
        if edit.get(key) is not None:
            scene[key] = str(edit[key])
    for old, new in (edit.get("replace") or {}).items():
        for key in list(scene):
            if key not in ("narration", "kind", "frames", "cam", "images", "src"):
                scene[key] = _swap(scene[key], str(old), str(new))
    return json.dumps(scene, sort_keys=True) != before


# ------------------------------------------------------------------------------------------------- captions and subtitles
def recaption(captions: List[dict], start: int, frames: int, words: list) -> List[dict]:
    """The caption lines of one shot replaced by lines made from its new words (frames counted from the video's start)."""
    keep = [c for c in captions if not (start + LEAD - 2 <= c["from"] < start + frames)]
    new = [{"from": start + LEAD + round(a * FPS), "to": start + LEAD + round(b * FPS), "text": line}
           for a, b, line in video.word_lines(words, 0, 42)]
    return sorted(keep + new, key=lambda c: c["from"])


def _cues(text: str) -> List[tuple]:
    """(start s, end s, text) of every cue of a subtitle file."""
    def secs(ts):
        h, m, rest = ts.split(":")
        s, ms = rest.split(",")
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        rows = block.splitlines()
        if len(rows) >= 3 and "-->" in rows[1]:
            a, b = (secs(x.strip()) for x in rows[1].split("-->"))
            cues.append((a, b, " ".join(rows[2:])))
    return cues


def patch_srt(text: str, start: int, frames: int, words: list) -> str:
    """The subtitle file with the cues of one shot replaced (the file's cues are whole seconds-based blocks)."""
    cues = _cues(text)
    lo, hi = (start + LEAD) / FPS - 0.05, (start + frames) / FPS
    cues = [c for c in cues if not lo <= c[0] < hi]
    base = (start + LEAD) / FPS
    cues += [(base + a, base + b, t) for a, b, t in video.word_lines(words, 0, 84)]
    return video.srt(sorted(cues))


# -------------------------------------------------------------------------------------------------------- the splice itself
def ranges(edited: List[int], starts: List[int], frames: List[int]) -> List[Tuple[int, int]]:
    """The frame ranges (first, last inclusive) to draw again: each edited shot, neighbours merged."""
    out: List[Tuple[int, int]] = []
    for k in sorted(set(edited)):
        a, b = starts[k], starts[k] + frames[k] - 1
        if out and a <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def splice_filter(spans: List[Tuple[int, int]], total_frames: int, cuts: List[Tuple[int, int]] = ()) -> str:
    """ffmpeg filter graph: the old video's frames outside the spans, the new segments (inputs 1..n) inside them, and the
    old timeline's frame ranges in `cuts` ([first, end) each) left out."""
    pieces, prev = [], 0            # (input, first frame, end frame, where the input's frame 0 sits), on the old timeline
    for i, (a, b) in enumerate(spans):
        if a > prev:
            pieces.append((0, prev, a, 0))
        pieces.append((i + 1, a, b + 1, a))
        prev = b + 1
    if prev < total_frames:
        pieces.append((0, prev, total_frames, 0))
    for ca, cb in cuts:
        pieces = [p for x in pieces for p in ((x[0], x[1], min(x[2], ca), x[3]), (x[0], max(x[1], cb), x[2], x[3]))
                  if p[1] < p[2]]
    parts = [f"[{n}:v]trim=start_frame={a - z}:end_frame={b - z},setpts=PTS-STARTPTS[p{k}]"
             for k, (n, a, b, z) in enumerate(pieces)]
    return ";".join(parts + [f"{''.join(f'[p{k}]' for k in range(len(pieces)))}concat=n={len(pieces)}:v=1:a=0[v]"])


# ----------------------------------------------------------------------------------------------------- cutting whole shots
# A cut shot leaves the finished video as a clean hard cut, nothing drawn again: the picture jumps from the shot before
# it straight to the next kept shot once that one has fully arrived (its transition in goes with the cut). The shot
# before is TRANSITION frames shorter in the saved script, so every kept frame keeps its place for a later fix; the next
# shot's voice starts a moment before the picture changes (an L-cut). The soundtrack is mixed again on the new timeline.
def cut_runs(cuts: List[int]) -> List[Tuple[int, int]]:
    """Cut shots, consecutive ones merged: [(first, last)] inclusive."""
    out: List[Tuple[int, int]] = []
    for k in sorted(set(cuts)):
        if out and k == out[-1][1] + 1:
            out[-1] = (out[-1][0], k)
        else:
            out.append((k, k))
    return out


def cut_frames(cuts: List[int], starts: List[int]) -> List[Tuple[int, int]]:
    """The old video's frames each run of cut shots removes, [first, end). Never the first or last shot."""
    return [(starts[a], starts[b + 1] + video.TRANSITION) for a, b in cut_runs(cuts)]


def cut_timeline(scenes: List[dict], starts: List[int], cuts: List[int]) -> tuple:
    """(kept scenes, their starts, shift): shift[i] = how many frames old shot i moved earlier, None if it was cut."""
    drop, shorter = set(cuts), {a - 1 for a, _ in cut_runs(cuts)}
    kept = [dict(sc, frames=sc["frames"] - (video.TRANSITION if i in shorter else 0))
            for i, sc in enumerate(scenes) if i not in drop]
    new_starts = [sum(s["frames"] for s in kept[:j]) - j * video.TRANSITION for j in range(len(kept))]
    shift, j = [], 0
    for i in range(len(scenes)):
        if i in drop:
            shift.append(None)
        else:
            shift.append(starts[i] - new_starts[j])
            j += 1
    return kept, new_starts, shift


def owner(frame: int, starts: List[int]) -> int:
    """The shot whose narration a frame belongs to (a caption, a reaction, a subtitle cue)."""
    return max((i for i, st in enumerate(starts) if st + LEAD - 2 <= frame), default=0)


def moved(frame: int, starts: List[int], shift: list) -> Optional[int]:
    d = shift[owner(frame, starts)]
    return None if d is None else frame - d


def move_srt(text: str, starts: List[int], shift: list) -> str:
    cues = []
    for a, b, t in _cues(text):
        d = shift[owner(round(a * FPS), starts)]
        if d is not None:
            cues.append((a - d / FPS, b - d / FPS, t))
    return video.srt(cues)


alike = video.alike          # the same repeat detector the story editor uses before a video is made


def video_frames(path: str) -> int:
    out = subprocess.run([video.ffmpeg_exe(), "-hide_banner", "-i", path, "-map", "0:v:0", "-c", "copy", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    return int(re.findall(r"frame=\s*(\d+)", out)[-1])


# ----------------------------------------------------------------------------------------------------------- the whole job
def fit(words: list, wav: str, frames: int) -> list:
    """A new narration clip fitted into its shot: sped up (at most 30%, pitch kept) when it runs past the shot, else left
    as it is (the picture simply holds). Returns the words' timings, moved to match."""
    seconds = words[-1][1] + 0.3
    room = (frames - LEAD - 4) / FPS
    if seconds <= room:
        return words
    tempo = seconds / room
    if tempo > video.MAX_TEMPO:
        raise ValueError(f"the new narration is {seconds:.1f}s but the shot has {room:.1f}s (at most {room * video.MAX_TEMPO:.1f}s "
                         "with a faster delivery): shorten it")
    tmp = wav + ".fast.wav"
    video.ffmpeg(["-i", wav, "-filter:a", f"atempo={tempo:.4f}", "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", tmp])
    os.replace(tmp, wav)
    return [(a / tempo, b / tempo, w) for a, b, w in words]


def pick_folder(client, bucket: str, want: str = "") -> str:
    """The newest video folder that has both its saved state and its finished video (the state is saved before the
    render: a video still rendering, or whose render failed, has a state but nothing to fix yet)."""
    objs = client.list_objects_v2(Bucket=bucket, Prefix="videos/").get("Contents", [])
    done = {o["Key"].rsplit("/", 1)[0] for o in objs if o["Key"].endswith("/long_video_en.mp4")}
    keys = [o for o in objs if o["Key"].endswith("/state.zip") and o["Key"].rsplit("/", 1)[0] in done]
    if want:
        keys = [o for o in keys if want in o["Key"]]
    if not keys:
        raise RuntimeError("no finished video with a saved state found (a video still rendering, or made before this "
                           "feature, cannot be fixed)")
    return max(keys, key=lambda o: o["LastModified"])["Key"].rsplit("/", 1)[0]


def feedback_edits(scenes: List[dict], feedback: str, s: Settings, log) -> list:
    """The owner's plain-English note turned into patch edits: the model reads the whole numbered script and returns
    [{"shot": n, "narration": "..."}] changes (same kind the Fix-a-video workflow takes as JSON). Used when feedback
    was given instead of hand-written edits, e.g. "it keeps repeating the same points"."""
    rows = "\n".join(f'{i + 1}. [{sc.get("kind")}] {str(sc.get("narration", "")).strip()}' for i, sc in enumerate(scenes))
    pairs = alike(scenes)[:30]
    hints = ("\nShots whose words overlap a lot (check each pair: a real repeat, or only the same topic words?): "
             + ", ".join(f"{a} & {b}" for a, b in pairs) + "\n") if pairs else ""
    prompt = (FEEDBACK_PROMPT.replace("[feedback]", " ".join(feedback.split()))
              .replace("[n]", str(len(scenes))).replace("[rows]", rows).replace("[hints]", hints))
    try:
        reply = LLMClient(s, log).complete_json(prompt, max_tokens=6000)
    except LLMError as exc:
        log(f"the feedback could not be turned into edits: {str(exc)[:120]}")
        return []
    raw = (reply.get("edits") if isinstance(reply, dict) else reply) or []
    return [e for e in raw if isinstance(e, dict) and (e.get("shot") is not None or e.get("at") is not None)][:40]


def cure(scene: dict, edit: dict, ask, log) -> dict:
    """The edit for a shot the last check found wrong (watch.repairs): corrected words where that is enough, else the shot goes."""
    say, kept = str(scene.get("narration", "")), {k: v for k, v in edit.items() if k != "fault"}
    seen = {k: v for k, v in scene.items() if k not in ("narration", "images", "src", "frames", "cam", "video")}
    n = max(6, len(say.split()))
    try:
        reply = ask(FAULT_PROMPT.format(fault=edit["fault"], say=say, scene=json.dumps(seen, ensure_ascii=False)[:9000], n=n), max_tokens=1500, temperature=0.1)
    except LLMError as exc:
        log(f"no answer on how to repair shot {edit['shot']}: {str(exc)[:80]}")
        reply = {}
    reply = reply if isinstance(reply, dict) else {}
    pairs = {str(a): str(b) for a, b in (reply.get("replace") or {}).items() if len(str(a).strip()) > 1} if isinstance(reply.get("replace"), dict) else {}
    line = " ".join(str(reply.get("narration") or "").split())
    if pairs and len(pairs) <= 4 and apply_text_edit(json.loads(json.dumps(scene)), {"replace": pairs}):
        return {**kept, "replace": pairs}
    if line and line != say and len(line.split()) <= n and video._verified(line, say):
        return {**kept, "narration": line}
    return {"shot": edit["shot"], "cut": True}


def look_again(s: Settings, path: str, scenes: List[dict], starts: List[int], shots: List[int], title: str, log) -> Tuple[str, List[int]]:
    """The new shots of the fixed video, read again and heard: one line for the email, and the shots (from 1) still wrong."""
    rows = [{"at": a / FPS, "seconds": sc["frames"] / FPS, "say": str(sc.get("narration", ""))} for a, sc in zip(starts, scenes)]
    seen, heard = watch.look(s, path, rows, title, log, only=shots), watch.listen(s, path, rows, log)
    faults = seen["faults"] + heard["faults"]
    if faults:
        return ("CHECKED AGAIN, STILL WRONG: " + "; ".join(f"at {f['at']}: {f['what']}" for f in faults),
                sorted({f["shot"] for f in faults if f.get("shot")}))
    if seen["seen"] >= len(shots) and heard["heard"] is not None:
        return "Checked again: nothing wrong found.", []
    return "The second check did not run completely: watch the changed places yourself.", [0]


def main() -> int:
    log = print
    s = Settings.from_env()
    c = storage._client(s)
    folder = pick_folder(c, s.s3_bucket, os.environ.get("PATCH_RUN", "").strip())
    given = (os.environ.get("PATCH_EDITS") or "").strip() or "[]"
    from_check = given == "checked"
    if from_check:                     # what the last check of this video found (watch.send_repairs)
        given = c.get_object(Bucket=s.s3_bucket, Key=f"{folder}/{watch.REPAIRS}")["Body"].read().decode("utf-8")
    edits = json.loads(given)
    feedback = (os.environ.get("PATCH_FEEDBACK") or "").strip() or (AUTO_NOTE if not edits else "")
    log(f"patching {folder}")
    work = tempfile.mkdtemp(prefix="patch_")
    shutil.rmtree(JOB, ignore_errors=True)
    os.makedirs(JOB)
    zpath = os.path.join(work, "state.zip")
    c.download_file(s.s3_bucket, f"{folder}/state.zip", zpath)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(JOB)
    old = os.path.join(work, "old.mp4")
    c.download_file(s.s3_bucket, f"{folder}/long_video_en.mp4", old)
    with open(os.path.join(JOB, "long.json"), encoding="utf-8") as f:
        props = json.load(f)
    with open(os.path.join(JOB, "patch.json"), encoding="utf-8") as f:
        meta = json.load(f)
    scenes, starts, total = props["scenes"], meta["starts"], meta["total"]
    frames = [sc["frames"] for sc in scenes]
    if not edits:                      # feedback in plain words (or none: a review): the model works out what to change
        edits = feedback_edits(scenes, feedback, s, log)
        if not edits:
            log("the review found nothing to change" if feedback == AUTO_NOTE else "the feedback did not map to any shot change")
            return 1
        log(f"feedback -> {len(edits)} edit(s): " + json.dumps(edits, ensure_ascii=False)[:600])
    resolved, unfixed, checked = [], [], from_check or any(e.get("fault") or e.get("respeak") for e in edits)
    for e in edits:
        try:
            k = locate(starts, frames, e)
            if e.get("fault"):
                e = cure(scenes[k], e, LLMClient(s, log).complete_json, log)
                log(f"shot {k + 1}: {json.dumps(e, ensure_ascii=False)[:300]}")
                if e.get("cut") and k in (0, len(scenes) - 1):
                    unfixed.append(k)
            resolved.append((k, e))
        except (ValueError, TypeError) as exc:     # a shot number the model made up is skipped, not fatal
            log(f"edit skipped ({exc}): {json.dumps(e, ensure_ascii=False)[:120]}")
    cuts = sorted({k for k, e in resolved if e.get("cut")} - {0, len(scenes) - 1})
    if len(cuts) > len(scenes) // 4:
        log(f"{len(cuts)} cuts asked; only the first {len(scenes) // 4} are made (at most a quarter of the shots)")
        unfixed += cuts[len(scenes) // 4:]
        cuts = cuts[:len(scenes) // 4]
    edited, spoken_new = [], {}
    for k, e in resolved:
        if k in cuts or e.get("cut"):
            continue
        changed = apply_text_edit(scenes[k], e)
        if e.get("narration") or e.get("respeak"):
            text = " ".join(str(e["narration"] if e.get("narration") else scenes[k]["narration"]).split())
            path = os.path.join(JOB, f"en_long{k}.new.wav")      # the old clip stays until the new one is good
            try:
                got = video.speak_cloned([(video.speakable(text), video.VOICES["en"], path)], s, JOB, log)[0]
                if not got:
                    raise RuntimeError(f"shot {k + 1}: the new narration could not be spoken")
                words = video.tighten(path, got)
                # a shot just before a cut loses its last TRANSITION frames: its line must end before them
                words = fit(words, path, frames[k] - (video.TRANSITION if k + 1 in cuts else 0))
            except (RuntimeError, ValueError) as exc:
                if not checked:
                    raise
                log(f"not repaired: {exc}")          # nobody is there to shorten it: the other repairs still go ahead
                unfixed.append(k)
                if changed:
                    edited.append(k)
                continue
            os.replace(path, os.path.join(JOB, f"en_long{k}.wav"))
            scenes[k]["narration"] = text
            props["captions"] = recaption(props["captions"], starts[k], frames[k], words)
            spoken_new[k] = words
            changed = True
        if changed:
            edited.append(k)
            log(f"shot {k + 1}: changed")
    if not edited and not cuts:
        log("nothing changed")
        return 1
    for k in cuts:
        log(f"shot {k + 1}: cut (\"{str(scenes[k].get('narration', ''))[:80]}\")")
    with open(os.path.join(JOB, "long.json"), "w", encoding="utf-8") as f:
        json.dump(props, f, ensure_ascii=False)        # the redraw below draws on the old timeline

    # the sound again, when a narration changed or shots were cut (then on the new, shorter timeline)
    audio = old
    kept_idx = [i for i in range(len(scenes)) if i not in cuts]
    kept, new_starts, shift = cut_timeline(scenes, starts, cuts)
    new_total = sum(sc["frames"] for sc in kept) - video.TRANSITION * (len(kept) - 1)
    tempos = meta.get("tempos") or [1.0] * len(scenes)
    if spoken_new or cuts:
        assets = {n: os.path.join(JOB, f"{n}.wav") for n in ("music", "whoosh", "hit")}
        silence = os.path.join(JOB, "silence.wav")
        clips = [os.path.join(JOB, f"en_long{i}.wav") if os.path.exists(os.path.join(JOB, f"en_long{i}.wav")) else silence
                 for i in kept_idx]
        audio = os.path.join(work, "soundtrack.mp3")
        video.master(clips, new_starts, [sc["kind"] for sc in kept], new_total, assets, audio, log,
                     [tempos[i] for i in kept_idx], sfx.cues(kept, new_starts, FPS), meta.get("root_hz", 65.0))

    # only the changed shots are drawn again
    spans = ranges(edited, starts, frames)
    segs = []
    for i, (a, b) in enumerate(spans):
        seg = os.path.join(work, f"seg{i}.mp4")
        log(f"drawing frames {a}-{b}")
        video.remotion(["render", "src/index.jsx", "Long", seg, "--props=public/job/long.json", f"--frames={a}-{b}",
                        *video.QUALITY, f"--scale={video.LONG_SCALE}", "--timeout=240000"], log)
        segs.append(seg)
    new = os.path.join(work, "long_video_en.mp4")
    encoder, args = video.CODECS["h264"]
    graph = splice_filter(spans, video_frames(old), cut_frames(cuts, starts))
    cmd = ["-i", old, *sum((["-i", sg] for sg in segs), []), *(["-i", audio] if audio != old else []),
           "-filter_complex", graph, "-map", "[v]", "-map", f"{len(segs) + 1}:a" if audio != old else "0:a",
           "-c:v", encoder, *args, "-preset", "fast", "-c:a", "aac" if audio != old else "copy", *(["-b:a", "192k", "-ar", "48000"] if audio != old else []),
           "-movflags", "+faststart", new]
    log("joining the old picture and the new shots")
    video.ffmpeg(cmd, timeout=4 * 3600)
    check = video.playback_check(new)
    log("playback check: " + check["summary"])
    if check.get("problems"):      # never replace a good stored video with a broken one
        log("the fixed video has playback problems; nothing was uploaded: " + "; ".join(check["problems"])[:300])
        return 1

    # upload: the original is kept beside, the same names carry the fix, the state follows so a next fix builds on this one
    key = f"{folder}/long_video_en.mp4"
    if not c.list_objects_v2(Bucket=s.s3_bucket, Prefix=key.replace(".mp4", ".orig.mp4")).get("Contents"):
        c.copy_object(Bucket=s.s3_bucket, CopySource={"Bucket": s.s3_bucket, "Key": key}, Key=key.replace(".mp4", ".orig.mp4"))
    c.upload_file(new, s.s3_bucket, key, ExtraArgs={"ContentType": "video/mp4"})
    srt_key = f"{folder}/subtitles_en.srt"
    try:
        text = c.get_object(Bucket=s.s3_bucket, Key=srt_key)["Body"].read().decode("utf-8")
        for k, words in spoken_new.items():
            text = patch_srt(text, starts[k], frames[k], words)
        if cuts:
            text = move_srt(text, starts, shift)
        c.put_object(Bucket=s.s3_bucket, Key=srt_key, Body=text.encode("utf-8"), ContentType="text/plain; charset=utf-8")
    except Exception as exc:        # the subtitles are a nicety; the video is fixed
        log(f"subtitles not updated: {type(exc).__name__}")
    if cuts:                           # the saved script follows the cut video, so a next fix lines up with it
        props["scenes"] = kept
        props["captions"] = [{**cap, "from": f, "to": cap["to"] - (cap["from"] - f)} for cap in props["captions"]
                             for f in [moved(cap["from"], starts, shift)] if f is not None]
        props["reactions"] = [{**r, "at": f} for r in props.get("reactions") or []
                              for f in [moved(r["at"], starts, shift)] if f is not None]
        if props.get("subscribe"):
            at = moved(props["subscribe"]["at"], starts, shift)
            props["subscribe"] = None if at is None else {**props["subscribe"], "at": at}
        with open(os.path.join(JOB, "long.json"), "w", encoding="utf-8") as f:
            json.dump(props, f, ensure_ascii=False)
        for i in range(len(scenes)):   # each shot's narration clip takes its new number
            p = os.path.join(JOB, f"en_long{i}.wav")
            if os.path.exists(p):
                if i in cuts:
                    os.remove(p)
                else:
                    os.replace(p, os.path.join(JOB, f"en_long_tmp{kept_idx.index(i)}.wav"))
        for j in range(len(kept)):
            p = os.path.join(JOB, f"en_long_tmp{j}.wav")
            if os.path.exists(p):
                os.replace(p, os.path.join(JOB, f"en_long{j}.wav"))
        with open(os.path.join(JOB, "patch.json"), "w", encoding="utf-8") as f:
            json.dump({**meta, "starts": new_starts, "total": new_total, "tempos": [tempos[i] for i in kept_idx]}, f)
    video.upload_state(s, JOB, folder, log)
    link = storage.link_for(s, key, c)
    from .mailer import send_email
    what, again, wrong = [], "", []
    if checked:
        try:
            line, wrong = look_again(s, new, kept, new_starts, [kept_idx.index(k) for k in edited], folder.split("/")[-1], log)
            again = "\n\n" + line
        except Exception as exc:       # the check must never cost the fixed video
            again, wrong = f"\n\nThe second check failed ({type(exc).__name__}): watch the changed places yourself.", [0]
        if unfixed:
            again += f"\nNOT FIXED: shot {', '.join(str(k + 1) for k in unfixed)}."
    if from_check:                     # the repair of a new video: the owner's ONE email comes now, or after one more round
        bad = [k for k in wrong if k] + [kept_idx.index(k) + 1 for k in unfixed if k in kept_idx]
        if bad and os.environ.get("PATCH_ROUND", "1") == "1" and 0 not in wrong:
            storage.put_text(s, f"{folder}/{watch.REPAIRS}", json.dumps([{"shot": k, "cut": True} for k in sorted(set(bad))]),
                             "application/json", c)       # what is still wrong after a repair is cut out in the next round
            if os.environ.get("GITHUB_OUTPUT"):
                with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
                    f.write("again=true\n")
            log(f"still wrong in shot(s) {sorted(set(bad))}: they are cut in a second round")
            return 0
        ready = not wrong and not unfixed
        video.held_mail(s, folder, "FACT CHECK: passed. Only the changed shots were checked again; the rest was read once, before the repair. " + again.strip(), ready, log)
        if ready and os.environ.get("GITHUB_OUTPUT"):      # make.yml tells the Video queue: verified, wait for the owner's click
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
                f.write("verified=true\n")
        log(f"done: {link}")
        return 0
    if edited:
        what.append(f"rewritten in shots {', '.join(str(k + 1) for k in edited)}")
    if cuts:
        what.append(f"{len(cuts)} shot(s) cut ({', '.join(str(k + 1) for k in cuts)}), "
                    f"{(total - new_total) / FPS:.0f} s shorter")
    send_email(s, "[Video fixed] " + folder.split("/")[-1][:80], f"The video was fixed: {'; '.join(what)}.{again}\n\n{link}\n\n"
               "The Short and the thumbnail are as they were. The upload button of the first email now uploads the fixed video.", [], log)
    log(f"done: {link}")
    return 0


def commit() -> str:
    """The git commit the video was made with ("" when unknown); the Fix a video workflow draws with that code."""
    s = Settings.from_env()
    c = storage._client(s)
    try:
        folder = pick_folder(c, s.s3_bucket, os.environ.get("PATCH_RUN", "").strip())
        return c.get_object(Bucket=s.s3_bucket, Key=f"{folder}/commit.txt")["Body"].read().decode().strip()
    except Exception:
        return ""


if __name__ == "__main__":
    if sys.argv[1:] == ["commit"]:
        print(commit())
        sys.exit(0)
    sys.exit(main())
