"""The channel's three playlists: every full lesson goes into the one it belongs to.

    python -m blogwriter.playlists [--preview]        # file every lesson already on the channel (or only show the plan)

youtube.run calls file_video() after each upload; the "Organize playlists" job runs this file for the whole channel.
The typed topic decides ("Statistics: ..."), then the words of the title and tags; a video that fits none is left out
and reported, never guessed. Shorts stay out: a playlist plays lesson after lesson, and each Short links to its lesson.
A missing playlist is created, a video already in its playlist is never added twice, and nothing is ever removed.
"""
import json
import re
import sys
import time
from typing import Dict, List, Set

import requests

from . import youtube

ML, DESIGN, STATS = "Machine Learning/AI", "System Design", "Statistics"
ABOUT = {
    ML: "Machine learning and AI explained in simple words: one idea per lesson, with pictures and worked examples.",
    DESIGN: "System design explained in simple words: how large systems are built, one building block per lesson.",
    STATS: "Statistics and probability explained in simple words: one idea per lesson, with pictures and worked examples.",
}
FIELD = {"machine learning": ML, "deep learning": ML, "ai": ML, "artificial intelligence": ML, "system design": DESIGN,
         "statistics": STATS, "probability": STATS}                 # the label in front of a topic, "Field: topic"
WORDS = {
    ML: r"machine learning|deep learning|reinforcement learning|(?:un)?supervised|neural|ai|artificial intelligence|llms?|gpt|"
        r"transformers?|attention|overfitting|underfitting|hyperparameters?|gradient (?:descent|boosting)|backpropagation|"
        r"random forests?|decision trees?|classifiers?|embeddings?|generative|fine tuning|rag|bias variance",
    DESIGN: r"system design|distributed|databases?|sharding|replication|load balanc\w+|cach(?:e|es|ing)|cdns?|api|apis|"
            r"microservices?|latency|throughput|scalab\w+|message queues?|kafka|websockets?|http|consensus|rate limit\w+",
    STATS: r"statistics|statistical|probability|bayes\w*|distributions?|hypothesis|p values?|confidence intervals?|variance|"
           r"standard deviation|correlation|covariance|permutations?|sampling|median|percentiles?|outliers?|z scores?",
}


def classify(topic: str, title: str = "", tags=()) -> str:
    """The playlist a lesson belongs to, or '' when nothing says so. `topic` may be the run folder."""
    def plain(text: str) -> str:
        return " ".join(re.sub(r"[^a-z0-9]+", " ", re.sub(r"^\d{8}_\d{6}_", "", str(text)).lower()).split())
    topic = plain(topic)
    for field, name in FIELD.items():
        if re.match(rf"{field}\b", topic):
            return name
    for text in (topic, plain(title), plain(" ".join(tags or []))):     # the first text that points somewhere decides
        hits = {name: len(re.findall(rf"\b(?:{words})\b", text)) for name, words in WORDS.items()}
        if any(hits.values()):
            return max(hits, key=hits.get)
    return ""


def api(token: str, method: str, path: str, params: dict, body: dict = None) -> dict:
    for left in (2, 1, 0):
        r = requests.request(method, f"{youtube.API_URL}/{path}", params=params, json=body, timeout=30,
                             headers={"Authorization": f"Bearer {token}"})
        if r.status_code not in (409, 503) or not left:            # YouTube aborts inserts that come too close together
            break
        time.sleep(3)
    if r.status_code != 200:
        raise RuntimeError(f"YouTube {path} {r.status_code}: {r.text[:200]}")
    return r.json()


def pages(token: str, path: str, params: dict) -> List[dict]:
    out, page = [], {}
    while True:
        data = api(token, "GET", path, {**params, "maxResults": 50, **page})
        out += data.get("items") or []
        if not data.get("nextPageToken"):
            return out
        page = {"pageToken": data["nextPageToken"]}


def existing(token: str) -> Dict[str, str]:
    """The channel's playlists: lower-case title -> id."""
    return {p["snippet"]["title"].strip().lower(): p["id"] for p in pages(token, "playlists", {"part": "snippet", "mine": "true"})}


def videos_in(token: str, playlist: str) -> Set[str]:
    return {i["contentDetails"]["videoId"] for i in pages(token, "playlistItems", {"part": "contentDetails", "playlistId": playlist})}


def create(token: str, name: str) -> str:
    return api(token, "POST", "playlists", {"part": "snippet,status"},
               {"snippet": {"title": name, "description": ABOUT[name], "defaultLanguage": "en"},
                "status": {"privacyStatus": "public"}})["id"]


def add(token: str, playlist: str, vid: str) -> None:
    api(token, "POST", "playlistItems", {"part": "snippet"},
        {"snippet": {"playlistId": playlist, "resourceId": {"kind": "youtube#video", "videoId": vid}}})


def file_video(token: str, vid: str, topic: str, title: str = "", tags=(), log=print) -> str:
    """Put one lesson into its playlist; returns a line for the upload report. Raises nothing."""
    name = classify(topic, title, tags)
    if not name:
        return "- Playlist: none of the three fits this video, so it was not added to one."
    try:
        playlist = existing(token).get(name.lower())
        if playlist and vid in videos_in(token, playlist):
            return f"- Playlist: already in {name}."
        add(token, playlist or create(token, name), vid)
        return f"- Playlist: added to {name}."
    except (requests.RequestException, RuntimeError, ValueError, KeyError) as exc:
        log(f"[playlists] {str(exc)[:200]}")
        return f"- Playlist: not added to {name} ({type(exc).__name__}). Run the Organize playlists job to retry."


def topics(log=print) -> Dict[str, str]:
    """YouTube id -> run folder, for every video this pipeline uploaded (its marker uploads/<run>/video.json)."""
    from .storage import _client, get_text
    s, out = youtube._settings(), {}
    if not s.storage_configured:
        return out
    client = _client(s)
    for page in client.get_paginator("list_objects_v2").paginate(Bucket=s.s3_bucket, Prefix="uploads/"):
        for item in page.get("Contents") or []:
            if item["Key"].endswith("/video.json"):
                try:
                    out[json.loads(get_text(s, item["Key"], client))["id"]] = item["Key"].split("/")[1]
                except (ValueError, KeyError, TypeError):
                    log(f"[playlists] unreadable marker {item['Key']}")
    return out


def seconds(iso: str) -> int:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return sum(int(v or 0) * k for v, k in zip(m.groups(), (86400, 3600, 60, 1))) if m else 0


def organize(preview: bool = False, log=print) -> int:
    """File every lesson on the channel, oldest first. Returns how many were added (or would be)."""
    token, runs, added = youtube.access_token(), topics(log), 0
    uploads = api(token, "GET", "channels", {"part": "contentDetails", "mine": "true"})["items"][0]["contentDetails"][
        "relatedPlaylists"]["uploads"]
    ids = list(videos_in(token, uploads))
    videos = [v for k in range(0, len(ids), 50) for v in api(
        token, "GET", "videos", {"part": "snippet,contentDetails", "id": ",".join(ids[k:k + 50])}).get("items") or []]
    videos.sort(key=lambda v: v["snippet"]["publishedAt"])
    have = existing(token)
    log(f"Playlists on the channel now: {', '.join(sorted(have)) or 'none'}; {len(videos)} videos, Shorts included")
    inside = {name: videos_in(token, have[name.lower()]) if name.lower() in have else set() for name in ABOUT}
    for v in videos:
        sn, vid = v["snippet"], v["id"]
        if vid not in runs and ("#shorts" in sn["title"].lower() or seconds(v["contentDetails"].get("duration")) <= 180):
            continue
        name = classify(runs.get(vid, ""), sn["title"], sn.get("tags"))
        if not name or vid in inside[name]:
            log(f"{'already in ' + name if name else 'NO PLAYLIST FITS'}: {sn['title']}")
            continue
        if not preview:
            if name.lower() not in have:
                have[name.lower()] = create(token, name)
            add(token, have[name.lower()], vid)
        inside[name].add(vid)
        added += 1
        log(f"{'would go to' if preview else 'added to'} {name}: {sn['title']}  [{runs.get(vid, 'not from this pipeline')}]")
    log(f"{added} {'to add' if preview else 'added'}. " + ", ".join(f"{n}: {len(x)}" for n, x in inside.items()))
    return added


if __name__ == "__main__":
    organize("--preview" in sys.argv[1:])
