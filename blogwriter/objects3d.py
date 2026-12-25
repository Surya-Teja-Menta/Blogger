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


# ------------------------------------------------------------- the machinery of AI research papers, as models to look round
def _tag(name: str, word: str) -> dict:
    return {"label": name, "on": word}


def _path(*pts) -> List[float]:
    return [round(v, 3) for p in pts for v in p]


def network() -> List[dict]:
    """A small neural network: 3 inputs, 4 hidden neurons, 2 outputs, every neuron joined to every one of the next layer,
    signals flowing forward along the connections."""
    xs, rows = (-1.6, 0.0, 1.6), (3, 4, 2)
    at = [[(x, 0.75 * (n - 1) / 2 - 0.75 * k, 0) for k in range(n)] for x, n in zip(xs, rows)]
    mats = ("blue paint", "plasma", "gold")
    names = (("input layer", "input"), ("hidden layer", "hidden"), ("output layer", "output"))
    parts = [_part("sphere", (0.17,), p, mats[li], **(_tag(*names[li]) if k == 0 else {})) for li, layer in enumerate(at) for k, p in enumerate(layer)]
    for a in at[0]:                       # each input to every hidden neuron, out and back along one wire
        parts.append(_part("tube", (0.018,), material="light", path=_path(*sum(([h, a] for h in at[1]), [])[:-1]), motion="flow", count=6, speed=0.5))
    for o in at[2]:                       # every hidden neuron to each output
        parts.append(_part("tube", (0.018,), material="light", path=_path(*sum(([h, o] for h in at[1]), [])[:-1]), motion="flow", count=6, speed=0.5,
                           **(_tag("weights", "weights") if o == at[2][0] else {})))
    return parts


def transformer() -> List[dict]:
    """One Transformer block as a tower: the tokens' vectors at the bottom, multi-head attention (four heads side by side),
    add and norm, the feed-forward network, add and norm again, the new vectors on top; the two residual paths bypass on the side."""
    toks = [_part("box", (0.34, 0.12, 0.34), (-1.2 + 0.6 * k, -1.65, 0), "white plastic", **(_tag("token vectors", "token") if k == 0 else {})) for k in range(5)]
    heads = [_part("box", (0.5, 0.62, 0.7), (-0.93 + 0.62 * k, -0.85, 0), "glass", **(_tag("attention heads", "heads") if k == 0 else {})) for k in range(4)]
    return toks + heads + [
        _part("box", (2.9, 0.9, 1.0), (0, -0.85, 0), "blue paint", shell=True, **_tag("multi-head attention", "attention")),
        _part("box", (2.9, 0.1, 1.0), (0, -0.2, 0), "aluminium", **_tag("add and norm", "norm")),
        _part("box", (2.9, 0.9, 1.0), (0, 0.42, 0), "green paint", **_tag("feed-forward network", "feed")),
        _part("box", (2.9, 0.1, 1.0), (0, 1.05, 0), "aluminium"),
        *[_part("box", (0.34, 0.12, 0.34), (-1.2 + 0.6 * k, 1.5, 0), "gold", **(_tag("new vectors", "output") if k == 0 else {})) for k in range(5)],
        _part("tube", (0.03,), material="light", path=_path((1.45, -1.6, 0), (1.85, -1.4, 0), (1.85, -0.3, 0), (1.45, -0.2, 0)), motion="flow", count=5,
              **_tag("residual connection", "residual")),
        _part("tube", (0.03,), material="light", path=_path((1.45, -0.15, 0), (1.85, 0.0, 0), (1.85, 0.95, 0), (1.45, 1.05, 0)), motion="flow", count=5),
    ]


def attention() -> List[dict]:
    """An attention map as a field of bars: four query words along one side, four key words along the other, each bar as tall as
    the attention weight of that pair (each row of weights adds up to 1; most weight on the related word)."""
    w = [[0.55, 0.2, 0.15, 0.1], [0.1, 0.6, 0.2, 0.1], [0.05, 0.15, 0.7, 0.1], [0.3, 0.1, 0.15, 0.45]]
    assert all(abs(sum(r) - 1) < 1e-9 for r in w)
    g = 0.62
    parts = [_part("box", (0.42, 2.2 * v, 0.42), (-0.93 + g * j, -1.0 + 1.1 * v, -0.93 + g * i), "plasma" if v == max(row) else "glass",
                   **(_tag("attention weight", "weight") if (i, j) == (0, 0) else {}))
             for i, row in enumerate(w) for j, v in enumerate(row)]
    parts += [_part("sphere", (0.13,), (-1.6, -1.0, -0.93 + g * i), "blue paint", **(_tag("queries", "query") if i == 0 else {})) for i in range(4)]
    parts += [_part("sphere", (0.13,), (-0.93 + g * j, -1.0, -1.6), "gold", **(_tag("keys", "key") if j == 0 else {})) for j in range(4)]
    return parts


def embeddings() -> List[dict]:
    """An embedding space: three axes, three clusters of word vectors (things that mean alike sit together) and a query
    vector reaching to its nearest neighbour."""
    parts = [_rod((-1.7, -1.3, -1.0), end, 0.015, "aluminium") for end in ((1.9, -1.3, -1.0), (-1.7, 1.6, -1.0), (-1.7, -1.3, 1.6))]
    clusters = (((-0.9, 0.7, 0.3), "blue paint", ("animals", "animals")), ((0.9, 0.9, -0.4), "green paint", ("fruits", "fruits")),
                ((0.6, -0.6, 0.8), "red paint", ("vehicles", "vehicles")))
    for c, mat, tag in clusters:
        for k, (dx, dy, dz) in enumerate(((0, 0, 0), (0.28, 0.12, -0.1), (-0.22, 0.2, 0.15), (0.1, -0.25, 0.2), (-0.15, -0.12, -0.25))):
            parts.append(_part("sphere", (0.11,), (c[0] + dx, c[1] + dy, c[2] + dz), mat, **(_tag(*tag) if k == 0 else {})))
    q, near = (-0.35, 0.35, 0.05), (-0.9 + 0.28, 0.7 + 0.12, 0.3 - 0.1)
    parts.append(_part("sphere", (0.14,), q, "light", motion="pulse", amount=0.3, **_tag("query vector", "query")))
    parts.append(_part("tube", (0.02,), material="plasma", path=_path(q, near), motion="flow", count=4, **_tag("nearest neighbour", "nearest")))
    return parts


def gan() -> List[dict]:
    """A generative adversarial network: random noise goes into the generator, which makes a fake image; the discriminator
    sees fakes and real images and says real or fake; its verdict flows back to teach the generator."""
    return [
        _part("sphere", (0.2,), (-2.0, 0.4, 0), "plasma", motion="pulse", amount=0.25, **_tag("random noise", "noise")),
        _part("box", (0.9, 1.0, 0.9), (-1.1, 0.4, 0), "blue paint", **_tag("generator", "generator")),
        _part("box", (0.62, 0.62, 0.05), (0.05, 0.75, 0), "white plastic", **_tag("fake image", "fake")),
        _part("box", (0.62, 0.62, 0.05), (0.05, -0.55, 0), "ceramic", **_tag("real image", "real")),
        _part("cone", (0.55, 1.1), (1.25, 0.1, 0), "red paint", rot=[0, 0, 90], **_tag("discriminator", "discriminator")),
        _part("sphere", (0.18,), (2.15, 0.1, 0), "gold", **_tag("real or fake", "verdict")),
        _part("tube", (0.025,), material="light", path=_path((-1.8, 0.4, 0), (-1.55, 0.4, 0)), motion="flow", count=3),
        _part("tube", (0.025,), material="light", path=_path((-0.65, 0.4, 0), (-0.3, 0.75, 0)), motion="flow", count=3),
        _part("tube", (0.025,), material="light", path=_path((0.38, 0.75, 0), (0.75, 0.2, 0)), motion="flow", count=3),
        _part("tube", (0.025,), material="light", path=_path((0.38, -0.55, 0), (0.75, 0.0, 0)), motion="flow", count=3),
        _part("tube", (0.025,), material="light", path=_path((1.8, 0.1, 0), (1.97, 0.1, 0)), motion="flow", count=2),
        _part("tube", (0.03,), material="fire", path=_path((2.15, 0.3, 0), (1.6, 1.5, 0), (0.0, 1.75, 0), (-1.1, 1.0, 0)), motion="flow", count=7,
              **_tag("feedback to the generator", "gradient")),
    ]


def diffusion() -> List[dict]:
    """Diffusion, left to right: five frames from pure noise to a clean image (fewer specks of noise on each), the denoising
    network above taking one step at a time."""
    parts = [_part("box", (0.62, 0.62, 0.05), (-1.8 + 0.9 * k, -0.3, 0), "ceramic" if k == 4 else "stone",
                   **(_tag("pure noise", "noise") if k == 0 else _tag("clean image", "clean") if k == 4 else {})) for k in range(5)]
    specks = ((0.18, 0.15), (-0.2, -0.12), (0.05, -0.2), (-0.12, 0.2))
    for k, n in enumerate((4, 3, 2, 1)):
        parts += [_part("sphere", (0.045,), (-1.8 + 0.9 * k + dx, -0.3 + dy, 0.05), "plasma") for dx, dy in specks[:n]]
    parts.append(_part("box", (1.5, 0.45, 0.6), (0, 0.85, 0), "blue paint", **_tag("denoising network", "denoise")))
    parts.append(_part("tube", (0.025,), material="light", path=_path((-1.8, 0.05, 0), (-0.5, 0.62, 0), (0.5, 0.62, 0), (1.8, 0.05, 0)), motion="flow", count=8,
                       **_tag("one step at a time", "step")))
    return parts


def cnn() -> List[dict]:
    """A convolutional network as a row of layers: the input picture, a filter sliding over it, feature maps that get smaller
    and deeper, then the fully connected neurons and the answer."""
    parts = [_part("box", (0.06, 1.8, 1.8), (-1.9, 0, 0), "ceramic", **_tag("input image", "image")),
             _part("box", (0.08, 0.45, 0.45), (-1.75, 0.5, 0.5), "light", motion="slide", axis="z", amount=0.9, **_tag("filter", "filter"))]
    for k, (x, s, n) in enumerate(((-1.1, 1.4, 3), (-0.3, 1.0, 4), (0.4, 0.62, 5))):
        parts += [_part("box", (0.05, s, s), (x + 0.1 * m, 0, 0), "blue paint" if m % 2 else "glass",
                        **(_tag("feature maps", "feature") if (k, m) == (0, 0) else {})) for m in range(n)]
    parts += [_part("sphere", (0.09,), (1.35, 0.6 - 0.3 * m, 0), "plasma", **(_tag("fully connected", "connected") if m == 0 else {})) for m in range(5)]
    parts.append(_part("sphere", (0.15,), (2.0, 0, 0), "gold", **_tag("prediction", "prediction")))
    return parts


def rag() -> List[dict]:
    """Retrieval-augmented generation: documents are split and embedded into a vector database; the question is embedded
    too, the nearest passages are fetched and handed with the question to the language model, which writes the answer."""
    docs = [_part("box", (0.5, 0.06, 0.66), (-1.9, -0.9 + 0.1 * k, 0), "white paint", **(_tag("documents", "documents") if k == 0 else {})) for k in range(4)]
    return docs + [
        _part("box", (0.55, 0.5, 0.55), (-1.0, -0.75, 0), "green paint", **_tag("embedding model", "embedding")),
        _part("cylinder", (0.45, 0.9), (0.05, -0.75, 0), "aluminium", **_tag("vector database", "database")),
        _part("torus", (0.45, 0.03), (0.05, -0.45, 0), "chrome", rot=[90, 0, 0]),
        _part("torus", (0.45, 0.03), (0.05, -1.05, 0), "chrome", rot=[90, 0, 0]),
        _part("sphere", (0.16,), (-1.9, 0.9, 0), "plasma", motion="pulse", amount=0.3, **_tag("question", "question")),
        _part("box", (0.5, 0.06, 0.66), (0.05, 0.35, 0), "gold", **_tag("retrieved passages", "retrieved")),
        _part("box", (0.95, 0.8, 0.8), (1.35, 0.75, 0), "blue paint", **_tag("language model", "model")),
        _part("box", (0.55, 0.38, 0.05), (1.35, 1.6, 0), "white plastic", **_tag("answer", "answer")),
        _part("tube", (0.025,), material="light", path=_path((-1.6, -0.75, 0), (-1.3, -0.75, 0)), motion="flow", count=3),
        _part("tube", (0.025,), material="light", path=_path((-0.7, -0.75, 0), (-0.42, -0.75, 0)), motion="flow", count=3),
        _part("tube", (0.025,), material="light", path=_path((-1.7, 0.9, 0), (-1.0, 0.9, 0), (-1.0, -0.45, 0)), motion="flow", count=5),
        _part("tube", (0.025,), material="light", path=_path((0.05, -0.28, 0), (0.05, 0.3, 0)), motion="flow", count=3),
        _part("tube", (0.025,), material="light", path=_path((0.32, 0.4, 0), (0.85, 0.65, 0)), motion="flow", count=3),
        _part("tube", (0.025,), material="light", path=_path((-1.7, 1.0, 0), (0.0, 1.25, 0), (0.85, 0.95, 0)), motion="flow", count=5),
    ]


def hnsw() -> List[dict]:
    """A layered search graph (HNSW, inside most vector databases): a few far-apart points on the top layer, more below, all
    of them at the bottom; a search starts at the top, takes long jumps, then drops a layer to search closer."""
    layers = ((1.1, ((-1.2, -0.4), (1.1, 0.5))), (0.0, ((-1.4, 0.5), (-0.4, -0.6), (0.6, 0.3), (1.4, -0.4))),
              (-1.1, ((-1.6, -0.5), (-1.0, 0.6), (-0.3, -0.2), (0.3, 0.7), (0.9, -0.6), (1.6, 0.2))))
    parts = [_part("box", (3.8, 0.03, 2.0), (0, y - 0.1, 0), "glass", **(_tag("layers", "layer") if k == 0 else {})) for k, (y, _) in enumerate(layers)]
    for k, (y, pts) in enumerate(layers):
        parts += [_part("sphere", (0.09,), (x, y, z), "blue paint", **(_tag("points", "points") if (k, m) == (2, 0) else {})) for m, (x, z) in enumerate(pts)]
    parts.append(_part("tube", (0.03,), material="plasma", motion="flow", count=8, path=_path(
        (-1.2, 1.1, -0.4), (1.1, 1.1, 0.5), (0.6, 0.0, 0.3), (1.4, 0.0, -0.4), (0.9, -1.1, -0.6)), **_tag("search path", "search")))
    return parts


PRESETS: Dict[str, Callable[[], List[dict]]] = {
    "atom": atom, "dna": dna, "solar system": solar, "telescope": telescope, "greek temple": temple,
    "lab glassware": glassware, "salt crystal": crystal, "light bulb": bulb, "hourglass": hourglass, "solids": solids,
    "neural network": network, "transformer block": transformer, "attention map": attention, "embedding space": embeddings,
    "gan": gan, "diffusion steps": diffusion, "convolutional network": cnn, "rag pipeline": rag, "vector search graph": hnsw,
}
assert all(6 <= len(f()) <= 24 for f in PRESETS.values())


# ---------------------------------------------------------------------- the props of a 3D story (video/src/stage/Play.jsx)
def _wheels(xs, z: float, r: float) -> List[dict]:
    out = []
    for x in xs:
        for s in (-z, z):
            out += [_part("cylinder", (r, r * 0.6), (x, r, s), "rubber", rot=[90, 0, 0]),
                    _part("cylinder", (r * 0.55, r * 0.66), (x, r, s), "aluminium", rot=[90, 0, 0])]
    return out


def _server() -> List[dict]:
    parts = [_part("box", (0.8, 2.0, 0.9), (0, 1.0, 0), "black plastic")]
    for k in range(7):
        y = 0.24 + k * 0.25
        parts += [_part("box", (0.7, 0.2, 0.06), (0, y, 0.45), "steel"), _part("box", (0.3, 0.03, 0.02), (-0.14, y, 0.49), "black plastic"),
                  _part("sphere", (0.022,), (0.26, y, 0.49), "plasma")]
    return parts


def _database() -> List[dict]:
    parts = []
    for k in range(3):
        parts += [_part("cylinder", (0.6, 0.38), (0, 0.2 + k * 0.44, 0), "blue paint"),
                  _part("cylinder", (0.57, 0.08), (0, 0.42 + k * 0.44, 0), "aluminium"),
                  _part("sphere", (0.035,), (0.3, 0.2 + k * 0.44, 0.52), "plasma")]
    return parts


def _robot() -> List[dict]:
    return [_part("box", (0.62, 0.66, 0.4), (0, 1.0, 0), "white plastic"), _part("box", (0.3, 0.2, 0.03), (0, 1.06, 0.2), "plasma"),
            _part("box", (0.48, 0.36, 0.38), (0, 1.58, 0), "white plastic"), _part("box", (0.4, 0.2, 0.03), (0, 1.58, 0.19), "black plastic"),
            _part("sphere", (0.045,), (-0.1, 1.58, 0.21), "plasma"), _part("sphere", (0.045,), (0.1, 1.58, 0.21), "plasma"),
            _part("cylinder", (0.08, 0.14), (0, 1.37, 0), "steel"), _part("cylinder", (0.015, 0.2), (0, 1.85, 0), "steel"),
            _part("sphere", (0.04,), (0, 1.97, 0), "fire")] + [
        _part("capsule", (0.07, 0.5), (s * 0.41, 0.98, 0), "steel") for s in (-1, 1)] + [
        _part("capsule", (0.09, 0.42), (s * 0.17, 0.4, 0), "steel") for s in (-1, 1)] + [
        _part("box", (0.2, 0.1, 0.34), (s * 0.17, 0.05, 0.04), "black plastic") for s in (-1, 1)]


def _magnet() -> List[dict]:
    arc = [v for k in range(9) for v in (0.4 * math.cos(math.pi * k / 8), 0.6 + 0.4 * math.sin(math.pi * k / 8), 0)]
    return [_part("tube", (0.14,), material="red paint", path=arc)] + [
        p for s, m in ((-0.4, "red paint"), (0.4, "red paint")) for p in (
            _part("cylinder", (0.14, 0.34), (s, 0.44, 0), m), _part("cylinder", (0.142, 0.24), (s, 0.15, 0), "chrome"))]


def _car() -> List[dict]:
    return [_part("box", (3.9, 0.55, 1.65), (0, 0.62, 0), "red paint"), _part("box", (2.1, 0.55, 1.45), (-0.2, 1.12, 0), "red paint"),
            _part("box", (1.8, 0.38, 1.49), (-0.2, 1.14, 0), "black plastic"), _part("box", (2.14, 0.34, 1.2), (-0.2, 1.14, 0), "black plastic"),
            _part("box", (0.05, 0.12, 1.3), (1.95, 0.7, 0), "light"), _part("box", (0.05, 0.12, 1.3), (-1.95, 0.7, 0), "fire")] + _wheels((-1.2, 1.2), 0.75, 0.32)


def _table() -> List[dict]:
    return [_part("box", (1.6, 0.06, 0.8), (0, 0.77, 0), "wood")] + [
        _part("box", (0.07, 0.74, 0.07), (x, 0.37, z), "wood") for x in (-0.72, 0.72) for z in (-0.33, 0.33)]


def _house() -> List[dict]:
    return [_part("box", (4, 2.4, 3), (0, 1.2, 0), "white paint"), _part("extrude", (3.4,), (0, 2.4, 0), "red paint", path=[-2.3, 0, 2.3, 0, 0, 1.5]),
            _part("box", (0.8, 1.6, 0.08), (0, 0.8, 1.5), "wood")] + [
        _part("box", (0.8, 0.8, 0.08), (x, 1.4, 1.5), "blue paint") for x in (-1.3, 1.3)]


def _rocket() -> List[dict]:
    return [_part("lathe", (3.0,), (0, 1.9, 0), "white paint", path=[0.34, 0.42, 0.45, 0.45, 0.45, 0.42, 0.34, 0.2, 0.02]),
            _part("cylinder", (0.455, 0.2), (0, 2.1, 0), "red paint"), _part("sphere", (0.15,), (0, 2.5, 0.35), "glass"),
            _part("lathe", (0.4,), (0, 0.24, 0), "steel", path=[0.34, 0.24, 0.2])] + [
        _part("extrude", (0.05,), (0, 0.5, 0), "red paint", path=[0.3, 0.9, 0.95, -0.2, 0.95, -0.45, 0.3, 0.1], rot=[0, a, 0]) for a in (0, 120, 240)]


def _balance() -> List[dict]:
    return [_part("cylinder", (0.4, 0.08), (0, 0.04, 0), "brass"), _part("cylinder", (0.04, 1.3), (0, 0.7, 0), "brass"),
            _part("box", (1.5, 0.05, 0.05), (0, 1.32, 0), "brass")] + [
        p for s in (-0.7, 0.7) for p in (_part("cylinder", (0.008, 0.6), (s, 1.0, 0), "steel"), _part("lathe", (0.1,), (s, 0.68, 0), "brass", path=[0.05, 0.2, 0.27, 0.28]))]


def _scales() -> List[dict]:
    """Weighing scales with a flat top to put things on and a big dial in front; the needle is the last part."""
    ticks = [_part("box", (0.02, 0.07, 0.02), (0.27 * math.sin(a), 0.42 + 0.27 * math.cos(a), 0.68), "black plastic", rot=[0, 0, round(-math.degrees(a), 1)])
             for k in range(11) for a in [math.radians(30 * k)]]
    return [_part("lathe", (0.84,), (0, 0.42, 0), "blue paint", path=[0.62, 0.6, 0.5, 0.42, 0.36]), _part("cylinder", (0.72, 0.06), (0, 0.9, 0), "steel"),
            _part("cylinder", (0.36, 0.1), (0, 0.42, 0.62), "white plastic", rot=[90, 0, 0]), _part("torus", (0.36, 0.03), (0, 0.42, 0.67), "brass")] + ticks + [
        _part("sphere", (0.035,), (0, 0.42, 0.71), "brass"), _part("extrude", (0.015,), (0, 0.42, 0.695), "red paint", path=[-0.018, -0.06, 0.018, -0.06, 0, 0.25])]


def _clock() -> List[dict]:
    flat = {"rot": [90, 0, 0]}
    ticks = [_part("box", (0.04, 0.12, 0.03), (0.8 * math.sin(a), 0.8 * math.cos(a), 0.08), "black plastic", rot=[0, 0, -30 * k])
             for k in range(12) for a in [math.radians(30 * k)]]
    return [_part("cylinder", (1.0, 0.12), (0, 0, 0), "white plastic", **flat), _part("torus", (1.0, 0.07), (0, 0, 0), "brass")] + ticks + [
        _part("box", (0.06, 0.5, 0.03), (0, 0, 0.1), "black plastic", rot=[0, 0, 60]),
        _part("box", (0.03, 1.4, 0.03), (0, 0, 0.13), "red paint", motion="spin", axis="z", speed=-0.1), _part("sphere", (0.07,), (0, 0, 0.13), "brass")]


def _ruler() -> List[dict]:
    return [_part("box", (4, 0.4, 0.06), (0, 0.2, 0), "yellow paint")] + [
        _part("box", (0.025, 0.24 if k % 5 == 0 else 0.13, 0.02), (-2 + 0.2 * k, 0.4 - (0.12 if k % 5 == 0 else 0.065), 0.035), "black plastic") for k in range(1, 20)]


def _thermometer() -> List[dict]:
    return [_part("capsule", (0.13, 1.5), (0, 1.05, 0), "glass"), _part("sphere", (0.21,), (0, 0.2, 0), "red paint"),
            _part("cylinder", (0.06, 1.0), (0, 0.75, 0), "red paint"), _part("box", (0.5, 1.9, 0.05), (0, 1.02, -0.17), "white plastic")] + [
        _part("box", (0.12, 0.02, 0.02), (0.2, 0.5 + 0.15 * k, -0.13), "black plastic") for k in range(9)]


def _meter() -> List[dict]:
    """A dial on a stand (speed, current, voltage, pressure...); the needle is the last part."""
    ticks = [_part("box", (0.03, 0.12, 0.02), (0.72 * math.sin(a), 1.0 + 0.72 * math.cos(a), 0.12), "black plastic", rot=[0, 0, round(-math.degrees(a), 1)])
             for k in range(9) for a in [math.radians(-116 + 29 * k)]]
    return [_part("cylinder", (0.95, 0.2), (0, 1.0, 0), "white plastic", rot=[90, 0, 0]), _part("torus", (0.95, 0.07), (0, 1.0, 0.05), "steel"),
            _part("box", (1.0, 0.12, 0.6), (0, 0.04, 0), "black plastic")] + ticks + [
        _part("sphere", (0.07,), (0, 1.0, 0.14), "brass"), _part("extrude", (0.02,), (0, 1.0, 0.13), "red paint", path=[-0.04, -0.12, 0.04, -0.12, 0, 0.66])]


def _tree() -> List[dict]:
    return [_part("cylinder", (0.16, 1.6), (0, 0.8, 0), "wood")] + [_part("sphere", (r,), p, "green paint") for r, p in (
        (0.75, (0, 2.1, 0)), (0.55, (-0.55, 1.8, 0.1)), (0.55, (0.55, 1.85, -0.1)), (0.5, (0.1, 1.8, 0.5)), (0.5, (0, 2.6, 0)))]


def _open_box(w: float, h: float, d: float, y: float, material: str) -> List[dict]:
    """A floor and four walls, open at the top: what is put in it is seen."""
    return [_part("box", (w, 0.05, d), (0, y, 0), material)] + [_part("box", (w, h, 0.05), (0, y + h / 2, z), material) for z in (-d / 2, d / 2)] + [
        _part("box", (0.05, h, d), (x, y + h / 2, 0), material) for x in (-w / 2, w / 2)]


def _bicycle() -> List[dict]:
    wheels = [_part("torus", (0.42, 0.03), (x, 0.45, 0), "rubber") for x in (-0.65, 0.65)] + [
        _part("box", (0.8 if a % 2 else 0.02, 0.02 if a % 2 else 0.8, 0.01), (x, 0.45, 0), "chrome") for x in (-0.65, 0.65) for a in (0, 1)]
    bars = [((-0.65, 0.45), (-0.2, 0.95)), ((-0.65, 0.45), (-0.05, 0.42)), ((-0.05, 0.42), (-0.22, 1.05)), ((-0.05, 0.42), (0.45, 0.92)),
            ((-0.2, 0.95), (0.45, 0.95)), ((0.65, 0.45), (0.42, 1.1))]
    return wheels + [_rod((*a, 0), (*b, 0), 0.03, "blue paint") for a, b in bars] + [
        _part("box", (0.28, 0.06, 0.14), (-0.24, 1.08, 0), "black plastic"), _part("cylinder", (0.02, 0.5), (0.42, 1.12, 0), "chrome", rot=[90, 0, 0])]


def _train() -> List[dict]:
    return [_part("box", (5.0, 1.5, 1.4), (0, 1.15, 0), "blue paint"), _part("box", (5.02, 0.18, 1.42), (0, 0.8, 0), "white paint"),
            _part("box", (0.04, 0.6, 1.1), (2.5, 1.5, 0), "black plastic"), _part("box", (0.05, 0.12, 0.9), (2.52, 0.75, 0), "light")] + [
        _part("box", (0.7, 0.5, 1.44), (x, 1.45, 0), "black plastic") for x in (-1.9, -0.95, 0, 0.95, 1.8)] + _wheels((-1.7, -1.0, 1.0, 1.7), 0.6, 0.24)


def _plane() -> List[dict]:
    return [_part("lathe", (4.4,), (0, 0.9, 0), "white paint", path=[0.03, 0.2, 0.3, 0.32, 0.32, 0.32, 0.3, 0.2, 0.04], rot=[0, 0, -90]),
            _part("extrude", (0.06,), (0, 0.8, 0), "aluminium", path=[0.5, 0, -0.3, 0, -1.0, 2.2, -0.7, 2.2], rot=[90, 0, 0]),
            _part("extrude", (0.06,), (0, 0.8, 0), "aluminium", path=[0.5, 0, -0.3, 0, -1.0, 2.2, -0.7, 2.2], rot=[-90, 0, 0]),
            _part("extrude", (0.06,), (-1.6, 1.1, 0), "red paint", path=[0.3, 0, -0.35, 0, -0.55, 0.9, -0.2, 0.9]),
            _part("box", (0.35, 0.05, 1.5), (-1.85, 1.0, 0), "aluminium"), _part("box", (0.3, 0.14, 0.4), (1.75, 1.05, 0), "black plastic")] + [
        _part("cylinder", (0.13, 0.5), (0.0, 0.62, z), "steel", rot=[0, 0, 90]) for z in (-0.8, 0.8)]


def _galaxy() -> List[dict]:
    """Two spiral arms of stars round a bright middle, tilted towards the viewer."""
    arms = [_part("sphere", (0.075 - 0.002 * k,), (r * math.cos(a), 1.0 + 0.55 * r * math.sin(a), 0.8 * r * math.sin(a)), "light" if k % 3 else "plasma")
            for s in (0, math.pi) for k in range(11) for r in [0.35 + 0.13 * k] for a in [s + 0.42 * k]]
    return [_part("sphere", (0.26,), (0, 1.0, 0), "light"), _part("torus", (0.4, 0.02), (0, 1.0, 0), "plasma", rot=[55, 0, 0])] + arms


def _scatter(n: int, r: float, wide: float, y0: float, layer: float, material) -> List[dict]:
    """n small balls heaped in a round jar, layer on layer."""
    out = []
    for k in range(n):
        ring, row = k % 6, k // 6
        q = 0 if ring == 5 else wide
        a = ring * 2 * math.pi / 5 + row * 0.6
        out.append(_part("sphere", (r,), (q * math.cos(a), y0 + row * layer, q * math.sin(a)), material[k % len(material)]))
    return out


def _cell() -> List[dict]:
    return [_part("sphere", (1.0,), (0, 1, 0), "water"), _part("sphere", (0.36,), (0.1, 1.05, 0), "muscle"), _part("sphere", (0.14,), (0.15, 1.1, 0.26), "fire")] + [
        _part("capsule", (0.08, 0.26), (0.68 * math.cos(a), 1 + 0.62 * math.sin(a), 0.2 * (-1) ** k), "yellow paint", rot=[0, 0, 50 * k])
        for k in range(6) for a in [k * math.pi / 3]]


def _germ() -> List[dict]:
    spikes = []
    for k in range(16):                                              # evenly spread over the ball (a golden spiral)
        y = 1 - 2 * (k + 0.5) / 16
        q, a = math.sqrt(1 - y * y), 2.39996 * k
        spikes.append(_part("sphere", (0.11,), (0.82 * q * math.cos(a), 1 + 0.82 * y, 0.82 * q * math.sin(a)), "red paint"))
    return [_part("sphere", (0.7,), (0, 1, 0), "green paint")] + spikes


def _prop(parts, tall: float, mass: float, bounce: float = 0.25, grip: float = 0.35, air: float = 0.0, **kw) -> dict:
    """parts: a function giving the parts; tall: metres; mass: kg; bounce 0-1; grip: friction; air: how much air slows it."""
    return {"parts": parts, "tall": tall, "mass": mass, "bounce": bounce, "grip": grip, "air": air, **kw}


_ball = lambda m: lambda: [_part("sphere", (1,), material=m), _part("torus", (1.0, 0.02), material="black plastic"),       # noqa: E731
                           _part("torus", (1.0, 0.02), material="black plastic", rot=[90, 0, 0])]
_one = lambda *a, **k: lambda: [_part(*a, **k)]                                                                          # noqa: E731
def _die() -> List[dict]:
    """Opposite faces add up to seven, as on a real die."""
    d, spots = 0.27, {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, 1), (-1, 1), (1, -1)]}
    spots[5], spots[6] = spots[4] + [(0, 0)], spots[4] + [(-1, 0), (1, 0)]
    at = {1: lambda u, v: (u, 0.94, v), 6: lambda u, v: (u, 0.06, v), 2: lambda u, v: (u, 0.5 + v, 0.44), 5: lambda u, v: (u, 0.5 + v, -0.44),
          3: lambda u, v: (0.44, 0.5 + v, u), 4: lambda u, v: (-0.44, 0.5 + v, u)}
    return [_part("box", (1, 1, 1), (0, 0.5, 0), "white plastic")] + [_part("sphere", (0.085,), at[n](d * u, d * v), "black plastic") for n in at for u, v in spots[n]]


def _benzene() -> List[dict]:
    """The flat ring: six carbons, six hydrogens, and the shared electrons as one ring above and one below."""
    ring = lambda r: [(r * math.cos(k * math.pi / 3), 1 + r * math.sin(k * math.pi / 3), 0) for k in range(6)]      # noqa: E731
    c, h = ring(0.62), ring(1.05)
    return [_part("sphere", (0.17,), p, "black plastic") for p in c] + [_part("sphere", (0.1,), p, "white plastic") for p in h] + [
        _rod(c[k], c[(k + 1) % 6], 0.05, "steel") for k in range(6)] + [_rod(c[k], h[k], 0.04, "steel") for k in range(6)] + [
        _part("torus", (0.4, 0.04), (0, 1, z), "yellow paint") for z in (-0.22, 0.22)]


def _bow() -> List[dict]:
    """A war bow, strung: the wood bends away from the string."""
    limb = [(1.3 * (1 - y ** 2), 3 + 3 * y) for y in (-1, -0.8, -0.5, -0.2, 0, 0.2, 0.5, 0.8, 1)]
    return [_part("tube", (0.09,), material="wood", path=[v for x, y in limb for v in (round(x, 3), round(y, 3), 0)]), _rod((0, 0, 0), (0, 6, 0), 0.01, "bone"),
            _part("cylinder", (0.13, 0.7), (1.3, 3, 0), "brass")]


def _sword() -> List[dict]:
    return [_part("extrude", (0.03,), (0, 0.5, 0), "chrome", path=[-0.07, 0, 0.07, 0, 0.06, 1.4, 0, 1.6, -0.06, 1.4]), _part("box", (0.5, 0.07, 0.1), (0, 0.48, 0), "brass"),
            _part("cylinder", (0.04, 0.4), (0, 0.27, 0), "wood"), _part("sphere", (0.075,), (0, 0.06, 0), "brass")]


def _throne() -> List[dict]:
    return [_part("box", (1.3, 0.5, 1.1), (0, 0.25, 0), "brass"), _part("box", (1.1, 0.14, 0.95), (0, 0.56, 0.05), "red paint"), _part("box", (1.3, 1.7, 0.16), (0, 1.3, -0.5), "brass"),
            _part("box", (0.95, 1.1, 0.06), (0, 1.25, -0.4), "red paint"), _part("cone", (0.3, 0.4), (0, 2.3, -0.5), "brass")] + [
        _part("box", (0.16, 0.5, 1.0), (s * 0.6, 0.8, 0), "brass") for s in (-1, 1)] + [_part("sphere", (0.14,), (s * 0.6, 2.25, -0.5), "brass") for s in (-1, 1)]


def _chariot() -> List[dict]:
    """Two wheels, a railed car and a canopy with its flag."""
    return [_part("torus", (0.56, 0.05), (0, 0.6, z), "wood") for z in (-0.85, 0.85)] + [_part("box", (0.05, 1.1, 0.05), (0, 0.6, z), "wood", rot=[0, 0, a]) for z in (-0.85, 0.85) for a in (0, 60, 120)] + [
        _part("cylinder", (0.05, 1.9), (0, 0.6, 0), "brass", rot=[90, 0, 0]),_part("box", (1.7, 0.1, 1.3), (0, 0.72, 0), "wood"), _part("box", (0.08, 0.8, 1.3), (0.8, 1.15, 0), "brass"), _part("box", (1.6, 0.6, 0.06), (0, 1.05, 0.63), "red paint"),
                                       _part("box", (1.6, 0.6, 0.06), (0, 1.05, -0.63), "red paint"), _rod((0.8, 0.7, 0), (2.4, 0.6, 0), 0.05, "wood"), _part("cone", (1.05, 0.5), (0, 2.75, 0), "brass")] + [
        _part("cylinder", (0.035, 1.8), (x, 1.65, z), "brass") for x in (-0.7, 0.7) for z in (-0.55, 0.55)]


PROPS: Dict[str, dict] = {
    # old stories: epics, myths, history
    "bow": _prop(_bow, 1.5, 2), "sword": _prop(_sword, 1.0, 1.5), "throne": _prop(_throne, 1.7, 150), "chariot": _prop(_chariot, 2.6, 300, 0.1, 0.05),
    "arrow": _prop(lambda: [_part("cylinder", (0.03, 3), (0, 0.1, 0), "wood", rot=[0, 0, 90]), _part("cone", (0.08, 0.3), (1.6, 0.1, 0), "steel", rot=[0, 0, -90]),
                            _part("box", (0.45, 0.2, 0.02), (-1.35, 0.1, 0), "red paint"), _part("box", (0.45, 0.02, 0.2), (-1.35, 0.1, 0), "red paint")], 0.06, 0.05, 0, 0.6, 0.02),
    "shield": _prop(lambda: [_part("cylinder", (0.5, 0.06), (0, 0.5, 0), "wood", rot=[90, 0, 0]), _part("torus", (0.5, 0.04), (0, 0.5, 0), "brass"), _part("sphere", (0.13,), (0, 0.5, 0.05), "brass")], 0.75, 5),
    "crown": _prop(lambda: [_part("lathe", (0.3,), (0, 0.15, 0), "brass", path=[0.4, 0.42, 0.42])] + [_part("cone", (0.09, 0.32), (0.4 * math.cos(k * math.pi / 4), 0.45, 0.4 * math.sin(k * math.pi / 4)), "brass") for k in range(8)] + [
        _part("sphere", (0.07,), (0, 0.2, 0.42), "red paint")], 0.2, 1),
    "chest": _prop(lambda: [_part("box", (1.2, 0.55, 0.7), (0, 0.28, 0), "wood"), _part("cylinder", (0.35, 1.2), (0, 0.55, 0), "wood", rot=[0, 0, 90])] + [
        _part("box", (0.08, 0.6, 0.74), (x, 0.3, 0), "brass") for x in (-0.45, 0, 0.45)], 0.6, 40),
    # a bar chart that stands in the room: its bars (cast "bars" and "heights") rise when it grows (stage/Play.jsx draws them)
    "chart": _prop(lambda: [_part("box", (2.2, 1.5, 0.06), (0, 0.75, -0.12), "white paint"), _part("box", (2.2, 0.26, 0.5), (0, 0.13, 0.1), "wood")], 1.7, 1500, gauge="bars"),
    "pizza": _prop(lambda: [_part("cylinder", (0.5, 0.08), (0, 0.04, 0), "wood"), _part("cylinder", (0.44, 0.03), (0, 0.085, 0), "yellow paint")] + [
        _part("cylinder", (0.07, 0.02), (r * math.cos(a), 0.105, r * math.sin(a)), "red paint") for a, r in ((0.3, 0.3), (1.4, 0.16), (2.3, 0.32), (3.5, 0.26), (4.6, 0.31), (5.5, 0.14))], 0.06, 0.5),
    "target": _prop(lambda: [_part("cylinder", (r, 0.05), (0, 1.1, 0.02 * k), m, rot=[90, 0, 0]) for k, (r, m) in enumerate(((0.6, "white paint"), (0.45, "red paint"), (0.3, "white paint"), (0.15, "red paint")))] + [
        _rod((s * 0.45, 0, -0.1), (s * 0.2, 1.1, -0.06), 0.035, "wood") for s in (-1, 1)], 1.5, 40),
    "die": _prop(_die, 0.3, 0.1, 0.4, 0.3), "benzene ring": _prop(_benzene, 1.2, 1, floats=True),
    "p orbital": _prop(lambda: [_part("lathe", (0.95,), (0, y, 0), m, path=[0.02, 0.14, 0.25, 0.34, 0.39, 0.4, 0.36, 0.26, 0.12, 0.01], rot=[r, 0, 0]) for y, r, m in ((1.5, 0, "red paint"), (0.5, 180, "blue paint"))] + [
        _part("sphere", (0.07,), (0, 1, 0), "brass")], 1.2, 1, floats=True),
    "beaker": _prop(lambda: [_part("lathe", (1.1,), (0, 0.55, 0), "glass", path=[0.42, 0.44, 0.44, 0.44, 0.47]), _part("cylinder", (0.41, 0.55), (0, 0.3, 0), "water")], 0.42, 0.4, holds=True),
    "test tube": _prop(lambda: [_part("lathe", (1.4,), (0, 0.8, 0), "glass", path=[0.02, 0.13, 0.16, 0.16, 0.16, 0.16, 0.18]), _part("cylinder", (0.13, 0.5), (0, 0.5, 0), "plasma"),
                                _part("box", (0.7, 0.08, 0.4), (0, 0.04, 0), "wood"), _part("torus", (0.2, 0.04), (0, 0.75, 0), "wood", rot=[90, 0, 0])] + [
        _part("cylinder", (0.035, 0.75), (x, 0.4, 0), "wood") for x in (-0.26, 0.26)], 0.5, 0.3),
    "burette": _prop(lambda: [_part("box", (0.7, 0.06, 0.5), (0, 0.03, 0), "black plastic"), _part("cylinder", (0.03, 2.4), (-0.25, 1.2, 0), "steel"), _part("cylinder", (0.07, 1.4), (0.1, 1.6, 0), "glass"),
                              _part("cylinder", (0.055, 0.9), (0.1, 1.4, 0), "water"), _part("cylinder", (0.03, 0.25), (0.1, 0.8, 0), "glass"), _part("box", (0.2, 0.05, 0.05), (0.1, 0.93, 0), "red paint"),
                              _part("box", (0.4, 0.05, 0.06), (-0.08, 1.9, 0), "steel")], 1.3, 2),
    "ball": _prop(_ball("yellow paint"), 0.26, 0.5, 0.75, 0.03, 0.01, round=True),
    "bowling ball": _prop(_ball("blue paint"), 0.3, 6, 0.3, 0.015, 0, round=True),
    "red ball": _prop(_ball("red paint"), 0.4, 1, 0.8, 0.01, 0, round=True), "blue ball": _prop(_ball("blue paint"), 0.4, 1, 0.8, 0.01, 0, round=True),
    "feather": _prop(lambda: [_part("extrude", (0.02,), material="white paint", path=[0, 0, 0.1, 0.3, 0.13, 0.7, 0, 1.2, -0.13, 0.7, -0.1, 0.3], rot=[0, 0, 60]),
                              _part("tube", (0.012,), material="bone", path=[0.12, -0.1, 0, -0.5, 0.3, 0.02, -1.05, 0.6, 0])], 0.2, 0.01, 0, 0.6, 5),
    "hammer": _prop(lambda: [_part("cylinder", (0.05, 1.1), (0, 0.55, 0), "wood"), _part("box", (0.5, 0.18, 0.18), (0, 1.15, 0), "steel")], 0.34, 1.3, 0.1, 0.5),
    "box": _prop(lambda: [_part("box", (1, 0.9, 1), (0, 0.45, 0), "wood"), _part("box", (0.16, 0.92, 1.02), (0, 0.45, 0), "fat")], 0.6, 20, 0.1, 0.06),
    "heavy box": _prop(lambda: [_part("box", (1, 1, 1), (0, 0.5, 0), "cast iron"), _part("box", (1.03, 0.12, 1.03), (0, 0.15, 0), "yellow paint"),
                                _part("box", (1.03, 0.12, 1.03), (0, 0.85, 0), "yellow paint")], 0.8, 90, 0.1, 0.06),
    "cart": _prop(lambda: _open_box(1.1, 0.26, 0.7, 0.32, "blue paint") + _wheels((-0.38, 0.38), 0.32, 0.16) + [
        _rod((-0.55, 0.55, z), (-0.8, 1.0, z), 0.025, "chrome") for z in (-0.3, 0.3)] + [_rod((-0.8, 1.0, -0.3), (-0.8, 1.0, 0.3), 0.03, "black plastic")], 0.9, 25, 0.5, 0.01, holds=0.5),
    "basket": _prop(lambda: _open_box(1.2, 0.4, 0.9, 0.05, "wood") + [_part("torus", (0.56, 0.03), (0, 0.42, 0), "wood")], 0.5, 4, holds=0.45),
    "vase": _prop(_one("lathe", (1.2,), (0, 0.6, 0), "ceramic", path=[0.24, 0.36, 0.42, 0.34, 0.18, 0.14, 0.22]), 0.4, 1),
    "plant": _prop(lambda: [_part("lathe", (0.5,), (0, 0.25, 0), "copper", path=[0.24, 0.3, 0.34])] + [
        _part("lathe", (0.9,), (0.2 * math.cos(a), 0.85, 0.2 * math.sin(a)), "green paint", path=[0.02, 0.1, 0.12, 0.08, 0.01], rot=[25 * math.sin(a), 0, -25 * math.cos(a)])
        for a in [k * math.pi / 3 for k in range(6)]], 0.6, 3),
    "orange": _prop(_one("sphere", (0.5,), (0, 0.5, 0), "copper"), 0.16, 0.2, 0.2, 0.1, round=True),
    "car": _prop(_car, 1.4, 900, 0.2, 0.02), "house": _prop(_house, 3.6, 9000), "table": _prop(_table, 0.8, 1200, flat=True),
    "laptop": _prop(lambda: [_part("box", (1.2, 0.05, 0.8), (0, 0.03, 0), "aluminium"), _part("box", (1.05, 0.02, 0.4), (0, 0.06, -0.1), "black plastic"),
                             _part("box", (1.2, 0.8, 0.04), (0, 0.44, -0.44), "aluminium", rot=[-12, 0, 0]),
                             _part("box", (1.1, 0.68, 0.03), (0, 0.45, -0.415), "plasma", rot=[-12, 0, 0])], 0.45, 2),
    "phone": _prop(lambda: [_part("box", (0.5, 1.0, 0.06), (0, 0.5, 0), "black plastic"), _part("box", (0.45, 0.88, 0.02), (0, 0.5, 0.03), "plasma")], 0.5, 0.2),
    "server": _prop(_server, 1.9, 1500), "database": _prop(_database, 1.3, 1500), "robot": _prop(_robot, 1.5, 60),
    "cloud": _prop(lambda: [_part("sphere", (r,), p, "white paint") for r, p in ((0.5, (0, 0.5, 0)), (0.38, (-0.5, 0.38, 0)), (0.4, (0.5, 0.4, 0)),
                                                                                (0.3, (-0.85, 0.3, 0)), (0.3, (0.88, 0.3, 0)))], 0.9, 5, air=2, floats=True),
    "magnet": _prop(_magnet, 0.6, 2), "gear": _prop(_one("gear", (0.5, 0.18), (0, 0.55, 0), "steel", count=16), 0.7, 8, axle=True),
    "battery": _prop(lambda: [_part("cylinder", (0.3, 0.9), (0, 0.45, 0), "black plastic"), _part("cylinder", (0.302, 0.3), (0, 0.78, 0), "copper"),
                              _part("cylinder", (0.1, 0.08), (0, 0.97, 0), "chrome")], 0.5, 1, wired=True),
    "book": _prop(lambda: [_part("box", (0.8, 0.05, 1.05), (0, 0.025, 0), "green paint"), _part("box", (0.76, 0.16, 1.0), (0.01, 0.13, 0), "white paint"),
                           _part("box", (0.8, 0.05, 1.05), (0, 0.235, 0), "green paint")], 0.1, 1),
    "coin": _prop(_one("cylinder", (0.5, 0.08), material="gold", rot=[90, 0, 0]), 0.2, 0.05, 0.3, 0.3),
    "apple": _prop(lambda: [_part("lathe", (1.0,), (0, 0.5, 0), "red paint", path=[0.08, 0.33, 0.46, 0.52, 0.5, 0.4, 0.1]), _part("tube", (0.025,), material="wood", path=[0, 0.9, 0, 0.02, 1.05, 0, 0.08, 1.2, 0])],
                   0.16, 0.2, 0.2, 0.1, round=True),
    "bottle": _prop(lambda: [_part("lathe", (1.2,), (0, 0.6, 0), "glass", path=[0.2, 0.22, 0.22, 0.22, 0.2, 0.1, 0.07, 0.07]), _part("cylinder", (0.19, 0.6), (0, 0.33, 0), "water"),
                             _part("cylinder", (0.08, 0.1), (0, 1.22, 0), "red paint")], 0.35, 1),
    "flask": _prop(lambda: [_part("lathe", (1.2,), (0, 0.6, 0), "glass", path=[0.5, 0.48, 0.36, 0.22, 0.12, 0.12, 0.13]), _part("lathe", (0.45,), (0, 0.24, 0), "plasma", path=[0.46, 0.4, 0.3])], 0.5, 0.5, holds=True),
    "rocket": _prop(_rocket, 3.2, 1500), "balance": _prop(_balance, 1.2, 10), "scales": _prop(_scales, 0.62, 1200, flat=True, gauge="load", needle=-1), "lamp": _prop(bulb, 0.5, 0.2, light=True, wired=True),
    "earth": _prop(lambda: [_part("sphere", (1,), material="water"), _part("sphere", (0.985,), material="blue paint")] + [
        _part("sphere", (0.42,), (0.62 * math.cos(a) * math.cos(b), 0.62 * math.sin(b), 0.62 * math.sin(a) * math.cos(b)), "green paint")
        for a, b in ((0.3, 0.4), (1.7, 0.1), (3.2, 0.5), (4.3, -0.4), (5.3, 0.2), (2.4, -0.6))], 1.3, 6000, round=True, floats=True),
    "moon": _prop(_one("sphere", (1,), material="stone"), 0.5, 800, round=True, floats=True),
    "sun": _prop(_one("sphere", (1,), material="fire"), 1.9, 99999, round=True, floats=True, light=True),
    "card": _prop(_one("box", (1.7, 0.9, 0.12), material="white paint"), 0.62, 1, 0.2, 0.3, floats=True), "clock": _prop(_clock, 0.9, 3, gauge="spin", needle=-2), "ruler": _prop(_ruler, 0.1, 0.3),
    "thermometer": _prop(_thermometer, 0.8, 0.5, gauge="level", needle=2), "weight": _prop(lambda: [
        _part("lathe", (0.8,), (0, 0.4, 0), "brass", path=[0.4, 0.42, 0.42, 0.42, 0.4, 0.16, 0.14]), _part("sphere", (0.2,), (0, 0.92, 0), "brass")], 0.35, 5),
    "candle": _prop(lambda: [_part("cylinder", (0.2, 0.9), (0, 0.45, 0), "bone"), _part("cylinder", (0.42, 0.06), (0, 0.03, 0), "brass"),
                             _part("cylinder", (0.012, 0.1), (0, 0.94, 0), "black plastic"), _part("lathe", (0.34,), (0, 1.12, 0), "fire", path=[0.03, 0.08, 0.075, 0.04, 0.005])], 0.5, 0.3, light=True),
    "cup": _prop(lambda: [_part("lathe", (0.8,), (0, 0.4, 0), "ceramic", path=[0.26, 0.32, 0.36, 0.38]), _part("torus", (0.2, 0.045), (0.42, 0.42, 0), "ceramic"),
                          _part("cylinder", (0.34, 0.03), (0, 0.78, 0), "wood")], 0.24, 0.3, holds=True),
    "bucket": _prop(lambda: [_part("lathe", (0.9,), (0, 0.45, 0), "blue paint", path=[0.3, 0.34, 0.38, 0.42]), _part("cylinder", (0.39, 0.04), (0, 0.8, 0), "water")], 0.5, 8, holds=True),
    "money": _prop(lambda: [_part("box", (1.0, 0.03, 0.45), (0.02 * (k % 3), 0.02 + 0.035 * k, 0), "green paint") for k in range(9)], 0.22, 0.2),
    "door": _prop(lambda: [_part("box", (1.0, 2.1, 0.08), (0, 1.05, 0), "wood"), _part("box", (1.2, 2.2, 0.05), (0, 1.1, -0.05), "white paint"), _part("sphere", (0.05,), (0.38, 1.0, 0.09), "brass")], 2.1, 2000),
    "atom": _prop(atom, 1.2, 1, floats=True), "dna": _prop(dna, 1.9, 1, floats=True), "telescope": _prop(telescope, 1.5, 20), "hourglass": _prop(hourglass, 0.8, 3),
    "salt crystal": _prop(crystal, 1.0, 5), "temple": _prop(temple, 3.4, 99999),
    # tools that show an amount: the needle, the crowd of particles or the cable moves when they grow, shrink or are sent something
    "meter": _prop(_meter, 0.8, 2, gauge="dial", needle=-1, wired=True),
    "particles": _prop(_one("box", (2, 2, 2), (0, 1, 0), "glass"), 1.5, 900, gauge="heat"),
    "switch": _prop(lambda: [_part("box", (0.7, 0.14, 1.0), (0, 0.07, 0), "white plastic"), _part("box", (0.3, 0.1, 0.5), (0, 0.19, 0), "red paint", rot=[14, 0, 0])], 0.16, 0.2, wired=True),
    "motor": _prop(lambda: [_part("cylinder", (0.4, 1.0), (0, 0.5, 0), "blue paint", rot=[0, 0, 90]), _part("cylinder", (0.06, 0.4), (0.68, 0.5, 0), "chrome", rot=[0, 0, 90]),
                            _part("gear", (0.24, 0.1), (0.85, 0.5, 0), "brass", rot=[0, 90, 0], count=12), _part("box", (0.8, 0.12, 0.6), (0, 0.06, 0), "black plastic")], 0.5, 5, wired=True),
    "wire": _prop(_one("spring", (0.4, 0.3, 0.03), (0, 0.15, 0), "copper", count=5), 0.2, 0.3),
    "spring": _prop(lambda: [_part("spring", (0.3, 1.0, 0.045), (0, 0.55, 0), "steel", count=7), _part("cylinder", (0.4, 0.06), (0, 0.03, 0), "black plastic"),
                             _part("cylinder", (0.4, 0.06), (0, 1.08, 0), "black plastic")], 0.6, 1),
    "pendulum": _prop(lambda: [_part("box", (1.4, 0.08, 0.6), (0, 0.04, 0), "wood"), _part("box", (0.08, 2.4, 0.08), (0, 1.2, -0.25), "wood"), _part("box", (0.08, 0.08, 0.5), (0, 2.4, 0), "wood"),
                               _part("sphere", (0.03,), (0, 2.36, 0.2), "steel", motion="swing", axis="z", amount=2.2, speed=0.5),
                               _part("cylinder", (0.012, 1.7), (0, -0.85, 0), "steel", parent=3), _part("sphere", (0.18,), (0, -1.75, 0), "brass", parent=3)], 1.5, 15),
    "wheel": _prop(lambda: [_part("torus", (0.8, 0.14), (0, 0.94, 0), "rubber"), _part("cylinder", (0.16, 0.24), (0, 0.94, 0), "chrome", rot=[90, 0, 0])] + [
        _part("box", (0.07, 1.5, 0.05), (0, 0.94, 0), "aluminium", rot=[0, 0, a]) for a in (0, 45, 90, 135)], 0.8, 8, 0.3, 0.02, round=True, axle=True),
    "fire": _prop(lambda: [_rod((-0.5, 0.08, -0.2), (0.5, 0.08, 0.2), 0.08, "wood"), _rod((-0.5, 0.08, 0.2), (0.5, 0.08, -0.2), 0.08, "wood")] + [
        _part("lathe", (h,), (x, h / 2 + 0.1, z), "fire", path=[0.1, 0.2, 0.17, 0.08, 0.01], motion="pulse", amount=0.12, speed=1.1) for h, x, z in ((0.9, 0, 0), (0.6, -0.22, 0.1), (0.65, 0.22, -0.05))], 0.7, 50, light=True),
    "pot": _prop(lambda: [_part("lathe", (0.7,), (0, 0.35, 0), "steel", path=[0.5, 0.52, 0.52, 0.54]), _part("cylinder", (0.5, 0.03), (0, 0.6, 0), "water")] + [
        _part("box", (0.16, 0.06, 0.2), (s * 0.6, 0.55, 0), "black plastic") for s in (-1, 1)], 0.35, 3, holds=True),
    "ice cube": _prop(_one("box", (1, 1, 1), (0, 0.5, 0), "water"), 0.25, 0.3, 0.1, 0.02),
    "bread": _prop(lambda: [_part("box", (1.2, 0.5, 0.6), (0, 0.25, 0), "fat"), _part("capsule", (0.33, 0.62), (0, 0.5, 0), "wood", rot=[0, 0, 90])], 0.2, 0.5),
    "egg tray": _prop(lambda: [_part("box", (1.9, 0.16, 0.7), (0, 0.08, 0), "concrete")] + [
        _part("lathe", (0.36,), (-0.78 + 0.31 * i, 0.3, z), "bone", path=[0.05, 0.12, 0.14, 0.11, 0.02]) for i in range(6) for z in (-0.17, 0.17)], 0.18, 0.8),
    "jar of marbles": _prop(lambda: [_part("lathe", (1.5,), (0, 0.75, 0), "glass", path=[0.5, 0.52, 0.52, 0.5, 0.4]), _part("cylinder", (0.44, 0.1), (0, 1.52, 0), "wood")]
                            + _scatter(20, 0.17, 0.3, 0.2, 0.28, ("red paint", "blue paint", "yellow paint", "green paint")), 0.45, 2),
    "sack": _prop(lambda: [_part("lathe", (1.2,), (0, 0.6, 0), "bone", path=[0.42, 0.5, 0.52, 0.48, 0.36, 0.14, 0.24]), _part("torus", (0.16, 0.03), (0, 1.0, 0), "wood", rot=[90, 0, 0])], 0.75, 25),
    "chair": _prop(lambda: [_part("box", (0.6, 0.06, 0.6), (0, 0.6, 0), "wood"), _part("box", (0.6, 0.7, 0.06), (0, 0.98, -0.27), "wood")] + [
        _part("box", (0.06, 0.6, 0.06), (x, 0.3, z), "wood") for x in (-0.26, 0.26) for z in (-0.26, 0.26)], 0.95, 6),
    "tree": _prop(_tree, 3.4, 99999), "bicycle": _prop(_bicycle, 1.1, 12, 0.1, 0.01), "train": _prop(_train, 2.6, 40000, 0.1, 0.01), "plane": _prop(_plane, 1.6, 5000, 0.1, 0.01),
    "boat": _prop(lambda: [_part("extrude", (0.9,), (0, 0.1, 0), "red paint", path=[-1.1, 0, 1.0, 0, 1.6, 0.6, -1.3, 0.6]), _part("cylinder", (0.04, 2.2), (0.1, 1.7, 0), "wood"),
                           _part("extrude", (0.03,), (0.1, 0.85, 0), "white paint", path=[0.08, 0, 1.2, 0, 0.08, 1.8])], 2.4, 300),
    "satellite": _prop(lambda: [_part("box", (0.6, 0.8, 0.6), (0, 0.6, 0), "gold"), _part("cylinder", (0.03, 2.4), (0, 0.6, 0), "steel", rot=[0, 0, 90]),
                                _part("lathe", (0.2,), (0, 1.15, 0), "white paint", path=[0.05, 0.25, 0.4])] + [_part("box", (1.1, 0.6, 0.04), (s * 1.0, 0.6, 0), "blue paint") for s in (-1, 1)], 0.9, 300, floats=True),
    "galaxy": _prop(_galaxy, 1.6, 99999, floats=True), "cell": _prop(_cell, 1.2, 1, floats=True), "germ": _prop(_germ, 0.9, 0.1, floats=True),
    "water molecule": _prop(lambda: [_part("sphere", (0.55,), (0, 0.6, 0), "red paint"), _part("sphere", (0.34,), (-0.52, 0.98, 0), "white paint"), _part("sphere", (0.34,), (0.52, 0.98, 0), "white paint")],
                            0.6, 0.1, floats=True),
    "balloon": _prop(lambda: [_part("lathe", (1.2,), (0, 1.3, 0), "red paint", path=[0.04, 0.3, 0.46, 0.5, 0.42, 0.24, 0.02]), _part("cylinder", (0.008, 0.8), (0, 0.35, 0), "white plastic")], 0.9, 0.01, 0.5, 0.3, 6, floats=True),
    "mirror": _prop(lambda: [_part("box", (1.0, 1.8, 0.06), (0, 1.0, 0), "wood"), _part("box", (0.88, 1.66, 0.03), (0, 1.0, 0.03), "chrome"), _part("box", (0.9, 0.08, 0.5), (0, 0.04, 0), "wood")], 1.8, 20),
    "prism": _prop(_one("extrude", (0.8,), (0, 0, 0), "water", path=[-0.5, 0, 0.5, 0, 0, 0.87]), 0.45, 1),
    "pill": _prop(lambda: [_part("capsule", (0.3, 0.6), (0, 0.3, 0), "white paint", rot=[0, 0, 90]), _part("cylinder", (0.302, 0.45), (0.23, 0.3, 0), "red paint", rot=[0, 0, 90])], 0.2, 0.01),
    "syringe": _prop(lambda: [_part("cylinder", (0.16, 1.0), (0, 0.4, 0), "glass", rot=[0, 0, 90]), _part("cylinder", (0.13, 0.6), (0.15, 0.4, 0), "plasma", rot=[0, 0, 90]),
                              _part("cylinder", (0.04, 0.7), (-0.75, 0.4, 0), "white plastic", rot=[0, 0, 90]), _part("box", (0.05, 0.4, 0.4), (-1.1, 0.4, 0), "white plastic"),
                              _part("cylinder", (0.015, 0.6), (0.8, 0.4, 0), "steel", rot=[0, 0, 90])], 0.18, 0.1),
    "letter": _prop(lambda: [_part("box", (1.1, 0.7, 0.04), (0, 0.35, 0), "white paint"), _rod((-0.54, 0.69, 0.03), (0, 0.3, 0.03), 0.012, "steel"), _rod((0.54, 0.69, 0.03), (0, 0.3, 0.03), 0.012, "steel"),
                             _part("sphere", (0.07,), (0, 0.3, 0.02), "red paint")], 0.3, 0.05, 0.1, 0.5, 1),
}
