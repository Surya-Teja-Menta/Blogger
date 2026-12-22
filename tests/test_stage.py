"""The 3D stage's physics (video/src/stage/physics.mjs): bodies and coins must move the way real ones do."""
import os
import shutil
import subprocess

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
CHECK = """
import {FLIGHT, at, coin, simulate} from "./video/src/stage/physics.mjs";
import assert from "assert";
const sim = simulate(["start", "cruise", "brake"], 4);
const tip = (from) => sim.out.filter((s) => s.t >= from && s.t < from + 4).map((s) => s.lean);
assert(Math.min(...tip(0)) < -0.1, "starting must tip the body back");
assert(Math.max(...tip(8)) > 0.1, "braking must throw the body forward");
assert(Math.abs(at(sim, 7.5).lean) < 0.02, "at a steady speed nothing tips");
assert(Math.abs(coin(sim, 5, FLIGHT, false).x) < 0.01, "cruising: the coin returns to the hand");
assert(coin(sim, 5, FLIGHT, true).x < -0.5, "out of the window it falls behind");
assert(Math.abs(coin(sim, 5, 5, true, 2).y + 2) < 0.01, "outside, it ends on the road");
assert(coin(sim, 9.2, FLIGHT, false).x > 0.2, "braking: it lands ahead");
assert(coin(sim, 1.2, FLIGHT, false).x < -0.2, "speeding up: it lands behind");
"""


def test_the_stage_obeys_inertia():
    node = shutil.which("node") or shutil.which("node.exe")
    if not node:
        pytest.skip("node is not installed")
    r = subprocess.run([node, "--input-type=module", "-e", CHECK], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
