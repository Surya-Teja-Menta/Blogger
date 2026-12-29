"""THE RICH WORDS: the vocabulary of light, air, surface, lens and colour a model may use to describe a spectacular picture. Every word here is an
effect the renderer really draws (3D stories: video/src/stage/finish.js; the 2D frames: video/src/air.jsx), so a prompt can never ask for something that
does nothing. tests/test_richwords.py holds the two sides together.

word: (group, "out" if it needs the open air, what it does and when it is right)"""
import re
from typing import List, Sequence

STORY = {
    "mist": ("air", "", "soft clouds low in the air; morning, mystery, depth"),
    "motes": ("air", "", "dust turning in the light; quiet rooms, study, memory"),
    "god_rays": ("air", "", "slanting shafts of light; discovery, the moment it becomes clear"),
    "fireflies": ("air", "", "small living lights; night, wonder, calm"),
    "lanterns": ("air", "out", "glowing paper lanterns rising; celebration, many small things together"),
    "petals": ("air", "", "petals sailing past; spring, success, kindness"),
    "leaves": ("air", "out", "leaves coming down; time passing, decay, autumn"),
    "snow": ("air", "out", "soft snow; cold, silence, low temperature"),
    "rain": ("air", "out", "fine slanting rain; trouble, a storm of requests, monsoon"),
    "embers": ("air", "", "glowing sparks rising; heat, danger, energy, war"),
    "sparkle": ("air", "", "tiny glints that flash; precision, magic, a precious result"),
    "bloom": ("glow", "", "lamps, screens and signals shine softly"),
    "reflections": ("ground", "", "a glossy floor that mirrors the lights; night, polished rooms"),
    "puddles": ("ground", "out", "still pools on the ground that hold the sky; after rain"),
    "flowers": ("ground", "out", "hundreds of small flowers; joy, growth, childhood"),
    "candles": ("ground", "", "many small flames on the floor; vigil, history, prayer"),
    "ripples": ("ground", "", "a surface that keeps moving; water, waves"),
    "stars": ("sky", "out", "a sky full of stars with a pale river of light; scale, the unknown"),
    "moon": ("sky", "out", "a huge low moon with a soft ring; night, waiting"),
    "aurora": ("sky", "out", "slow curtains of coloured light; fields, energy, wonder"),
    "rim_light": ("light", "", "a bright edge round people and things; heroes, a clear outline"),
    "backlight": ("light", "", "light from behind, the front in half shade; suspense, an entrance"),
    "side_light": ("light", "", "one side bright, the other in shadow; doubt, a hard choice, conflict"),
    "soft_light": ("light", "", "large gentle light; teaching, family, care"),
    "warm_cool": ("light", "", "warm from one side, blue from the other; two ideas compared"),
    "underlight": ("light", "", "red light from below; failure, danger, attack"),
    "dappled": ("light", "", "moving spots of sun through leaves; outdoors, holidays, calm"),
    "caustics": ("light", "", "rippling nets of light as thrown by water; oceans, flow, waves, refraction"),
    "teal_amber": ("grade", "", "warm skin against blue-green shade; adventure, action"),
    "honey": ("grade", "", "golden light, soft brown shade; home, success, memory"),
    "indigo": ("grade", "", "deep blue shade, cream lights; night, computing, space"),
    "rose": ("grade", "", "rose light, violet shade; beginnings, hope"),
    "emerald": ("grade", "", "green depth, gold light; nature, life, health"),
    "pearl": ("grade", "", "pale and quiet; medicine, purity, clean ideas"),
    "vintage": ("grade", "", "faded browns; history, old experiments"),
    "crimson": ("grade", "", "dark reds; war, risk, overload"),
}
AIR = {
    "light_shafts": "broad slanting beams from a corner; discovery, architecture, hope",
    "dust_motes": "fine specks turning in the light; history, books, calm",
    "gold_dust": "slow golden glitter; finance, luxury, success",
    "soft_bokeh": "large out-of-focus discs of light; cities, evenings, people",
    "haze": "slow banks of fog low in the frame; mystery, war, the unknown",
    "embers": "glowing sparks rising; energy, heat, conflict",
    "caustics": "rippling nets of light like the floor of a pool; water, waves, optics, flow",
    "aurora_veil": "soft vertical curtains of colour; fields, space, energy",
    "starfield": "depth of stars, near ones drifting faster; space, scale, big numbers",
    "snowfall": "quiet falling flakes; cold, stillness",
    "lens_streak": "one thin level streak of light that breathes; technology, precision",
    "spot_pool": "a pool of light on the floor as in a studio; products, single ideas",
}
ALIKE = {"fog": "mist", "volumetric_fog": "mist", "volumetric_light": "god_rays", "light_shafts": "god_rays", "sunbeams": "god_rays", "dust": "motes", "dust_motes": "motes", "sparks": "embers", "sparkles": "sparkle", "glow": "bloom", "emissive": "bloom", "wet_floor": "puddles",
         "reflection": "reflections", "planar_reflection": "reflections", "wildflowers": "flowers", "starfield": "stars", "milky_way": "stars", "rim": "rim_light", "silhouette": "backlight", "chiaroscuro": "side_light", "low_key": "side_light", "high_key": "soft_light", "softbox": "soft_light",
         "teal_and_orange": "teal_amber", "golden_hour": "honey", "sepia": "vintage", "dappled_light": "dappled", "snowfall": "snow", "falling_leaves": "leaves", "paper_lanterns": "lanterns", "firefly": "fireflies", "ripple": "ripples"}
MOST = {"air": 3, "ground": 2, "sky": 2, "glow": 1, "light": 1, "grade": 1}
KEEP = 7                                 # words one story may carry: software WebGL draws every one of them in every frame


def story(text, outdoor: bool = True) -> List[str]:
    """The effects of a 3D story from whatever the model wrote (a list or a sentence): known, possible here, no group overfull."""
    if isinstance(text, (list, tuple)):
        text = ", ".join(map(str, text))
    text = re.sub(r"[-\s]+", "_", str(text or "").lower())
    names = {**{w: w for w in STORY}, **ALIKE}
    hits = [(m.start(), names[m[0]]) for m in re.finditer("|".join(rf"(?<![a-z]){w}(?![a-z])" for w in sorted(names, key=len, reverse=True)), text)]
    out, n = [], {}
    for _, w in sorted(hits):
        g, where, _say = STORY[w]
        if w not in out and n.get(g, 0) < MOST[g] and (outdoor or not where):
            out.append(w)
            n[g] = n.get(g, 0) + 1
    return out[:KEEP]


def air(raw) -> List[str]:
    """At most two effects for the air of the 2D frames."""
    raw = raw if isinstance(raw, (list, tuple)) else [raw]
    got = [re.sub(r"[-\s]+", "_", str(w).strip().lower()) for w in raw]
    return list(dict.fromkeys(w for w in got if w in AIR))[:2]


def story_menu() -> str:
    return "; ".join(f"{g.upper()} (at most {k}): " + ", ".join(f"{w} ({d}{' [outdoors]' if where else ''})" for w, (q, where, d) in STORY.items() if q == g) for g, k in MOST.items())


def air_menu(words: Sequence[str] = tuple(AIR)) -> str:
    return "; ".join(f"{w} ({AIR[w]})" for w in words)
