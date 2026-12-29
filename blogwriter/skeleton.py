"""The skeleton of a video: its layout plan. Viewers saw different colours on the same layout: the same decoration in the
same corners of the big-type shots, the same end card, the same label above every headline. Now every video draws a
layout plan (video/src/skeleton.jsx draws it), and every choice differs from the previous video's, so consecutive
videos differ in their skeleton as well as their skin.

  decor    what decorates the big-type shots
  kicker   the small label above a headline: on every shot, only where a new part begins, or never
  outro    the end card
  flow     how a chain of steps runs
  capAlign where a wide video's captions sit
  logo     the top corner of the channel badge
  progress the thin progress line, at the top or the bottom
  hub, spot, versus, stack, quote, list: how those shots are arranged (ring or fan, centre at the left or right, a
           diagonal or straight split, stacked cards, the quote's layout, the list's columns)
  title    the headline at the left, the centre or the right
  hud      the instrument layer: a viewfinder, telemetry, a focus reticle, or none"""
import hashlib
import json
import re
import random
from typing import Dict, List, Optional

# (capAlign and logo are gone: the badge is always top right and the captions always centred, the owner's rule; the
# shapes, dots and band decorations read as a template)
# every option is drawn by video/src/skeleton.jsx, scenes.jsx, graphics.jsx or Video.jsx (tests/test_skeleton.py checks)
OPTIONS: Dict[str, List[str]] = {
    "decor": ["rules", "brackets", "frame", "none"],
    "kicker": ["all", "parts", "none"],
    "outro": ["side", "flip", "center", "ribbon"],
    "flow": ["line", "stair", "zigzag", "rise"],
    "progress": ["top", "bottom"],
    "hub": ["ring", "fan", "fanr"],
    "spot": ["left", "right"],
    "versus": ["diag", "straight"],
    "stack": ["center", "left", "right"],
    "quote": ["left", "center", "split"],
    "list": ["stack", "stagger", "cols"],
    "title": ["left", "center", "right"],
    "hook": ["center", "left", "stacked"],
    "hud": ["viewfinder", "telemetry", "reticle", "none"],
}
# how often each kicker choice is drawn: a label on every shot is the template tell, so it is the rarest
WEIGHTS = {"kicker": {"all": 1, "parts": 3, "none": 2}, "hud": {"viewfinder": 3, "telemetry": 2, "reticle": 2, "none": 1}}


def choose(seed: str, last: Optional[dict] = None) -> dict:
    """The layout plan for a video: every field drawn by the title, and never the value the last video had (when there
    is another to choose)."""
    last = last or {}
    plan = {}
    for field, options in OPTIONS.items():
        pool = [o for o in options if o != last.get(field)] or options
        weights = [WEIGHTS.get(field, {}).get(o, 1) for o in pool]
        rnd = random.Random(int(hashlib.sha256((field + seed).encode()).hexdigest(), 16))
        plan[field] = rnd.choices(pool, weights)[0]
    return plan


def last_plan(history: Optional[dict]) -> dict:
    """The previous video's plan from the design history ({} if none)."""
    try:
        return json.loads((history or {}).get("layouts", [""])[-1] or "{}")
    except (ValueError, IndexError, TypeError):
        return {}


def mark_parts(scenes: List[dict]) -> int:
    """Flag the shots that open a part (the first shot, an act title, a new label): the label above a headline may be
    shown only there. Returns how many shots open a part."""
    last = None
    n = 0
    for k, s in enumerate(scenes):
        opens = k == 0 or bool(s.get("chapter")) or (s.get("kicker") or "") != last
        s["partStart"] = opens
        last = s.get("kicker") or ""
        n += opens
    return n


THIN, MERGEABLE = 9, ("diagram", "photo", "steps", "list")


def merge_thin(scenes: List[dict]) -> Dict[int, int]:
    """A shot with almost nothing to say ("Joseph Proust found this rule.") is two seconds of cut, not a shot: its words join the shot
    before it (the picture that was already there stays), in place. Never the hook, a shot that begins a part, or a formula/graph shot.
    Returns old index -> new index for everything that points at a shot (the Shorts' beats)."""
    keep, where = [], {}
    for i, s in enumerate(scenes):
        words = len(str(s.get("narration", "")).split())
        before = keep[-1] if keep else None
        if (before is not None and i > 0 and words < THIN and s.get("kind") in MERGEABLE and before.get("kind") in MERGEABLE
                and not s.get("act") and not s.get("chapter") and not s.get("partStart")):
            before["narration"] = f"{str(before.get('narration', '')).rstrip()} {str(s.get('narration', '')).strip()}".strip()
            where[i] = len(keep) - 1
            continue
        where[i] = len(keep)
        keep.append(s)
    scenes[:] = keep
    return where


CLOSER = re.compile(r"\b(?:thanks? (?:you )?for watching|subscribe|see you (?:next|in the next)|until next time)\b", re.I)
DIRECTION = re.compile(r"^\s*(?:\.{3}|…)|\b(?:shows? up in the dark|fades? (?:in|out|to)|on[- ]screen|the camera|cuts? to|zooms? (?:in|out|on))\b|^\s*(?:an?|the)\s+(?:soft |faint |dark |bright )?(?:grid|light|glow|beam|hand|shadow)\s+(?:shows? up|appears?|fades?|lays?|flickers?|glows? )|^\s*(?:an?|the)\s+(?:split[- ]screen|camera|screen|montage|visual|shot|animation|graphic)\b[^.!?]*?\b(?:showing|shows|pulls|zooms|cuts|fades|reveals|slides|flashes)\b", re.I)


def tidy(scenes: List[dict]) -> Dict[int, int]:
    """Two things the writer leaves in the voice track. A camera note read as narration ("A split screen showing...", "...versus a modern 4K
    stream"): that sentence is cut, and a shot with nothing else to say goes. And more than one goodbye: shots before the end card that only
    thank or ask to subscribe (the end card does both) go, so the viewer is asked once. Returns old index -> new index."""
    for s in scenes:
        parts = re.split(r"(?<=[.!?])\s+", str(s.get("narration", "")).strip())
        kept = [p for p in parts if not DIRECTION.search(p)]
        if len(kept) != len(parts):
            s["narration"] = " ".join(kept)
    last = len(scenes) - 1
    ends = last >= 0 and scenes[last].get("kind") == "outro" and bool(CLOSER.search(str(scenes[last].get("narration", ""))))
    drop = set()
    for i, s in enumerate(scenes):
        empty = not str(s.get("narration", "")).strip() and s.get("kind") in MERGEABLE
        bye = ends and last - 5 <= i < last and s.get("kind") in MERGEABLE and bool(CLOSER.search(str(s.get("narration", "")))) and len(str(s["narration"]).split()) < 45
        if i > 0 and (empty or bye) and not s.get("act") and not s.get("chapter"):
            drop.add(i)
    keep, where = [], {}
    for i, s in enumerate(scenes):
        where[i] = len(keep) - 1 if i in drop else len(keep)
        if i not in drop:
            keep.append(s)
    scenes[:] = keep
    return where
