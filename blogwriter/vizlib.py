"""The visual-technique library: 247 animated diagram parts (video/src/viz/*.jsx draws them) the diagram designer
can drop into a shot, beside the eleven older parts in diagram.py. Each technique is a moving picture of one kind
of idea: charts (waffle, sankey, ridgeline...), system design (hash rings, Raft elections, caches, queues, sequence
diagrams...), machine learning, deep learning, LLMs and GenAI architecture (attention, KV cache, RLHF, RAG...), Kubernetes
and MLOps (rollouts, autoscaling, drift...), design patterns, research papers, data structures and general explainers
(iceberg, see-saw, chat, dominoes...).

Every technique is declared once here: when to use it, its fields (checked and cleaned by `fill`), the smallest
region it reads well in, and a worked example (used by the tests and the render bench). Numbers follow the
channel's rule: a number appears on screen only if the narration says it (`show` is set only then); otherwise
values only shape the picture. Each video is offered a different selection (`pick`), topic first, so videos do
not look alike, and a technique is used at most once per video."""
import json
import math
import os
import random
import re
from typing import Callable, Dict, List, Optional, Tuple

from . import graphics, objects3d, places, richwords

# field kinds: ("text", words) ("texts", words, lo, hi) ("num", lo, hi, default) ("int", lo, hi, default)
# ("choice", options, default) ("bool", default) ("nums", lo, hi) ("icon",) ("list", lo, hi, {sub}) ("ref", field)
# ("bars", hi): the bars of a chart, [{"name", "value"}], also understood as pairs or as {name: value}
TECH: Dict[str, dict] = {}


def _t(name: str, fam: str, use: str, fields: dict, sample: dict, tags: str = "", size: Tuple[int, int] = (40, 45),
       need: Tuple[str, ...] = ()) -> None:
    assert name not in TECH, f"technique {name} declared twice"
    TECH[name] ={"fam": fam, "use": use, "fields": fields, "sample": sample, "size": size,
                  "tags": set(tags.split()) | set(re.findall(r"[a-z]+", use.lower())), "need": need}


ITEMS = lambda lo, hi, w=2: ("list", lo, hi, {"text": ("text", w), "value": ("num", -1e9, 1e9, 1)})   # noqa: E731

# ---------------------------------------------------------------------------------------------------- charts (31)
_t("waffle", "chart", "a 10x10 grid of squares filling in by category: shares of a whole the viewer can count",
   {"items": ITEMS(2, 5)}, {"items": [{"text": "mobile", "value": 62}, {"text": "desktop", "value": 30},
                                     {"text": "other", "value": 8}]}, "share percent proportion part whole split")
_t("treemap", "chart", "nested rectangles sized by value that split the canvas: how a total divides into parts",
   {"items": ITEMS(3, 9)}, {"items": [{"text": "storage", "value": 40}, {"text": "compute", "value": 30},
                                     {"text": "network", "value": 18}, {"text": "other", "value": 12}]},
   "share budget cost breakdown composition hierarchy")
_t("sankey", "chart", "bands flowing from sources on the left to destinations on the right, widths by amount: "
   "where things go", {"flows": ("list", 2, 8, {"from": ("text", 2), "to": ("text", 2), "value": ("num", 0, 1e9, 1)})},
   {"flows": [{"from": "requests", "to": "cache", "value": 80}, {"from": "requests", "to": "database", "value": 20},
              {"from": "database", "to": "disk", "value": 5}]}, "flow traffic routing energy money where", (50, 55))
_t("funnel", "chart", "a funnel narrowing stage by stage with the drop at each step",
   {"items": ITEMS(3, 6, 3)}, {"items": [{"text": "visitors", "value": 1000}, {"text": "sign ups", "value": 300},
                                         {"text": "buyers", "value": 40}]}, "conversion drop loss stages pipeline")
_t("radar", "chart", "a spider chart: two options scored on 3-7 qualities, the shapes compared",
   {"axes": ("texts", 2, 3, 7), "a": ("nums", 3, 7), "b": ("nums", 0, 7), "names": ("texts", 2, 0, 2)},
   {"axes": ["speed", "cost", "safety", "scale", "ease"], "a": [8, 4, 6, 9, 5], "b": [5, 8, 8, 4, 7],
    "names": ["option A", "option B"]}, "compare tradeoff qualities profile strengths", (40, 55))
_t("heatmap", "chart", "a labelled matrix whose cells light up by value: patterns across two dimensions",
   {"rows": ("texts", 2, 2, 6), "cols": ("texts", 2, 2, 6), "values": ("nums", 4, 36)},
   {"rows": ["mon", "tue", "wed"], "cols": ["morning", "noon", "night"], "values": [2, 8, 3, 1, 9, 4, 3, 7, 2]},
   "matrix pattern correlation intensity table")
_t("histogram", "chart", "bars rising bin by bin into the shape of a distribution, one bin can be marked",
   {"values": ("nums", 5, 20), "xlabel": ("text", 3), "highlight": ("int", -1, 19, -1)},
   {"values": [1, 3, 7, 12, 15, 11, 6, 3, 1], "xlabel": "response time", "highlight": 4},
   "distribution frequency spread shape bins")
_t("boxplot", "chart", "box-and-whisker plots drawn for 1-4 groups: median, quartiles and range compared",
   {"groups": ("list", 1, 4, {"text": ("text", 2), "min": ("num", -1e9, 1e9, 0), "q1": ("num", -1e9, 1e9, 1),
                              "median": ("num", -1e9, 1e9, 2), "q3": ("num", -1e9, 1e9, 3),
                              "max": ("num", -1e9, 1e9, 4)})},
   {"groups": [{"text": "group A", "min": 2, "q1": 4, "median": 5, "q3": 7, "max": 10},
               {"text": "group B", "min": 1, "q1": 5, "median": 7, "q3": 8, "max": 9}]},
   "median quartile spread range outlier distribution compare")
_t("ridgeline", "chart", "stacked bell-shaped curves, one per group, drifting into place: how distributions shift",
   {"groups": ("list", 2, 5, {"text": ("text", 2), "mean": ("num", -1e9, 1e9, 0), "sd": ("num", 0.01, 1e9, 1)})},
   {"groups": [{"text": "2019", "mean": 10, "sd": 2}, {"text": "2021", "mean": 13, "sd": 3},
               {"text": "2023", "mean": 17, "sd": 2.5}]}, "distribution shift groups compare change over time")
_t("bubble", "chart", "packed circles sized by value that pop in and settle: relative sizes at a glance",
   {"items": ITEMS(3, 10)}, {"items": [{"text": "videos", "value": 70}, {"text": "images", "value": 20},
                                      {"text": "text", "value": 6}, {"text": "code", "value": 4}]},
   "size relative big small share magnitude")
_t("slope", "chart", "lines from a left column to a right column: how each item changed between two moments",
   {"items": ("list", 2, 7, {"text": ("text", 2), "a": ("num", -1e9, 1e9, 0), "b": ("num", -1e9, 1e9, 0)}),
    "left": ("text", 2, True), "right": ("text", 2, True)},
   {"items": [{"text": "SQL", "a": 60, "b": 45}, {"text": "NoSQL", "a": 25, "b": 35}, {"text": "graph", "a": 5, "b": 12}],
    "left": "before", "right": "after"}, "change before after rise fall rank shift two moments")
_t("dumbbell", "chart", "two dots per item joined by a bar: the gap between two values for each item",
   {"items": ("list", 2, 7, {"text": ("text", 2), "a": ("num", -1e9, 1e9, 0), "b": ("num", -1e9, 1e9, 0)}),
    "left": ("text", 2, True), "right": ("text", 2, True)},
   {"items": [{"text": "reads", "a": 2, "b": 9}, {"text": "writes", "a": 5, "b": 7}], "left": "single node",
    "right": "cluster"}, "gap difference range improvement before after")
_t("lollipop", "chart", "stems with a ball on top, rising one by one: ranked values, clean",
   {"items": ITEMS(3, 8)}, {"items": [{"text": "Redis", "value": 9}, {"text": "Postgres", "value": 6},
                                     {"text": "S3", "value": 3}]}, "rank values compare top")
_t("area", "chart", "stacked areas over time: how a total and its parts grow",
   {"series": ("list", 2, 4, {"text": ("text", 2), "values": ("nums", 4, 12)})},
   {"series": [{"text": "reads", "values": [2, 3, 5, 8, 12, 15]}, {"text": "writes", "values": [1, 1, 2, 3, 4, 6]}]},
   "growth over time trend composition total traffic", (45, 50))
_t("bump", "chart", "ranks over time, lines crossing as items overtake each other",
   {"series": ("list", 3, 6, {"text": ("text", 2), "values": ("nums", 3, 8)})},
   {"series": [{"text": "MySQL", "values": [9, 8, 6, 5]}, {"text": "Postgres", "values": [6, 7, 8, 9]},
               {"text": "MongoDB", "values": [7, 9, 7, 6]}]}, "rank race overtake popularity over time", (45, 50))
_t("gauge", "chart", "a dial whose needle swings to a level, with coloured zones: how full, how risky, how fast",
   {"value": ("num", 0, 1, 0.7), "text": ("text", 3), "zones": ("texts", 1, 0, 3)},
   {"value": 0.85, "text": "CPU load", "zones": ["low", "ok", "high"]}, "level utilisation load meter risk speed")
_t("rings", "chart", "concentric progress rings filling to their share",
   {"items": ("list", 1, 4, {"text": ("text", 2), "value": ("num", 0, 100, 0.5)})},
   {"items": [{"text": "hit rate", "value": 0.92}, {"text": "uptime", "value": 0.999}]},
   "progress share goal completion percent")
_t("normal", "chart", "a bell curve drawn on, then its 1, 2 and 3 standard-deviation bands fill in",
   {"sigma": ("bool", True), "unit": ("text", 2), "text": ("text", 4)},
   {"sigma": True, "unit": "height", "text": "most values sit near the middle"},
   "normal bell standard deviation average spread", (40, 50))
_t("cdf", "chart", "a cumulative S-curve with a percentile marker sliding up it",
   {"percentile": ("num", 1, 99.9, 95), "text": ("text", 4)}, {"percentile": 99, "text": "slowest requests"},
   "percentile cumulative tail p99 share below")
_t("intervals", "chart", "many confidence intervals stacked around the true value, a few missing it",
   {"count": ("int", 10, 30, 20), "miss": ("int", 0, 6, 1), "text": ("text", 4)},
   {"count": 20, "miss": 1, "text": "true value"}, "confidence interval uncertainty sampling estimate", (40, 55))
_t("calendar", "chart", "a GitHub-style calendar of days lighting up by activity",
   {"weeks": ("int", 8, 26, 16), "text": ("text", 4)}, {"weeks": 20, "text": "daily deploys"},
   "activity daily habit streak frequency over time")
_t("butterfly", "chart", "a population pyramid: bars to the left and right of a centre line, level by level",
   {"rows": ("texts", 2, 3, 8), "left": ("nums", 3, 8), "right": ("nums", 3, 8), "lname": ("text", 2, True),
    "rname": ("text", 2, True)},
   {"rows": ["0-20", "20-40", "40-60", "60+"], "left": [20, 30, 25, 10], "right": [18, 28, 27, 14],
    "lname": "men", "rname": "women"}, "population two groups compare age distribution mirror", (45, 50))
_t("numberline", "chart", "points dropping onto a number line, then the mean or median marker sliding into place",
   {"values": ("nums", 2, 12), "lo": ("num", -1e9, 1e9, 0), "hi": ("num", -1e9, 1e9, 10),
    "marker": ("choice", ("mean", "median", "none"), "mean"), "unit": ("text", 2)},
   {"values": [2, 3, 3, 4, 5, 9], "lo": 0, "hi": 10, "marker": "median", "unit": "seconds"},
   "average mean median position scale outlier")
_t("beeswarm", "chart", "every data point as a dot settling into a swarm, by group: the whole distribution",
   {"groups": ("texts", 2, 1, 3), "n": ("int", 20, 120, 60), "text": ("text", 4)},
   {"groups": ["cache", "database"], "n": 60, "text": "response time"},
   "distribution every point spread compare groups")
_t("scatter", "chart", "a cloud of points that tightens from no pattern into a correlation (or loosens)",
   {"corr": ("num", -1, 1, 0.8), "start": ("num", -1, 1, 0), "xlabel": ("text", 3), "ylabel": ("text", 3)},
   {"corr": 0.85, "start": 0, "xlabel": "users", "ylabel": "load"}, "correlation relationship trend scatter variables")
_t("confusion", "chart", "a 2x2 confusion matrix whose cells fill with counts: right and wrong guesses",
   {"values": ("nums", 4, 4), "pos": ("text", 2), "neg": ("text", 2)},
   {"values": [40, 5, 10, 45], "pos": "spam", "neg": "not spam"},
   "classification accuracy error false positive negative precision recall")
_t("multiples", "chart", "small multiples: 2-6 mini charts side by side, each with its own trend",
   {"items": ("list", 2, 6, {"text": ("text", 2), "trend": ("choice", ("up", "down", "flat", "spike", "cycle"), "up")})},
   {"items": [{"text": "CPU", "trend": "spike"}, {"text": "memory", "trend": "up"}, {"text": "errors", "trend": "flat"}]},
   "compare many metrics trends dashboard monitoring")
_t("variance", "chart", "points around their mean with their deviations drawn, then squared into growing squares",
   {"values": ("nums", 5, 12), "squares": ("bool", True)}, {"values": [3, 5, 6, 7, 9, 12], "squares": True},
   "variance deviation spread squared error mean", (40, 50))
_t("pie", "chart", "a pie whose slices pull apart as they are named",
   {"items": ITEMS(2, 6)}, {"items": [{"text": "reads", "value": 80}, {"text": "writes", "value": 20}]},
   "share part whole proportion split")
_t("waterfall", "chart", "a waterfall: each step adds or takes away from a running total",
   {"items": ITEMS(3, 8)}, {"items": [{"text": "start", "value": 100}, {"text": "cache", "value": -40},
                                     {"text": "index", "value": -25}, {"text": "network", "value": 10}]},
   "running total change contribution add subtract budget latency breakdown")
_t("stacked", "chart", "100% stacked bars: the make-up of several groups compared side by side",
   {"groups": ("list", 2, 6, {"text": ("text", 2), "parts": ("nums", 2, 5)}), "legend": ("texts", 2, 2, 5)},
   {"groups": [{"text": "startup", "parts": [70, 30]}, {"text": "enterprise", "parts": [30, 70]}],
    "legend": ["cloud", "on premises"]}, "composition share compare groups mix")

# ---------------------------------------------------------------------------------------------- system design (51)
_t("architecture", "system", "tiers of a system left to right (users, load balancer, servers, cache, database) "
   "with requests travelling through and answers coming back",
   {"tiers": ("list", 2, 5, {"text": ("text", 2), "icon": ("icon",), "count": ("int", 1, 4, 1)})},
   {"tiers": [{"text": "users", "icon": "users", "count": 1}, {"text": "load balancer", "icon": "split", "count": 1},
              {"text": "servers", "icon": "server", "count": 3}, {"text": "database", "icon": "database", "count": 1}]},
   "architecture request system design servers database client tiers", (55, 55))
_t("sequence", "system", "a sequence diagram: actors with lifelines and messages arrowing between them in order",
   {"actors": ("texts", 2, 2, 5), "messages": ("list", 2, 8, {"from": ("ref", "actors"), "to": ("ref", "actors"),
                                                             "text": ("text", 4)})},
   {"actors": ["client", "server", "database"],
    "messages": [{"from": 0, "to": 1, "text": "GET /user"}, {"from": 1, "to": 2, "text": "query"},
                 {"from": 2, "to": 1, "text": "row"}, {"from": 1, "to": 0, "text": "response"}]},
   "sequence protocol request response order message api call", (50, 60))
_t("loadbalancer", "system", "requests spread across servers by a load balancer (round robin, least busy or hash), "
   "each server's load bar filling", {"servers": ("int", 2, 6, 3), "algo": ("choice", ("round-robin", "least-busy", "hash"),
                                                                                     "round-robin"), "text": ("text", 3)},
   {"servers": 3, "algo": "round-robin", "text": "load balancer"}, "load balancer distribute traffic servers scale")
_t("cache", "system", "requests checking a cache first: hits bounce straight back, misses travel to the slow store "
   "and fill the cache; a hit-rate counter climbs",
   {"hit": ("num", 0, 1, 0.8), "cache": ("text", 2), "store": ("text", 2)},
   {"hit": 0.8, "cache": "cache", "store": "database"}, "cache hit miss latency memory fast slow redis", (50, 50))
_t("queue", "system", "producers dropping messages into a queue and consumers taking them; a burst fills it, "
   "then it drains", {"producers": ("int", 1, 3, 2), "consumers": ("int", 1, 4, 2), "text": ("text", 3),
                      "burst": ("bool", True)},
   {"producers": 2, "consumers": 2, "text": "message queue", "burst": True},
   "queue buffer async message broker backlog burst producer consumer", (50, 50))
_t("pubsub", "system", "a publisher sends one message to a topic and it fans out to every subscriber",
   {"topic": ("text", 2, True), "publisher": ("text", 2), "subscribers": ("texts", 2, 2, 5)},
   {"topic": "orders", "publisher": "checkout", "subscribers": ["email", "billing", "analytics"]},
   "publish subscribe event fan out topic broadcast notification")
_t("log", "system", "an append-only log: entries added at the end with offsets, readers' pointers advancing at "
   "their own pace", {"entries": ("texts", 2, 4, 10), "readers": ("texts", 2, 1, 3)},
   {"entries": ["signup", "login", "order", "pay", "ship"], "readers": ["search", "analytics"]},
   "log append offset kafka stream event sourcing replay", (50, 50))
_t("globe", "system", "a slowly turning dot-matrix globe with pins on real places and arcs of traffic between them: users and "
   "servers spread over the world, CDN edges and cloud regions, delay growing with distance, where something happens",
   {"places": ("texts", 2, 2, 6), "links": ("choice", ("star", "chain"), "star")},
   {"places": ["Mumbai", "London", "New York", "Singapore"], "links": "star"},
   "globe world global cdn region latency geo distance replication datacenter edge international countries cities trade", (50, 55))
# ----------------------------------------------------------------------------------- live simulations (video/src/viz/sim.jsx)
# These RUN the thing they explain (real gradient descent, real gravity, the engine's exact crank geometry) instead of
# drawing a picture of it; the video code computes them with a seeded generator, so every render is identical.
_t("nntrain", "ml", "a small neural network that really trains: the coloured regions bend around the points as the mistakes "
   "shrink on a loss curve",
   {"data": ("choice", ("circles", "xor", "moons", "spiral"), "circles"), "units": ("int", 3, 10, 6)},
   {"data": "circles", "units": 6},
   "neural network training backpropagation learning decision boundary classification deep learning weights hidden layer "
   "loss gradient descent live", (55, 50))
_t("optimizers", "ml", "plain gradient descent zig-zagging down a narrow valley while momentum and Adam glide to the lowest point",
   {"methods": ("choice", ("all", "gd-vs-momentum", "gd-vs-adam"), "all")}, {"methods": "all"},
   "optimizer gradient descent momentum adam learning rate loss landscape convergence sgd", (50, 55))
_t("orbits", "science", "planets orbiting a star under real gravity: closer planets move faster, orbits are ellipses, equal areas "
   "are swept in equal times", {"planets": ("texts", 1, 1, 3), "ecc": ("num", 0, 0.7, 0.3), "law2": ("bool", False)},
   {"planets": ["Mercury", "Venus", "Earth"], "ecc": 0.3, "law2": True},
   "orbit planet gravity kepler solar system astronomy astrophysics orbital sun satellite ellipse", (55, 55))
_t("engine4", "mechanics", "a PISTON car engine only (never a jet, turbine or rocket engine: build those as a model3d), a four-stroke engine cross-section: the piston, crank and valves move exactly as the crank geometry "
   "says, the gas changes with each stroke, and the pressure-volume loop draws itself",
   {"labels": ("bool", True), "speed": ("int", 1, 3, 1),
    "stroke": ("choice", ("all", "intake", "compression", "power", "exhaust"), "all")}, {"labels": True, "speed": 1, "stroke": "all"},
   "engine piston cylinder crankshaft combustion four stroke otto cycle petrol car intake compression power exhaust valve "
   "spark internal combustion. stroke: 'all' runs the whole cycle; 'intake', 'compression', 'power' or 'exhaust' loops just that "
   "stroke, for a shot that is about it", (60, 55))
_t("gears", "mechanics", "a gear train whose teeth really mesh: each gear turns the other way, faster or slower by its tooth count",
   {"teeth": ("nums", 2, 4), "names": ("texts", 2, 0, 4)}, {"teeth": [24, 12, 18], "names": ["motor", "idler", "output"]},
   "gear gears teeth ratio torque speed transmission gearbox mesh mechanism", (60, 45))
# a real 3D model of anything, built from parts (video/src/viz/three.jsx renders it with three.js)
# what each part is really made of (video/src/viz/three.jsx gives each its colour, shine and surface grain)
MATERIALS3D = ("steel", "aluminium", "chrome", "cast iron", "titanium", "brass", "copper", "gold", "rubber", "black plastic",
               "white plastic", "red paint", "blue paint", "yellow paint", "green paint", "white paint", "glass", "ceramic",
               "muscle", "artery", "vein", "fat", "bone", "skin", "wood", "concrete", "stone", "soil", "water", "fire",
               "plasma", "light")
PART3D = {"kind": ("choice", ("box", "cylinder", "sphere", "cone", "capsule", "torus", "gear", "tube", "spring", "lathe", "extrude", "rotor"), "box"),
          "label": ("text", 3), "on": ("text", 1), "size": ("nums", 1, 3), "pos": ("nums", 0, 3), "rot": ("nums", 0, 3),
          "material": ("choice", MATERIALS3D, "steel"), "shell": ("bool", False),
          "parent": ("int", -1, 23, -1), "motion": ("choice", ("none", "spin", "swing", "slide", "pulse", "orbit", "crank", "mesh", "flow"), "none"),
          "drive": ("int", -1, 23, -1), "axis": ("choice", ("y", "x", "z"), "y"), "speed": ("num", 0, 3, 0.5),
          "amount": ("num", 0, 20, 1), "phase": ("num", 0, 360, 0), "count": ("int", 3, 80, 20), "path": ("nums", 0, 30)}
MAX_3D = 4               # 3D shots per video: each is drawn in software on the render machines (slow)
MAX_3D_MODELS = 14       # ... in a video shown with 3D models of its machinery (a research paper): about as slow as its 3D stories would be
MIN_3D_PARTS = 6         # fewer parts than this is a few plain blocks, not a model a viewer recognises
_t("model3d", "3d", "a REAL 3D MODEL of a physical thing, built from 1-24 parts and lit like a product film: its shape, its inside "
   "and how its parts move together (machines, engines, pumps, the heart and other organs, buildings, bridges, vehicles, "
   "rockets, planets, devices, tools). Units: the model is about 4 wide, y is up, the middle at 0,0,0; \"pos\" x,y,z; \"rot\" "
   "degrees about x,y,z. \"size\" by kind: box w,h,d | cylinder radius,height (along y) | cone radius,height | sphere radius | "
   "capsule radius,length | torus ring radius,tube radius | gear pitch radius,thickness (flat in its own x-y, axle along z; "
   "\"count\" = teeth) | tube radius, \"path\" = points x,y,z,x,y,z... | spring coil radius,length,wire radius (\"count\" = turns) | "
   "lathe height, \"path\" = radii bottom to top (bottles, rockets, pistons, vases, nozzles) | extrude depth, \"path\" = outline "
   "x,y,x,y... (brackets, wings, walls) | rotor blade-tip radius,depth,hub radius (a fan, propeller, compressor or turbine "
   "stage; axle along y; \"count\" = blades). \"parent\": index of an earlier part it is fixed to (it moves with it). Motion: spin "
   "(turns about \"axis\", \"speed\" turns a second) | swing (to and fro, \"amount\" x10 degrees) | slide (back and forth by "
   "\"amount\") | pulse (beats, \"amount\" 0-1: a heart, lungs) | orbit (circles the middle about \"axis\") | crank (a piston "
   "driven by the spinning part \"drive\": moves by the exact crank equation, \"amount\" = the crank's throw, \"axis\" = the "
   "piston's line, \"phase\" degrees for other cylinders; its rod is drawn for it) | mesh (a gear driven by gear \"drive\": "
   "placed touching it, turning at the true ratio) | flow (\"count\" glowing particles along tube \"drive\", or along itself "
   "if it is a tube). \"material\": what the part is really made of, so it looks real (an engine: cast iron, steel, "
   "aluminium; a heart: muscle, artery, vein, fat; a jet: titanium, aluminium, fire) - never colour-code the parts: the "
   "light on each named part and its label show which is which. \"shell\": true for an outer casing (the cutaway and xray views open it). \"label\" + \"on\" (one "
   "word of the narration): the part lights up and is labelled when that word is spoken. \"view\": orbit (circle it) | push "
   "(slow push in) | exploded (parts fly apart: what it is made of) | cutaway (the casing slices open: the inside) | xray "
   "(the casing turns to glass) | still",
   {"parts": ("list", 1, 26, PART3D), "view": ("choice", ("orbit", "push", "exploded", "cutaway", "xray", "still"), "orbit")},
   {"view": "cutaway", "parts": [
       {"kind": "box", "label": "engine block", "size": [2.2, 2.6, 1.6], "pos": [0, 0.9, 0], "material": "cast iron", "shell": True},
       {"kind": "cylinder", "label": "crankshaft", "on": "crankshaft", "size": [0.55, 0.35], "pos": [0, -0.4, 0], "rot": [90, 0, 0],
        "material": "steel", "motion": "spin", "axis": "y", "speed": 0.6},
       {"kind": "lathe", "label": "piston", "on": "piston", "size": [0.6], "path": [0.48, 0.5, 0.5, 0.46], "pos": [0, 1.4, 0],
        "material": "aluminium", "motion": "crank", "drive": 1, "axis": "y", "amount": 0.5},
       {"kind": "cylinder", "label": "spark plug", "on": "spark", "size": [0.08, 0.5], "pos": [0, 2.45, 0], "material": "ceramic"},
       {"kind": "gear", "label": "timing gear", "size": [0.5, 0.15], "count": 20, "pos": [1.75, -0.4, 0], "rot": [0, 90, 0],
        "material": "brass", "motion": "spin", "speed": 0.3},
       {"kind": "gear", "size": [0.25, 0.15], "count": 10, "pos": [1.75, 0.4, 0], "material": "steel",
        "motion": "mesh", "drive": 4}]},
   "3d three dimensional model object machine engine device inside structure body organ anatomy heart lung building bridge "
   "vehicle car rocket aircraft plane spacecraft satellite planet tool pump turbine motor valve piston gear assembly parts "
   "mechanism shape cutaway exploded physical hardware", (55, 60))
_t("rigidbody", "mechanics", "a real rigid-body physics scene (pendulum, chaos, lever, collision, pulley, ramp, Newton's cradle) "
   "where weights, joints and collisions behave as they really do. Settings by scene: pendulum (a weight 1-4, b start angle "
   "10-80 degrees); chaos (b start angle 90-165: two double pendulums started 3 degrees apart drift completely apart); lever "
   "(a left weight, b right weight, 1-6); collision (a, b masses 1-6, elastic true or false: the total push is kept); "
   "pulley (a left mass, b right mass, 1-6); ramp (a angle 8-55 degrees, b friction 0-1.2: it slides or sticks); cradle "
   "(a balls 3-6, b balls lifted 1-3)",
   {"scene": ("choice", ("pendulum", "chaos", "lever", "collision", "pulley", "ramp", "cradle"), "pendulum"),
    "a": ("num", 0, 165, 1), "b": ("num", 0, 165, 50), "elastic": ("bool", True), "note": ("text", 9)},
   {"scene": "pendulum", "a": 1, "b": 50, "elastic": True, "note": ""},
   "rigid body physics pendulum chaos lever collision momentum pulley ramp friction newton cradle energy gravity force mass torque "
   "mechanics rigid body simulation", (55, 50))
_t("blackbox", "explain", "the black box opening: a closed box shows what goes in and what comes out, then an x-ray scan makes its "
   "shell transparent and the stages inside are seen working, data flowing through them. For any 'how does it work inside' "
   "idea: an engine, a compiler, a kidney, a language model, a phone",
   {"name": ("text", 4), "inputs": ("texts", 2, 1, 3), "outputs": ("texts", 2, 1, 3), "inside": ("texts", 2, 2, 5)},
   {"name": "the engine", "inputs": ["fuel", "air"], "outputs": ["motion", "exhaust"], "inside": ["intake", "compress", "burn", "exhaust"]},
   "black box inside internals how it works mechanism cutaway x-ray stages pipeline process inputs outputs", (60, 55))
# ----------------------------------------------------------------------------- probability and quantum, computed for real
_t("montecarlo", "chart", "random points thrown into a square: the share landing inside the quarter circle gives pi, the guess "
   "settling as the points pile up (Monte Carlo)", {"dots": ("int", 200, 2000, 800)}, {"dots": 800},
   "monte carlo simulation random sampling estimate pi probability law of large numbers convergence", (50, 50))
_t("randomwalk", "chart", "hundreds of random walkers taking coin-flip steps: their paths spread and the crowd piles up into a bell "
   "curve (the central limit theorem, diffusion, drunkard's walk)", {"walkers": ("int", 60, 300, 200), "steps": ("int", 30, 120, 70)},
   {"walkers": 200, "steps": 70}, "random walk diffusion central limit theorem bell curve normal brownian stochastic coin flip", (50, 55))
_t("markov", "chart", "a Markov chain: a token hops between states by fixed probabilities, and the time spent in each state "
   "settles on the stationary distribution", {"states": ("texts", 1, 2, 4), "steps": ("int", 60, 500, 300)},
   {"states": ["sunny", "cloudy", "rainy"], "steps": 300}, "markov chain states transition probability stationary distribution pagerank "
   "weather random process", (55, 50))
_t("bayes", "chart", "Bayes' rule counted in a crowd of 1000 people: who is sick, who tests positive, and of the positives how many "
   "really are sick (base rates, false positives)",
   {"prevalence": ("num", 0.001, 0.3, 0.01), "sens": ("num", 0.5, 1, 0.9), "fpr": ("num", 0.005, 0.3, 0.05), "labels": ("texts", 1, 0, 2)},
   {"prevalence": 0.01, "sens": 0.9, "fpr": 0.05, "labels": ["sick", "healthy"]},
   "bayes theorem conditional probability base rate false positive medical test prior posterior", (55, 50))
_t("qubit", "quantum", "a qubit on the Bloch sphere: gates (H, X, Y, Z, S, T) really rotate its state, and the chances of 0 and 1 "
   "follow; optionally it is measured and collapses", {"gates": ("texts", 1, 1, 6), "measure": ("bool", False)},
   {"gates": ["H", "T", "H"], "measure": True}, "qubit quantum bloch sphere superposition gate hadamard measurement collapse "
   "quantum computing state", (55, 55))
_t("qcircuit", "quantum", "a two-qubit quantum circuit run on an exact state vector: gates H, X, Z and CX (written like H0, CX01) build "
   "superposition and entanglement; the exact chances of 00, 01, 10, 11 and 200 simulated measurements are drawn",
   {"circuit": ("texts", 4, 1, 8)}, {"circuit": ["H0", "CX01"]},
   "quantum circuit entanglement bell state cnot hadamard superposition measurement qubits quantum computing algorithm", (60, 50))
_t("doubleslit", "quantum", "the double-slit experiment: photons arrive one at a time and still build interference stripes; with 'watch' "
   "on, knowing which slit they used makes the stripes vanish", {"photons": ("int", 150, 1500, 700), "watch": ("bool", False)},
   {"photons": 700, "watch": False}, "double slit interference wave particle duality quantum observation photon electron "
   "superposition measurement", (60, 50))
# ------------------------------------------------------- chemistry, astronomy, and mind-reading and perception
_t("molecule", "chem", "a molecule drawn from its real structure (atoms and bonds laid out by RDKit; a name from the table of common "
   "molecules: water, methane, ethanol, benzene, glucose, aspirin, caffeine, ammonia, carbon dioxide, ...)",
   {"name": ("text", 3)}, {"name": "caffeine"}, "molecule chemistry structure bonds atoms organic compound formula benzene water "
   "glucose caffeine aspirin ethanol methane", (50, 50))
_t("gaslaw", "chem", "a gas of hard particles in a box with a lid: heating makes them faster and the pressure, counted from their "
   "hits on the walls, rises; squeezing the lid raises it too (gas laws, kinetic theory)",
   {"change": ("choice", ("heat", "squeeze", "both"), "heat"), "particles": ("int", 30, 120, 70)}, {"change": "both", "particles": 70},
   "gas pressure temperature volume boyle charles kinetic theory particles ideal gas collisions heat", (55, 50))
_t("equilibrium", "chem", "a reversible reaction A to B and back run particle by particle: both crowds change until they stop, "
   "at the balance the two rates predict", {"forward": ("num", 0.002, 0.05, 0.02), "reverse": ("num", 0.002, 0.05, 0.01), "labels": ("texts", 2, 0, 2)},
   {"forward": 0.02, "reverse": 0.01, "labels": ["reactant", "product"]},
   "chemical equilibrium reversible reaction rate le chatelier concentration reactants products dynamic", (55, 50))
_t("transit", "science", "a planet crossing in front of its star dims it: the light curve's dip is the exact share of the star "
   "covered (how exoplanets are found)", {"depth": ("num", 0.002, 0.05, 0.01)}, {"depth": 0.01},
   "exoplanet transit light curve star planet brightness dip kepler astronomy detection", (55, 50))
_t("doppler", "science", "light from a receding galaxy: every spectral line shifts toward red by the real Doppler factor "
   "(redshift, the expanding universe)", {"speed": ("num", 0.02, 0.3, 0.12), "object": ("text", 3)}, {"speed": 0.12, "object": "a distant galaxy"},
   "redshift doppler spectrum spectral lines expanding universe hubble galaxy astronomy light speed", (55, 50))
_t("binarycards", "explain", "the 'guess your number' magic cards: each card holds the numbers with one binary digit set, and adding "
   "the first number of the cards you point to gives your number (binary, a mind-reading trick explained)",
   {"cards": ("int", 4, 6, 6), "secret": ("int", 1, 63, 37)}, {"cards": 6, "secret": 37},
   "binary numbers magic trick mind reading cards guess number powers of two mentalism math", (60, 55))
_t("illusion", "explain", "an optical illusion whose lines or circles are really equal, measured on screen at the reveal: "
   "Muller-Lyer arrows, Ebbinghaus circles, or the Hermann grid's ghost spots (perception, the mind's shortcuts)",
   {"kind": ("choice", ("mullerlyer", "ebbinghaus", "hermann"), "mullerlyer")}, {"kind": "mullerlyer"},
   "optical illusion perception vision brain eyes mentalism psychology cognitive bias seeing trick", (55, 50))
# ------------------------------------------------------------------ physics, computed from the real laws (viz/physics2.jsx)
_t("efield", "physics", "electric field lines of 1-4 point charges traced from Coulomb's law over the electric potential, and a "
   "small test charge let go that follows its field line (charges: q from -3 to 3, x from -1.4 to 1.4, y from -0.8 to 0.8)",
   {"charges": ("list", 1, 4, {"q": ("num", -3, 3, 1), "x": ("num", -1.4, 1.4, 0), "y": ("num", -0.8, 0.8, 0)})},
   {"charges": [{"q": 1, "x": -0.7, "y": 0}, {"q": -1, "x": 0.7, "y": 0}]},
   "electric field charge coulomb electrostatics positive negative dipole potential force lines voltage static electricity "
   "capacitor", (75, 75))
_t("ecircuit", "physics", "a battery, a switch and 1-3 bulbs in series or parallel, solved by Ohm's law: charges flow at the speed "
   "the current sets and each bulb glows by the power it really takes (resistors in ohms)",
   {"layout": ("choice", ("series", "parallel"), "series"), "volts": ("num", 1, 240, 9), "resistors": ("nums", 1, 3)},
   {"layout": "parallel", "volts": 9, "resistors": [10, 20]},
   "electric circuit current voltage resistance ohm law series parallel bulb battery electricity power watts amps electrons "
   "switch", (75, 75))
_t("induction", "physics", "a bar magnet pushed into a coil and pulled out: the changing flux induces a voltage (Faraday's law), "
   "a meter needle swings one way then the other and the voltage is traced over time",
   {"poles": ("choice", ("N first", "S first"), "N first"), "speed": ("num", 0.5, 2, 1)}, {"poles": "N first", "speed": 1},
   "electromagnetic induction faraday lenz magnet coil flux generator dynamo transformer voltage alternating current "
   "electricity magnetism", (75, 75))
_t("ripple", "physics", "waves on water computed wave by wave: 'one' source spreading, 'two' sources interfering (bright and dark "
   "bands), or a 'moving' source bunching its waves ahead (Doppler effect; speed 1 or more makes the cone of a sonic boom)",
   {"kind": ("choice", ("one", "two", "moving"), "two"), "wavelength": ("num", 4, 20, 10), "speed": ("num", 0.3, 1.6, 0.6)},
   {"kind": "two", "wavelength": 10, "speed": 0.6},
   "wave interference superposition ripple water sound doppler sonic boom shock wave frequency wavelength diffraction "
   "constructive destructive", (75, 75))
_t("optics", "physics", "light rays traced by the real laws: a 'convex' or 'concave' lens forming the image of an arrow (object "
   "distance in focal lengths), a 'prism' splitting white light into colours, a curved 'mirror' focusing parallel light, "
   "'refraction' into glass or water (n, angle in degrees) or total internal reflection ('tir') as the angle passes critical",
   {"kind": ("choice", ("convex", "concave", "prism", "mirror", "refraction", "tir"), "convex"), "object": ("num", 0.5, 4, 2.5),
    "n": ("num", 1.1, 2.5, 1.5), "angle": ("num", 5, 80, 40)}, {"kind": "prism", "object": 2.5, "n": 1.5, "angle": 40},
   "light optics lens refraction reflection prism rainbow dispersion snell mirror focus image telescope camera eye glasses "
   "optical fibre total internal reflection", (75, 75))
_t("projectile", "physics", "projectiles launched at 1-4 angles (degrees) at one speed (m/s), their real paths under gravity; "
   "with drag on, the path without air is dashed beside the real one with air resistance",
   {"angles": ("nums", 1, 4), "speed": ("num", 5, 60, 20), "drag": ("bool", False)}, {"angles": [30, 45, 60], "speed": 20, "drag": False},
   "projectile motion trajectory gravity parabola launch angle range throw ball cannon air resistance drag kinematics "
   "newton", (75, 75))
_t("lightclock", "physics", "two light clocks, one at rest and one moving at a share of light speed (0.1 to 0.99): the moving one's "
   "light runs a longer zig-zag, so it ticks slower by the Lorentz factor (time dilation, special relativity)",
   {"speed": ("num", 0.1, 0.99, 0.8)}, {"speed": 0.8},
   "relativity einstein time dilation special relativity light speed lorentz clock twin paradox spacetime moving clocks",
   (75, 75))
_t("spring", "physics", "a mass bouncing on a spring (simple harmonic motion, mass in kg, stiffness in N/m, damping 0 to 0.5): its "
   "position traced into a sine wave over time and its energy swapping between motion and the spring",
   {"mass": ("num", 0.1, 10, 1), "stiffness": ("num", 1, 200, 20), "damping": ("num", 0, 0.5, 0.05)},
   {"mass": 1, "stiffness": 20, "damping": 0.05},
   "spring oscillation simple harmonic motion hooke law vibration period frequency pendulum energy kinetic potential "
   "damping resonance sine wave", (75, 75))
_t("buoyancy", "physics", "1-4 objects dropped into a liquid settle where the liquid they push aside weighs as much as they do "
   "(Archimedes): the share under the surface is their density over the liquid's; denser ones sink (densities in kg/m3, water 1000)",
   {"objects": ("list", 1, 4, {"text": ("text", 2), "density": ("num", 10, 25000, 500)}), "fluid": ("num", 600, 14000, 1000)},
   {"objects": [{"text": "wood", "density": 600}, {"text": "ice", "density": 917}, {"text": "iron", "density": 7870}], "fluid": 1000},
   "buoyancy float sink archimedes density fluid water upthrust ship iceberg pressure displacement", (75, 75))
HEAT_MATERIALS = ("copper", "aluminium", "aluminum", "gold", "silver", "iron", "steel", "stainless steel", "brick", "glass",
                  "water", "wood", "rubber", "air", "ice", "concrete")      # viz/physics2.jsx holds their diffusivities
_t("heat", "physics", "1-3 bars of different materials, one end of each held hot: heat creeps along by the heat equation with each "
   "material's real diffusivity (materials: " + ", ".join(HEAT_MATERIALS) + "; seconds of time shown, 30-3600)",
   {"materials": ("texts", 2, 1, 3), "seconds": ("num", 30, 3600, 600)}, {"materials": ["copper", "steel", "glass"], "seconds": 600},
   "heat conduction temperature thermal conductor insulator diffusion thermodynamics metal hot cold transfer", (75, 75))
# ------------------------------------------------------------- chemistry from real data and rules (viz/chem2.jsx, chem.py)
_t("periodic", "chem", "the whole periodic table, every element in its true place, tiles arriving in order of atomic number; "
   "coloured by kind (metals, nonmetals, noble gases...), or by atomic radius or mass; elements named in focus (symbols or "
   "names), a group (column 1-18) or a period (row 1-7) light up while the rest dim",
   {"color_by": ("choice", ("kind", "radius", "mass"), "kind"), "focus": ("texts", 2, 0, 8), "group": ("int", 0, 18, 0),
    "period": ("int", 0, 7, 0)}, {"color_by": "kind", "focus": [], "group": 0, "period": 0},
   "periodic table elements mendeleev groups periods metals nonmetals noble gases halogens alkali atomic number trends "
   "chemistry element", (75, 75))
_t("atom", "chem", "an atom of one element (symbol or name) in the shell picture: protons in the nucleus and its real electron "
   "shells filling one electron at a time (exceptions like copper included), the outer shell lit and the configuration "
   "written out (1s2 2s2 2p6 ...)", {"element": ("text", 2, True)}, {"element": "sodium"},
   "atom electron shells configuration bohr model protons neutrons nucleus valence electrons orbitals energy levels "
   "atomic structure element", (75, 75))
_t("orbital", "chem", "where a hydrogen electron can be found, sampled dot by dot from the real wavefunction: 1-3 of the orbitals "
   "1s, 2s, 2p, 3s, 3p, 3d side by side (lobes coloured by the wave's sign)", {"orbitals": ("texts", 1, 1, 3)},
   {"orbitals": ["1s", "2p", "3d"]}, "orbital quantum electron cloud probability wavefunction s p d orbitals shape "
   "atomic orbital quantum mechanics hydrogen schrodinger", (75, 75))
_t("reaction", "chem", "a chemical equation (written like 'CH4 + O2 -> CO2 + H2O', formulas only) balanced exactly and acted "
   "out: the reactant molecules break apart and every atom flies to its place in the products; the atom count is the same "
   "on both sides", {"equation": ("text", 14, True)}, {"equation": "CH4 + O2 -> CO2 + H2O"},
   "chemical reaction equation balancing combustion conservation of mass atoms molecules reactants products burning "
   "rusting photosynthesis stoichiometry", (75, 75))
_t("titration", "chem", "a titration: base dripped into 25 mL of acid, the pH curve solved from the acid's real constant "
   "(a 'strong' acid, or a 'weak' one with its pKa), the indicator in the flask changing colour at the right pH",
   {"acid": ("choice", ("strong", "weak"), "weak"), "pka": ("num", 2, 10, 4.76),
    "indicator": ("choice", ("phenolphthalein", "methyl orange", "universal"), "phenolphthalein")},
   {"acid": "weak", "pka": 4.76, "indicator": "phenolphthalein"},
   "acid base titration ph neutralisation indicator equivalence point buffer pka weak acid strong acid alkali "
   "phenolphthalein", (75, 75))
_t("bond", "chem", "how two elements bond, with the electrons each really has in its outer shell: 'ionic' (a metal a hands "
   "electrons to a nonmetal b, the ions attract, the formula like MgCl2 comes out), 'covalent' (a and b share pairs: "
   "single, double or triple) or 'metallic' (metal a's ions in a sea of electrons)",
   {"kind": ("choice", ("ionic", "covalent", "metallic"), "ionic"), "a": ("text", 2, True), "b": ("text", 2)},
   {"kind": "ionic", "a": "sodium", "b": "chlorine"},
   "chemical bond ionic covalent metallic electrons shared transfer ions salt lewis structure valence octet "
   "double bond", (75, 75))
_t("molecule3d", "chem", "a molecule turning slowly in its true 3D shape (RDKit's force field: tetrahedral methane, bent water, "
   "flat benzene...), atoms as shaded spheres in their element colours (common molecules by name, like molecule)",
   {"name": ("text", 3, True)}, {"name": "ethanol"},
   "molecule 3d shape geometry structure tetrahedral bent linear vsepr bond angle atoms organic", (75, 75))
_t("energy", "chem", "a reaction's energy hill: reactants climb the activation energy and drop to the products (energy released "
   "when dh is negative, taken in when positive, in kJ/mol); with catalyst on, a lower hill is drawn beside it",
   {"dh": ("num", -400, 400, -90), "ea": ("num", 10, 400, 120), "catalyst": ("bool", True), "labels": ("texts", 2, 0, 2)},
   {"dh": -90, "ea": 120, "catalyst": True, "labels": ["reactants", "products"]},
   "activation energy catalyst enzyme exothermic endothermic reaction rate energy profile enthalpy transition state "
   "collision theory", (75, 75))
# ------------------------------------------------------------- psychology and the brain from real models (viz/mind2.jsx)
BRAIN_PARTS = ("frontal", "parietal", "temporal", "occipital", "motor", "sensory", "prefrontal", "broca", "wernicke",
               "auditory", "visual", "cerebellum", "brainstem", "thalamus", "hypothalamus", "amygdala", "hippocampus")
_t("brain", "mind", "the left side of a brain in its true anatomy (lobes, folds, cerebellum, brainstem); 1-4 named parts light "
   "up one by one with what each does. Parts: " + ", ".join(BRAIN_PARTS), {"regions": ("texts", 3, 1, 4)},
   {"regions": ["frontal", "hippocampus", "amygdala"]},
   "brain lobes cortex neuroscience anatomy memory fear emotion speech vision movement hippocampus amygdala frontal "
   "psychology mind nervous system", (75, 75))
_t("spike", "mind", "a neuron firing, computed by the Hodgkin-Huxley equations: sodium rushing in and potassium flowing out "
   "through the membrane while the voltage spikes; mode single (one spike), threshold (a small push fails, a bigger one "
   "fires the same full spike: all or nothing) or train (a steady push fires again and again)",
   {"mode": ("choice", ("single", "threshold", "train"), "single")}, {"mode": "threshold"},
   "neuron action potential nerve impulse spike firing sodium potassium membrane voltage synapse brain signal all or "
   "nothing threshold nervous system", (75, 75))
_t("stroop", "mind", "the Stroop effect: colour words printed in matching inks beside words in clashing inks; naming the ink "
   "of the clashing ones is slower because reading wins", {"rows": ("int", 2, 4, 3)}, {"rows": 3},
   "stroop attention interference reading automatic cognitive control colour words focus brain test", (75, 75))
_t("forgetting", "mind", "Ebbinghaus' forgetting curve: memory fades exponentially over the days; reviews on the given days "
   "(reviews: day numbers) reset it and each one makes it fade slower, beside the curve with no reviews",
   {"reviews": ("nums", 0, 6), "days": ("int", 7, 90, 30), "stability": ("num", 0.3, 10, 1), "gain": ("num", 1.2, 5, 2.5)},
   {"reviews": [1, 3, 7, 14], "days": 30, "stability": 1, "gain": 2.5},
   "forgetting curve memory ebbinghaus spaced repetition review study learning recall retention exam revision", (75, 75))
_t("conditioning", "mind", "classical conditioning (Pavlov) learned by the Rescorla-Wagner rule: trials of a cue paired with a "
   "reward build the response to the cue alone; then the cue alone (extinction) makes it fade. Cue and reward are words "
   "(bell, food) with icons; the subject an icon (dog)",
   {"trials": ("int", 3, 20, 10), "extinction": ("int", 0, 20, 8), "rate": ("num", 0.05, 0.8, 0.3), "cue": ("text", 2),
    "reward": ("text", 2), "cue_icon": ("icon",), "reward_icon": ("icon",), "subject_icon": ("icon",)},
   {"trials": 10, "extinction": 8, "rate": 0.3, "cue": "bell", "reward": "food", "cue_icon": "bell", "reward_icon": "bone",
    "subject_icon": "dog"},
   "classical conditioning pavlov dog bell learning association reward habit behaviour behaviorism stimulus response "
   "extinction psychology", (75, 75))
_t("conformity", "mind", "Asch's conformity test: a card with one line and three to match, a row of people all giving the same "
   "wrong answer, then the real subject; with ally on, one person gives the right answer first",
   {"people": ("int", 4, 9, 7), "ally": ("bool", False)}, {"people": 7, "ally": False},
   "conformity asch peer pressure social influence group majority obedience social psychology experiment", (75, 75))
IPD_STRATEGIES = ("tit for tat", "always cooperate", "always defect", "grudger", "pavlov", "tit for two tats",
                  "suspicious tit for tat", "random")        # viz/mind2.jsx plays them
_t("dilemma", "mind", "a prisoner's dilemma tournament (Axelrod): 3-7 strategies each play every other many rounds of share or "
   "cheat; the payoffs, each match's moves and the running scores, all really played. Strategies: " + ", ".join(IPD_STRATEGIES),
   {"strategies": ("texts", 4, 3, 7), "rounds": ("int", 10, 200, 100)},
   {"strategies": ["tit for tat", "always defect", "always cooperate", "grudger", "tit for two tats", "random"], "rounds": 100},
   "prisoner's dilemma game theory cooperation trust betrayal tit for tat axelrod evolution of cooperation strategy "
   "nash equilibrium behavioural economics", (75, 75))
# ------------------------------------------------------------- history on real maps and calendars (viz/history2.jsx)
_t("empire", "history", "an empire or country's territory stage by stage on the world map (2-6 stages, each a label, a year "
   "(negative for BC) and the TODAY's countries it covered, English names); countries gained glow in, lost ones fade. "
   "Old region names work too (Gaul, Persia, Mesopotamia, Hispania, Anatolia, Levant...); the picture notes it uses "
   "today's borders",
   {"name": ("text", 4), "stages": ("list", 2, 6, {"text": ("text", 4), "year": ("num", -5000, 2100, None),
                                                    "countries": ("texts", 4, 1, 30)})},
   {"name": "Roman Empire", "stages": [
       {"text": "the Republic", "year": -264, "countries": ["Italy"]},
       {"text": "after the Punic Wars", "year": -133, "countries": ["Italy", "Spain", "Tunisia", "Greece", "Macedonia"]},
       {"text": "under Trajan", "year": 117, "countries": ["Italy", "Spain", "Portugal", "France", "Belgium", "United Kingdom",
        "Tunisia", "Greece", "Turkey", "Egypt", "Syria", "Israel", "Romania", "Bulgaria", "Iraq", "Libya", "Morocco", "Algeria"]}]},
   "empire kingdom conquest territory expansion rise fall history map dynasty colonial colonisation rule ancient medieval "
   "war border world history", (75, 75))
_t("campaign", "history", "a campaign, voyage or journey between 2-8 real places (cities, battlefields, ancient cities: "
   "Hastings, Waterloo, Carthage, Alexandria, Panipat, Stalingrad...), each with a year (negative for BC); the route is "
   "drawn stop by stop on the map",
   {"stops": ("list", 2, 8, {"text": ("text", 3), "year": ("num", -5000, 2100, None)})},
   {"stops": [{"text": "Paris", "year": 1812}, {"text": "Vilnius", "year": 1812}, {"text": "Borodino", "year": 1812},
              {"text": "Moscow", "year": 1812}]},
   "campaign march route journey voyage invasion army battle war conquest explorer expedition retreat travel history "
   "map silk road trade route", (75, 75))
_t("eras", "history", "periods side by side on one time axis (1-10 eras, each a name, start and end year (negative for BC) "
   "and a lane: the place or theme it belongs to, up to 4 lanes), with up to 6 events pinned; a year cursor sweeps "
   "across and the bars fill as it passes",
   {"eras": ("list", 1, 10, {"text": ("text", 4), "start": ("num", -10000, 2100, None), "end": ("num", -10000, 2100, None),
                              "lane": ("text", 3)}),
    "events": ("list", 0, 6, {"text": ("text", 4), "year": ("num", -10000, 2100, None)})},
   {"eras": [{"text": "Maurya", "start": -322, "end": -185, "lane": "India"}, {"text": "Gupta", "start": 320, "end": 550, "lane": "India"},
             {"text": "Han", "start": -206, "end": 220, "lane": "China"}, {"text": "Tang", "start": 618, "end": 907, "lane": "China"},
             {"text": "Roman Empire", "start": -27, "end": 476, "lane": "Rome"}],
    "events": [{"text": "Fall of Rome", "year": 476}]},
   "timeline era period dynasty age history chronology centuries ancient medieval modern parallel civilisations "
   "civilizations kingdoms reign", (75, 75))
# ------------------------------------------------------------- maths you can watch being true (viz/maths2.jsx)
_t("proof", "maths", "a proof that moves: pythagoras (four triangles rearranged in one square show a² + b² = c², legs a and "
   "b), anglesum (a triangle's three corners torn off line up into a straight line: 180°), circlearea (a circle cut into "
   "more and more slices becomes a rectangle π r by r) or inscribed (the angle at the edge is always half the angle at "
   "the centre)",
   {"proof": ("choice", ("pythagoras", "anglesum", "circlearea", "inscribed"), "pythagoras"), "a": ("num", 1, 12, 3),
    "b": ("num", 1, 12, 4)}, {"proof": "pythagoras", "a": 3, "b": 4},
   "proof geometry pythagoras theorem triangle angles sum 180 circle area pi radius inscribed angle centre euclid "
   "maths math visual proof", (75, 75))
_t("unitcircle", "maths", "a point going round the unit circle; its height draws the sine wave and its across the cosine "
   "(waves: sine, cosine or both), with the angle in degrees and radians",
   {"turns": ("num", 0.5, 3, 1.25), "waves": ("choice", ("sine", "cosine", "both"), "both")}, {"turns": 1.25, "waves": "both"},
   "unit circle trigonometry sine cosine sin cos wave angle radians degrees periodic oscillation maths math", (75, 75))
_t("calculus", "maths", "calculus on a real curve (expr in x with + - * / ^ and sin cos tan exp log sqrt abs, from lo to hi): "
   "derivative mode closes a secant through two points into the tangent at x0, its slope computed; integral mode fills "
   "the area with 2, 4, 8... 128 rectangles closing in on the exact area",
   {"mode": ("choice", ("derivative", "integral"), "derivative"), "expr": ("text", 6), "lo": ("num", -100, 100, 0),
    "hi": ("num", -100, 100, 3), "x0": ("num", -100, 100, 1)},
   {"mode": "derivative", "expr": "x^2", "lo": 0, "hi": 3, "x0": 1},
   "calculus derivative slope tangent rate of change limit integral area under the curve riemann sum differentiation "
   "integration newton leibniz maths math", (75, 75))
_t("epicycles", "maths", "Fourier series as circles spinning on circles: their sum draws a wave (square, sawtooth, triangle) "
   "or a closed shape (heart, star, infinity) from its Fourier transform; the number of circles grows up to terms",
   {"shape": ("choice", ("square", "sawtooth", "triangle", "heart", "star", "infinity"), "square"), "terms": ("int", 1, 80, 0)},
   {"shape": "square", "terms": 9},
   "fourier series transform epicycles frequency harmonics signal sine waves sum circles sound music jpeg compression "
   "maths math", (75, 75))
_t("transform", "maths", "a 2x2 matrix [a, b, c, d] (rows) bending the whole grid: î and ĵ land on its columns, the unit "
   "square's area scales by the determinant, and its eigenvector lines are drawn when they are real",
   {"matrix": ("nums", 4, 4)}, {"matrix": [2, 1, 0, 1]},
   "matrix linear transformation linear algebra determinant eigenvector eigenvalue vector basis shear rotation "
   "scaling grid maths math", (75, 75))
_t("sieve", "maths", "the sieve of Eratosthenes on the numbers 1 to n (30-200): each prime in turn crosses out its multiples, "
   "what is left is prime, counted at the end",
   {"n": ("int", 30, 200, 100)}, {"n": 100},
   "prime numbers primes sieve eratosthenes number theory divisibility factors multiples maths math", (75, 75))
_t("object3d", "3d", "a READY-MADE 3D model of a classic object, lit like a product film, its parts labelled and lighting up on "
   "their words, moving the real way (electrons circle, planets go round at Kepler's speeds): " + ", ".join(objects3d.PRESETS)
   + ". Use it instead of building a model3d when one of these is the thing the sentence is about",
   {"object": ("choice", tuple(objects3d.PRESETS), "atom"), "view": ("choice", ("orbit", "push", "exploded", "still"), "orbit")},
   {"object": "atom", "view": "orbit"},
   "3d model object atom nucleus electron dna helix gene solar system planets sun telescope astronomy greek temple ancient "
   "column architecture lab glassware flask beaker test tube salt crystal ionic lattice light bulb filament edison "
   "hourglass time sand geometry solids cube sphere cone cylinder neural network neuron layer weights transformer "
   "attention head query key embedding vector space cluster nearest gan generator discriminator adversarial diffusion "
   "denoising noise convolutional cnn filter feature map rag retrieval retrieve vector database hnsw graph search paper", (55, 60))
# ------------------------------------------------ more simulations and findings (viz/science3, mind3, maths3, history2)
_t("pendulum", "physics", "pendulums run from their equations: 'wave' = 15 pendulums of slightly different lengths falling in "
   "and out of step; 'chaos' = two double pendulums started a thousandth of a radian apart that soon move nothing alike",
   {"mode": ("choice", ("wave", "chaos"), "wave")}, {"mode": "chaos"},
   "pendulum swing period length gravity oscillation harmonic motion double pendulum chaos butterfly effect "
   "sensitive dependence pendulum wave", (75, 75))
_t("collision", "physics", "two carts collide on a track (cart 1 on the left moving right faster than cart 2): momentum is the "
   "same before and after; motion energy too if 'elastic', part turned to heat if 'inelastic' (they stick). Masses in kg, "
   "speeds in m/s (negative = moving left)",
   {"m1": ("num", 0.5, 20, 2), "m2": ("num", 0.5, 20, 1), "v1": ("num", -10, 10, 3), "v2": ("num", -10, 10, -1),
    "kind": ("choice", ("elastic", "inelastic"), "elastic")},
   {"m1": 2, "m2": 1, "v1": 3, "v2": -1, "kind": "inelastic"},
   "collision momentum conservation elastic inelastic crash impact newton's laws kinetic energy carts car crash "
   "billiards recoil impulse", (75, 75))
_t("standing", "physics", "standing waves on a string fixed at both ends: each harmonic (1-8) vibrating with its loops and "
   "still points (nodes), n times the pitch; 'sum' adds a row with them together, the shape the string really makes",
   {"harmonics": ("nums", 1, 4), "sum": ("bool", True)}, {"harmonics": [1, 2, 3], "sum": True},
   "standing wave harmonics overtones string guitar violin music sound nodes antinodes resonance frequency pitch "
   "musical instrument vibration", (75, 75))
_t("lorenz", "physics", "the Lorenz equations (a toy weather model) drawn by one moving point: the butterfly-shaped strange "
   "attractor; 'twin' adds a second start a hundred-thousandth away that soon takes a completely different path",
   {"twin": ("bool", True)}, {"twin": True},
   "chaos theory lorenz attractor butterfly effect weather prediction forecast unpredictable sensitive dependence "
   "dynamical systems strange attractor", (75, 75))
_t("states", "chem", "states of matter from a real molecular simulation: 64 atoms pulling and pushing each other (Lennard-Jones), "
   "heated from solid to liquid to gas ('cool': the other way, gas condensing then freezing), each coloured by its "
   "speed, with a thermometer",
   {"cool": ("bool", False)}, {"cool": False},
   "states of matter solid liquid gas melting boiling evaporation phase change temperature heat molecules kinetic "
   "theory particles ice water steam", (75, 75))
ISOTOPES = ("carbon-14", "uranium-238", "iodine-131", "radon-222", "cobalt-60", "caesium-137", "potassium-40",
            "plutonium-239", "tritium")                                    # viz/science3.jsx holds their half-lives
_t("halflife", "chem", "radioactive decay of a crowd of atoms: each decays at its own random moment, half are gone every "
   "half-life, the count beside the exact curve. Isotope: " + ", ".join(ISOTOPES),
   {"isotope": ("choice", tuple(ISOTOPES), "carbon-14"), "count": ("int", 100, 900, 400)},
   {"isotope": "carbon-14", "count": 400},
   "radioactive decay half life radioactivity carbon dating isotope nuclear radiation uranium atoms decay "
   "exponential decay dating fossils", (75, 75))
_t("bystander", "mind", "the bystander effect from Darley and Latane's 1968 study: the share who helped someone having a "
   "seizure, alone (85%), with 1 other listening (62%), with 4 others (31%); 'caption' names the study under it",
   {"caption": ("bool", True)}, {"caption": True},
   "bystander effect diffusion of responsibility helping emergency crowd social psychology kitty genovese "
   "darley latane apathy", (75, 75))
_t("milgram", "mind", "Milgram's 1963 obedience study: the switchboard climbs from 15 to 450 volts and each of the 40 men is a "
   "dot that drops out where he refused to go on; 26 went to the end; 'caption' notes no one was really shocked",
   {"caption": ("bool", True)}, {"caption": True},
   "milgram obedience authority experiment shock social psychology conformity orders compliance ethics", (75, 75))
_t("prospect", "mind", "loss aversion on Tversky and Kahneman's value curve: winning an amount feels less good than losing "
   "it feels bad (about 2.25 times), shown for one amount and currency sign",
   {"amount": ("num", 1, 1000000, 100), "currency": ("text", 1)}, {"amount": 100, "currency": "$"},
   "loss aversion prospect theory kahneman tversky behavioural economics decision making risk gains losses "
   "bias money psychology", (75, 75))
_t("lineage", "history", "a family tree or royal line (2-24 people, each a name, their parent's name, empty for the first, "
   "and a short note such as reign years); generations drawn top to bottom; the line from 'focus' up to the first glows",
   {"people": ("list", 2, 24, {"text": ("text", 3), "parent": ("text", 3), "note": ("text", 4)}), "focus": ("text", 3)},
   {"people": [{"text": "Chandragupta", "parent": "", "note": "322-297 BC"}, {"text": "Bindusara", "parent": "Chandragupta", "note": "297-273 BC"},
               {"text": "Ashoka", "parent": "Bindusara", "note": "268-232 BC"}, {"text": "Susima", "parent": "Bindusara", "note": ""},
               {"text": "Mahinda", "parent": "Ashoka", "note": ""}, {"text": "Kunala", "parent": "Ashoka", "note": ""}],
    "focus": "Ashoka"},
   "dynasty family tree royal line succession kings queens heirs genealogy ancestors descendants monarchy "
   "house lineage", (75, 75))
_t("fractal", "maths", "fractals from simple rules: 'mandelbrot' = a deep zoom into z² + c; 'koch' = the snowflake whose edge "
   "grows without end around a finite area; 'sierpinski' = the chaos game drawing Sierpinski's triangle from random jumps",
   {"kind": ("choice", ("mandelbrot", "koch", "sierpinski"), "mandelbrot")}, {"kind": "mandelbrot"},
   "fractal mandelbrot set koch snowflake sierpinski triangle self similarity infinite chaos game complex numbers "
   "patterns nature geometry", (75, 75))
_t("golden", "maths", "Fibonacci squares (each side the two before added) curling into the golden spiral while the ratio of "
   "neighbours closes on phi = 1.618; terms = how many squares (5-10)", {"terms": ("int", 5, 10, 10)}, {"terms": 10},
   "fibonacci sequence golden ratio phi spiral nature sunflower shell golden rectangle numbers pattern", (75, 75))
_t("pascal", "maths", "Pascal's triangle built row by row (each number the two above added), the odd ones coloured so "
   "Sierpinski's triangle appears", {"rows": ("int", 5, 64, 16)}, {"rows": 16},
   "pascal's triangle binomial coefficients combinations choose combinatorics counting binomial expansion "
   "probability patterns", (75, 75))
_t("llmreal", "llm","a small real language model (GPT-2) reading a short sentence of 4 to 10 words: the attention one of its heads "
   "really paid, word by word, and the chances it really gave the next word (written in the field text: a plain sentence the "
   "narration reads, ending where the next word is the question)", {"text": ("text", 12)},
   {"text": "The cat sat on the"}, "llm attention transformer language model next token prediction probabilities gpt "
   "real model internals inside how a language model works", (60, 55))
_t("hashring", "system", "consistent hashing: nodes and keys on a ring, each key going to the next node clockwise; "
   "a new node arrives and only a few keys move",
   {"nodes": ("texts", 2, 2, 6), "keys": ("int", 4, 16, 10), "add": ("text", 2)},
   {"nodes": ["A", "B", "C"], "keys": 10, "add": "D"}, "consistent hashing ring sharding partition keys rebalance", (40, 60))
_t("shards", "system", "keys routed into shards by range or by hash; one hot shard glows under load",
   {"shards": ("int", 2, 6, 3), "by": ("choice", ("range", "hash"), "hash"), "keys": ("texts", 2, 3, 10),
    "hot": ("bool", False)},
   {"shards": 3, "by": "range", "keys": ["alice", "bob", "carol", "dave", "erin", "zara"], "hot": True},
   "shard partition split data key range hash hot spot", (50, 50))
_t("replication", "system", "a write lands on the leader and copies to followers (sync or async); a lagging follower "
   "still answers with the old value", {"followers": ("int", 1, 4, 2), "mode": ("choice", ("sync", "async"), "async"),
                                        "text": ("text", 4)},
   {"followers": 2, "mode": "async", "text": "replication lag"}, "replication leader follower copy lag consistency", (50, 50))
_t("quorum", "system", "N replicas; a write reaches W of them, a read asks R, and the overlap lights up (W + R > N)",
   {"n": ("int", 3, 7, 5), "writes": ("int", 1, 7, 3), "reads": ("int", 1, 7, 3)}, {"n": 5, "writes": 3, "reads": 3},
   "quorum replicas read write overlap leaderless consistency")
_t("raft", "system", "a Raft cluster: the leader's heartbeats, then the leader fails, a timeout fires, votes are "
   "cast and a new leader takes over", {"nodes": ("int", 3, 7, 5)}, {"nodes": 5},
   "consensus raft paxos leader election vote heartbeat failure", (40, 55))
_t("partition", "system", "a network partition splits the cluster in two; messages across the cut are lost",
   {"nodes": ("int", 4, 8, 6), "left": ("text", 2), "right": ("text", 2)}, {"nodes": 6, "left": "side A", "right": "side B"},
   "network partition split brain cap failure distributed")
_t("clocks", "system", "two or three clocks ticking at slightly different speeds and drifting apart, events "
   "landing out of order", {"names": ("texts", 2, 2, 3), "text": ("text", 4)},
   {"names": ["server A", "server B"], "text": "clock skew"}, "clock time skew drift ordering timestamp")
_t("lamport", "system", "process timelines with messages between them and Lamport counters ticking up",
   {"processes": ("int", 2, 4, 3)}, {"processes": 3}, "logical clock lamport ordering causality events messages", (45, 55))
_t("lsm", "system", "an LSM tree: writes fill a memtable, it flushes into sorted files, and the files compact into "
   "bigger levels", {"text": ("text", 4)}, {"text": "writes"}, "lsm memtable sstable compaction storage write", (50, 55))
_t("btree", "system", "a B-tree: a key is found by walking from the root down one path of sorted pages",
   {"keys": ("nums", 7, 20), "find": ("num", -1e9, 1e9, 0)},
   {"keys": [3, 8, 12, 17, 21, 25, 30, 34, 40, 45, 51], "find": 34}, "btree index search page tree database lookup", (50, 55))
_t("index", "system", "a full table scan crawling every row versus an index jumping straight to the row",
   {"rows": ("int", 6, 14, 10), "mode": ("choice", ("scan", "index", "both"), "both"), "find": ("text", 2)},
   {"rows": 10, "mode": "both", "find": "carol"}, "index scan lookup search table query fast slow database", (50, 50))
_t("table", "system", "a database table drawn row by row; a query lights up the rows it selects",
   {"columns": ("texts", 2, 2, 5), "rows": ("list", 2, 6, {"cells": ("texts", 3, 1, 5)}), "where": ("nums", 0, 4)},
   {"columns": ["id", "name", "city"], "rows": [{"cells": ["1", "Ana", "Pune"]}, {"cells": ["2", "Raj", "Delhi"]},
                                                {"cells": ["3", "Mei", "Pune"]}], "where": [0, 2]},
   "table rows columns sql query select database relational", (45, 50))
_t("schema", "system", "entity boxes with their fields, joined by relationship lines",
   {"entities": ("list", 2, 4, {"text": ("text", 2), "fields": ("texts", 2, 1, 5)}),
    "links": ("list", 0, 5, {"a": ("ref", "entities"), "b": ("ref", "entities")})},
   {"entities": [{"text": "user", "fields": ["id", "name"]}, {"text": "order", "fields": ["id", "user id", "total"]}],
    "links": [{"a": 0, "b": 1}]}, "schema entity relationship model tables foreign key join normalization", (50, 50))
_t("transactions", "system", "two transactions on parallel timelines, their reads and writes interleaving into a "
   "conflict", {"a": ("text", 2, True), "b": ("text", 2, True),
                "ops": ("list", 3, 10, {"t": ("choice", ("a", "b"), "a"), "text": ("text", 4)})},
   {"a": "Alice", "b": "Bob", "ops": [{"t": "a", "text": "read balance"}, {"t": "b", "text": "read balance"},
                                     {"t": "a", "text": "write balance"}, {"t": "b", "text": "write balance"}]},
   "transaction isolation race condition lost update write skew conflict concurrency", (50, 55))
_t("mvcc", "system", "one row with a stack of versions; each reader sees the version from its own snapshot",
   {"versions": ("texts", 2, 2, 5), "readers": ("texts", 2, 1, 3)},
   {"versions": ["balance 100", "balance 70", "balance 90"], "readers": ["report", "checkout"]},
   "mvcc snapshot isolation version reader writer")
_t("twopc", "system", "two-phase commit: the coordinator asks to prepare, everyone votes, then all commit (or one "
   "no-vote aborts all)", {"participants": ("int", 2, 5, 3), "fail": ("bool", False)}, {"participants": 3, "fail": False},
   "two phase commit distributed transaction coordinator vote abort atomic", (45, 55))
_t("tokenbucket", "system", "a token bucket: tokens drip in at a fixed rate, each request spends one, and requests "
   "with no token left are turned away", {"capacity": ("int", 3, 12, 6), "text": ("text", 3)},
   {"capacity": 6, "text": "rate limiter"}, "rate limit throttle token bucket burst requests api")
_t("circuit", "system", "a circuit breaker going closed, open after repeated failures, then half-open to test again",
   {"text": ("text", 4)}, {"text": "payment service"}, "circuit breaker failure resilience fallback retry")
_t("backoff", "system", "retries on a timeline with the wait doubling each time (and jitter spreading them)",
   {"retries": ("int", 3, 6, 5), "jitter": ("bool", True)}, {"retries": 5, "jitter": True},
   "retry backoff exponential wait jitter timeout failure")
_t("cdn", "system", "a world map with edge servers; users connect to the nearest edge instead of the far origin",
   {"edges": ("int", 3, 7, 5), "text": ("text", 3)}, {"edges": 5, "text": "origin"},
   "cdn edge cache latency geography global content delivery", (50, 55))
_t("latency", "chart", "a latency distribution with its long tail and markers at p50, p95 and p99",
   {"unit": ("text", 2), "text": ("text", 4)}, {"unit": "ms", "text": "tail latency"},
   "latency percentile tail p99 response time slow requests", (45, 50))
_t("queueing", "system", "load rising toward capacity while the waiting line explodes near 100%",
   {"load": ("num", 0.3, 1.2, 0.95)}, {"load": 0.95}, "queueing utilisation capacity overload waiting latency", (45, 50))
_t("fanout", "system", "one post copied into every follower's timeline (fan-out on write) or gathered on read",
   {"followers": ("int", 3, 12, 6), "mode": ("choice", ("write", "read"), "write")}, {"followers": 6, "mode": "write"},
   "fan out timeline feed followers social write read", (45, 55))
_t("statemachine", "system", "states as circles and transitions as arrows; a token hops from state to state",
   {"states": ("texts", 2, 2, 6), "moves": ("list", 1, 10, {"from": ("ref", "states"), "to": ("ref", "states"),
                                                           "text": ("text", 3)})},
   {"states": ["pending", "paid", "shipped", "done"], "moves": [{"from": 0, "to": 1, "text": "pay"},
                                                               {"from": 1, "to": 2, "text": "ship"},
                                                               {"from": 2, "to": 3, "text": "deliver"}]},
   "state machine workflow status transition lifecycle", (50, 50))
_t("dag", "system", "a workflow graph of tasks with dependencies, running in order and ticking off",
   {"tasks": ("texts", 2, 3, 9), "deps": ("list", 1, 14, {"from": ("ref", "tasks"), "to": ("ref", "tasks")})},
   {"tasks": ["extract", "clean", "join", "train", "report"],
    "deps": [{"from": 0, "to": 1}, {"from": 1, "to": 2}, {"from": 2, "to": 3}, {"from": 2, "to": 4}]},
   "dag workflow pipeline dependency task orchestration etl", (50, 50))
_t("mapreduce", "system", "map, shuffle, reduce: words split across workers, grouped by key, then counted",
   {"words": ("texts", 1, 4, 10)}, {"words": ["cat", "dog", "cat", "fish", "dog", "cat"]},
   "mapreduce batch map shuffle reduce parallel spark count", (55, 55))
_t("windows", "system", "a stream of events on a timeline grouped into tumbling, sliding or session windows",
   {"kind": ("choice", ("tumbling", "sliding", "session"), "tumbling"), "text": ("text", 4)},
   {"kind": "tumbling", "text": "clicks per minute"}, "stream window event time aggregate real time", (50, 45))
_t("cdc", "system", "change data capture: each change to a database becomes an event flowing to other systems",
   {"db": ("text", 2, True), "targets": ("texts", 2, 1, 4)}, {"db": "orders db", "targets": ["search", "cache", "warehouse"]},
   "change data capture sync replicate event stream database")
_t("bloom", "system", "a Bloom filter: each item sets a few bits through hash arrows; a lookup says maybe or no",
   {"bits": ("int", 12, 32, 20), "items": ("texts", 2, 1, 4), "query": ("text", 2)},
   {"bits": 20, "items": ["apple", "pear"], "query": "plum"}, "bloom filter probabilistic membership bits hash", (50, 45))
_t("invindex", "system", "an inverted index: each word points to the documents that contain it",
   {"docs": ("texts", 6, 2, 5), "terms": ("texts", 1, 2, 6)},
   {"docs": ["fast cache for reads", "cache invalidation is hard", "reads and writes"], "terms": ["cache", "reads"]},
   "inverted index search full text documents terms", (50, 50))
_t("encoding", "system", "the same record as wordy JSON and as compact bytes; the binary version is far shorter",
   {"fields": ("texts", 2, 2, 6)}, {"fields": ["user id", "name", "email"]},
   "encoding json protobuf avro binary serialization size bytes")
_t("evolve", "system", "schema evolution: an old reader and a new writer, extra fields ignored, missing ones defaulted",
   {"old": ("texts", 2, 2, 5), "new": ("texts", 2, 2, 6)}, {"old": ["id", "name"], "new": ["id", "name", "phone"]},
   "schema evolution compatibility backward forward version fields")
_t("quadtree", "system", "points on a map; any square holding too many splits into four, until each is small",
   {"n": ("int", 10, 60, 36), "cap": ("int", 2, 6, 4)}, {"n": 36, "cap": 4},
   "quadtree geohash spatial location nearby map index", (40, 55))
_t("dns", "system", "a DNS lookup hopping from resolver to root to TLD to the authoritative server, then the "
   "address coming back", {"domain": ("text", 1)}, {"domain": "example.com"},
   "dns domain lookup resolver address internet", (55, 50))
_t("handshake", "system", "a TCP or TLS handshake: the opening messages between client and server, in order",
   {"kind": ("choice", ("tcp", "tls"), "tcp")}, {"kind": "tcp"}, "handshake tcp tls connection protocol network", (45, 55))
_t("packets", "system", "packets crossing a network, some lost and sent again",
   {"count": ("int", 4, 12, 8), "loss": ("num", 0, 0.5, 0.2)}, {"count": 8, "loss": 0.25},
   "packet loss retransmit network unreliable tcp")
_t("scaling", "system", "scaling up (one bigger machine) versus scaling out (more machines) as load grows",
   {"mode": ("choice", ("vertical", "horizontal", "both"), "both")}, {"mode": "both"},
   "scaling vertical horizontal scale up out machines load", (50, 50))
_t("failover", "system", "the primary dies, its heartbeat stops, and a replica is promoted to take over",
   {"replicas": ("int", 2, 4, 2)}, {"replicas": 2}, "failover primary replica promote outage availability")
_t("heartbeat", "system", "nodes pulsing heartbeats; one goes quiet, its timeout fills and it is marked dead",
   {"nodes": ("int", 3, 8, 5)}, {"nodes": 5}, "heartbeat failure detection timeout health check node")
_t("idempotency", "system", "a request retried with the same key: the server sees the key and returns the stored "
   "result instead of doing it twice", {"text": ("text", 4)}, {"text": "charge card"},
   "idempotency retry duplicate key exactly once payment")
_t("saga", "system", "a saga: steps across services run in order; one fails and the earlier steps are undone",
   {"steps": ("texts", 2, 2, 6), "fail": ("int", -1, 5, 2)}, {"steps": ["reserve", "charge", "ship"], "fail": 2},
   "saga compensation microservices transaction rollback undo", (50, 45))
_t("gossip", "system", "gossip: one node hears news and tells a few random others until every node knows",
   {"nodes": ("int", 4, 9, 7)}, {"nodes": 7}, "gossip eventual consistency spread replicas converge epidemic")
_t("expiry", "system", "cached items with draining timers; when a timer runs out the item drops away",
   {"items": ("texts", 2, 2, 6), "ttl": ("text", 2)}, {"items": ["user", "cart", "feed"], "ttl": "TTL"},
   "ttl expiry cache timeout eviction stale")
_t("lock", "system", "a distributed lock with a lease: one client holds it, pauses too long, the lease expires and "
   "a fencing token stops the stale write", {"text": ("text", 4)}, {"text": "lock service"},
   "lock lease fencing token mutual exclusion pause", (50, 50))

_t("lru", "system", "an LRU cache: items are used, a used item jumps to the front, and when the cache is full the "
   "least recently used one falls off the end", {"items": ("texts", 1, 4, 12), "capacity": ("int", 2, 6, 3)},
   {"items": ["A", "B", "C", "A", "D", "B", "E"], "capacity": 3}, "lru cache eviction recently used memory policy", (50, 40))

# ---------------------------------------------------------------------------------------------- machine learning (15)
_t("neuron", "ml", "a neuron: inputs times weights flow into a sum, through an activation, to the output",
   {"inputs": ("texts", 2, 2, 5), "output": ("text", 2, True)}, {"inputs": ["size", "rooms", "age"], "output": "price"},
   "neuron weights activation neural network perceptron", (50, 50))
_t("attention", "ml", "attention: one word looks at every other word, lines thick where it pays attention",
   {"tokens": ("texts", 1, 3, 10), "focus": ("int", 0, 9, 0)},
   {"tokens": ["the", "cat", "sat", "because", "it", "was", "tired"], "focus": 4},
   "attention transformer token weights context llm", (55, 45))
_t("tokenize", "ml", "a sentence breaking into token chips, the way a language model reads it",
   {"text": ("text", 12, True)}, {"text": "Tokenization splits unbelievable words"},
   "token tokenizer llm text words split")
_t("boundary", "ml", "two classes of points and the boundary between them: a straight line, a curve, or an "
   "overfitted wiggle", {"mode": ("choice", ("line", "curve", "overfit"), "curve")}, {"mode": "curve"},
   "classification boundary classifier overfit decision", (40, 50))
_t("kmeans", "ml", "k-means: centres jump around and points recolour until the clusters settle",
   {"k": ("int", 2, 5, 3), "n": ("int", 30, 120, 80)}, {"k": 3, "n": 80},
   "clustering kmeans groups unsupervised centroid", (40, 50))
_t("losscurve", "ml", "training and validation loss falling; with overfitting the validation curve turns back up",
   {"overfit": ("bool", True)}, {"overfit": True}, "loss training validation overfit epochs learning curve", (40, 45))
_t("softmax", "ml", "raw scores turning into probabilities that add up to 1",
   {"items": ITEMS(2, 6)}, {"items": [{"text": "cat", "value": 3.2}, {"text": "dog", "value": 1.5},
                                     {"text": "fish", "value": 0.2}]}, "softmax probability scores classes logits")
_t("diffusion", "ml", "a picture of pure noise cleaned step by step until a shape appears",
   {"steps": ("int", 3, 6, 5), "shape": ("choice", ("circle", "heart", "star", "square"), "heart")},
   {"steps": 5, "shape": "star"}, "diffusion noise denoise image generation generative", (50, 40))
_t("nexttoken", "ml", "a language model scoring candidate next words and appending the winner",
   {"prefix": ("text", 6, True), "items": ITEMS(2, 5)},
   {"prefix": "The cat sat on the", "items": [{"text": "mat", "value": 0.6}, {"text": "sofa", "value": 0.25},
                                              {"text": "moon", "value": 0.02}]},
   "next token prediction language model llm probability generation", (50, 45))
_t("context", "ml", "a long strip of tokens with a fixed-size window sliding along it; what falls out is forgotten",
   {"tokens": ("int", 30, 120, 60), "window": ("int", 8, 40, 20)}, {"tokens": 60, "window": 20},
   "context window memory tokens limit llm", (55, 35))
_t("rag", "ml", "retrieval-augmented generation: the question fetches documents, they join the prompt, the model "
   "answers", {"query": ("text", 6, True), "docs": ("texts", 3, 2, 5), "answer": ("text", 6, True)},
   {"query": "What is our refund policy?", "docs": ["policy page", "FAQ", "old email"], "answer": "30 days, full refund"},
   "rag retrieval documents search llm grounding embeddings", (55, 50))
_t("dropout", "ml", "a layered network whose neurons blink off at random while training (dropout)",
   {"layers": ("nums", 2, 5)}, {"layers": [3, 5, 5, 2]}, "dropout regularization neural network training", (45, 50))
_t("contour", "ml", "gradient descent on a contour map: a small step creeps, a good one converges, a large one "
   "zigzags or blows up", {"lr": ("choice", ("small", "good", "large"), "good")}, {"lr": "large"},
   "gradient descent learning rate optimisation contour loss", (40, 55))
_t("pca", "ml", "a tilted cloud of points, its main direction found, every point projected onto it",
   {"n": ("int", 20, 80, 40)}, {"n": 40}, "pca principal component dimension reduction projection", (40, 50))
_t("vectors", "ml", "words as points in an embedding space; a query lands and its nearest neighbours light up",
   {"words": ("texts", 1, 4, 12), "query": ("text", 1)},
   {"words": ["king", "queen", "prince", "apple", "banana", "pear"], "query": "princess"},
   "embedding vector similarity search semantic nearest neighbours", (45, 50))

# ------------------------------------------------------------------------------------------------- explainers (20)
_t("split", "explain", "a before/after split: a divider wipes across from one side to the other",
   {"left": ("text", 3, True), "right": ("text", 3, True), "licon": ("icon",), "ricon": ("icon",)},
   {"left": "one big server", "right": "many small servers", "licon": "server", "ricon": "boxes"},
   "before after compare contrast old new")
_t("magnifier", "explain", "a lens sweeping across a crowd of icons until it finds the odd one out",
   {"icon": ("icon",), "find": ("text", 2), "count": ("int", 20, 80, 48)}, {"icon": "file-text", "find": "the row", "count": 48},
   "search find needle haystack scan lookup")
_t("iceberg", "explain", "an iceberg: the little you see above the water and the much bigger part hidden below",
   {"top": ("texts", 3, 1, 3), "below": ("texts", 3, 2, 5)},
   {"top": ["the API"], "below": ["retries", "caching", "replication", "monitoring"]},
   "hidden complexity iceberg surface beneath unseen", (40, 55))
_t("balance", "explain", "a see-saw weighing one side against the other until it tips",
   {"left": ("texts", 2, 1, 3), "right": ("texts", 2, 1, 3), "tip": ("choice", ("left", "right", "level"), "left")},
   {"left": ["consistency"], "right": ["availability"], "tip": "right"}, "tradeoff balance weigh compare cost benefit")
_t("staircase", "explain", "a staircase climbed one level at a time, each step a stage",
   {"steps": ("texts", 2, 3, 6)}, {"steps": ["nominal", "ordinal", "interval", "ratio"]},
   "levels progression steps hierarchy maturity climb", (45, 50))
_t("quadrant", "explain", "a 2x2 map with two axes; items drop into their quadrants",
   {"xlo": ("text", 2, True), "xhi": ("text", 2, True), "ylo": ("text", 2, True), "yhi": ("text", 2, True),
    "items": ("list", 2, 8, {"text": ("text", 2), "x": ("num", 0, 1, 0.5), "y": ("num", 0, 1, 0.5)})},
   {"xlo": "slow", "xhi": "fast", "ylo": "cheap", "yhi": "costly",
    "items": [{"text": "RAM", "x": 0.9, "y": 0.9}, {"text": "SSD", "x": 0.6, "y": 0.5}, {"text": "tape", "x": 0.1, "y": 0.1}]},
   "quadrant matrix tradeoff two axes position compare", (45, 55))
_t("spectrum", "explain", "a scale from one extreme to the other with items sliding to their place on it",
   {"left": ("text", 2, True), "right": ("text", 2, True), "items": ("list", 2, 7, {"text": ("text", 2), "at": ("num", 0, 1, 0.5)})},
   {"left": "strong", "right": "eventual", "items": [{"text": "linearizable", "at": 0.05},
                                                     {"text": "causal", "at": 0.5}, {"text": "DNS", "at": 0.95}]},
   "spectrum scale range continuum degree between", (50, 40))
_t("checklist", "explain", "a checklist ticking off one item after another (one can be crossed out)",
   {"items": ("texts", 4, 3, 6), "fail": ("int", -1, 5, -1)},
   {"items": ["atomic", "consistent", "isolated", "durable"], "fail": -1}, "checklist requirements criteria rules", (40, 50))
_t("terminal", "explain", "a terminal window: commands typed at the prompt and their output scrolling up",
   {"lines": ("texts", 8, 1, 8)}, {"lines": ["$ curl api/users", "200 OK", "$ redis-cli GET user", "(nil)"]},
   "terminal command line shell output developer", (45, 50))
_t("chat", "explain", "a chat conversation with bubbles arriving from each side",
   {"left": ("text", 2, True), "right": ("text", 2, True),
    "messages": ("list", 2, 6, {"side": ("choice", ("left", "right"), "left"), "text": ("text", 10)})},
   {"left": "client", "right": "server", "messages": [{"side": "left", "text": "Are you alive?"},
                                                      {"side": "right", "text": "Yes, still here"}]},
   "chat conversation dialogue message request reply", (40, 55))
_t("browser", "explain", "a browser window loading a page: the address, the spinner, then the content",
   {"url": ("text", 3), "lines": ("texts", 6, 1, 4)}, {"url": "shop.example.com", "lines": ["Your cart", "3 items"]},
   "browser web page website load user", (45, 55))
_t("phone", "explain", "a phone screen with notifications stacking up one after another",
   {"items": ("texts", 5, 2, 5)}, {"items": ["Order shipped", "Payment received", "New follower"]},
   "phone notification mobile app alert push", (30, 60))
_t("dashboard", "explain", "a monitoring dashboard of live metric tiles with sparklines; one tile turns red",
   {"metrics": ("list", 2, 4, {"text": ("text", 2), "trend": ("choice", ("up", "down", "flat", "spike"), "flat")})},
   {"metrics": [{"text": "latency", "trend": "spike"}, {"text": "errors", "trend": "up"}, {"text": "traffic", "trend": "flat"}]},
   "dashboard monitoring metrics observability alert", (50, 50))
_t("dominoes", "explain", "a row of dominoes falling in a chain: one failure knocking over the next",
   {"items": ("texts", 2, 3, 8)}, {"items": ["database", "API", "web", "users"]},
   "cascade chain reaction failure domino effect", (50, 40))
_t("tug", "explain", "a tug of war between two forces, the rope shifting toward the winner",
   {"left": ("text", 2, True), "right": ("text", 2, True), "winner": ("choice", ("left", "right", "none"), "none")},
   {"left": "speed", "right": "safety", "winner": "none"}, "tradeoff tension conflict forces opposing")
_t("hourglass", "explain", "an hourglass whose sand runs out: a timeout or a deadline",
   {"text": ("text", 3)}, {"text": "timeout"}, "time timeout deadline wait expire ttl", (30, 55))
_t("pyramid", "explain", "a pyramid built level by level, the base widest",
   {"levels": ("texts", 3, 3, 6)}, {"levels": ["data", "information", "knowledge", "wisdom"]},
   "pyramid hierarchy levels foundation", (40, 55))
_t("onion", "explain", "concentric layers peeling outward, from the core to the outermost layer",
   {"layers": ("texts", 2, 2, 6)}, {"layers": ["data", "service", "API", "gateway"]},
   "layers onion abstraction security core shell", (40, 55))
_t("puzzle", "explain", "puzzle pieces sliding in and snapping together into one whole",
   {"pieces": ("texts", 2, 2, 6)}, {"pieces": ["storage", "compute", "network", "cache"]},
   "parts together combine components fit")
_t("paper", "explain", "a research paper or book card sliding in with its title, authors and one highlighted line",
   {"title": ("text", 10, True), "who": ("text", 6), "when": ("text", 2), "quote": ("text", 14)},
   {"title": "Dynamo: Amazon's Highly Available Key-value Store", "who": "DeCandia et al.", "when": "2007",
    "quote": "always writeable"}, "paper book reference source research citation", (45, 55))

# ---------------------------------------------------------------------------------------------- data structures (5)
_t("hashtable", "data", "keys hashed into buckets, collisions chaining in the same bucket",
   {"keys": ("texts", 1, 3, 10), "buckets": ("int", 3, 8, 5)}, {"keys": ["ana", "raj", "mei", "tom", "zoe"], "buckets": 4},
   "hash table map bucket collision dictionary lookup", (50, 50))
_t("stackqueue", "data", "a stack (last in, first out) or a queue (first in, first out): items pushed and popped",
   {"kind": ("choice", ("stack", "queue"), "stack"), "items": ("texts", 2, 3, 6)},
   {"kind": "queue", "items": ["job 1", "job 2", "job 3"]}, "stack queue lifo fifo push pop")
_t("linkedlist", "data", "a linked list of nodes and pointers; a new node is spliced in",
   {"items": ("texts", 2, 3, 6), "insert": ("text", 2)}, {"items": ["A", "B", "D"], "insert": "C"},
   "linked list pointer node insert", (50, 35))
_t("sorting", "data", "bars swapping places until they are sorted",
   {"values": ("nums", 5, 12)}, {"values": [5, 2, 8, 1, 9, 3, 7]}, "sort sorting order algorithm swap", (45, 45))
_t("binarysearch", "data", "binary search: the range halves again and again until the target is found",
   {"values": ("nums", 7, 16), "target": ("num", -1e9, 1e9, 0)},
   {"values": [2, 5, 8, 12, 16, 23, 38, 56, 72, 91], "target": 23}, "binary search sorted halve lookup log n", (55, 35))

# ---------------------------------------------------------------------------------------------- deep learning (6)
_t("backprop", "dl", "backpropagation: the forward pass lights the network left to right, the error is measured, "
   "and gradients flow back right to left adjusting every weight", {"layers": ("nums", 3, 5), "text": ("text", 3)},
   {"layers": [3, 4, 4, 2], "text": "loss"}, "backpropagation gradient chain rule training weights neural network", (50, 50))
_t("cnn", "dl", "a convolutional network: an image passes through stacks of feature maps that shrink and deepen, "
   "ending in a class", {"stages": ("texts", 2, 2, 5), "output": ("text", 2, True)},
   {"stages": ["edges", "shapes", "parts"], "output": "cat"}, "cnn convolution feature map image vision layers", (55, 45))
_t("rnn", "dl", "a recurrent network unrolled in time: each word updates a hidden state passed to the next step",
   {"tokens": ("texts", 1, 3, 7)}, {"tokens": ["I", "love", "deep", "learning"]},
   "rnn lstm recurrent sequence hidden state memory time", (55, 40))
_t("transformer", "dl", "a transformer block: tokens go through attention and a feed-forward layer, with residual "
   "paths around each and a norm after; stacked N times", {"blocks": ("int", 1, 4, 2), "text": ("text", 3)},
   {"blocks": 2, "text": "decoder"}, "transformer block attention feed forward residual layer norm architecture", (45, 55))
_t("gan", "dl", "a GAN: the generator turns noise into fakes, the discriminator judges real versus fake, and both "
   "improve until the fakes fool it", {"text": ("text", 3)}, {"text": "faces"},
   "gan generator discriminator adversarial fake real generative", (55, 45))
_t("autoencoder", "dl", "an autoencoder: input squeezed through a narrow bottleneck code and rebuilt on the other side",
   {"text": ("text", 3)}, {"text": "latent code"}, "autoencoder encoder decoder bottleneck latent compression vae", (50, 45))

# ---------------------------------------------------------------------------------------------- LLMs and GenAI (11)
_t("kvcache", "llm", "the KV cache: keys and values of earlier tokens are kept, so each new token only computes its "
   "own row instead of redoing the whole prompt", {"tokens": ("texts", 1, 3, 8)},
   {"tokens": ["The", "sky", "is", "blue", "today"]}, "kv cache inference attention keys values speed llm serving", (50, 50))
_t("moe", "llm", "mixture of experts: a router sends each token to its top experts out of many; most experts stay "
   "idle", {"experts": ("int", 4, 8, 6), "top": ("int", 1, 2, 2), "tokens": ("texts", 1, 2, 5)},
   {"experts": 6, "top": 2, "tokens": ["code", "poem", "math"]}, "mixture of experts moe router sparse llm", (50, 50))
_t("lora", "llm", "LoRA: the big weight matrix stays frozen and two thin trainable matrices add a small update beside it",
   {"text": ("text", 3)}, {"text": "fine-tuning"}, "lora fine tuning low rank adapter frozen weights peft", (50, 45))
_t("quantize", "llm", "quantization: weights in 32-bit floats squeezed to 8 or 4 bits, the model shrinking while the "
   "values round onto a coarser grid", {"bits": ("choice", ("8", "4"), "4")}, {"bits": "4"},
   "quantization bits precision compress model size memory int8 int4", (50, 45))
_t("rlhf", "llm", "RLHF: people rank two answers, a reward model learns their taste, and the model is tuned to score "
   "higher", {"text": ("text", 4)}, {"text": "helpful and harmless"},
   "rlhf alignment human feedback reward model preference dpo", (55, 50))
_t("agent", "llm", "an AI agent loop: think, pick a tool, act, observe the result, and repeat until the task is done",
   {"tools": ("texts", 2, 2, 5), "task": ("text", 6)}, {"tools": ["search", "calculator", "code"], "task": "plan a trip"},
   "agent tools loop reasoning act observe react autonomous", (50, 55))
_t("sampling", "llm", "temperature and top-p: the next-word distribution sharpening (low temperature) or flattening "
   "(high), and the low-probability tail cut off", {"items": ITEMS(3, 7), "temp": ("choice", ("low", "high"), "high")},
   {"items": [{"text": "mat", "value": 5}, {"text": "sofa", "value": 3}, {"text": "roof", "value": 2},
              {"text": "moon", "value": 0.5}], "temp": "high"}, "temperature top p sampling decoding randomness creativity")
_t("beam", "llm", "beam search: a tree of candidate continuations where only the best few branches survive each step",
   {"width": ("int", 2, 3, 2), "words": ("texts", 1, 4, 12)},
   {"width": 2, "words": ["the", "a", "cat", "dog", "sat", "ran", "down", "away"]}, "beam search decoding tree candidates", (50, 50))
_t("chunking", "llm", "a long document cut into overlapping chunks, each turned into an embedding vector",
   {"chunk": ("choice", ("small", "large"), "small"), "text": ("text", 4)}, {"chunk": "small", "text": "policy handbook"},
   "chunking chunks overlap rag document split embeddings", (50, 45))
_t("guardrails", "llm", "guardrails: the input is screened before the model and the output checked after it; unsafe "
   "ones are stopped", {"checks": ("texts", 2, 2, 4)}, {"checks": ["PII", "jailbreak", "toxicity"]},
   "guardrails safety filter moderation policy llm input output", (55, 45))
_t("llmtraining", "llm", "how a chat model is made: pretraining on huge text, then instruction fine-tuning, then "
   "alignment, the model growing at each stage", {"stages": ("texts", 2, 3, 4)},
   {"stages": ["pretraining", "fine-tuning", "alignment"]}, "pretraining fine tuning alignment llm training stages", (55, 40))
_t("prompt", "llm", "the anatomy of a prompt: system rules, retrieved context, conversation history and the question "
   "stacking into one context window", {"parts": ("texts", 3, 2, 5)},
   {"parts": ["system rules", "retrieved docs", "chat history", "user question"]},
   "prompt engineering context window system message template", (45, 55))

# ---------------------------------------------------------------------------------------------- GenAI architecture (4)
_t("llmgateway", "genai", "an LLM gateway: requests pass auth, a cache and a router that picks a model, with fallback "
   "to another model when one fails", {"models": ("texts", 2, 2, 4)}, {"models": ["GPT", "Claude", "Llama"]},
   "llm gateway router fallback model selection cost latency proxy", (55, 50))
_t("ingest", "genai", "a RAG ingestion pipeline: documents loaded, split into chunks, embedded and written into a "
   "vector database", {"sources": ("texts", 2, 1, 4)}, {"sources": ["PDFs", "wiki", "tickets"]},
   "ingestion pipeline rag embedding vector database index documents", (55, 45))
_t("semanticcache", "genai", "a semantic cache: a new question close in meaning to an old one gets the stored answer "
   "without calling the model", {"old": ("text", 8, True), "new": ("text", 8, True)},
   {"old": "How do I reset my password?", "new": "Forgot my password, what now?"},
   "semantic cache similarity embedding cost latency llm", (55, 45))
_t("multiagent", "genai", "multiple agents: a planner hands tasks to specialist agents who report back and the results "
   "are combined", {"agents": ("texts", 2, 2, 4), "task": ("text", 5)},
   {"agents": ["researcher", "coder", "reviewer"], "task": "build a feature"},
   "multi agent orchestration planner specialists collaboration", (50, 55))

# ---------------------------------------------------------------------------------------------- Kubernetes (6)
_t("k8scluster", "k8s", "a Kubernetes cluster: the scheduler places pods onto nodes that have room",
   {"nodes": ("int", 2, 4, 3), "pods": ("int", 3, 12, 8)}, {"nodes": 3, "pods": 8},
   "kubernetes cluster node pod scheduler control plane", (50, 55))
_t("rollout", "k8s", "a rolling update: new-version pods start one by one while old ones drain, with no downtime",
   {"replicas": ("int", 3, 6, 4)}, {"replicas": 4}, "rolling update deployment version zero downtime kubernetes", (50, 45))
_t("hpa", "k8s", "autoscaling: as CPU load crosses the target, more pods are added; when it falls, they are removed",
   {"most": ("int", 3, 8, 6)}, {"most": 6}, "autoscaling hpa horizontal pod autoscaler cpu load kubernetes", (50, 50))
_t("k8sservice", "k8s", "a Service: one stable address that spreads traffic over the pods matching its label, even as "
   "pods come and go", {"pods": ("int", 2, 5, 3), "text": ("text", 3)}, {"pods": 3, "text": "app: web"},
   "service label selector load balancing kubernetes pods stable address", (50, 50))
_t("selfheal", "k8s", "self-healing: the controller compares desired and actual pods; a crashed pod is replaced",
   {"desired": ("int", 2, 6, 3)}, {"desired": 3}, "reconcile desired state controller self healing restart kubernetes", (50, 50))
_t("containers", "k8s", "virtual machines versus containers: each VM carries a whole OS, containers share one kernel",
   {"apps": ("texts", 1, 2, 3)}, {"apps": ["App A", "App B", "App C"]}, "container docker virtual machine vm kernel isolation", (55, 50))

# ---------------------------------------------------------------------------------------------- MLOps, AIOps, LLMOps (7)
_t("mlpipeline", "ops", "an ML pipeline: data, train, evaluate, a quality gate, the model registry, deploy and monitor, "
   "with a loop back when quality drops", {"stages": ("texts", 2, 4, 7)},
   {"stages": ["data", "train", "evaluate", "registry", "deploy", "monitor"]},
   "mlops pipeline training deployment registry ci cd monitoring retrain", (55, 45))
_t("drift", "ops", "data drift: today's live data distribution slides away from the training one until an alert fires",
   {"feature": ("text", 3, True)}, {"feature": "user age"}, "drift data distribution shift monitoring alert mlops", (45, 50))
_t("featurestore", "ops", "a feature store: features computed once, kept offline for training and online for serving, "
   "so both use the same values", {"features": ("texts", 2, 2, 5)}, {"features": ["clicks 7d", "avg spend", "country"]},
   "feature store offline online training serving consistency mlops", (55, 50))
_t("abtest", "ops", "an A/B or canary test: traffic split between the old and new model, metrics compared, the winner "
   "taking all traffic", {"a": ("text", 2, True), "b": ("text", 2, True), "share": ("num", 0.01, 0.5, 0.1)},
   {"a": "model v1", "b": "model v2", "share": 0.1}, "ab test canary experiment traffic split rollout metrics", (50, 50))
_t("anomaly", "ops", "AIOps: a metric streams by, a learned normal band surrounds it, and the spike outside it opens "
   "an incident automatically", {"metric": ("text", 2, True)}, {"metric": "error rate"},
   "aiops anomaly detection incident monitoring alert observability", (50, 45))
_t("cicd", "ops", "a CI/CD pipeline: commit, build, test, scan and deploy stages lighting up in turn (one can fail)",
   {"stages": ("texts", 2, 3, 6), "fail": ("int", -1, 5, -1)}, {"stages": ["commit", "build", "test", "scan", "deploy"], "fail": -1},
   "ci cd pipeline build test deploy devops automation", (55, 35))
_t("evalloop", "ops", "LLMOps evaluation: two prompt or model versions scored over the same test cases, the better "
   "one promoted", {"a": ("text", 2, True), "b": ("text", 2, True), "cases": ("int", 4, 10, 6)},
   {"a": "prompt v1", "b": "prompt v2", "cases": 6}, "llmops evaluation eval test cases prompt version regression", (50, 50))

# ---------------------------------------------------------------------------------------------- design patterns (8)
_t("uml", "pattern", "a class diagram: classes with their methods, inheritance and composition arrows drawing in",
   {"classes": ("list", 2, 4, {"text": ("text", 2), "methods": ("texts", 2, 0, 3)}),
    "links": ("list", 1, 4, {"a": ("ref", "classes"), "b": ("ref", "classes"),
                             "kind": ("choice", ("inherits", "uses"), "inherits")})},
   {"classes": [{"text": "Shape", "methods": ["area()"]}, {"text": "Circle", "methods": ["area()"]},
                {"text": "Square", "methods": ["area()"]}],
    "links": [{"a": 1, "b": 0, "kind": "inherits"}, {"a": 2, "b": 0, "kind": "inherits"}]},
   "class diagram uml inheritance interface object oriented", (50, 50))
_t("observer", "pattern", "the observer pattern: observers subscribe to a subject; when its state changes every "
   "observer is notified", {"subject": ("text", 2, True), "observers": ("texts", 2, 2, 4)},
   {"subject": "weather station", "observers": ["phone app", "display", "logger"]},
   "observer pattern subscribe notify event listener", (50, 50))
_t("strategy", "pattern", "the strategy pattern: one context with a slot where interchangeable algorithms are swapped "
   "in at run time", {"context": ("text", 2, True), "strategies": ("texts", 2, 2, 4)},
   {"context": "checkout", "strategies": ["card", "UPI", "wallet"]}, "strategy pattern interchangeable algorithm plug", (50, 50))
_t("adapter", "pattern", "the adapter pattern: a plug that does not fit, and an adapter between that makes it fit",
   {"client": ("text", 2, True), "service": ("text", 2, True)}, {"client": "new app", "service": "old API"},
   "adapter pattern wrapper interface incompatible legacy", (55, 40))
_t("decorator", "pattern", "the decorator pattern: an object wrapped in layer after layer, each adding one behaviour",
   {"core": ("text", 2, True), "layers": ("texts", 2, 1, 4)}, {"core": "coffee", "layers": ["milk", "sugar", "whip"]},
   "decorator pattern wrap add behaviour layers", (40, 55))
_t("factory", "pattern", "the factory pattern: requests go into one factory and the right kind of object comes out",
   {"products": ("texts", 2, 2, 4)}, {"products": ["Car", "Truck", "Bike"]}, "factory pattern create object creation", (55, 45))
_t("singleton", "pattern", "the singleton pattern: many callers ask for the object and all get the very same one",
   {"text": ("text", 3)}, {"text": "config"}, "singleton pattern one instance global shared", (45, 50))
_t("facade", "pattern", "the facade pattern: one simple front door hiding a tangle of subsystems behind it",
   {"front": ("text", 2, True), "parts": ("texts", 2, 3, 6)}, {"front": "order()", "parts": ["stock", "payment", "shipping", "email"]},
   "facade pattern simple interface subsystem complexity", (55, 50))

# ---------------------------------------------------------------------------------------------- research papers (2)
_t("ablation", "paper", "an ablation study: the full model's score, then the drop when each component is removed",
   {"items": ITEMS(2, 6, 3), "full": ("text", 2)},
   {"items": [{"text": "no attention", "value": 61}, {"text": "no pretraining", "value": 70},
              {"text": "no dropout", "value": 79}], "full": "full model"},
   "ablation study components contribution research paper results", (50, 50))
_t("leaderboard", "paper", "a benchmark leaderboard: rows slide into rank order and the paper's own result is "
   "highlighted", {"items": ITEMS(3, 7, 3), "ours": ("text", 3)},
   {"items": [{"text": "baseline", "value": 71}, {"text": "prior best", "value": 84}, {"text": "this paper", "value": 89}],
    "ours": "this paper"}, "benchmark leaderboard results state of the art sota comparison research", (45, 50))

FAMILY_WORDS = {
    "system":"system design database server servers distributed cache api network scale scaling replication "
              "shard sharding queue kafka microservice microservices latency storage index transaction "
              "consensus cloud load web http dns tcp stream batch",
    "ml": "machine learning neural network deep model ai llm transformer gpt training embedding classification "
          "regression gradient diffusion attention token rag",
    "chart": "statistics data mean median mode distribution probability variance sample average percent survey "
             "regression correlation types",
    "data": "algorithm structure array list hash tree sort search stack queue",
    "dl": "deep learning neural network cnn rnn lstm transformer gan autoencoder backpropagation layers",
    "llm": "llm language model gpt claude token prompt fine tuning lora rlhf agent inference genai generative",
    "genai": "genai generative rag llm architecture gateway agent vector embedding system design",
    "k8s": "kubernetes k8s container docker pod cluster deployment devops cloud native helm",
    "ops": "mlops aiops llmops devops pipeline monitoring drift deployment evaluation ci cd production",
    "pattern": "design pattern patterns object oriented class gang four solid software architecture",
    "paper": "paper research arxiv study results benchmark ablation",
    "physics": "physics force motion energy electricity magnetism wave waves light optics heat gravity newton field "
               "current voltage circuit relativity momentum thermodynamics",
    "chem": "chemistry chemical element elements atom atoms molecule molecules reaction bond acid base periodic "
            "compound electron",
    "mind": "psychology brain mind behaviour behavior memory emotion cognitive bias habit learning motivation social "
            "personality neuroscience",
    "history": "history empire war ancient medieval dynasty kingdom revolution civilisation civilization century "
               "battle colonial",
    "maths": "maths math mathematics geometry algebra calculus trigonometry theorem proof number prime equation "
             "matrix",
}


# keys every diagram element already uses (position, colour, timing, motions): a technique field must not reuse one
# ---------------------------------------------------------------------------------------------------- JEE exam pictures (5)
_t("incline", "physics", "a block on a rough inclined plane: weight, normal and friction arrows appear, weight splits into "
   "components, then it slides or stays by the real law (angle in degrees, friction coefficient mu)",
   {"angle": ("num", 5, 60, 30), "mu": ("num", 0, 1.5, 0.2)}, {"angle": 30, "mu": 0.2},
   "free body diagram inclined plane friction normal force newton laws of motion block ramp slope components", (60, 70))
_t("pvcycle", "physics", "a gas taken round a cycle on a pressure-volume graph, each process traced (isothermal, adiabatic, "
   "isochoric), the enclosed area filling as the net work",
   {"cycle": ("choice", ["carnot", "otto"], "carnot")}, {"cycle": "carnot"},
   "thermodynamics heat engine carnot otto pv diagram isothermal adiabatic work efficiency gas", (60, 70))
_t("substitution", "chem", "a nucleophilic substitution with curly electron arrows: SN2 (backside attack, transition state, "
   "inversion) or SN1 (leaving group first, flat carbocation, attack on either face)",
   {"mech": ("choice", ["sn2", "sn1"], "sn2"), "nucleophile": ("text", 1), "leaving": ("text", 1)},
   {"mech": "sn2", "nucleophile": "OH⁻", "leaving": "Br"},
   "organic reaction mechanism sn1 sn2 nucleophile leaving group carbocation inversion haloalkane curly arrow", (70, 70))
_t("conic", "maths", "a conic section swept by its eccentricity from a circle to the asked curve (0 circle, below 1 ellipse, "
   "1 parabola, above 1 hyperbola) with focus, directrix and a moving point",
   {"ecc": ("num", 0, 2, 1)}, {"ecc": 1},
   "conic sections ellipse parabola hyperbola circle eccentricity focus directrix coordinate geometry locus", (55, 75))
_t("argand", "maths", "two complex numbers z = ar + ai i and w = br + bi i on the Argand plane: z turns by the angle of w and "
   "stretches by its length to land on the product",
   {"ar": ("num", -9, 9, 2), "ai": ("num", -9, 9, 1), "br": ("num", -9, 9, 0), "bi": ("num", -9, 9, 1)},
   {"ar": 2, "ai": 1, "br": 0, "bi": 1},
   "complex numbers argand plane multiplication rotation modulus argument iota polar form de moivre", (55, 75))

# ---------------------------------------------------------------------------------------------------- the 3D stage (1)
STAGE_ACTS = ["start", "cruise", "brake", "stop", "toss", "toss_window"]
_t("stage", "3d", "a 3D STORY acted out in a real world: a person standing in a bus with seated passengers on a moving street. "
   "Beats in order: start (bus pulls away, the body falls back), cruise, brake (the body lurches forward), stop, toss (a coin "
   "tossed inside the bus), toss_window (tossed out of the window). Give each beat \"when\": the narration word, copied exactly, on which it must happen. Use it for inertia, Newton's first law, relative motion "
   "and frames of reference; give it the whole canvas and at least 3 seconds a beat",
   {"beats": ("list", 1, 6, {"do": ("choice", STAGE_ACTS, "cruise"), "when": ("text", 1)}), "env": ("choice", ["city", "village", "highway"], "city"),
    "passengers": ("int", 0, 5, 4)},
   {"beats": [{"do": "start", "when": ""}, {"do": "toss", "when": ""}, {"do": "brake", "when": ""}], "env": "city", "passengers": 4},
   "inertia newton first law motion rest bus passenger brake accelerate coin toss relative motion frame of reference", (80, 80))

# ---------------------------------------------------------------------------------------------------- 3D stories (1)
PEOPLE = {"man": "m1", "woman": "f1", "man in shirt": "m2", "woman in jacket": "f2", "man in denim": "m3", "man in hoodie": "m6", "older man": "m7",
          "woman in t-shirt": "f5", "doctor": "m4", "chef": "f3", "footballer": "m5", "engineer": "f4",
          "prince": "m2", "king": "m7", "warrior": "m3", "sage": "m1", "princess": "f1", "queen": "f5"}
WEAR = ("prince", "king", "warrior", "sage", "princess", "queen")      # dressed for an old story: robes, crowns (stage/people.js)
PLAY_PLACES = ["park", "street", "classroom", "lab", "server room", "studio", "moon", "space", "kitchen", "living room", "workshop", "shop", "hospital",
               "mountain", "beach", "sports track", "forest", "palace", "battlefield"]
STAND = 0.8               # metres: small things stand on a plinth this high, as high as a table
PLAY_MOODS = ["day", "golden", "dusk", "night", "dawn", "neon", "overcast", "storm", "underwater", "candlelit"]       # the light of a story (video/src/stage/finish.js)
PLAY_FX = list(richwords.STORY)       # what fills its air, floor and sky, how it is lit and graded
OUTDOORS = ("park", "street", "mountain", "beach", "sports track", "forest", "battlefield")       # places.js: outdoor: true
PLAY_ACTS = {"person": ("walk", "run", "push", "throw", "toss", "drop", "lift", "give", "break", "write", "count", "point", "talk", "think", "cheer", "worry"),
             "thing": ("roll", "drop", "lift", "orbit", "spin", "grow", "shrink", "appear", "vanish", "glow", "join", "break"), "any": ("send",)}
_t("play", "3d", "a 3D STORY you write like a short film, for ANY topic: real people and objects in a real place act the idea out while "
   "the camera cuts between angles. You only say who does what; the physics is computed (weight, gravity, bounces, momentum, air). "
   "\"cast\": who and what is there: \"name\" = the label the viewer sees, \"is\" = a person or an object from the list, \"x\" (left to "
   "right) and \"z\" (towards the camera) in metres, things 1.5 or more apart, \"up\" = metres above the floor (it hangs there until an action "
   "moves it), \"kg\" = its mass, when the words call it heavy or light or give its weight (two things compared by weight need it; people lift up to 45 kg; above that a \"lift\" is a try that fails and it stays on the ground, except with \"power\" 10 for the hero of an old story). \"beats\", in order, 1-7, at least 2.5 seconds each: \"who\" does it, \"what\" thing they do it with, \"to\" whom or what (all cast "
   "names), \"with\" = a second one that does the same at the same moment (Asha drops the ball \"with\" the feather: one in each hand; the red car rolls \"with\" the blue car: a race), \"power\" = how hard, \"say\" = the caption, a full short sentence, \"when\" = the narration word, copied exactly, on which it happens. A PERSON can walk, run "
   "(to), push (what, to), throw (what, to), toss (what, up), drop (what), lift (what), break (what: it snaps in two in their hands), give (what, to: to a person, or put down on the scales or a table, or into a basket, cart, bucket, pot or cup: things only go INTO those; one that is in it from the start says so with \"in\"), "
   "write (what: a card: they walk up and write it, it appears as they write), count (what: a basket or cart, or one of a group of the same things: they point at each one in turn "
   "and each lights up as it is counted), point (to), talk (to), think, "
   "cheer, worry. A THING can roll (to), drop, lift, orbit (to), spin, grow, shrink, appear, vanish, glow, break (snaps in two), join (to: it glides over and stays beside it, or inside a basket, cart, bucket, pot or cup). \"color\" = its true colour when the words name one or it matters (dark chocolate \"dark brown\", a red lamp \"red\"). To show that something is "
   "empty or full use a basket, bucket, cart or pot you can see into, never a closed box. The costumes prince, king, warrior, sage, princess and queen are only for "
   "myths, epics and ancient history: anyone of the last 500 years (a scientist, a mathematician) is a man or a woman. A \"card\" is a 3D tile with its own name printed large on it: "
   "use it for units, symbols, numbers and words. Measuring tools read by themselves: the needle of the \"scales\" swings when something is put on them, the hands of a \"clock\" "
   "race when it spins, a \"thermometer\" and the needle of a \"meter\" (speed, current, pressure: you name it) rise when they grow and fall when they shrink, \"particles\" (a glass box of atoms or molecules, for gas, heat, pressure, anything too small to see) fly faster when they grow and slower when they shrink. A \"chart\" is a real bar chart standing in the room, for chances, shares, counts, totals and curves. Its \"bars\": 2 to 9 of {\"name\": what stands under the bar (\"0\", \"one head\"), \"value\": its true height}; chances are written as chances (0.25, 0.5, 0.25: they add up to 1), a cumulative chart climbs to 1; \"smooth\": true draws the curve through these heights with the area under it filled (a density, a trend: at least 5 points, a bell is low, high, low). It rises when it grows, so first the thing really happens (coins are tossed, pizzas are timed), then the chart grows. A \"lamp\" lights the room when it glows or when a battery or switch sends to it, along a real cable. Small things stand on a plinth by themselves. Anything can send (to): glowing packets "
   "fly from who to it, labelled \"what it sends\" by \"say\". Tell a small story a child could follow, with a cause and its effect: a "
   "queue of customers for a load balancer, two boxes pushed equally hard for mass, a sorting robot for a classifier. "
   "MAKE IT SPECTACULAR like the best frame of a great film, never a flat default. Think first as its cinematographer: what does the light do, what hangs in the "
   "air, what does the ground give back, what is the ONE thing people will remember of this picture? Then choose the words that build it. \"mood\" = the hour and its light, fitting the "
   "story's feeling (day only when nothing else fits; a late-night debugging story is night, a victory is golden, trouble is storm, the sea is underwater, old times are candlelit). "
   "\"fx\" = 4 to 7 words from at least three of these groups, each a real effect: " + richwords.story_menu() + ". The words must help each other: something that shines needs "
   "something that answers it (lanterns with reflections, god_rays with mist, a moon with puddles); one leading idea, the rest quiet; another story of the same video gets other words. "
   "Name real materials in the names of things (a worn oak table, a brass lamp, a glass flask, a wet stone floor), never a bare \"box\" when a better true object exists. It takes the whole "
   "canvas alone; best for a story, an analogy or an experiment",
   {"place": ("choice", PLAY_PLACES, "studio"), "arrows": ("bool", False), "rule": ("text", 12), "mood": ("choice", PLAY_MOODS, "day"), "fx": ("text", 14),
    "cast": ("list", 1, 7, {"name": ("text", 3), "is": ("choice", list(PEOPLE) + list(objects3d.PROPS), ""), "x": ("num", -6, 6, 0),
                            "z": ("num", -2.5, 2.5, 0), "up": ("num", 0, 4, 0), "in": ("text", 3), "kg": ("num", 0, 5000, 0), "color": ("text", 2), "bars": ("bars", 9), "smooth": ("bool", False)}),
    "beats": ("list", 1, 7, {"do": ("choice", [a for v in PLAY_ACTS.values() for a in v], "glow"), "who": ("text", 3), "what": ("text", 3),
                             "to": ("text", 3), "with": ("text", 3), "power": ("num", 0, 10, 0), "say": ("text", 9), "when": ("text", 1)})},
   {"place": "park", "arrows": True, "rule": "The same push moves a heavier thing less",
    "cast": [{"name": "Ravi", "is": "man", "x": -2.6}, {"name": "light box", "is": "box", "x": -1.2, "z": 0.9}, {"name": "heavy box", "is": "heavy box", "x": -1.2, "z": -0.9}],
    "beats": [{"do": "push", "who": "Ravi", "what": "light box", "power": 4, "say": "A light box speeds up fast"},
              {"do": "push", "who": "Ravi", "what": "heavy box", "power": 4, "say": "A heavy box barely moves"},
              {"do": "think", "who": "Ravi", "say": "Same push, more mass, less speed"}]},
   "story people person scene analogy experiment everyday example force mass acceleration newton momentum gravity fall throw push "
   "customer user client server request teamwork", (80, 80))


def as_written(el: dict) -> dict:
    """A play the way it was written (names, not numbers), with what was corrected since: captions, rule and the heights of a chart."""
    raw = json.loads(json.dumps(el["raw"]))
    if len(el["beats"]) == len(raw["beats"]):
        for b, now in zip(raw["beats"], el["beats"]):
            b["say"] = now.get("say", b.get("say", ""))
    raw["rule"] = el.get("rule", raw.get("rule", ""))
    for c, now in zip(raw["cast"], el["cast"]):
        if now.get("items"):
            c["bars"] = [{"name": x["text"], "value": x["value"]} for x in now["items"]]
    return raw


# objects that may carry another name: machines stand for parts of a system, a ball for any body, a card for any word
STANDS_FOR = {"beaker", "box", "heavy box", "card", "ball", "red ball", "blue ball", "bowling ball", "server", "database", "laptop", "phone", "robot", "cloud", "meter", "particles",
              "weight", "earth", "moon", "sun", "galaxy", "atom", "cell", "germ", "sack", "flask", "letter", "money", "motor", "wire", "salt crystal", "jar of marbles", "cup", "pot", "pill",
              "bow", "sword", "throne", "crown", "chariot", "arrow", "chest", "chart"}
ALSO = {"table": ("counter", "desk", "bench"), "clock": ("timer", "watch", "alarm"), "scales": ("scale",), "book": ("clipboard", "notebook", "diary", "ledger", "recipe", "menu"),
        "bread": ("loaf", "bun", "roll", "sandwich"), "coin": ("penny", "rupee"), "die": ("dice",), "jar of marbles": ("jar", "marble"),
        "basket": ("box", "bin", "hamper", "container"), "bucket": ("pail", "bin", "container"), "cart": ("trolley",)}      # other everyday names of the same object
BOXES = re.compile(r"\bset\b|cache|contain|storage|drawer|basket|\bbin\b|\btray|box|pizza|crate|parcel|packag|packet|carton|gift|load|luggage|block|cargo|goods|deliver|order")


def true_name(name: str, is_: str) -> bool:
    """Is `name` what the object `is_` may be called (a box called \"volcano\" is not)?"""
    return is_ in STANDS_FOR or is_ not in objects3d.PROPS or any(w in name for w in (*is_.split(), *ALSO.get(is_, ())))


LABELLED = {"bottle", "basket", "bucket", "jar", "mug", "vase", "bowl", "tray", "bin", "lamp", "cart", "pot", "cup", "flask", "beaker"}      # holders and fixtures a label may name


def label_untrue_names(play: dict) -> int:
    """A bottle called "honey" or a basket called "Set A" is a bottle OF honey, a basket LABELLED Set A: the object's own word is added to its name
    ("honey bottle", "Set A basket") everywhere it is mentioned, instead of refusing a whole story over a label. Returns how many were put right."""
    names = {}
    for c in play.get("cast") or []:
        name, is_ = str(c.get("name", "")).strip(), str(c.get("is", "")).lower()
        if name and is_ in LABELLED and not true_name(name.lower(), is_):
            names[name] = f"{name} {is_}"
    for old, new in names.items():
        for c in play["cast"]:
            for k in ("name", "in"):
                if c.get(k) == old:
                    c[k] = new
        for b in play.get("beats") or []:
            for k in ("who", "what", "to", "with"):
                if b.get(k) == old:
                    b[k] = new
    return len(names)


NEW_PLACES = ("street", "classroom", "lab", "server room", "kitchen", "living room", "workshop", "shop", "hospital", "sports track", "moon", "space")      # no robes and crowns here
COLORS = {"red": "#b3261e", "dark red": "#6e1414", "blue": "#1f4fa3", "dark blue": "#16305f", "light blue": "#7fb2e5", "green": "#2e7d3a", "dark green": "#1d4a26",
          "light green": "#8cc68a", "yellow": "#e3b51c", "orange": "#e07a1f", "purple": "#6c3fa0", "violet": "#7b4fc4", "pink": "#e58fb0", "white": "#f1efe9",
          "black": "#1c1d20", "grey": "#8a8d91", "gray": "#8a8d91", "silver": "#c0c4c8", "gold": "#d4a52c", "brown": "#7a4a26", "dark brown": "#3e2514",
          "light brown": "#b07a4a", "cream": "#efe3c4", "beige": "#d8c7a3", "milk": "#f3efe4", "chocolate": "#4a2c18", "dark chocolate": "#2f1b0f", "milk chocolate": "#7b4a2a"}
NATURAL = {"steel", "aluminium", "chrome", "cast iron", "titanium", "brass", "copper", "gold", "glass", "water", "fire", "plasma", "light", "rubber",
           "black plastic", "concrete", "stone", "soil"}      # what keeps its own look when a thing is given a colour
_human = lambda n: " ".join(re.sub(r"(?<=[a-z]{2})(?=[A-Z][a-z]|[A-Z]$)|_", " ", str(n)).split())      # noqa: E731    "RosterCard" -> "Roster Card"
BY_HAND = {"join": "give", "drop": "drop", "lift": "lift"}      # what a thing would do by itself, and what a person does with it instead
REACH_UP, CARRY_KG = 1.2, 20


def _by_hand(b: dict, cast: List[dict], done: List[dict], place: str) -> None:
    """A thing told to move by itself ("the apple joins the basket") is moved by a person in the scene: picked up, carried, put there or
    let go. Things gliding about on their own while people stand by looked lifeless (the owner, 2026-12-27). Cards, things that float,
    hang out of reach or are too heavy to carry, and anything in space keep moving by themselves; a card joining a thing is carried there."""
    it = cast[b["who"]] if b["who"] >= 0 else None
    to = cast[b["to"]] if b["to"] >= 0 else None
    hands = [k for k, c in enumerate(cast) if c.get("person")]
    card = it and it["is"] == "card" and b["do"] == "join"           # a word card is carried over and hung by the thing it names
    if (not it or it.get("person") or b["do"] not in BY_HAND or b["what"] >= 0 or not hands or place == "space" or (it.get("floats") and not card)
            or (it.get("y", 0) > REACH_UP and not card) or it.get("mass", 1) > CARRY_KG or (to and (to.get("person") or to["is"] == "card" or to.get("y", 0) > REACH_UP))):
        return
    last = next((x["who"] for x in reversed(done) if x["who"] in hands), None)      # whoever acted last carries on, else whoever stands nearest
    by = last if last is not None else min(hands, key=lambda k: math.hypot(cast[k]["x"] - it["x"], cast[k].get("z", 0) - it.get("z", 0)))
    b["who"], b["what"], b["do"] = by, b["who"], BY_HAND[b["do"]]


def _play(el: dict, why: List[str]) -> bool:
    """A 3D story made playable: names turned into cast numbers, every prop given its parts, weight and bounce, and a beat
    whose actor or action cannot work left out (with the reason)."""
    label_untrue_names(el)
    el["raw"] = json.loads(json.dumps({k: el[k] for k in ("place", "arrows", "rule", "cast", "beats")}))       # as written: what the reviewer reads
    el["fx"] = richwords.story(el.get("fx", ""), el.get("place") in OUTDOORS)      # words become the effects the renderer knows
    for c, was in zip(el["cast"], el["raw"]["cast"]):
        c["items"] = [{"text": b["name"], "value": b["value"]} for b in c["bars"]] if c["is"] == "chart" else []
        if c["is"] == "chart" and (len(c["items"]) < 2 or min(b["value"] for b in c["bars"]) < 0 or max(b["value"] for b in c["bars"]) <= 0):
            why.append(f'play: the chart "{c["name"]}" needs "bars": [{{"name": "0", "value": 0.25}}, ...], 2 to 9 of them, one for every outcome, none below 0')
            return True
        c["curve"] = bool(c["smooth"]) and len(c["items"]) > 2
        for k in ("bars", "smooth"):
            c.pop(k)
            if c["is"] != "chart":
                was.pop(k)
        if not was.get("color"):
            was.pop("color", None)
        if not c["items"]:
            c.pop("items")
            c.pop("curve")
    bare = lambda n: re.sub(r"^(?:card|label|sign|tag)\s+(?=\S)|\s+(?:card|label|sign|tag)$", "", n, flags=re.I)          # noqa: E731    a "kg card" and a "Card null" have "kg" and "null" printed on them
    for c in el["cast"]:                                      # a name as the viewer reads it: "RosterCard" is "Roster Card"
        c["name"], c["in"] = _human(c["name"]), _human(c.get("in", ""))
    for b in el["beats"]:
        b.update({k: _human(b[k]) for k in ("who", "what", "to", "with")})
    cards = {c["name"].lower() for c in el["cast"] if c["is"] == "card"}
    for c in el["cast"]:
        c["name"] = bare(c["name"]) if c["is"] == "card" else c["name"]
    for b in el["beats"]:
        b.update({k: bare(b[k]) for k in ("who", "what", "to", "with") if b[k].lower() in cards})
    cast, names = el["cast"], [c["name"].lower() for c in el["cast"]]
    if len(set(names)) < len(names) or not all(names):
        why.append("play: every cast member needs its own name")
        return True
    if any(not c["is"] for c in cast):
        why.append("play: not on the list of people and objects: " + ", ".join(c["name"] for c in cast if not c["is"]) + "; choose one that is, or leave it out")
        return True
    for c in cast:                                            # a box called "basket" is the basket
        named = next((w for w in (c["name"].lower(), c["name"].lower().split()[-1]) if w in objects3d.PROPS and w != "card"), None)
        if named and named not in c["is"] and c["is"] in STANDS_FOR and c["is"] not in ("card", "chart") and not objects3d.PROPS[c["is"]].get("gauge"):
            c["is"] = named
    wrong = [c for c in cast if c["is"] in objects3d.PROPS and (not true_name(c["name"].lower(), c["is"]) or c["is"] in ("box", "heavy box") and not BOXES.search(c["name"].lower()))]
    if wrong:                                                 # the viewer sees what it is, and reads what it is called: they must agree
        why.append("play: a thing is only what it is called: " + ", ".join(f'"{c["name"]}" cannot be a {c["is"]}' for c in wrong) + "; put its true name in, take the true object from the list, or choose another example")
        return True
    old = el["place"] not in NEW_PLACES and all(c["is"] in WEAR for c in cast if c["is"] in PEOPLE)      # robes and crowns only in an old story, all in costume
    for c in cast:
        prop = objects3d.PROPS.get(c["is"])
        c["y"] = c.pop("up")
        if not prop:
            c.pop("kg", 0)
            c.pop("color", "")
            c.update(person=PEOPLE[c["is"]], tall=1.75, wide=0.25, mass=70, y=0, **({"wear": c["is"]} if c["is"] in WEAR and old else {}))
            continue
        model = {"type": "model3d"}
        fill(model, {"parts": prop["parts"](), "view": "still"}, "", lambda *a: True, [])
        kg, tint = c.pop("kg", 0), str(c.pop("color", "") or "").strip().lower()
        tint = "" if c["is"] in ("card", "chart") else tint if re.fullmatch(r"#[0-9a-f]{6}", tint) else COLORS.get(tint, "")      # dark chocolate is dark brown
        c.update({k: v for k, v in prop.items() if k != "parts"}, **({"mass": kg} if kg else {}), **({"color": tint} if tint else {}),
                 parts=[{**p, "label": "", "on": "", **({"tint": tint} if tint and p.get("material") not in NATURAL else {})} for p in model["parts"]])
    find = lambda n: names.index(n.lower()) if n.lower() in names else -1          # noqa: E731
    beats = []
    for b in el["beats"]:
        named = [b["who"], b["what"], b["to"]]
        b["who"], b["what"], b["to"], b["with"] = map(find, named + [b["with"]])
        machine = b["who"] >= 0 and not cast[b["who"]].get("person") and b["what"] >= 0 and b["do"] != "send"
        if machine:
            b["who"], b["what"] = b["what"], -1           # "the robot lifts the apple": a thing has no hands, the apple rises
        if b["to"] in (b["who"], b["what"]):              # thrown "to" itself: simply thrown
            b["to"] = -1
        if not machine:                                   # what a machine does stays the machine's
            _by_hand(b, cast, beats, el["place"])
        if b["do"] == "push" and b["what"] >= 0 and cast[b["what"]].get("wired"):      # a switch is pressed, not shoved along the floor
            b["do"], b["to"], b["what"] = "point", b["what"], -1
        if b["do"] == "drop" and b["what"] >= 0 and b["to"] >= 0:      # "drops the salt on the scales": put there, not let go beside it
            b["do"] = "give"
        who = cast[b["who"]] if b["who"] >= 0 else None
        kind = "person" if who and who.get("person") else "thing"
        thing = b["what"] >= 0 and not cast[b["what"]].get("person")
        if kind == "person" and b["do"] in PLAY_ACTS["thing"] and b["do"] not in PLAY_ACTS["person"]:      # nobody glows: they show it
            b["do"] = "point" if b["to"] >= 0 or b["what"] >= 0 else "talk"
        if kind == "person" and b["do"] == "point" and b["to"] < 0:
            b["to"], b["what"] = b["what"], -1
        if not who:
            why.append(f'play: "{named[0]}" is not in the cast')
        elif b["do"] not in PLAY_ACTS[kind] + PLAY_ACTS["any"]:
            why.append(f'play: a {kind} cannot "{b["do"]}"')
        elif kind == "person" and b["do"] in ("push", "throw", "toss", "drop", "lift", "give", "break", "write", "count") and not thing:
            why.append(f'play: "{b["do"]}" needs "what": a thing in the cast')
        elif b["do"] in ("give", "join", "drop") and b["to"] >= 0 and cast[b["to"]]["is"] == "card" and not cast[b["what"] if b["what"] >= 0 else b["who"]]["is"] == "card":
            why.append(f'play: a card hangs in the air: "{named[1] or named[0]}" cannot be put on "{named[2]}"; put it on a table or in a basket, and let the card only name it')
        elif b["do"] in ("send", "orbit", "give", "join") and (b["to"] < 0 or b["to"] == b["who"]):
            why.append(f'play: "{b["do"]}" needs "to": another member of the cast')
        else:
            pair = cast[b["with"]] if b["with"] >= 0 and b["with"] not in (b["who"], b["what"], b["to"]) else None      # a thing beside a thing, a person beside a person
            if not pair or bool(pair.get("person")) != (kind == "person" and b["what"] < 0) or (kind == "person" and b["what"] >= 0 and b["do"] != "drop"):
                b["with"] = -1
            beats.append(b)
    el["beats"] = beats
    for c in cast:                                            # what lies in the basket from the start
        k = find(c.pop("in", ""))
        c["in"] = k if k >= 0 and cast[k].get("holds") and not c.get("person") and not cast[k] is c else -1
    span = [c["x"] for c in cast if c["is"] != "card"] or [0]
    for i, c in enumerate(cast):                              # word cards hang behind and above the actors, never over a face, never off to one side
        if c["is"] == "card":
            written = any(b["do"] == "write" and b["what"] == i for b in beats)      # a card being written hangs where a hand writes
            c["y"], c["z"] = (1.05 if written else max(c["y"], 1.95)), -1.4
            c["x"] = min(max(c["x"], min(span) - 0.8), max(span) + 0.8)
    for i, c in enumerate(cast):                              # nothing hangs in the air that would not in life
        if c.get("person") or c.get("floats") or c["in"] >= 0 or el["place"] == "space":
            continue
        alone = [b["do"] for b in beats if (b["who"] == i or b["with"] == i and b["what"] < 0) and b["do"] in ("roll", "drop", "lift", "orbit", "join", "break")]
        pushed = any(b["do"] == "push" and b["what"] == i for b in beats)
        table = any(o.get("flat") and o is not c and math.hypot(o["x"] - c["x"], o["z"] - c["z"]) < 0.8 for o in cast)
        if not alone or (c["y"] <= 0 and alone == ["lift"]):
            c["stand"] = c["tall"] <= 0.9 and c["mass"] <= 5 and not table and not pushed
            c["y"] = STAND if c["stand"] else 0
    return not beats


RESERVED = {"type", "id", "x", "y", "w", "h", "r", "color", "on", "anim", "at", "size", "points", "move", "glow",
            "hide", "mark", "fit", "click", "show"}
_clash = {f"{n}.{f}" for n, t in TECH.items() for f in t["fields"] if f in RESERVED}
assert not _clash, f"technique fields reuse reserved keys: {_clash}"


# words too common to say what a video is about (they pulled database pictures into "Types of data")
GENERIC = {"data", "type", "types", "system", "systems", "design", "designs", "pattern", "patterns", "model", "models",
           "what", "how", "why", "approach", "problem", "need", "needs", "all", "you", "your", "the", "and", "for",
           "with", "explained", "introduction", "intro", "basics", "part", "guide", "using", "use", "work", "works",
           "about", "into", "from", "this", "that", "is", "are", "a", "an", "of", "in", "on", "to", "vs", "versus"}
# two-word subjects -> the family they name
PHRASES = {("system", "design"): "system", ("design", "pattern"): "pattern", ("design", "patterns"): "pattern",
           ("research", "paper"): "paper", ("research", "papers"): "paper", ("machine", "learning"): "ml",
           ("deep", "learning"): "dl", ("data", "structure"): "data", ("data", "structures"): "data",
           ("neural", "network"): "dl", ("language", "model"): "llm", ("language", "models"): "llm",
           ("world", "war"): "history", ("social", "psychology"): "mind", ("linear", "algebra"): "maths",
           ("number", "theory"): "maths"}


def _stem(w: str) -> str:
    """sharding -> shard, quorums -> quorum, caches -> cache; short words stay as they are (mode is not model)."""
    if len(w) <= 4:
        return w
    for end in ("ings", "ing", "ers", "er", "ies", "es", "ed", "s"):
        if w.endswith(end) and len(w) - len(end) >= 4:
            return w[: -len(end)] + ("y" if end == "ies" else "")
    return w


def _clean_num(v) -> Optional[float]:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and abs(x) != float("inf") else None


def _show(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else f"{x:g}"


def _field(kind: tuple, v, allowed: str, verified: Callable[[str, str], bool], why: List[str], name: str):
    k = kind[0]
    if k == "text":
        t = " ".join(str(v or "").split()[:kind[1]])[:80]
        if t and not verified(t, allowed):
            why.append(f'"{name}" text "{t[:30]}" has a number the narration never says; left out')
            return ""
        return t
    if k == "texts":
        out = []
        for x in (v if isinstance(v, list) else [])[:kind[3]]:
            t = " ".join(str(x if isinstance(x, (str, int, float)) else "").split()[:kind[1]])[:60]
            if t and verified(t, allowed):
                out.append(t)
        return out
    if k == "num":
        x = _clean_num(v)
        return kind[3] if x is None else round(min(kind[2], max(kind[1], x)), 4)
    if k == "int":
        x = _clean_num(v)
        return kind[3] if x is None else int(min(kind[2], max(kind[1], round(x))))
    if k == "choice":
        return v if v in kind[1] else kind[2]
    if k == "bool":
        return bool(v) if v is not None else kind[1]
    if k == "bars":
        rows = list(v.items()) if isinstance(v, dict) else v if isinstance(v, list) else []
        out = []
        for r in rows[:kind[1]]:
            if isinstance(r, dict):
                r = (next((r[n] for n in ("name", "text", "label") if r.get(n) is not None), ""), next((r[n] for n in ("value", "height") if r.get(n) is not None), None))
            if isinstance(r, (list, tuple)) and len(r) == 2 and _clean_num(r[1]) is not None and str(r[0]).strip():
                out.append({"name": " ".join(str(r[0]).split()[:3])[:24], "value": _clean_num(r[1])})
        return out
    if k == "nums":
        out = [x for x in (_clean_num(y) for y in (v if isinstance(v, list) else [])[:kind[2]]) if x is not None]
        return out
    if k == "icon":
        return graphics.icon(v or "")
    raise ValueError(k)


def _numbers_spoken(values: List[float], allowed: str, verified: Callable[[str, str], bool]) -> bool:
    return bool(values) and all(verified(_show(x), allowed) for x in values)


def fill(el: dict, e: dict, allowed: str, verified: Callable[[str, str], bool], why: List[str]) -> bool:
    """Copy the technique's own fields from the model's element e into el, cleaned; True when it cannot be drawn
    (the reason goes to why). Numbers are shown on screen (el["show"]) only when every one is spoken."""
    spec = TECH[el["type"]]
    shown: List[float] = []
    lists: Dict[str, list] = {}
    refs: List[tuple] = []
    for name, kind in spec["fields"].items():
        v = e.get(name)
        if kind[0] == "list":
            out = []
            for item in (v if isinstance(v, list) else [])[:kind[2]]:
                if isinstance(item, (list, tuple)) and len(item) >= 2 and "text" in kind[3] and "value" in kind[3]:
                    item = {"text": item[0], "value": item[1]}
                if not isinstance(item, dict):
                    continue
                rec, ok = {}, True
                for sub, sk in kind[3].items():
                    if sk[0] == "ref":
                        rec[sub] = item.get(sub)
                        refs.append((name, rec, sub, sk[1]))
                        continue
                    rec[sub] = _field(sk, item.get(sub), allowed, verified, why, f"{name}.{sub}")
                    if sk[0] == "num" and _clean_num(item.get(sub)) is not None:
                        shown.append(rec[sub])
                    if sk[0] == "nums":
                        shown.extend(rec[sub])
                    if sk[0] == "text" and sub == "text" and not rec[sub]:
                        ok = False
                    if sk[0] == "texts" and len(rec[sub]) < sk[2]:
                        ok = False
                if ok:
                    out.append(rec)
            lists[name] = out
            el[name] = out
            if len(out) < kind[1]:
                why.append(f'{el["type"]} needs at least {kind[1]} "{name}" (got {len(out)} usable)')
                return True
            continue
        val = _field(kind, v, allowed, verified, why, name)
        el[name] = val
        if kind[0] == "texts":
            lists[name] = val
            if len(val) < kind[2]:
                why.append(f'{el["type"]} needs at least {kind[2]} "{name}" (got {len(val)} usable)')
                return True
        if kind[0] == "nums":
            shown.extend(val)
            if len(val) < kind[1]:
                why.append(f'{el["type"]} needs at least {kind[1]} numbers in "{name}"')
                return True
        if kind[0] == "text" and len(kind) > 2 and kind[2] and not val:
            why.append(f'{el["type"]} needs "{name}"')
            return True
    # references to another list's entries: an index, or the entry's own text
    for name, rec, sub, target in refs:
        pool = lists.get(target) or []
        names = [str(x.get("text", "") if isinstance(x, dict) else x).lower() for x in pool]
        raw = rec.get(sub)
        idx = int(raw) if isinstance(raw, (int, float)) and not isinstance(raw, bool) else (
            names.index(str(raw).lower()) if str(raw).lower() in names else -1)
        rec[sub] = idx if 0 <= idx < len(pool) else -1
    for name, kind in spec["fields"].items():
        if kind[0] == "list" and any(sk[0] == "ref" for sk in kind[3].values()):
            el[name] = [r for r in el[name] if all(r[s] >= 0 for s, sk in kind[3].items() if sk[0] == "ref")]
            if len(el[name]) < kind[1]:
                why.append(f'{el["type"]} "{name}" must point at entries that exist (by index or by their text)')
                return True
    el["show"] = _numbers_spoken(shown, allowed, verified)
    el["text"] = el.get("text") if isinstance(el.get("text"), str) else ""
    return _special(el, why)


def _brain_part(name: str) -> Optional[str]:
    """frontal lobe / Broca's area / the hippocampus -> the part's key in BRAIN_PARTS, or None."""
    words = re.sub(r"[^a-z ]", "", str(name).lower().replace("'s", "")).split()
    words = [w for w in words if w not in ("the", "lobe", "lobes", "area", "cortex", "region", "primary", "brain")]
    key = " ".join(words)
    alias = {"premotor": "motor", "somatosensory": "sensory", "pfc": "prefrontal", "brain stem": "brainstem",
             "medulla": "brainstem", "pons": "brainstem", "hippocampi": "hippocampus", "amygdalae": "amygdala"}
    key = alias.get(key, key)
    return key if key in BRAIN_PARTS else None


# old region names -> the countries that cover them today (for the empire map)
HISTORIC_REGIONS = {
    "gaul": ["France", "Belgium"], "hispania": ["Spain", "Portugal"], "iberia": ["Spain", "Portugal"],
    "britannia": ["United Kingdom"], "persia": ["Iran"], "mesopotamia": ["Iraq", "Syria"], "anatolia": ["Turkey"],
    "asia minor": ["Turkey"], "levant": ["Israel", "Lebanon", "Syria", "Jordan", "Palestine"], "dacia": ["Romania"],
    "macedon": ["Macedonia", "Greece"], "macedonia": ["Macedonia"], "bohemia": ["Czechia"], "prussia": ["Germany", "Poland"],
    "ceylon": ["Sri Lanka"], "burma": ["Myanmar"], "siam": ["Thailand"], "abyssinia": ["Ethiopia"], "holland": ["Netherlands"],
    "bengal": ["Bangladesh", "India"], "punjab": ["Pakistan", "India"], "korea": ["South Korea", "North Korea"],
    "soviet union": ["Russia", "Ukraine", "Belarus", "Kazakhstan", "Uzbekistan", "Georgia", "Armenia", "Azerbaijan", "Lithuania",
                     "Latvia", "Estonia", "Moldova", "Kyrgyzstan", "Tajikistan", "Turkmenistan"],
    "ussr": ["Russia", "Ukraine", "Belarus", "Kazakhstan", "Uzbekistan", "Georgia", "Armenia", "Azerbaijan", "Lithuania",
             "Latvia", "Estonia", "Moldova", "Kyrgyzstan", "Tajikistan", "Turkmenistan"],
    "yugoslavia": ["Serbia", "Croatia", "Slovenia", "Bosnia and Herz.", "Montenegro", "Macedonia", "Kosovo"],
    "czechoslovakia": ["Czechia", "Slovakia"], "rhodesia": ["Zimbabwe"], "zaire": ["Dem. Rep. Congo"],
}


def _countries(name: str) -> List[str]:
    """A country (or an old region) as today's country names on the map; [] when unknown."""
    from . import video
    names = getattr(_countries, "names", None)
    if names is None:
        names = _countries.names = video.country_names()
    key = " ".join(str(name).lower().replace("the ", "").split())
    if key in HISTORIC_REGIONS:
        return [n for n in HISTORIC_REGIONS[key] if n.lower() in names] if names else HISTORIC_REGIONS[key]
    hit = names.get(key) or names.get(video.COUNTRY_ALIASES.get(key, "").lower())
    return [hit] if hit else []


def _strategy(name: str) -> Optional[str]:
    key = " ".join(re.sub(r"[^a-z0-9 ]", " ", str(name).lower().replace("-", " ")).split())
    alias = {"tft": "tit for tat", "always cheat": "always defect", "always share": "always cooperate", "alld": "always defect",
             "allc": "always cooperate", "grim trigger": "grudger", "grim": "grudger", "win stay lose shift": "pavlov",
             "tf2t": "tit for two tats", "suspicious tft": "suspicious tit for tat", "random player": "random"}
    key = alias.get(key, key)
    return key if key in IPD_STRATEGIES else None


def _special(el: dict, why: List[str]) -> bool:
    """Checks one technique needs beyond its field kinds."""
    t = el["type"]
    if t == "radar":
        n = len(el["axes"])
        el["a"] = (el["a"] + [0] * n)[:n]
        el["b"] = (el["b"] + [0] * n)[:n] if el["b"] else []
    if t == "heatmap":
        need = len(el["rows"]) * len(el["cols"])
        if len(el["values"]) < need:
            el["values"] = (el["values"] * (need // max(1, len(el["values"])) + 1))[:need]
        el["values"] = el["values"][:need]
    if t == "butterfly":
        n = len(el["rows"])
        if len(el["left"]) < n or len(el["right"]) < n:
            why.append("butterfly needs a left and a right number for every row")
            return True
        el["left"], el["right"] = el["left"][:n], el["right"][:n]
    if t in ("area", "bump"):
        n = min(len(s["values"]) for s in el["series"])
        if n < 3:
            why.append(f"{t} needs at least 3 values in every series")
            return True
        for s in el["series"]:
            s["values"] = s["values"][:n]
    if t == "numberline" and el["hi"] <= el["lo"]:
        el["lo"], el["hi"] = min(el["values"]), max(el["values"])
        if el["hi"] <= el["lo"]:
            el["hi"] = el["lo"] + 1
    if t == "globe":
        el["geo"] = places.resolve(el["places"])
        if len(el["geo"]) < 2:
            why.append("globe needs at least 2 places it knows (big cities or cloud regions such as us-east)")
            return True
    if t == "efield":
        el["charges"] = [c for c in el["charges"] if abs(c["q"]) >= 0.2]
        if not el["charges"]:
            why.append("efield needs at least one charge that is not zero")
            return True
    if t == "ecircuit":
        el["resistors"] = [round(min(10000, max(0.5, r)), 2) for r in el["resistors"][:3]]
        if not el["resistors"]:
            why.append("ecircuit needs 1-3 resistors (ohms)")
            return True
    if t == "projectile":
        el["angles"] = sorted({int(min(85, max(5, a))) for a in el["angles"]})[:4]
        if not el["angles"]:
            why.append("projectile needs 1-4 launch angles in degrees")
            return True
    if t == "heat":
        el["materials"] = [m.lower() for m in el["materials"] if m.lower() in HEAT_MATERIALS]
        if not el["materials"]:
            why.append(f"heat needs materials it knows ({', '.join(HEAT_MATERIALS)})")
            return True
    if t == "periodic":
        from . import chem
        el["table"] = chem.table()
        found = [chem.element(f) for f in el["focus"]]
        el["focus"] = [f["sym"] for f in found if f]
        if not el["table"]:
            why.append("periodic needs RDKit for the element data")
            return True
    if t in ("atom", "bond"):
        from . import chem
        names = [el["element"]] if t == "atom" else [el["a"]] + ([el["b"]] if el["kind"] != "metallic" else [])
        found = [chem.element(n) for n in names]
        if not all(found):
            why.append(f'{t}: "{", ".join(n for n, f in zip(names, found) if not f)}" is not an element it knows')
            return True
        if t == "atom":
            el["el"] = found[0]
        else:
            el["a"], el["b"] = found[0], found[-1]
            metal = lambda f: f["kind"] in ("alkali metal", "alkaline earth", "transition metal", "post-transition metal", "lanthanide", "actinide")  # noqa: E731
            if el["kind"] == "ionic" and not (metal(found[0]) and not metal(found[1]) and found[0]["valence"] <= 3 and 5 <= found[1]["valence"] <= 7):
                why.append("ionic bond needs a main-group metal a (like sodium, magnesium) and a nonmetal b (like chlorine, oxygen)")
                return True
            if el["kind"] == "covalent" and (metal(found[0]) or metal(found[1]) or found[0]["kind"] == "noble gas" or found[1]["kind"] == "noble gas"):
                why.append("covalent bond needs two nonmetals (like hydrogen, oxygen, nitrogen, chlorine, carbon)")
                return True
            if el["kind"] == "metallic" and not metal(found[0]):
                why.append("metallic bond needs a metal a")
                return True
    if t == "orbital":
        el["orbitals"] = [o.lower() for o in el["orbitals"] if o.lower() in ("1s", "2s", "2p", "3s", "3p", "3d")]
        if not el["orbitals"]:
            why.append("orbital needs some of 1s, 2s, 2p, 3s, 3p, 3d")
            return True
    if t == "reaction":
        from . import chem
        el["eq"] = chem.balance(el["equation"])
        if not el["eq"]:
            why.append(f'reaction "{el["equation"]}" cannot be balanced; write formulas like CH4 + O2 -> CO2 + H2O')
            return True
        # too many atoms to fly one by one: the balanced equation with its atom count instead
        el["big"] = sum(c * sum(a.values()) for c, _, a in el["eq"]["left"]) > 60
    if t == "molecule3d":
        from . import chem
        el["mol3d"] = chem.embed3d(el["name"])
        if not el["mol3d"]:
            why.append(f'molecule3d "{el["name"]}" is not one it can build (common molecules like water, methane, ethanol, benzene)')
            return True
    if t == "brain":
        el["regions"] = list(dict.fromkeys(p for p in (_brain_part(r) for r in el["regions"]) if p))
        if not el["regions"]:
            why.append("brain needs parts it knows: " + ", ".join(BRAIN_PARTS))
            return True
    if t == "dilemma":
        el["strategies"] = list(dict.fromkeys(s for s in (_strategy(x) for x in el["strategies"]) if s))
        if len(el["strategies"]) < 3:
            why.append("dilemma needs 3 or more strategies it can play: " + ", ".join(IPD_STRATEGIES))
            return True
    if t == "empire":
        for s in el["stages"]:
            s["countries"] = list(dict.fromkeys(c for x in s["countries"] for c in _countries(x)))
        el["stages"] = [s for s in el["stages"] if s["countries"]]
        if len(el["stages"]) < 2:
            why.append("empire needs 2 or more stages, each with today's countries it covered (English names)")
            return True
    if t == "campaign":
        for s in el["stops"]:
            key = re.sub(r"^(the )?(battle|siege|sack|fall) of ", "", s["text"].lower().strip())
            at = places.lookup(key)
            s["geo"] = list(at) if at else None
            land = [] if at else _countries(key)
            s["country"] = land[0] if len(land) == 1 else None          # a country: its middle, worked out on the map
        el["stops"] = [s for s in el["stops"] if s["geo"] or s["country"]]
        if len(el["stops"]) < 2:
            why.append("campaign needs 2 or more places it knows (big cities, ports, famous battlefields, ancient cities or countries)")
            return True
    if t == "eras":
        el["eras"] = [x for x in el["eras"] if x["start"] is not None and x["end"] is not None and x["end"] > x["start"]]
        el["events"] = [x for x in el["events"] if x["year"] is not None]
        lanes = list(dict.fromkeys(x["lane"] for x in el["eras"]))[:4]
        el["eras"] = [x for x in el["eras"] if x["lane"] in lanes]
        if not el["eras"]:
            why.append("eras needs periods with a start year before their end year")
            return True
    if t == "lineage":
        ppl = list({p["text"].strip().lower(): p for p in el["people"] if p["text"].strip()}.values())   # one box per name
        at = {p["text"].strip().lower(): i for i, p in enumerate(ppl)}
        for i, p in enumerate(ppl):
            j = at.get(p["parent"].strip().lower(), -1)
            p["parent"] = j if j != i else -1
        for i, p in enumerate(ppl):                         # a loop in the parents (A of B, B of A): cut it at its first
            seen, j = {i}, p["parent"]
            while j >= 0 and j not in seen:
                seen.add(j)
                j = ppl[j]["parent"]
            if j >= 0:
                p["parent"] = -1
        el["people"], el["focus"] = ppl, at.get(el["focus"].strip().lower(), -1)
        if len(ppl) < 2:
            why.append("lineage needs 2 or more people, each with their parent's name (empty for the first)")
            return True
    if t == "collision" and el["v1"] <= el["v2"]:
        why.append("collision needs cart 1 (on the left) moving right faster than cart 2, or they never meet")
        return True
    if t == "calculus":
        from . import mathexpr
        expr = (el["expr"] or "x^2").replace("**", "^")
        lo, hi = el["lo"], el["hi"]
        try:
            f = mathexpr.compile_expr(expr)
        except ValueError:
            f = None
        if (f is None or re.search(r"(?<![a-z])a(?![a-z])", expr.lower()) or not lo < hi
                or mathexpr.finite_share(f, lo, hi, [1.0]) < 1):
            why.append(f'calculus needs a curve in x that is finite from lo to hi (got "{expr}" on {lo}..{hi})')
            return True
        el["expr"], el["x0"] = expr, min(hi, max(lo, el["x0"]))
    if t == "forgetting":
        el["reviews"] = sorted({r for r in el["reviews"] if 0 < r < el["days"]})
    if t == "conditioning":
        neutral = graphics.icon("")
        for k, d in (("cue_icon", "bell"), ("reward_icon", "bone"), ("subject_icon", "dog")):
            if el[k] == neutral:
                el[k] = d
        el["cue"], el["reward"] = el["cue"] or "bell", el["reward"] or "food"
    if t == "molecule":
        from . import chem
        el["mol"] = chem.layout(el["name"])
        if not el["mol"]:
            why.append(f'molecule "{el["name"]}" is not one it can draw (common molecules like water, ethanol, benzene, glucose, caffeine)')
            return True
    if t == "llmreal":
        from . import llmprobe
        data = llmprobe.probe(el["text"]) if 3 <= len(el["text"].split()) <= 12 else None
        if not data:
            why.append("llmreal needs a sentence of 3 to 12 words and a machine that can run the small model; draw the idea another way")
            return True
        el.update(tokens=data["tokens"], attn=data["attn"], next=data["next"], layer=data["layer"], head=data["head"])
    if t == "qubit":
        el["gates"] = [g.strip().upper() for g in el["gates"] if g.strip().upper() in ("H", "X", "Y", "Z", "S", "T")]
        if not el["gates"]:
            why.append("qubit needs gates from H, X, Y, Z, S, T")
            return True
    if t == "qcircuit":
        el["circuit"] = [c.strip().upper() for c in el["circuit"] if re.fullmatch(r"[HXZ][01]|CX(01|10)", c.strip().upper())]
        if not el["circuit"]:
            why.append("qcircuit needs gates written like H0, X1, Z0, CX01 or CX10")
            return True
    if t == "quorum":
        el["writes"], el["reads"] = min(el["writes"], el["n"]), min(el["reads"], el["n"])
    if t == "confusion":
        el["values"] = [abs(v) for v in el["values"][:4]]
    if t == "stacked":
        n = min(len(g["parts"]) for g in el["groups"])
        for g in el["groups"]:
            g["parts"] = [abs(v) for v in g["parts"][:n]]
        el["legend"] = el["legend"][:n]
    if t in ("waffle", "treemap", "bubble", "pie", "funnel", "lollipop", "softmax", "nexttoken", "rings"):
        if t != "softmax":
            for it in el["items"]:
                it["value"] = abs(it["value"])
        if t not in ("softmax",) and not any(it["value"] > 0 for it in el["items"]):
            why.append(f"{t} needs positive values")
            return True
    if t == "rings":
        for it in el["items"]:
            if it["value"] > 1:
                it["value"] = min(1.0, it["value"] / 100)
    if t == "attention":
        el["focus"] = min(el["focus"], len(el["tokens"]) - 1)
    if t == "saga":
        el["fail"] = el["fail"] if el["fail"] < len(el["steps"]) else -1
    if t == "checklist":
        el["fail"] = el["fail"] if el["fail"] < len(el["items"]) else -1
    if t in ("sorting", "binarysearch", "btree", "variance", "histogram", "dropout"):
        if t in ("binarysearch", "btree"):
            el["values" if t == "binarysearch" else "keys"] = sorted(set(el["values" if t == "binarysearch" else "keys"]))
        if t == "dropout":
            el["layers"] = [int(min(7, max(1, v))) for v in el["layers"]]
        if t == "histogram":
            el["values"] = [abs(v) for v in el["values"]]
            el["highlight"] = el["highlight"] if el["highlight"] < len(el["values"]) else -1
    if t == "object3d":                                   # a ready-made model: drawn and checked as a model3d from here on
        model = {"type": "model3d"}
        if fill(model, {"parts": objects3d.PRESETS[el["object"]](), "view": el["view"]}, "", lambda *a: True, why):
            return True
        el.update(type="model3d", parts=model["parts"], view=model["view"])
    if t == "play":
        return _play(el, why)
    if t == "model3d":
        _model3d(el)
    if t == "table":
        n = len(el["columns"])
        for r in el["rows"]:
            r["cells"] = (r["cells"] + [""] * n)[:n]
        el["where"] = [int(w) for w in el["where"] if 0 <= w < len(el["rows"])]
    return False


def _model3d(el: dict) -> None:
    """A 3D model's parts made consistent: sizes and places in range, a parent or drive only an earlier/other part that
    exists, a driven gear in its driver's plane, a piston and its crank in the same frame, a motion that cannot work
    (a crank without a spinning driver, a mesh without two gears, a flow without a pipe) turned off."""
    parts = el["parts"]
    clip = lambda v, lo, hi: round(min(hi, max(lo, v)), 3)            # noqa: E731
    for k, p in enumerate(parts):
        size = [clip(abs(v), 0.02, 30) for v in p["size"]] or [1.0]
        p["size"] = (size + [size[0]] * 3)[:3]
        p["pos"] = [clip(v, -30, 30) for v in (p["pos"] + [0, 0, 0])[:3]]
        p["rot"] = [round(v % 360, 2) for v in (p["rot"] + [0, 0, 0])[:3]]
        p["path"] = [clip(v, -30, 30) for v in p["path"]]
        p["parent"] = p["parent"] if 0 <= p["parent"] < k else -1
        p["drive"] = p["drive"] if 0 <= p["drive"] < len(parts) and p["drive"] != k else -1
        if p["kind"] == "gear":
            p["count"] = max(8, p["count"])
        if p["kind"] == "lathe":
            p["path"] = [abs(v) for v in p["path"]]
        if p["kind"] == "tube" and len(p["path"]) < 6:      # a pipe without its path: a straight pipe of the length given
            p["kind"] = "cylinder"
    for k, p in enumerate(parts):
        d = parts[p["drive"]] if p["drive"] >= 0 else None
        if p["motion"] == "mesh" and not (d and d["kind"] == "gear" and p["kind"] == "gear" and d["motion"] in ("spin", "swing", "mesh")):
            p["motion"] = "none"
        elif p["motion"] == "mesh":
            p["rot"], p["parent"] = list(d["rot"]), d["parent"]       # meshing gears share a plane and a frame
        if p["motion"] == "crank" and not d:
            p["motion"] = "none"
        elif p["motion"] == "crank":
            if d["motion"] not in ("spin", "swing"):
                d["motion"], d["speed"] = "spin", d["speed"] or 0.5
            p["parent"] = d["parent"]
        tube = p if p["kind"] == "tube" else d
        if p["motion"] == "flow" and not (tube and tube["kind"] == "tube" and len(tube["path"]) >= 6):
            p["motion"] = "none"
        p.pop("text", None)


def catalogue(names: List[str]) -> str:
    """The prompt lines describing these techniques and their fields."""
    def kind_text(kind) -> str:
        k = kind[0]
        if k == "text":
            return f"max {kind[1]} words{', required' if len(kind) > 2 and kind[2] else ''}"
        if k == "texts":
            return f"[{kind[2]}-{kind[3]} texts, each max {kind[1]} words]"
        if k in ("num", "int"):
            return f"{'whole ' if k == 'int' else ''}number {_show(kind[1])} to {_show(kind[2])}" if abs(kind[2]) < 1e8 \
                else "number"
        if k == "choice":
            return " | ".join(kind[1])
        if k == "bool":
            return "true/false"
        if k == "bars":
            return '[{"name": text, "value": number}], only for a chart'
        if k == "nums":
            return f"[{kind[1]}-{kind[2]} numbers]"
        if k == "icon":
            return "an icon name"
        if k == "ref":
            return f"index into {kind[1]}"
        return f"[{kind[1]}-{kind[2]} of {{" + ", ".join(f'"{s}": {kind_text(sk)}' for s, sk in kind[3].items()) + "}]"

    lines = []
    for n in names:
        t = TECH[n]
        fields = "; ".join(f'"{f}": {kind_text(k)}' for f, k in t["fields"].items())
        lines.append(f'- "{n}" (w at least {t["size"][0]}, h at least {t["size"][1]}): {t["use"]}. {fields}')
    return "\n".join(lines)


# the pictures that run the real thing: they draw their own labels, and may be used in several shots of one video
LIVE = {"nntrain", "optimizers", "orbits", "engine4", "gears", "rigidbody", "blackbox", "montecarlo", "randomwalk", "markov", "bayes",
        "qubit", "qcircuit", "doubleslit", "molecule", "gaslaw", "equilibrium", "transit", "doppler", "binarycards", "illusion", "llmreal",
        "model3d", "efield", "ecircuit", "induction", "ripple", "optics", "projectile", "lightclock", "spring", "buoyancy", "heat",
        "periodic", "atom", "orbital", "reaction", "titration", "bond", "molecule3d", "energy",
        "brain", "spike", "stroop", "forgetting", "conditioning", "conformity", "dilemma", "empire", "campaign", "eras",
        "proof", "unitcircle", "calculus", "epicycles", "transform", "sieve", "pendulum", "collision", "standing", "lorenz",
        "states", "halflife", "stage", "incline", "pvcycle", "substitution", "conic", "argand", "bystander", "milgram", "prospect", "lineage", "fractal", "golden", "pascal", "object3d"}


# Where each technique can be chosen (every one is also a part the diagram designer can draw):
# - PLOT_TYPES: new types for the "plot" shot (5 before, 20 now): statistics and ML charts on axes
# - GRAPHIC_TYPES: new motion graphics the art director picks for a shot (7 before, 35 now): icon-and-label explainers
#   and simple charts
# - SHOT_KINDS: every other technique is a shot kind of its own the script writer can choose (20 before)
PLOT_TYPES = ("histogram", "boxplot", "ridgeline", "normal", "cdf", "intervals", "numberline", "beeswarm", "scatter",
              "variance", "losscurve", "contour", "boundary", "kmeans", "pca")
GRAPHIC_TYPES = tuple(n for n, t in TECH.items() if t["fam"] == "explain") + (
    "rings", "gauge", "waffle", "pie", "bubble", "treemap", "lollipop", "funnel")
SHOT_KINDS = tuple(n for n in TECH if n not in PLOT_TYPES and n not in GRAPHIC_TYPES)


# everyday words that say nothing about which picture fits (they would match every technique's description)
STOP = GENERIC | set("""when each one two three then there their they them its as at by be or but not no so up out
more most less other same every which who has have had was were will can could would should may might than too very
just only also like over under between after before while where until again back down off own both few some such
new old first last long little big small high low make makes made get gets go goes show shows way ways thing things
time times left right side top bottom put puts take takes come comes give gives keep keeps let lets turn turns see
seen look looks fit fits whole part parts kind kinds lot lots far near next end ends start starts once still even
much many any every here these those our its it his her him she he we us me my do does did done being been""".split())


def _keys(text: str) -> set:
    return {_stem(w) for w in re.findall(r"[a-z]+", str(text).lower()) if len(w) > 2 and w not in STOP}


def _family_boost(text: str) -> Dict[str, int]:
    raw = re.findall(r"[a-z]+", str(text).lower())
    words = {_stem(w) for w in set(raw) - GENERIC}
    boost = {f: sum(1 for t in set(w.split()) - GENERIC if _stem(t) in words) for f, w in FAMILY_WORDS.items()}
    for (a, b), fam in PHRASES.items():          # "system design", "design patterns": the subject is the phrase
        if any(x == a and y == b for x, y in zip(raw, raw[1:])):
            boost[fam] = boost.get(fam, 0) + 3
    return boost


RECENT: set = set()          # techniques the last videos used (palettes history "techs"), set by video.make


def match(context: str, n: int = 8, used: Optional[set] = None, pool: Optional[tuple] = None, title: str = "",
          seed: str = "") -> List[str]:
    """The techniques that fit a context best, from the WHOLE library: the family table is only how the library is
    organised, never a limit (a research-paper video may use attention, a loss curve and a data pipeline). context
    is what is being shown (a shot's headline, narration and picture, or the video's facts); the title counts too,
    lightly. Words of the context matching a technique's own words count most, its subject family a little. Neutral
    explainers fill up when little fits. Equal fits are ordered by seed (the title), so videos on the same subject
    still rotate. Techniques already used in the video are left out; pool limits the choice to one role."""
    used = used or set()
    ctx, ttl = _keys(context), _keys(title)
    fam_c, fam_t = _family_boost(context), _family_boost(title)
    # the run's own seed too: the same subject made again gets other close fits (os.environ: the GitHub run)
    rng = random.Random((re.sub(r"\W", "", (seed or title or context)[:200].lower()) or "x") + os.environ.get("GITHUB_RUN_ID", ""))
    scored = []
    for name, t in TECH.items():
        if name in used or (pool is not None and name not in pool):
            continue
        keys = TECH_KEYS[name]
        fit = 3 * len(keys & ctx) + len(keys & ttl) + fam_c.get(t["fam"], 0) + 0.5 * fam_t.get(t["fam"], 0)
        fresh = -1.5 if name in RECENT else 0.0                  # used in the last videos: still offered, further down
        scored.append((fit, fit + fresh + rng.uniform(0, 1.8), t["fam"] == "explain", rng.random(), name))
    # relevance decides who is in; among the relevant, a shuffle of near-equal fits (randomness), recent ones lower
    relevant = sorted((x for x in scored if x[0] >= 2), key=lambda x: x[1], reverse=True)
    neutral = sorted((x for x in scored if x[0] < 2 and x[2]), key=lambda x: (x[0], x[3]), reverse=True)
    out = [x[4] for x in relevant + neutral][:n]
    # and a wildcard: one loosely related technique from anywhere in the library, so a video can surprise
    loose = [x[4] for x in scored if 0 < x[0] < 2 and x[4] not in out and x[4] not in RECENT]
    if loose and n >= 4:
        out[-1] = rng.choice(loose)
    return out


def pick(title: str, n: int = 28, used: Optional[set] = None, pool: Optional[tuple] = None) -> List[str]:
    """The techniques that fit a title (match with the title as its only context)."""
    return match(title, n, used, pool, seed=title)


TECH_KEYS: Dict[str, set] = {name: _keys(" ".join([name, t["use"], " ".join(t["tags"])])) for name, t in TECH.items()}
