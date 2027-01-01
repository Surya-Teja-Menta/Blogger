"""The video's Shorts as Instagram Reels, published through the Instagram API (Facebook Login / Business Settings
System User: Settings > Users > System users > the "Adyora uploader" system user, assigned the Facebook Page and the
Instagram account with Content access, "Generate token" with instagram_basic, instagram_content_publish,
pages_show_list and pages_read_engagement checked).

The owner's "Upload Short" click (blogwriter/youtube.py) also queues each Short for Instagram, at the same spread as
YouTube (1, 4 and 7 hours after the click), in the private bucket (instagram/queue.json). The Instagram Reels job
(.github/workflows/instagram.yml) runs every 10 minutes: it re-encodes each Reel that is due to Instagram's limits,
puts it in the bucket under a temporary link, lets Instagram fetch it, waits until Instagram has processed it,
publishes it, removes the temporary copy and emails the links. Instagram's API cannot schedule a post itself, so the
queue does - each Reel goes live at close to the same moment YouTube releases its matching Short.

    python -m blogwriter.instagram          # publish the Reels that are due (the hourly job)

Sign-in: IG_ACCESS_TOKEN (GitHub Secret), the system user's token from Business Settings. A System User token
generated there is not refreshed through an API call (that grant type belongs to the other, Instagram Login flow);
it is either set to never expire or is replaced by hand when it is close to its chosen expiry - just regenerate it on
that same page and update the secret. A token is never printed: errors carry Instagram's message only, never a
request URL.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from typing import Callable, List, Optional

import requests

GRAPH = "https://graph.facebook.com/" + os.environ.get("IG_API_VERSION", "v25.0")
QUEUE = "instagram/queue.json"
TRIES = 3                        # a Reel that fails this many runs leaves the queue (and the owner is told)
AHEAD = 5 * 3600                 # a Reel due within this long is prepared now and published at its exact time (GitHub often wakes this
                                 # job only every 4 to 7 hours, not every 10 minutes: with a short look ahead Reels went out hours late)
CAPTION = 2200                   # Instagram's caption limit
HASHTAGS = 5                     # Instagram's hashtag limit per Reel
URL = re.compile(r"https?://\S+")


def on() -> bool:
    """Instagram publishing is set up (the upload job sees only this yes/no, never the token)."""
    return os.environ.get("IG_ON", "").strip().lower() == "true" or bool(os.environ.get("IG_ACCESS_TOKEN"))


def _call(method: str, path: str, token: str, **params) -> dict:
    """One Graph API call. Errors name Instagram's own message, never the URL (it would carry the token)."""
    try:
        r = requests.request(method, f"{GRAPH}/{path}", params={**params, "access_token": token}, timeout=120)
        body = r.json()
    except (requests.RequestException, ValueError) as exc:
        raise RuntimeError(f"Instagram did not answer ({type(exc).__name__})") from None
    if r.status_code >= 400 or "error" in body:
        err = body.get("error") or {}
        raise RuntimeError(f"Instagram said: {str(err.get('message') or r.status_code)[:300]}")
    return body


def caption(title: str, description: str) -> str:
    """The Short's title and description as a Reel caption: no links (they are not clickable there), no #Shorts."""
    title = re.sub(r"\s*#shorts\b", "", title, flags=re.I).strip()
    text = re.sub(r"\s*#shorts\b", "", URL.sub("", description), flags=re.I).strip()
    lines = [ln.rstrip() for ln in text.splitlines() if not ln.strip().lower().startswith(("watch", "full lesson"))]
    body = "\n".join(lines).strip()
    tags = re.findall(r"#\w+", body)
    if len(tags) > HASHTAGS:                    # Instagram allows only 5 hashtags per Reel since 2025-12-18 (was 30)
        for t in tags[HASHTAGS:]:
            body = body.replace(t, "", 1)
        body = re.sub(r"[ \t]{2,}", " ", body).strip()
    return (title + ("\n\n" + body if body else ""))[:CAPTION].strip()


# ---- the queue: written by the upload click, emptied by the hourly job ----------------------------------------------
def enqueue(s, folder: str, entries: List[dict], log=print) -> List[dict]:
    """entries: {"item", "file", "title", "description", "due"}. Skips what is already queued or already on
    Instagram. Returns what was added."""
    from .storage import get_text, put_text
    queue = _load(get_text(s, QUEUE), [])
    have = {(q["folder"], q["item"]) for q in queue}
    added = []
    for e in entries:
        if (folder, e["item"]) in have or get_text(s, f"uploads/{folder}/ig-{e['item']}.json"):
            continue
        added.append({"folder": folder, "tries": 0, **e})
    if added:
        put_text(s, QUEUE, json.dumps(queue + added), "application/json; charset=utf-8")
        log(f"[instagram] queued {len(added)} Reel(s) for {folder}")
    return added


def waiting(s, days: int = 14) -> set:
    """The run folders with a Reel still to publish: the clean-up leaves them alone (for `days` after the due time at most)."""
    from .storage import get_text
    return {q["folder"] for q in _load(get_text(s, QUEUE), []) if q.get("due", 0) > time.time() - days * 86400}


def _load(text: str, empty):
    try:
        v = json.loads(text or "null")
    except ValueError:
        return empty
    return v if isinstance(v, type(empty)) else empty


# ---- the sign-in --------------------------------------------------------------------------------------------------
def access_token(s, log=print) -> str:
    """The system user's token, straight from the secret: this token type has no API refresh call (that grant type
    belongs to the other, Instagram Login flow). When it is close to expiry (or was set to never expire), regenerate
    it in Business Settings and replace the secret."""
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not token:
        raise RuntimeError("IG_ACCESS_TOKEN is not set: add it in the repository's Secrets")
    _mask(token)
    return token


def _mask(token: str) -> None:
    if os.environ.get("GITHUB_ACTIONS"):            # hide it in the public job log, should anything ever print it
        print(f"::add-mask::{token}")


def ig_account(token: str) -> dict:
    """{"id", "username"} of the Instagram account linked to the first Facebook Page this system user can reach.
    Raises RuntimeError (naming the account's state, not the token) if no Page has one linked."""
    pages = _call("GET", "me/accounts", token, fields="name,instagram_business_account{id,username}").get("data") or []
    for p in pages:
        ig = p.get("instagram_business_account")
        if ig and ig.get("id"):
            return ig
    seen = ", ".join(p.get("name", "?") for p in pages) or "none"
    raise RuntimeError(f"no Instagram account is linked to a Facebook Page this token can reach (Pages seen: {seen})")


# ---- one Reel -----------------------------------------------------------------------------------------------------
def for_reels(src: str, dest: str) -> None:
    """Re-encoded to Instagram's Reels limits: 1080x1920, H.264 at most 20 Mbit/s, 30 fps, AAC 48 kHz, the index at
    the front (Instagram reads the file from a link)."""
    from .footage import ffmpeg_exe
    cmd = [ffmpeg_exe(), "-y", "-loglevel", "error", "-i", src,
           "-vf", "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,fps=30",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "20M", "-bufsize", "40M",
           "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
           "-movflags", "+faststart", dest]
    subprocess.run(cmd, check=True, timeout=1800)


def cover_words(title: str) -> tuple:
    """("Statistics", "Random Variables, PMF, PDF, CDF"): the field above, the words in large type below. A title without
    a field is all large; what follows a dash is left out (the cover is read at the size of a stamp)."""
    title = re.sub(r"\s*#\w+", "", title).strip()
    title = re.split(r"\s+[-\u2013\u2014|]\s+", title)[0].strip()
    field, _, rest = title.partition(": ")
    rest = rest.strip()
    return (field, rest[0].upper() + rest[1:]) if rest and len(field.split()) <= 3 else ("", title)


def cover(src: str, dest: str, title: str) -> None:
    """The Reel's cover, 1080x1920: the title over the liveliest picture of the Short's opening. The profile grid shows only
    the middle 3:4 (y 240 to 1680), so everything that matters stays inside it. The Short's own headline, badge and captions
    are cropped away."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageStat
    from .footage import ffmpeg_exe
    ink, paper, gold = (20, 19, 18), (245, 240, 232), (201, 155, 74)
    here = os.path.dirname(os.path.abspath(__file__))
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-t", "20", "-i", src, "-vf",
                        "fps=1/2,scale=1080:1920,crop=1080:1040:0:360", "-q:v", "2", os.path.join(tmp, "%02d.jpg")],
                       check=True, timeout=300)
        shots = [Image.open(os.path.join(tmp, n)).convert("RGB") for n in sorted(os.listdir(tmp))]

    def lively(im):                             # colour and detail: a blank wall, a dark card or a blurred cut loses
        small = im.resize((270, 260))
        return (ImageStat.Stat(small.convert("HSV")).mean[1]
                + 3 * ImageStat.Stat(small.convert("L").filter(ImageFilter.FIND_EDGES)).mean[0])
    top = 850
    page = Image.new("RGB", (1080, 1920), ink)
    page.paste(max(shots, key=lively), (0, top))
    fade = Image.new("L", (1, 1040), 0)         # the picture grows out of the dark above and sinks into it below
    for y in range(1040):
        fade.putpixel((0, y), round(255 * max(0.0, 1 - y / 150, (y - 890) / 150)))
    page.paste(Image.new("RGB", (1080, 1040), ink), (0, top), fade.resize((1080, 1040)))
    draw = ImageDraw.Draw(page)
    face = lambda size: ImageFont.truetype(os.path.join(here, "fonts", "ArchivoBlack-Regular.ttf"), size)
    field, words = cover_words(title)
    logo = Image.open(os.path.join(here, "..", "video", "public", "logo.png")).convert("RGBA").resize((100, 100))
    page.paste(logo, (70, 256), logo)
    draw.text((192, 306), field.upper(), font=face(46), fill=gold, anchor="lm")
    y = 376
    for size in range(128, 43, -4):             # the largest type that fits above the picture
        font, lines = face(size), [""]
        for w in words.split():
            line = (lines[-1] + " " + w).strip()
            if lines[-1] and font.getlength(line) > 940:
                lines.append(w)
            else:
                lines[-1] = line
        if y + len(lines) * size * 1.12 <= top + 10 and max(map(font.getlength, lines)) <= 940:
            break
    for k, line in enumerate(lines):
        draw.text((70, y + round(k * size * 1.12)), line, font=font, fill=gold if k == len(lines) - 1 and not field else paper)
    page.save(dest, "JPEG", quality=92)


def publish_reel(token: str, user: str, video_url: str, text: str, log=print, wait: int = 900, at: float = 0,
                 cover_url: str = "") -> dict:
    """{"id", "url"} of the published Reel: a container from the link, processed by Instagram, then (not before the
    time `at`) published, so a Reel prepared a little early still goes live at its exact moment."""
    box = _call("POST", f"{user}/media", token, media_type="REELS", video_url=video_url, caption=text,
                share_to_feed="true", **({"cover_url": cover_url} if cover_url else {}))["id"]
    t0, state = time.time(), ""
    while time.time() - t0 < wait:
        info = _call("GET", box, token, fields="status_code,status")
        state = info.get("status_code", "")
        if state == "FINISHED":
            break
        if state in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not process the video: {str(info.get('status') or state)[:200]}")
        time.sleep(15)
    else:
        raise RuntimeError(f"Instagram was still processing the video after {wait // 60} minutes ({state or 'no status'})")
    if at > time.time():
        time.sleep(at - time.time())
    media = _call("POST", f"{user}/media_publish", token, creation_id=box)["id"]
    link = _call("GET", media, token, fields="permalink").get("permalink", "")
    log(f"[instagram] published {link or media}")
    return {"id": media, "url": link}


def publish_due(log: Callable[[str], None] = print, now: Optional[float] = None) -> List[str]:
    """Publish every queued Reel that is due, or due within AHEAD seconds: those are made ready now and published at their
    exact due time (YouTube releases its Shorts to the second; this job only wakes every 10 minutes). Returns the report
    lines (empty when nothing was due)."""
    from .config import Settings
    from .storage import _client, get_text, link_for, put_text, remove
    s = Settings.from_env()
    now = time.time() if now is None else now
    due = sorted((q for q in _load(get_text(s, QUEUE), []) if q.get("due", 0) <= now + AHEAD), key=lambda q: q.get("due", 0))
    if not due:
        return []
    token = access_token(s, log)
    user = ig_account(token)
    lines, done, failed = [], set(), {}
    for q in due:
        key = (q["folder"], q["item"])
        if get_text(s, f"uploads/{q['folder']}/ig-{q['item']}.json"):       # a run that was stopped before it could empty the queue
            done.add(key)
            continue
        label = f"{q['title'][:80]} ({q['item']})"
        tmp_key = f"instagram/tmp/{q['folder']}_{q['item']}.mp4"
        cover_key, cover_url = tmp_key[:-4] + ".jpg", ""
        try:
            with tempfile.TemporaryDirectory() as tmp:
                src, out = os.path.join(tmp, "short.mp4"), os.path.join(tmp, "reel.mp4")
                _client(s).download_file(s.s3_bucket, f"videos/{q['folder']}/{q['file']}", src)
                for_reels(src, out)
                _client(s).upload_file(out, s.s3_bucket, tmp_key, ExtraArgs={"ContentType": "video/mp4"})
                if q.get("tries", 0) + 1 < TRIES:       # the last try goes without one: a cover never costs the Reel
                    try:
                        cover(src, os.path.join(tmp, "cover.jpg"), q["title"])
                        _client(s).upload_file(os.path.join(tmp, "cover.jpg"), s.s3_bucket, cover_key,
                                               ExtraArgs={"ContentType": "image/jpeg"})
                        cover_url = link_for(s, cover_key)
                    except Exception as exc:
                        log(f"[instagram] no cover for {q['item']}: {type(exc).__name__}")
            reel = publish_reel(token, user["id"], link_for(s, tmp_key), caption(q["title"], q["description"]), log,
                                at=q.get("due", 0), cover_url=cover_url)
            put_text(s, f"uploads/{q['folder']}/ig-{q['item']}.json", json.dumps({**reel, "at": int(time.time())}),
                     "application/json; charset=utf-8")
            lines.append(f"- {label}: [on Instagram]({reel['url'] or 'https://www.instagram.com/' + user.get('username', '')})")
            done.add(key)
        except Exception as exc:                    # one Reel's failure never stops the others
            msg = str(exc)[:250] if isinstance(exc, RuntimeError) else type(exc).__name__
            if str(((getattr(exc, "response", None) or {}).get("Error") or {}).get("Code")) in ("404", "NoSuchKey"):
                done.add(key)                       # trying again cannot bring the file back
                lines.append(f"- {label}: not published, its video file is no longer in storage. Post it by hand from YouTube if you want it there.")
                continue
            failed[key] = msg
            last = q.get("tries", 0) + 1 >= TRIES
            lines.append(f"- {label}: not published ({msg})" + ("; gave up after 3 tries." if last else "; will try again at the next check."))
        finally:
            remove(s, tmp_key)
            remove(s, cover_key)
    # read the queue again: the upload click may have added Reels meanwhile
    queue = []
    for q in _load(get_text(s, QUEUE), []):
        key = (q["folder"], q["item"])
        if key in done:
            continue
        if key in failed:
            q = {**q, "tries": q.get("tries", 0) + 1}
            if q["tries"] >= TRIES:
                continue
        queue.append(q)
    put_text(s, QUEUE, json.dumps(queue), "application/json; charset=utf-8")
    return lines


def publish_now(folder: str, log: Callable[[str], None] = print) -> List[str]:
    """On-demand: queue every Short of `folder` that is already on YouTube, due right away, and publish it - instead
    of waiting for the normal 1/4/7-hour spread after the upload click."""
    from .config import Settings
    from .storage import get_text
    from .youtube import fetch
    s = Settings.from_env()
    files = fetch(folder, ["youtube.json"], os.path.join("ig_now", folder), log)
    if "youtube.json" not in files:
        raise RuntimeError(f"videos/{folder} has no youtube.json: nothing to publish")
    with open(files["youtube.json"], encoding="utf-8") as f:
        meta = json.load(f)
    plan = [("short", "short_en.mp4", meta)]
    for k, extra in enumerate(meta.get("shorts") or [], 2):
        plan.append((f"short{k}", extra["file"], {**meta, "short_title": extra["title"], "short_description": extra["description"]}))
    entries = [{"item": item, "file": name, "title": info["short_title"], "description": info["short_description"], "due": 0}
              for item, name, info in plan if get_text(s, f"uploads/{folder}/{item}.json")]      # only what is on YouTube
    if not entries:
        raise RuntimeError("no Short for this video is on YouTube yet")
    enqueue(s, folder, entries, log)
    return publish_due(log, now=time.time() + 1)


def email(lines: List[str], log=print) -> bool:
    from .youtube import email_report
    head = "Uploaded to Instagram:" if any("on Instagram" in x for x in lines) else "Nothing new uploaded to Instagram:"
    return email_report(head + "\n\n" + "\n".join(lines), "Instagram Reels", log)


def check(log: Callable[[str], None] = print) -> str:
    """Read-only: confirm the sign-in works and name the account. Posts nothing."""
    from .config import Settings
    token = access_token(Settings.from_env(), log)
    me = ig_account(token)
    return f"Instagram sign-in works: connected as @{me.get('username', '?')} (id {me.get('id', '?')}). Nothing was posted."


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "check":
        try:
            print(check())
            return 0
        except Exception as exc:
            print(f"Instagram sign-in failed: {str(exc)[:300] if isinstance(exc, RuntimeError) else type(exc).__name__}")
            return 1
    try:
        lines = publish_now(argv[1]) if len(argv) > 1 and argv[0] == "now" else publish_due()
    except Exception as exc:
        lines = [f"- Instagram publishing stopped: {str(exc)[:300] if isinstance(exc, RuntimeError) else type(exc).__name__}"]
    if not lines:
        print("[instagram] nothing due")
        return 0
    print("\n".join(lines))
    if os.environ.get("UPLOAD_EMAIL", "on").strip().lower() not in ("off", "0", "false", "no"):
        email(lines)
    return 0 if all("on Instagram" in x for x in lines) else 1


if __name__ == "__main__":
    sys.exit(main())
