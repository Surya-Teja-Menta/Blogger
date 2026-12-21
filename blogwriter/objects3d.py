"""Ready-made 3D objects for the "object3d" part (vizlib.py): a subject's classic object, built once like a model maker
from the 3D model's own parts (boxes, spheres, lathe profiles, tubes...) in their true proportions, so the diagram
designer can just name it. Each preset is a list of model3d parts; vizlib checks and renders it as a model3d.
Where the motion means something it is the real one: electrons circle their nucleus, the planets go round at
Kepler's speeds (a planet twice as far out takes 2^1.5 = 2.8 times as long), the helix turns about its axis."""
import math
from typing import Callable, Dict, List


def _part(kind: str, size, pos=(0, 0, 0), material="steel", **kw) -> dict:
    return {"kind": kind, "size": list(size), "pos": [round(v, 3) for v in pos], "material": material, **kw}


def _rod(a, b, r: float, material: str, **kw) -> dict:
    """A cylinder from point a to point b (a cylinder stands along y; turned by Euler x,y,z so y points from a to b)."""
    d = [b[i] - a[i] for i in range(3)]
    n = math.sqrt(sum(v * v for v in d)) or 1.0
    dx, dy, dz = (v / n for v in d)
    rot = [0, round(math.degrees(math.atan2(dz, -dx)), 2), round(math.degrees(math.acos(max(-1.0, min(1.0, dy)))), 2)]
    return _part("cylinder", (r, n), [(a[i] + b[i]) / 2 for i in range(3)], material, rot=rot, **kw)


def atom() -> List[dict]:
    """A nucleus of protons and neutrons, three electron orbits, an electron circling on each."""
    nuc = [(0, 0, 0), (0.25, 0, 0), (-0.25, 0, 0), (0, 0.25, 0), (0, -0.25, 0), (0, 0, 0.25), (0, 0, -0.25)]
    parts = [_part("sphere", (0.2,), p, "red paint" if k % 2 == 0 else "white plastic",
                   **({"label": "nucleus", "on": "nucleus"} if k == 0 else {})) for k, p in enumerate(nuc)]
    for k, rot in enumerate(([90, 0, 0], [30, 60, 0], [30, -60, 0])):
        parts.append(_part("torus", (1.7, 0.012), material="aluminium", rot=rot))
        parts.append(_part("sphere", (0.11,), (1.7, 0, 0), "plasma", parent=len(parts) - 1, motion="orbit", axis="z",
                           speed=0.35 + 0.1 * k, phase=120 * k, **({"label": "electron", "on": "electron"} if k == 0 else {})))
    return parts


def dna() -> List[dict]:
    """Two backbones wound round each other (two turns, the grooves unequal as in the real molecule) and the base pairs
    joining them; the whole helix turns slowly about its axis. (A tube takes at most 10 points, so each backbone is
    four half-turn pieces meeting end to end.)"""
    r, h, turns, rungs, pieces = 0.75, 4.0, 2, 10, 4
    pt = lambda u, off: (r * math.cos(2 * math.pi * turns * u + off), -h / 2 + h * u, r * math.sin(2 * math.pi * turns * u + off))   # noqa: E731
    piece = lambda j, off: [round(v, 3) for k in range(10) for v in pt((j + k / 9) / pieces, off)]                                   # noqa: E731
    parts = []
    for off, mat in ((0, "blue paint"), (0.8 * math.pi, "gold")):
        for j in range(pieces):
            extra = {"motion": "spin", "axis": "y", "speed": 0.12, "label": "sugar-phosphate backbone", "on": "backbone"} if not parts else {"parent": 0}
            parts.append(_part("tube", (0.07,), material=mat, path=piece(j, off), **extra))
    for k in range(rungs):
        u = (k + 0.5) / rungs
        parts.append(_rod(pt(u, 0), pt(u, 0.8 * math.pi), 0.035, "white plastic" if k % 2 else "red paint", parent=0,
                          **({"label": "base pair", "on": "base"} if k == rungs // 2 else {})))
    return parts


def solar() -> List[dict]:
    """The Sun and four rocky planets on their orbits, each going round at Kepler's speed for its distance."""
    parts = [_part("sphere", (0.55,), material="fire", label="Sun", on="sun")]
    for k, (r, s, mat, name) in enumerate(((0.95, 0.07, "stone", "Mercury"), (1.35, 0.12, "yellow paint", "Venus"),
                                           (1.8, 0.13, "blue paint", "Earth"), (2.3, 0.09, "red paint", "Mars"))):
        parts.append(_part("torus", (r, 0.006), material="aluminium", rot=[90, 0, 0]))
        parts.append(_part("sphere", (s,), (r, 0, 0), mat, motion="orbit", axis="y", speed=round(0.3 * (0.95 / r) ** 1.5, 3),
                           phase=70 * k + 20, label=name, on=name.lower()))
    return parts


def telescope() -> List[dict]:
    """A refracting telescope on its tripod, pointed up at 30 degrees."""
    top = (0, 0.25, 0)
    legs = [_rod(top, (1.1 * math.cos(a), -1.9, 1.1 * math.sin(a)), 0.045, "aluminium", **({"label": "tripod", "on": "tripod"} if a == 0 else {}))
            for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)]
    c, d = (0, 0.75, 0), (math.cos(math.radians(30)), math.sin(math.radians(30)), 0)
    at = lambda s: tuple(c[i] + d[i] * s for i in range(3))            # noqa: E731
    return legs + [
        _part("box", (0.36, 0.32, 0.36), (0, 0.4, 0), "black plastic", label="mount", on="mount"),
        _rod(at(-1.4), at(1.2), 0.2, "white paint", label="tube", on="tube"),
        _rod(at(1.1), at(1.6), 0.24, "black plastic"),
        _rod(at(1.58), at(1.6), 0.2, "glass", label="objective lens", on="lens"),
        _rod(at(-1.4), at(-1.75), 0.07, "black plastic", label="eyepiece", on="eyepiece"),
        _rod(tuple(v + o for v, o in zip(at(-0.6), (0, 0.3, 0))), tuple(v + o for v, o in zip(at(0.3), (0, 0.3, 0))), 0.05, "black plastic"),
    ]


def temple() -> List[dict]:
    """A Greek temple: steps, eight columns that swell and taper with a flared capital, the beam and the pediment."""
    parts = [_part("box", (4.3, 0.16, 2.5), (0, -1.2, 0), "stone"), _part("box", (4.05, 0.16, 2.25), (0, -1.04, 0), "stone")]
    for z in (0.8, -0.8):
        for x in (-1.5, -0.5, 0.5, 1.5):
            parts.append(_part("lathe", (1.8,), (x, -0.06, z), "ceramic", path=[0.22, 0.2, 0.195, 0.19, 0.18, 0.17, 0.17, 0.26],
                               **({"label": "column", "on": "column"} if (x, z) == (-1.5, 0.8) else {})))
    parts.append(_part("box", (4.05, 0.26, 2.2), (0, 0.97, 0), "stone", label="entablature", on="beam"))
    parts.append(_part("extrude", (2.2,), (0, 1.1, 0), "stone", path=[-2.1, 0, 2.1, 0, 0, 0.6], label="pediment", on="pediment"))
    return parts


def glassware() -> List[dict]:
    """A conical flask and a beaker with liquids, and a rack of three test tubes."""
    parts = [
        _part("lathe", (1.6,), (-0.9, -0.2, 0.1), "glass", path=[0.7, 0.7, 0.6, 0.42, 0.24, 0.16, 0.16, 0.18], label="conical flask", on="flask"),
        _part("lathe", (0.44,), (-0.9, -0.78, 0.1), "plasma", path=[0.66, 0.66, 0.57]),
        _part("lathe", (1.2,), (0.75, -0.4, 0.3), "glass", path=[0.5, 0.5, 0.5, 0.54], label="beaker", on="beaker"),
        _part("lathe", (0.6,), (0.75, -0.69, 0.3), "water", path=[0.48, 0.48]),
        _part("box", (1.7, 0.08, 0.42), (0.1, -0.1, -0.9), "wood", label="test tube rack", on="rack"),
        _part("box", (1.7, 0.08, 0.42), (0.1, -0.96, -0.9), "wood"),
        _part("box", (0.08, 0.86, 0.42), (-0.71, -0.53, -0.9), "wood"),
        _part("box", (0.08, 0.86, 0.42), (0.91, -0.53, -0.9), "wood"),
    ]
    for k, (x, liquid) in enumerate(((-0.35, "fire"), (0.1, "plasma"), (0.55, "green paint"))):
        parts.append(_part("capsule", (0.1, 0.9), (x, -0.35, -0.9), "glass", **({"label": "test tube", "on": "tube"} if k == 0 else {})))
        parts.append(_part("capsule", (0.085, 0.25), (x, -0.68, -0.9), liquid))
    return parts


def crystal() -> List[dict]:
    """Table salt's crystal: sodium and chloride ions alternating on a cube, each joined to its neighbours."""
    s, pts = 0.8, [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    big = lambda p: p.count(1) % 2 == 1                                 # noqa: E731  (the ions alternate corner to corner)
    parts = [_part("sphere", (0.42 if big(p) else 0.26,), tuple(v * s for v in p), "green paint" if big(p) else "blue paint",
                   **({"label": "chloride ion", "on": "chloride"} if k == 1 else {"label": "sodium ion", "on": "sodium"} if k == 0 else {}))
             for k, p in enumerate(pts)]
    for i, a in enumerate(pts):
        for j, b in enumerate(pts):
            if i < j and sum(1 for u, v in zip(a, b) if u != v) == 1:
                parts.append(_rod(tuple(v * s for v in a), tuple(v * s for v in b), 0.05, "white plastic"))
    return parts


def bulb() -> List[dict]:
    """An incandescent light bulb: a round glass globe on its neck, the glowing coiled filament on its wires, the stem
    and the screw base."""
    ys = [-0.45 + 2.0 * k / 14 for k in range(15)]                    # the globe: a sphere of radius 0.85 round y = 0.7
    glass = [round(max(0.3 if y < 0.3 else 0.0, math.sqrt(max(0.0, 0.85 ** 2 - (y - 0.7) ** 2))), 3) for y in ys]
    glass[-1] = 0.02
    return [
        _part("lathe", (2.0,), (0, 0.55, 0), "glass", path=glass, label="glass bulb", on="glass"),
        _part("spring", (0.06, 0.62, 0.016), (0, 0.7, 0), "light", count=14, rot=[0, 0, 90], label="filament", on="filament"),
        _part("tube", (0.012,), material="copper", path=[-0.05, -0.3, 0, -0.18, 0.25, 0, -0.31, 0.7, 0]),
        _part("tube", (0.012,), material="copper", path=[0.05, -0.3, 0, 0.18, 0.25, 0, 0.31, 0.7, 0]),
        _part("cylinder", (0.07, 0.5), (0, -0.35, 0), "glass"),
        _part("spring", (0.31, 0.5, 0.045), (0, -0.7, 0), "aluminium", count=5, label="screw base", on="base"),
        _part("cylinder", (0.29, 0.52), (0, -0.7, 0), "aluminium"),
        _part("cylinder", (0.12, 0.12), (0, -1.02, 0), "brass"),
    ]


def hourglass() -> List[dict]:
    """An hourglass: wooden ends and posts, the glass, sand above, the falling stream and the pile below."""
    parts = [_part("cylinder", (0.92, 0.16), (0, y, 0), "wood") for y in (1.25, -1.25)]
    parts += [_part("cylinder", (0.05, 2.34), (0.75 * math.cos(a), 0, 0.75 * math.sin(a)), "wood")
              for a in (math.pi / 2, math.pi / 2 + 2 * math.pi / 3, math.pi / 2 + 4 * math.pi / 3)]
    return parts + [
        _part("lathe", (2.3,), material="glass", path=[0.62, 0.6, 0.5, 0.25, 0.06, 0.25, 0.5, 0.6, 0.62], label="glass", on="glass"),
        _part("lathe", (0.55,), (0, 0.42, 0), "fat", path=[0.12, 0.3, 0.42, 0.47], label="sand", on="sand"),
        _part("cylinder", (0.012, 1.0), (0, -0.45, 0), "fat"),
        _part("cone", (0.5, 0.42), (0, -0.94, 0), "fat"),
    ]


def solids() -> List[dict]:
    """The basic solids of geometry on a plate, each turning slowly: cube, sphere, cone, cylinder, torus."""
    spin = {"motion": "spin", "axis": "y", "speed": 0.12}
    return [
        _part("box", (4.6, 0.08, 1.4), (0, -0.48, 0), "black plastic"),
        _part("box", (0.7, 0.7, 0.7), (-1.75, -0.09, 0), "gold", label="cube", on="cube", **spin),
        _part("sphere", (0.4,), (-0.85, -0.04, 0), "chrome", label="sphere", on="sphere"),
        _part("cone", (0.4, 0.85), (0.05, -0.02, 0), "blue paint", label="cone", on="cone"),
        _part("cylinder", (0.33, 0.8), (0.95, -0.04, 0), "red paint", label="cylinder", on="cylinder", **spin),
        _part("torus", (0.3, 0.12), (1.85, -0.02, 0), "copper", rot=[0, 30, 0], label="torus", on="torus", **spin),
    ]


PRESETS: Dict[str, Callable[[], List[dict]]] = {
    "atom": atom, "dna": dna, "solar system": solar, "telescope": telescope, "greek temple": temple,
    "lab glassware": glassware, "salt crystal": crystal, "light bulb": bulb, "hourglass": hourglass, "solids": solids,
}
assert all(6 <= len(f()) <= 24 for f in PRESETS.values())
