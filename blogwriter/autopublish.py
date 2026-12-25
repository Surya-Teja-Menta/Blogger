"""Publish a scheduled video by itself, but only a clean one. The daily schedule (videoqueue.py daily) marks its videos "auto";
when one is made, the Video queue run calls this with the video's stored folder. It reads the verdict the checks left beside the
video (video.py after the render, patch.py after the repair):
  clean   -> the long video and its Shorts go to YouTube, each set to go public at its viewers' high time (youtube.peak_times),
             and the Shorts are queued for Instagram at the same times; the owner gets the usual upload email
  else    -> nothing is published; the owner gets an email saying why and that the upload button is still waiting for them
A video is never published by itself twice: youtube.run skips whatever is on YouTube already.

    python -m blogwriter.autopublish FOLDER
"""
import json
import os
import sys

from . import youtube
from .config import Settings
from .mailer import send_email
from .storage import get_text
from .video import VERDICT


def verdict(s: Settings, folder: str) -> dict:
    try:
        v = json.loads(get_text(s, f"videos/{folder}/{VERDICT}") or "null")
    except ValueError:
        v = None
    return v if isinstance(v, dict) else {}


def why_held(v: dict) -> str:
    """"" when the video may go out by itself, else the reason in plain words."""
    if not v:
        return "its check left no verdict (the check did not run)"
    if v.get("clean"):
        return ""
    if v.get("repaired"):
        return "the automatic repair was checked again and something is still wrong"
    if v.get("repairing"):
        return f"the check found {v.get('faults', 'some')} fault(s) and the repair did not finish"
    return f"the check found {v.get('faults', 'some')} fault(s), or a part of it did not run"


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    folder = (argv or [""])[0].strip()
    if not youtube.REQUEST.match(f"upload both {folder}"):
        print("give the video's stored folder")
        return 2
    s = Settings.from_env()
    held = why_held(verdict(s, folder))
    if held:
        print(f"not published by itself: {held}")
        send_email(s, f"[Held for you] {folder}", f"Today's scheduled video was made but NOT published by itself: {held}.\n\n"
                   "Watch it first. If it is right, press the upload buttons in its email; if not, run Fix a video.", [], print)
        return 0
    os.environ["YT_AT"] = "peak"
    report = youtube.run(f"upload both {folder}")
    print(report)
    youtube.email_report(report, folder)
    return 0 if report.startswith(("Uploaded", "Nothing new")) else 1


if __name__ == "__main__":
    sys.exit(main())
