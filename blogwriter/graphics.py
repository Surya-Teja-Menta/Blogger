"""Art direction: a language model picks a motion graphic for each shot that has no strong picture (a flow, a hub
of players, a unit chart, kinetic type, a spotlight, a versus split or a stack of layers; video/src/graphics.jsx
draws them) and fills it with icons and short labels. The model only chooses and names; every layout is fixed,
so a graphic always looks right. Each choice is checked: known type and icons, short labels, verified numbers."""
import collections
import difflib
import os
import re
from typing import Callable, Dict, List, Optional

# type -> (fewest, most) nodes
TYPES = {"flow": (2, 4), "hub": (3, 6), "spotlight": (2, 3), "versus": (2, 2), "stack": (3, 5), "kinetic": (0, 2),
         "grid": (0, 0)}
ELIGIBLE = {"hook", "photo", "list", "steps", "stat", "diagram"}   # a quote keeps its words

# Lucide icon names (checked against lucide 0.468)
ICONS = set("""smartphone wallet credit-card banknote landmark building-2 building globe globe-2 earth map map-pin users
user user-check shield shield-check shield-alert lock unlock zap cpu server database cloud wifi signal link arrow-right
trending-up trending-down chart-line chart-bar chart-pie chart-column percent coins piggy-bank handshake scale gavel
factory truck ship plane fuel flame leaf sun battery-charging atom rocket satellite microscope flask-conical brain
lightbulb target flag clock calendar hourglass search eye message-circle mail bell qr-code scan-line fingerprint key
network share-2 layers box package shopping-cart store receipt indian-rupee dollar-sign euro bitcoin repeat refresh-cw
circle-check circle-x triangle-alert sparkles star heart activity gauge swords crown graduation-cap book-open newspaper
mic video camera monitor laptop code terminal bot cog wrench hammer house school hospital train-front car microchip
radio-tower cable plug wind droplets mountain trees tractor wheat pill stethoscope dna syringe baby person-standing
briefcase file-text clipboard-check badge-check medal trophy timer infinity split merge git-branch workflow boxes
container warehouse anchor fish ban siren vote megaphone hand-coins scroll pickaxe gem sprout cloud-rain thermometer
telescope orbit cctv sigma calculator ruler square-function variable pi chart-scatter chart-spline mountain
arrow-down-to-line arrow-up-to-line crosshair puzzle list-checks filter sliders-horizontal trending-up-down magnet
axis-3d grid-3x3 waves spline dice-5 shuffle equal divide binary brain-circuit notebook-pen compass route footprints
circle-dot locate-fixed focus blocks combine tag bed-double weight test-tube book info circle-help list
log-in log-out""".split())

# everything the renderer can draw: the installed lucide package (falls back to the list above)
LUCIDE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "video", "node_modules", "lucide", "dist",
                          "esm", "icons")
_ALL: List[set] = []


def all_icons() -> set:
    if not _ALL:
        try:
            _ALL.append({f[:-3] for f in os.listdir(LUCIDE_DIR) if f.endswith(".js")} | ICONS)
        except OSError:
            _ALL.append(set(ICONS))
    return _ALL[0]


# ideas the model often names that have no icon of their own -> the icon that shows them
CONCEPTS = {
    "valley": "mountain", "hill": "mountain", "peak": "mountain", "landscape": "mountain", "surface": "waves",
    "error": "circle-x", "errors": "circle-x", "mistake": "circle-x", "wrong": "circle-x", "loss": "trending-down",
    "minimum": "arrow-down-to-line", "lowest": "arrow-down-to-line", "bottom": "arrow-down-to-line",
    "maximum": "arrow-up-to-line", "highest": "arrow-up-to-line", "descent": "trending-down", "decline": "trending-down",
    "drop": "trending-down", "growth": "trending-up", "increase": "trending-up", "rise": "trending-up",
    "model": "brain-circuit", "network": "network", "ai": "bot", "algorithm": "workflow", "process": "workflow",
    "data": "database", "dataset": "database", "feature": "list", "features": "list", "variables": "variable",
    "input": "log-in", "inputs": "log-in", "output": "log-out", "outputs": "log-out", "prediction": "crosshair",
    "predict": "crosshair", "predictions": "crosshair", "estimate": "crosshair", "price": "tag", "prices": "tag",
    "cost": "coins", "costs": "coins", "money": "banknote", "budget": "wallet", "home": "house", "homes": "house",
    "houses": "house", "room": "bed-double", "rooms": "bed-double", "age": "calendar", "year": "calendar",
    "location": "map-pin", "place": "map-pin", "size": "ruler", "length": "ruler", "formula": "sigma",
    "equation": "sigma", "sum": "sigma", "math": "calculator", "maths": "calculator", "calculation": "calculator",
    "probability": "dice-5", "chance": "dice-5", "random": "shuffle", "noise": "waves", "signal": "activity",
    "line": "chart-line", "trend": "chart-line", "regression": "chart-scatter", "scatter": "chart-scatter",
    "points": "chart-scatter", "fit": "chart-spline", "curve": "chart-spline", "penalty": "scale", "balance": "scale",
    "balanced": "scale", "tradeoff": "scale", "weights": "weight", "learning": "graduation-cap", "lesson": "graduation-cap",
    "student": "graduation-cap", "teacher": "school", "idea": "lightbulb", "insight": "lightbulb", "history": "scroll",
    "past": "scroll", "business": "briefcase", "businesses": "briefcase", "company": "building-2",
    "engineering": "cog", "engineers": "wrench", "engineer": "wrench", "science": "flask-conical", "research": "microscope",
    "security": "shield", "safety": "shield", "risk": "triangle-alert", "risks": "triangle-alert", "danger": "siren",
    "advertising": "megaphone", "marketing": "megaphone", "ads": "megaphone", "health": "stethoscope",
    "medicine": "pill", "finance": "landmark", "bank": "landmark", "time": "clock", "speed": "gauge",
    "fast": "zap", "energy": "zap", "power": "zap", "step": "footprints", "steps": "footprints", "goal": "target",
    "accuracy": "target", "precision": "target", "independent": "split", "split": "split", "informative": "info",
    "information": "info", "test": "test-tube", "experiment": "flask-conical", "question": "circle-help",
    "unknown": "circle-help", "people": "users", "person": "user", "world": "globe", "global": "globe",
    "rule": "ruler", "update": "refresh-cw", "repeat": "repeat", "loop": "repeat", "iteration": "repeat",
    "gradient": "trending-down", "slope": "trending-up", "axis": "axis-3d", "dimension": "axis-3d",
    "dimensions": "axis-3d", "plane": "layers", "space": "orbit", "simple": "circle-dot", "complex": "puzzle",
    "choice": "list-checks", "choose": "list-checks", "selection": "filter", "filter": "filter", "tune": "sliders-horizontal",
    "tuning": "sliders-horizontal", "parameter": "sliders-horizontal", "parameters": "sliders-horizontal",
    "book": "book-open", "theory": "book-open", "proof": "badge-check", "result": "badge-check", "answer": "badge-check",
}

PROMPT = """You are the art director of a premium explainer channel (Kurzgesagt, Vox, Bloomberg graphics). Below are
shots of one video. For as many shots as possible (aim for at least 3 in 4), choose ONE motion graphic that makes the
sentence instantly clear, and fill it in.

Graphics:
- "flow": a process or chain, A -> B -> C. 2-4 nodes in order. (how money moves, supply chains, cause and effect)
- "hub": one centre and the 3-6 players around it. Needs "center". (ecosystems, who is involved)
- "spotlight": one central idea with 2-3 tags around it. Needs "center". (a single thing, a risk, a product)
- "versus": two sides compared, exactly 2 nodes. (rivals, before/after, old vs new)
- "stack": 3-5 layers from bottom to top. (layers of a system, levels, building blocks)
- "kinetic": the headline itself as bold animated type, with 0-2 floating icons. Only when the headline is a
  complete, punchy claim a viewer can read alone ("Half the world's payments"), never a label.
- "grid": a unit chart of 100 icons. ONLY for a shot whose number is a percentage; give just "icon".

Rules:
- Labels: 1-3 words, taken from or very close to the narration. Never invent a number, name or date.
- Icons: only from this list: {icons}
- Vary the graphics: never the same graphic in two shots in a row; use at least 4 different graphics in the video.
- Leave out a shot that no graphic fits.

Shots (index | kind | headline | number | narration):
{shots}

Reply with a JSON list: [{{"scene": index, "type": "...", "center": {{"icon": "...", "label": "..."}},
"nodes": [{{"icon": "...", "label": "..."}}], "icon": "..."}}] (center only for hub and spotlight, icon only for grid)."""


MORE = """
More graphics: animated explainers and charts from the library, drawn large under the headline. Give "type" and
the fields named; each one at most once in the video; use them for shots where they fit better than the six above
(a trade-off, a hidden cost, a ranking, a share, a before and after, a familiar screen):
{catalogue}
"""


def more_types() -> tuple:
    from . import vizlib
    return vizlib.GRAPHIC_TYPES


def prompt(scenes: List[dict], only: Optional[set] = None, no_kinetic: bool = False) -> str:
    from . import vizlib
    seed = " ".join(str(s.get("headline", "")) for s in scenes)
    fits = []                    # each shot's own best fits among the library graphics, by what that shot says
    for s in scenes:
        if s.get("kind") in ELIGIBLE and not s.get("video"):
            fits += vizlib.match(f"{s.get('headline', '')} {s.get('narration', '')}", 3, pool=vizlib.GRAPHIC_TYPES,
                                 seed=seed)
    names = list(dict.fromkeys(fits))[:16] or vizlib.pick(seed, 12, pool=vizlib.GRAPHIC_TYPES)
    more = MORE.replace("{catalogue}", vizlib.catalogue(names))
    rows = "\n".join(f"{i} | {s['kind']} | {s.get('headline', '')} | {s.get('number', '')} | {s.get('narration', '')}"
                     for i, s in enumerate(scenes) if s["kind"] in ELIGIBLE and not s.get("video")
                     and (only is None or i in only))
    text = PROMPT.replace("{icons}", " ".join(sorted(ICONS))).replace("{shots}", rows) \
        .replace("{{", "{").replace("}}", "}").replace("\n\nRules:", "\n" + more + "\nRules:", 1)
    if only is not None:
        text = text.replace("For as many shots as possible (aim for at least 3 in 4)",
                            "For EVERY shot listed (these are lessons: each idea needs a picture, not only words)") \
            .replace("- Leave out a shot that no graphic fits.",
                     "- Every shot must get a graphic; use flow, hub, spotlight, versus or stack before kinetic"
                     + (", and NEVER kinetic: these shots are already only type." if no_kinetic else "."))
    return text


def _label(text, allowed: str, verified: Callable[[str, str], bool]) -> Optional[str]:
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if not text or len(text) > 24 or len(text.split()) > 3 or not verified(text, allowed):
        return None
    return text


def icon(name, hint: str = "") -> str:
    """A real icon for the name the model gave: itself, the closest known name, the icon for one of its words (or
    the words of the label it stands for, `hint`), or a neutral one."""
    name = re.sub(r"[^a-z0-9-]", "", str(name or "").lower().replace(" ", "-").replace("_", "-"))
    every = all_icons()
    if name in every:
        return name
    near = difflib.get_close_matches(name, ICONS, n=1, cutoff=0.7)
    if near:
        return near[0]
    words = [w for w in name.split("-") if len(w) > 2] + re.findall(r"[a-z]{3,}", str(hint or "").lower())
    for w in words:
        if CONCEPTS.get(w) in every:
            return CONCEPTS[w]
        if w in every:
            return w
    for w in words:
        if len(w) > 3:
            named = sorted((i for i in every if w in i.split("-")), key=len)
            if named:
                return named[0]
    return "sparkles"


def _node(raw, allowed, verified) -> Optional[dict]:
    if not isinstance(raw, dict):
        return None
    label = _label(raw.get("label"), allowed, verified)
    return {"icon": icon(raw.get("icon"), label), "label": label} if label else None


def _mend(raw: dict) -> dict:
    """Slips of form put right without asking again: {"icon", "label"} where the library wants plain text, "label" for "text",
    and made-up counters ("head1", "head2": a number nobody says is refused) as letters ("head A", "head B")."""
    from . import vizlib
    fields = (vizlib.TECH.get(raw.get("type")) or {}).get("fields", {})
    letter = lambda t: re.sub(r"^([A-Za-z][A-Za-z ]*?)[ _-]?([1-9])$", lambda m: f"{m[1]} {chr(64 + int(m[2]))}", t) if isinstance(t, str) else t   # noqa: E731
    out = {}
    for name, v in raw.items():
        if isinstance(v, list):
            items = [{**x, "text": x.get("text") or x.get("label")} if isinstance(x, dict) and (x.get("text") or x.get("label")) else x for x in v]
            names = [x.get("text") if isinstance(x, dict) else x for x in items]
            stems = {re.sub(r"[ _-]?[1-9]$", "", t) for t in names if isinstance(t, str)}
            if len(names) > 1 and len(stems) == 1 and all(isinstance(t, str) and t[-1:].isdigit() for t in names):
                items = [{**x, "text": letter(x["text"]), "label": letter(x["text"])} if isinstance(x, dict) else letter(x) for x in items]
            if fields.get(name, ("",))[0] == "texts":
                items = [x.get("text") if isinstance(x, dict) else x for x in items]
            v = items
        out[name] = v
    return out


def _as_flow(raw: dict, allowed: str, verified: Callable[[str, str], bool]) -> Optional[dict]:
    """A library graphic that cannot be drawn (a funnel of two, a puzzle with a piece missing) still names its ideas: two or
    more of them make a flow, which beats a bare headline."""
    names = [x if isinstance(x, dict) else {"text": x} for v in raw.values() if isinstance(v, list) for x in v]
    nodes = [n for n in (_node({"icon": x.get("icon"), "label": x.get("text")}, allowed, verified) for x in names) if n]
    nodes = list({n["label"].lower(): n for n in nodes}.values())[:TYPES["flow"][1]]
    return {"type": "flow", "nodes": nodes} if len(nodes) >= 2 else None


def check(raw, scene: dict, verified: Callable[[str, str], bool]) -> Optional[dict]:
    """The graphic as the video can draw it, or None if any part of it is unusable."""
    allowed = " ".join(str(scene.get(k, "")) for k in ("narration", "headline", "number", "label"))
    if isinstance(raw, dict):
        raw = _mend(raw)
    if isinstance(raw, dict) and raw.get("type") in more_types():       # a library technique: its own fields
        from . import vizlib
        el, why = {"type": raw["type"]}, []
        return _as_flow(raw, allowed, verified) if vizlib.fill(el, raw, allowed, verified, why) else el
    if not isinstance(raw, dict) or raw.get("type") not in TYPES:
        return None
    kind = raw["type"]
    lo, hi = TYPES[kind]
    if kind == "grid":
        number = str(scene.get("number", ""))
        m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*%\s*", number)
        if not m or not 0 < float(m.group(1)) <= 100:
            return None
        return {"type": "grid", "icon": icon(raw.get("icon")), "number": number.replace(" ", ""),
                "label": scene.get("label") or ""}
    if kind == "kinetic" and len(str(scene.get("headline", "")).split()) > 7:
        return None
    # a player the narration never names is left out; the graphic stays if enough remain
    nodes = [n for n in (_node(n, allowed, verified) for n in (raw.get("nodes") or [])[:hi]) if n]
    center = _node(raw.get("center"), allowed, verified) if kind in ("hub", "spotlight") else None
    if len(nodes) < lo or (kind in ("hub", "spotlight") and not center):
        if kind == "versus":                        # a comparison needs both sides; a lone side is not a versus
            return None
        # one real, grounded concept survived (a lone step like "Residual" or "Layer norm"): keep it as a single-node
        # highlight - the Flow renderer centres a lone node - instead of dropping the whole shot to plain text
        keep = (nodes or ([center] if center else []))[:1]
        return {"type": "flow", "nodes": keep} if keep else None
    out = {"type": kind, "nodes": nodes}
    if center:
        out["center"] = center
    return out


def assign(scenes: List[dict], reply, verified: Callable[[str, str], bool], log: Callable[[str], None],
           no_kinetic: bool = False) -> int:
    """Put the checked graphics on their scenes; a graphic like the previous shot's is dropped. no_kinetic: animated
    type is not accepted (the second pass for a plan that is mostly type)."""
    picks = {}
    for raw in reply if isinstance(reply, list) else []:
        k = raw.get("scene") if isinstance(raw, dict) else None
        if isinstance(k, int) and 0 <= k < len(scenes) and scenes[k]["kind"] in ELIGIBLE and not scenes[k].get("video"):
            g = check(raw, scenes[k], verified)
            if g and (k not in picks or len(g.get("nodes", [])) > len(picks[k].get("nodes", []))):
                picks[k] = g                        # a scene offered more than one graphic keeps the richer one
            elif not g:
                log(f"[graphics] shot {k}: unusable {str(raw)[:120]}")
    last = None
    count = collections.Counter(s["graphic"]["type"] for s in scenes if s.get("graphic"))
    used = {s["graphic"]["type"] for s in scenes if s.get("graphic") and s["graphic"]["type"] in more_types()}   # earlier passes
    for k, s in enumerate(scenes):
        g = picks.get(k)
        if g and no_kinetic and g["type"] == "kinetic":
            g = None
        if g and g["type"] in more_types() and g["type"] in used:       # a library graphic once per video
            g = None
        if g and g["type"] != "kinetic" and count[g["type"]] >= max(3, len(scenes) // 10):    # 19 "flow" shots in one video
            g = None
        if g and g["type"] != last:
            s["graphic"] = g
            used.add(g["type"])
            count[g["type"]] += 1
        last = s["graphic"]["type"] if s.get("graphic") else None
    return sum(1 for s in scenes if s.get("graphic"))


def no_stock_photos(scenes: List[dict]) -> int:
    """For lessons and concepts: a picture shot the art director left without a graphic becomes the headline as
    animated type instead of a stock photo search (which, for ideas, returns unrelated pictures)."""
    n = 0
    for s in scenes:
        if s["kind"] in ("photo", "hook") and not s.get("graphic") and not s.get("video") and s.get("headline"):
            s["graphic"] = {"type": "kinetic", "nodes": []}
            n += 1
    return n


def labels(g: Optional[dict]) -> List[str]:
    """The graphic's words, in a fixed order, for translation."""
    if not g:
        return []
    if g["type"] in more_types():
        return []
    return ([g["center"]["label"]] if g.get("center") else []) + [n["label"] for n in g.get("nodes", [])] + \
        ([g["label"]] if g["type"] == "grid" else [])


def relabel(g: dict, texts: List[str]) -> List[str]:
    """Put translated labels back (in the order of labels()); returns the texts left over."""
    if g.get("center"):
        g["center"]["label"], texts = texts[0], texts[1:]
    for n in g.get("nodes", []):
        n["label"], texts = texts[0], texts[1:]
    if g["type"] == "grid":
        g["label"], texts = texts[0], texts[1:]
    return texts


def _finder(words: List[tuple], fps: int, lead: int) -> Callable[[str], Optional[int]]:
    """text -> the frame the narrator says its longest word (or second longest), or None."""
    spoken = [(round(a * fps) + lead, w.lower()) for a, _, w in words]

    def when(text: str) -> Optional[int]:
        keys = sorted({w.lower() for w in re.findall(r"[^\W_]{3,}", text)}, key=len, reverse=True)
        for key in keys[:2]:
            hit = next((f for f, w in spoken if key in w), None)
            if hit is not None:
                return hit
        return None
    return when


def timed_parts(parts: List[dict], words: List[tuple], frames: int, fps: int, lead: int) -> List[dict]:
    """An equation's pieces with `at`: a labelled piece lands when its name is said, the others in reading order."""
    when = _finder(words, fps, lead)
    out, last = [], lead
    for k, p in enumerate(parts):
        hit = when(p["label"]) if p.get("label") else None
        guess = last + 6 if k else lead + 4
        latest = lead + 24 + 12 * k          # never leave the formula unseen for long, whatever the narration does
        out.append({**p, "at": min(hit, latest) if hit is not None and hit >= last else guess})
        last = out[-1]["at"]
    return out


def timed_steps(steps: List[dict], words: List[tuple], frames: int, fps: int, lead: int) -> List[dict]:
    """A derivation's lines with `at`: spread over the first 70% of the shot, or when the note's words are said
    if that is later; always in order and at least 20 frames apart, so each line is written before the next."""
    when = _finder(words, fps, lead)
    out, last = [], None
    span = max(1, len(steps) - 1)
    for k, st in enumerate(steps):
        at = lead + 4 + round((frames * 0.7 - lead) * k / span) if k else lead + 4
        hit = when(st.get("note", "")) if st.get("note") else None
        at = max(at, hit or 0, (last + 20) if last is not None else 0)
        out.append({**st, "at": at})
        last = at
    return out


def timed(g: Optional[dict], headline: str, words: List[tuple], frames: int, fps: int, lead: int) -> Optional[dict]:
    """A copy of the graphic with `at` (the frame its word is spoken) on every piece; pieces without a spoken
    match are spread over the first part of the shot, and a flow or stack never builds out of order."""
    if not g:
        return None
    if g["type"] in more_types():          # a library technique times itself from its start and the shot's length
        return {**g, "at": lead + 6}
    g = {**g, "nodes": [dict(n) for n in g.get("nodes", [])], **({"center": dict(g["center"])} if g.get("center") else {})}
    when = _finder(words, fps, lead)

    pieces = ([g["center"]] if g.get("center") else []) + g["nodes"]
    span = max(30, int(frames * 0.6))
    for k, piece in enumerate(pieces):
        guess = lead + 6 + round(span * k / max(1, len(pieces)))
        hit = when(piece["label"])          # on its word, but never more than ~0.5 s after its place in the build,
        piece["at"] = min(hit, guess + (15 if k else 0)) if hit is not None else guess    # and the first lands at once
    if g["type"] in ("flow", "stack"):
        for a, b in zip(g["nodes"], g["nodes"][1:]):
            b["at"] = max(b["at"], a["at"] + 8)
    if g["type"] == "grid":
        digits = re.findall(r"\d+", g["number"])[0]
        g["at"] = next((round(a * fps) + lead for a, _, w in words if digits in w), lead + 10)
    if g["type"] == "kinetic":
        g["words"] = []
        for k, w in enumerate(headline.split()):
            at = min(when(w), lead + 16 + 5 * k) if when(w) is not None else lead + 4 + 5 * k   # all read in ~1 s
            g["words"].append(max(at, g["words"][-1] + 3) if g["words"] else at)
    return g
