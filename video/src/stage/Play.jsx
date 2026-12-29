// play: a 3D story written by the pipeline like a short film: a place, a cast of people and things, and beats ("Ravi
// pushes the box"). stage/acts.mjs computes what happens; here people get their poses and faces, things their models,
// and a camera crew picks the shots: a wide view that holds everyone in the beat, then closer on whoever acts.
// (blogwriter/vizlib.py declares and checks the fields.)
import * as THREE from "three";
import {useEffect, useMemo, useState} from "react";
import {continueRender, delayRender, useVideoConfig} from "remotion";
import {FitTex} from "../math";
import {React, C, FONT, alpha, clamp, ease} from "../viz/kit";
import {pose} from "../viz/three";
import {act, moment, spread} from "./acts.mjs";
import {breath, expression, headTurn} from "./acting";
import {useCanvas} from "./canvas";
import {finish} from "./finish";
import {fit} from "./fit";
import {loadPeople, person} from "./people";
import {PLACES} from "./places";
import {schedule} from "./physics.mjs";
import {box, loadWorld, mat, mesh, seeded, tree} from "./world";

const V = (x, y, z) => new THREE.Vector3(x, y, z);

// a card's name, printed large on its face (both sides); "m/s" and "kg m" read as written
const printed = (text) => {
  const cv = document.createElement("canvas"), g = cv.getContext("2d");
  cv.width = 1024;
  cv.height = 542;
  g.fillStyle = C.bg;
  g.fillRect(0, 0, 1024, 542);
  g.strokeStyle = C.accent;
  g.lineWidth = 22;
  g.strokeRect(20, 20, 984, 502);
  let size = 330;
  do { size -= 12; g.font = `800 ${size}px ${FONT.body}`; } while (size > 60 && g.measureText(text).width > 880);
  g.fillStyle = C.text;
  g.textAlign = "center";
  g.textBaseline = "middle";
  g.fillText(text, 512, 285);
  const t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
};

// the theme's most vivid colour that is neither near black nor near white: bars in a graphite theme were black
export const vivid = (cols) => {
  const hsl = {h: 0, s: 0, l: 0};
  const ok = cols.filter(Boolean).map((c) => [c, new THREE.Color(c).getHSL(hsl) && hsl.s, hsl.l]).filter(([, , l]) => l >= 0.18 && l <= 0.75);
  return ok.length ? ok.sort((a, b) => b[1] - a[1])[0][0] : "#c0892e";
};

// a chart's bars, each with its name on the wooden foot under it; tick(0..1) lets them rise to their values
const barsOf = (items, curve) => {
  const tone = vivid([C.accent, C.hot, C.cool, C.violet]);
  const g = new THREE.Group(), step = 2.1 / items.length, top = Math.max(...items.map((x) => x.value)), wide = Math.min(0.42, step * 0.7);
  const bars = items.map((x, i) => {
    const at = -1.05 + step * (i + 0.5), bar = mesh(new THREE.BoxGeometry(wide, 1, 0.22), mat(tone, {roughness: 0.45}));
    const cv = document.createElement("canvas"), c = cv.getContext("2d"), long = Math.round((256 * step * 0.96) / 0.2);
    cv.width = long;
    cv.height = 256;
    c.fillStyle = "#fffaf0";
    c.fillRect(0, 0, long, 256);
    let size = 190;
    do { size -= 8; c.font = `800 ${size}px ${FONT.body}`; } while (size > 40 && c.measureText(x.text).width > long * 0.92);
    c.fillStyle = "#16181d";
    c.textAlign = "center";
    c.textBaseline = "middle";
    c.fillText(x.text, long / 2, 134);
    const map = new THREE.CanvasTexture(cv);
    map.colorSpace = THREE.SRGBColorSpace;
    map.anisotropy = 8;
    const label = new THREE.Mesh(new THREE.PlaneGeometry(step * 0.96, 0.2), new THREE.MeshStandardMaterial({map, roughness: 0.7}));
    label.position.set(at, 0.13, 0.356);
    bar.position.set(at, 0.26, 0.12);
    g.add(bar, label);
    return {bar, full: (1.12 * x.value) / top};
  });
  if (curve) {                                                    // a smooth curve that never overshoots its points, the area under it filled
    bars.forEach(({bar}) => { bar.visible = false; });
    const X = bars.map(({bar}) => bar.position.x), Y = bars.map((b) => b.full), d = X.slice(1).map((x, i) => (Y[i + 1] - Y[i]) / (x - X[i]));
    const m = X.map((_, i) => (i === 0 ? d[0] : i === X.length - 1 ? d[i - 1] : d[i - 1] * d[i] <= 0 ? 0 : (2 * d[i - 1] * d[i]) / (d[i - 1] + d[i])));
    const shape = new THREE.Shape();
    shape.moveTo(X[0], 0);
    for (let i = 0; i < d.length; i++) for (let k = 0; k <= 16; k++) {
      const u = k / 16, w = X[i + 1] - X[i], u2 = u * u, u3 = u2 * u;
      shape.lineTo(X[i] + u * w, Math.max(0.002, (2 * u3 - 3 * u2 + 1) * Y[i] + (u3 - 2 * u2 + u) * w * m[i] + (3 * u2 - 2 * u3) * Y[i + 1] + (u3 - u2) * w * m[i + 1]));
    }
    shape.lineTo(X[X.length - 1], 0);
    const hill = mesh(new THREE.ExtrudeGeometry(shape, {depth: 0.16, bevelEnabled: false}), mat(tone, {roughness: 0.45}));
    hill.position.set(0, 0.26, 0.04);
    g.add(hill);
    return {g, tick: (u) => { hill.visible = u > 0.004; hill.scale.y = Math.max(0.004, ease(clamp(u))); }};
  }
  return {g, tick: (u) => bars.forEach(({bar, full}, i) => {
    const now = full * ease(clamp(u * (1 + 0.35) - (0.35 * i) / bars.length));      // one after another, from the left
    bar.visible = now > 0.004;
    bar.scale.y = Math.max(0.004, now);
    bar.position.y = 0.26 + now / 2;
  })};
};

// a thing: its model scaled to its true height and stood on the ground, with a pivot at its middle to roll about
const thing = (c) => {
  if (c.is === "tree") {                                          // the parks' own tree, leaves and all
    const root = new THREE.Group(), pivot = new THREE.Group();
    pivot.add(tree(seeded(41), 0, 0));
    root.add(pivot);
    return {root, pivot, skins: [], wide: 0.5, deep: 0.5, tick: () => {}};
  }
  const {m, k, mid, deep, wide} = fit(c);
  if (c.is === "card") {
    const face = new THREE.MeshStandardMaterial({map: printed(c.name), roughness: 0.5});
    [1, -1].forEach((s) => {
      const p = new THREE.Mesh(new THREE.PlaneGeometry(1.64, 0.84), face);
      p.position.z = 0.0625 * s;
      if (s < 0) p.rotation.y = Math.PI;
      m.root.add(p);
    });
  }
  const bars = c.items && barsOf(c.items, c.curve);
  if (bars) m.root.add(bars.g);
  const crowd = c.gauge === "heat" && new THREE.InstancedMesh(new THREE.SphereGeometry(0.085, 14, 10), new THREE.MeshStandardMaterial({roughness: 0.35}), 40);
  if (crowd) m.root.add(crowd);
  const at = new THREE.Matrix4(), cold = new THREE.Color("#2f6fd0"), hot = new THREE.Color("#e8432e");
  const root = new THREE.Group(), pivot = new THREE.Group(), hold = new THREE.Group();
  hold.scale.setScalar(k);
  m.root.position.copy(mid.clone().negate());
  hold.add(m.root);
  pivot.position.y = c.tall / 2;
  pivot.add(hold);
  root.add(pivot);
  const skins = [];
  m.root.traverse((o) => { if (o.isMesh && o.material.emissive) skins.push([o.material, o.material.emissive.clone(), o.material.emissiveIntensity]); });
  // broken in two: the same model twice, each cut at the middle; the halves tip over and come to rest beside each other
  let halves = null;
  const snap = (since) => {
    if (since > 0 && !halves) halves = [-1, 1].map((s) => {
      const g = new THREE.Group(), local = new THREE.Plane(), plane = new THREE.Plane();
      g.add(hold.clone(true));
      g.traverse((o) => { if (o.isMesh) o.material = [].concat(o.material).map((x) => Object.assign(x.clone(), {clippingPlanes: [plane], side: THREE.DoubleSide})); if (o.isMesh && o.material.length === 1) o.material = o.material[0]; });
      root.add(g);
      return {s, g, local, plane};
    });
    pivot.visible = !(since > 0);
    if (halves) halves.forEach(({s, g, local, plane}) => {
      g.visible = since > 0;
      const u = ease(clamp(since / 0.55)), long = c.tall > 1.4 * wide, H = c.tall, at = long ? V(0, (s * H) / 4, 0) : V((s * wide) / 2, 0, 0);
      g.rotation.z = long ? (u * Math.PI) / 2 : -s * u * 0.16;      // both tip the same way, so a curved thing (a bow) lies on its straight side
      local.set(long ? V(0, s, 0) : V(s, 0, 0), 0);
      g.position.set(long ? -s * H * 0.3 * u : s * (wide / 2 + 0.16 * u), long ? H / 2 + ((s * H) / 4) * (1 - u) - (H / 2 - wide) * u : H / 2, long ? 0.12 * s * u : 0).sub(at.applyEuler(g.rotation));
      g.updateWorldMatrix(true, true);
      plane.copy(local).applyMatrix4(g.matrixWorld);
    });
  };
  return {root, pivot, skins, deep, wide, tick: (t, q) => {
    pose(m, null, t);
    snap(q.broken);
    if (bars) { bars.tick(clamp(q.reads * 1.02)); return; }
    if (crowd) {                                                  // straight lines from wall to wall, each at its own speed
      const go = (n, k) => { const u = (n * 0.618 * (k + 1) + q.turn * (0.16 + 0.05 * ((n * (k + 3)) % 7))) % 2; return 0.9 * (2 * (u < 1 ? u : 2 - u) - 1); };
      for (let n = 0; n < 40; n++) crowd.setMatrixAt(n, at.makeTranslation(go(n, 0), 1 + go(n, 1), go(n, 2)));
      crowd.instanceMatrix.needsUpdate = true;
      crowd.material.color.copy(cold).lerp(hot, clamp(0.5 + 0.5 * q.reads));
      return;
    }
    const n = c.gauge && m.parts[(c.needle + m.parts.length) % m.parts.length];      // the moving part of a measuring tool
    if (!n) return;
    if (c.gauge === "level") {                                    // the column stands on its bulb and gets longer or shorter
      n.holder.scale.y = 1 + 0.4 * q.reads;
      n.holder.position.y += 0.2 * q.reads * n.p.size[1];
    } else n.holder.rotateZ(c.gauge === "load" ? -q.reads * 5.2 : c.gauge === "dial" ? 2 - 4 * clamp(q.reads) : -q.turn);
  }};
};

const arrow = (color) => {
  const g = new THREE.Group(), m = mat(color, {emissive: color, emissiveIntensity: 0.7});
  const shaft = mesh(new THREE.CylinderGeometry(0.028, 0.028, 1, 12), m), head = mesh(new THREE.ConeGeometry(0.085, 0.2, 20), m);
  shaft.castShadow = head.castShadow = false;
  g.add(shaft, head);
  return {g, set: (from, dir, len) => {
    g.visible = len > 0.12;
    if (!g.visible) return;
    g.position.copy(from);
    g.quaternion.setFromUnitVectors(V(0, 1, 0), dir.clone().normalize());
    shaft.scale.y = len;
    shaft.position.y = len / 2;
    head.position.y = len;
  }};
};

// a soft warm halo round whatever is lit: seen in a bright room as well as in the dark
let haloTex = null;
// the table under small things is made of what the room is made of; places not named here have wood
const TOPS = {lab: "#dfe5ea", hospital: "#e3e8ea", "server room": "#8d969e", studio: "#e6dfd2", moon: "#9aa0a6", space: "#9aa0a6"};

const halo = () => {
  if (!haloTex) {
    const cv = document.createElement("canvas"), g = cv.getContext("2d");
    cv.width = cv.height = 128;
    const q = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    [[0, "rgba(255,244,205,1)"], [0.3, "rgba(255,214,120,0.6)"], [1, "rgba(255,190,80,0)"]].forEach(([k, c]) => q.addColorStop(k, c));
    g.fillStyle = q;
    g.fillRect(0, 0, 128, 128);
    haloTex = new THREE.CanvasTexture(cv);
    haloTex.colorSpace = THREE.SRGBColorSpace;
  }
  const s = new THREE.Sprite(new THREE.SpriteMaterial({map: haloTex, transparent: true, depthWrite: false, fog: false, toneMapped: false}));
  s.visible = false;
  return s;
};

const build = (e, assets) => {
  const scene = new THREE.Scene(), place = (PLACES[e.place] || PLACES.studio)(assets.world);
  scene.background = place.sky;
  if (place.outdoor) scene.fog = new THREE.Fog("#c3d3e2", 45, 130);
  const sun = new THREE.DirectionalLight(place.outdoor ? "#fff0d6" : "#fff6ea", place.black ? 3.2 : place.dim ? 1.9 : place.outdoor ? 2.1 : 1.6);
  sun.position.set(6, 11, 9);
  sun.castShadow = true;
  sun.shadow.mapSize.set(1536, 1536);
  Object.assign(sun.shadow.camera, {left: -9, right: 9, top: 8, bottom: -8, near: 1, far: 34});
  Object.assign(sun.shadow, {bias: -0.0004, normalBias: 0.02, radius: 4});
  const rim = new THREE.DirectionalLight(place.dim ? C.accent : "#dfeaff", place.dim ? 0.35 : 0.5);
  rim.position.set(-6, 6, -7);
  const hemi = new THREE.HemisphereLight("#eaf2ff", "#6f675a", place.black ? 0.12 : 0.5);
  scene.add(place.root, sun, rim, hemi);
  const look = finish(scene, place, {mood: e.mood, fx: e.fx}, {sun, rim, hemi});      // mood and effects the writer chose (stage/finish.js)
  const cast = e.cast.map((c) => {
    const o = c.person ? person(assets.people[c.person], c.wear) : thing(c);
    scene.add(o.root);
    if (!c.person) { o.halo = halo(); scene.add(o.halo); }
    return {...o, wide: c.person ? 0.25 : o.wide, c};
  });
  const body = spread(e.cast.map((c, i) => ({...c, wide: cast[i].wide})));
  // a small table under small things, with room for what is put beside them; things standing close share one table, not a row of stools
  const tables = [];
  body.forEach((c, i) => {
    if (!c.stand) return;
    const room = Math.max(0, ...e.beats.filter((b) => b.do === "give" && b.to === i && b.what >= 0 && !c.holds).map((b) => 2 * cast[b.what].wide + 0.05));
    const r = c.wide + 0.12 + room, q = cast[i].deep + 0.14, near = tables.find((g) => g.y === c.y && c.x - r < g.x1 + 0.7 && c.x + r > g.x0 - 0.7 && Math.abs(c.z - (g.z0 + g.z1) / 2) < 1.1);
    if (near) Object.assign(near, {x0: Math.min(near.x0, c.x - r), x1: Math.max(near.x1, c.x + r), z0: Math.min(near.z0, c.z - q), z1: Math.max(near.z1, c.z + q)});
    else tables.push({y: c.y, x0: c.x - r, x1: c.x + r, z0: c.z - q, z1: c.z + q});
  });
  tables.forEach(({y, x0, x1, z0, z1}) => {
    const w = x1 - x0, d = z1 - z0, x = (x0 + x1) / 2, z = (z0 + z1) / 2, wood = mat(TOPS[e.place] || "#a9764a", {roughness: 0.6}), leg = mat(TOPS[e.place] ? "#4a5058" : "#7d5433", {roughness: 0.6});
    scene.add(box(w, 0.06, d, wood, x, y - 0.03, z, 0.02), ...[[-1, -1], [-1, 1], [1, -1], [1, 1]].map(([a, b]) =>
      box(0.055, y - 0.06, 0.055, leg, x + a * (w / 2 - 0.06), (y - 0.06) / 2, z + b * (d / 2 - 0.06), 0.01)));
  });
  const packets = Array.from({length: 7}, () => mesh(new THREE.IcosahedronGeometry(0.085, 1), mat(C.accent, {emissive: C.accent, emissiveIntensity: 1.8})));
  const trail = Array.from({length: 26}, () => mesh(new THREE.SphereGeometry(0.022, 8, 6), mat("#ffffff", {emissive: "#ffffff", emissiveIntensity: 0.9})));
  [...packets, ...trail].forEach((m) => { m.castShadow = false; });
  // a cable between electrical things that send to each other; the packets run along it
  const cables = {};
  e.beats.filter((b) => b.do === "send" && e.cast[b.who].wired && b.to >= 0 && e.cast[b.to].wired).forEach((b) => {
    const [a, z] = [b.who, b.to].map((i) => V(body[i].x, body[i].y + 0.05, body[i].z + 0.12)), low = a.clone().lerp(z, 0.5);
    low.y = Math.max(0.04, low.y - 0.9);
    cables[`${b.who}-${b.to}`] = new THREE.QuadraticBezierCurve3(a, low, z);
    scene.add(mesh(new THREE.TubeGeometry(cables[`${b.who}-${b.to}`], 40, 0.022, 8), mat("#b3261e", {roughness: 0.4})));
  });
  const lamp = new THREE.PointLight("#ffd9a0", 0, 9, 1.6);
  scene.add(lamp);
  const speed = arrow("#37b6c9"), force = arrow("#e8543f");
  scene.add(...packets, ...trail, speed.g, force.g);
  return {scene, place, cast, body, packets, trail, speed, force, cables, lamp, look};
};

// ---- people --------------------------------------------------------------------------------------------------------
const act1 = (p, s, film, t, i, idea) => {
  const o = s[i], task = o.task, v = Math.hypot(o.vx, o.vz), fwd = V(Math.cos(o.face), 0, -Math.sin(o.face)), right = V(Math.sin(o.face), 0, Math.cos(o.face));
  const held = s.findIndex((q) => q.by === i || (q.lay === i && q.y > 0.5)), what = held >= 0 ? s[held] : null, aim = o.to >= 0 ? s[o.to] : null;      // hands go down with what they set down
  p.root.position.set(o.x, o.y, o.z);
  p.root.rotation.y = o.face;
  p.root.scale.setScalar(Math.max(0.001, o.scale));
  p.tip.position.y = 0;
  p.stand();
  const feet = {L: p.where("L_Foot"), R: p.where("R_Foot")}, shoulder = () => ({L: p.where("L_UpperArm"), R: p.where("R_UpperArm")});
  const going = clamp(v / 0.5), run = clamp((v - 2) / 1.5), stride = 1.25 + 0.75 * run, gait = o.went / stride, hard = (task === "push" && o.pushing) || o.strain ? 1 : 0;
  const low = hard ? clamp((1.15 - p.talls[o.on]) / 0.6) : 0;              // a low thing is pushed from a crouch
  // each foot stands still on the ground for the first part of its step, then swings forward: no skating
  if (going > 0.02) {
    p.tip.position.y = -0.045 * going - 0.03 * hard - 0.2 * low + 0.02 * going * Math.cos(gait * 4 * Math.PI);
    ["L", "R"].forEach((side, k) => {
      const f = (((gait + k * 0.5) % 1) + 1) % 1, on = 0.58, reach = (on * stride) / 2;
      const x = f < on ? reach - f * stride : -reach + 2 * reach * ease((f - on) / (1 - on)), up = f < on ? 0 : Math.sin(((f - on) / (1 - on)) * Math.PI);
      p.step(side, feet[side].clone().addScaledVector(fwd, x * going).add(V(0, (0.1 + 0.12 * run) * up * going, 0)));
    });
  } else {
    p.tip.position.y = -0.012 - 0.03 * hard - 0.2 * low;
    ["L", "R"].forEach((side) => p.step(side, feet[side].clone().addScaledVector(fwd, hard ? (side === "L" ? 0.2 : -0.28) : 0)));
  }
  if (p.worn) p.worn.wrap.scale.x = 1 + 0.5 * Math.max(going, 0.6 * hard);      // the cloth gives way to the stride
  const swing = Math.cos(gait * 2 * Math.PI) * going, lean = 0.05 * going + 0.14 * run + 0.3 * hard + 0.5 * low;
  p.bend("Spine", 0, -lean * 0.5);
  p.bend("Spine1", 0.05 * swing, -lean * 0.5 + breath(t, i) + (task === "worry" ? -0.12 : task === "cheer" ? 0.06 : 0));
  // hands: on what they hold or push, else the gesture, else the natural swing of a walk
  const S = shoulder(), from = (side, f, u, r) => S[side].clone().addScaledVector(fwd, f).add(V(0, u, 0)).addScaledVector(right, side === "R" ? r : -r);
  const beatIn = (since) => ease(clamp(since / 0.35));
  const g = beatIn(idea.since);
  const both = (f, u, r) => { p.reach("L", from("L", f, u, r)); p.reach("R", from("R", f, u, r)); };
  const rest = (side) => from(side, 0.08, -0.54, 0.05);
  const to = (side, goal, k = g) => p.reach(side, rest(side).lerp(goal, k));
  const both2 = s.map((q, j) => (q.by === i ? j : -1)).filter((j) => j >= 0);
  if (both2.length > 1) both2.slice(0, 2).forEach((j) => {          // one thing in each hand
    const q = s[j], left = (q.x - o.x) * right.x + (q.z - o.z) * right.z < 0;
    p.reach(left ? "L" : "R", V(q.x, q.y + p.talls[j] * 0.5, q.z).addScaledVector(right, (left ? -1 : 1) * p.sizes[j] * 0.7).addScaledVector(fwd, -0.04));
  });
  else if (what) {
    const w = Math.min(0.3, p.sizes[held] * 0.8), y = what.y + p.talls[held] * 0.42;
    ["L", "R"].forEach((side) => p.reach(side, V(what.x, y, what.z).addScaledVector(right, (side === "R" ? 1 : -1) * w).addScaledVector(fwd, -0.06)));
  } else if (hard) {                                                // palms flat on its near side
    const q = s[o.on], back = V(q.x, Math.min(1.25, p.talls[o.on] * 0.86), q.z).addScaledVector(fwd, -p.sizes[o.on] * 0.8 - 0.1);
    p.reach("L", back.clone().addScaledVector(right, -0.17));
    p.reach("R", back.clone().addScaledVector(right, 0.17));
  }
  else if (task === "write" && o.on >= 0 && s[o.on].scale > 0.05) {      // the hand nearer the card writes across it
    const q = s[o.on], side = (q.x - o.x) * right.x + (q.z - o.z) * right.z > 0 ? "R" : "L", near = Math.sign(o.x - q.x) || 1;
    const goal = V(q.x + near * p.sizes[o.on] * (0.45 - 0.35 * (0.5 + 0.5 * Math.sin(t * 2.1))), q.y + p.talls[o.on] * (0.55 + 0.05 * Math.sin(t * 9)), q.z + 0.12);
    to(side === "R" ? "L" : "R", rest(side === "R" ? "L" : "R"));
    to(side, goal);
    p.curl(side, 0.7);
  } else if ((task === "point" || task === "count") && aim) {
    const goal = V(aim.x, aim.y + p.talls[o.to] * 0.6, aim.z).sub(S.R).setLength(0.52).add(S.R);
    to("L", rest("L"));
    to("R", goal);
    p.curl("R", 0.35);
  } else if (task === "cheer") { const b = 0.05 * Math.sin(t * 11); to("L", from("L", 0.12, 0.42 + b, 0.16)); to("R", from("R", 0.12, 0.42 + b, 0.16)); p.curl("L", 1.1); p.curl("R", 1.1); }
  else if (task === "think") { to("R", p.where("Head").addScaledVector(fwd, 0.13).add(V(0, -0.07, 0))); to("L", from("L", 0.24, -0.33, -0.22)); }
  else if (task === "worry") { to("L", p.where("Head").addScaledVector(right, -0.13).add(V(0, 0.1, 0))); to("R", p.where("Head").addScaledVector(right, 0.13).add(V(0, 0.1, 0))); }
  else if (task === "talk") { const b = Math.sin(t * 3.1 + i), c = Math.sin(t * 2.3 + 1); to("R", from("R", 0.3, -0.3 + 0.08 * b, 0.06)); to("L", from("L", 0.26, -0.36 + 0.07 * c, 0.05)); }
  else if (task === "catch") { both(0.4, -0.18, -0.04); }
  else ["L", "R"].forEach((side) => p.reach(side, from(side, 0.08 + (side === "L" ? 1 : -1) * swing * (0.24 + 0.14 * run), -0.54 + 0.2 * run, 0.05), [-0.7, -0.4, side === "R" ? 0.4 : -0.4]));
  // eyes on the action: what they handle, the thing in the air, or whoever this beat is about
  const at = what ? [what.x, what.y + 0.2, what.z] : task === "count" && aim ? [aim.x, aim.y + p.talls[o.to] * 0.6, aim.z] : o.on >= 0 ? [s[o.on].x, s[o.on].y + p.talls[o.on] * 0.6, s[o.on].z] : idea.look && idea.look.i !== i ? [idea.look.x, idea.look.y, idea.look.z] : null;
  let yaw = headTurn(t, i) * 0.5, pitch = 0;
  if (at) {
    const h = p.where("Head"), d = V(at[0] - h.x, at[1] - h.y, at[2] - h.z).applyAxisAngle(V(0, 1, 0), -o.face);
    yaw = Math.max(-1.1, Math.min(1.1, Math.atan2(-d.z, d.x)));
    pitch = Math.max(-0.55, Math.min(0.5, Math.atan2(d.y, Math.hypot(d.x, d.z))));
  }
  if (task === "think") { yaw += 0.25; pitch = 0.22; }
  p.bend("Neck", yaw * 0.4, pitch * 0.4 + lean * 0.4);
  p.bend("Head", yaw * 0.45, pitch * 0.45 + lean * 0.4, task === "think" ? 0.1 : 0);
  p.face(expression(t, i, {talk: task === "talk", effort: hard * 0.9, shock: Math.max(clamp(o.jolt * 1.3 - 0.4), task === "worry" ? 0.35 : 0),
                           joy: task === "cheer" ? 0.95 : task === "hold" ? 0.6 : 0, upset: task === "worry" ? 0.8 : 0, lookUp: clamp(pitch * 1.4)}));
};

// ---- camera: [yaw, pitch, how far back] ------------------------------------------------------------------------------
const ANGLES = [[0.32, 0.16, 1.12], [-0.42, 0.1, 1], [0.12, 0.42, 1.15], [0.62, 0.07, 1], [-0.2, 0.24, 1.08], [-0.66, 0.14, 1.02]];
const HALF = Math.tan((32 / 2) * (Math.PI / 180));                 // the lens: 32 degrees high

// where the camera wants to be at time t: [centre x, y, z, yaw, pitch, distance, height looked at]. Wide for the first part of a beat,
// closer on the one who acts for the rest of a long one; the path is smoothed afterwards, so the camera glides from shot to shot
export const shot = ({film, starts, body, beats, total}, t, aspect, tall) => {
  const s = moment(film, t), k = Math.max(0, starts.filter((x) => t >= x).length - 1);
  const b = beats[k], from = starts[k], len = (starts[k + 1] ?? total) - from, tb = t - from;
  const inIt = [b.who, b.what, b.to, b.with ?? -1].filter((i) => i >= 0), mid = (o, i, q = 0.5) => V(o.x, o.y + body[i].tall * q * Math.max(0.2, o.scale), o.z);
  const lookAt = b.what >= 0 ? b.what : b.who, sends = b.do === "send";
  // the shot: wide for the first part of a beat, closer on the one who acts for the rest of a long one
  const near = len > 3.2 && tb > len * 0.55 && k < beats.length, who = b.who, crowded = body.some((x, i) => x.person && i !== b.who && !body[lookAt].person && Math.hypot(s[i].x - s[lookAt].x, s[i].z - s[lookAt].z) < 1.7);
  // close only on a person, and never while something travels (the catch is the point) or while they show something (what they show must be seen)
  const close = near && body[who].person && !crowded && !sends && !["orbit", "push", "walk", "run", "give", "drop", "break", "throw", "toss", "roll", "lift", "join", "point", "count", "write"].includes(b.do);
  const pts = [];
  let facing = null;
  if (close) {
    facing = s[who].face;
    const c = mid(s[who], who, 0.84), r = 0.62;
    pts.push(c.clone().add(V(-r, r * 0.8, 0)), c.clone().add(V(r, -r * 0.8, 0)));
  } else for (let j = 0; j <= 6; j++) {
    const q = moment(film, Math.min(from + len, Math.max(from, t - 0.5) + (1.6 * j) / 6));    // the camera follows, a little ahead
    const seen = body.map((x, i) => i).filter((i) => body[i].person && !inIt.includes(i) && inIt.some((n) => Math.hypot(s[i].x - s[n].x, s[i].z - s[n].z) < 1.7));    // whoever stands by is shown whole
    let framed = [...inIt, ...seen].filter((i) => body[i].person || q[i].scale >= 0.3);      // what has vanished is not framed: an empty shot
    if (!framed.length) framed = body.map((x, i) => i).filter((i) => body[i].person || q[i].scale >= 0.3);
    const shown = body.map((x, i) => i).filter((i) => body[i].is === "card" && !framed.includes(i) && q[i].scale >= 0.3 && framed.some((n) => Math.abs(q[i].x - q[n].x) < 3));
    framed.push(...shown);      // a card hanging over the scene is never left half out of the picture (it was cut off by the caption at the top)
    if (framed.length && !framed.some((i) => body[i].person)) {      // a thing alone (a card, a chart) is shown with whoever stands nearest to it
      const ppl = body.map((x, i) => i).filter((i) => body[i].person), c0 = framed[0];
      if (ppl.length) framed.push(ppl.sort((a, z) => Math.hypot(q[a].x - q[c0].x, q[a].z - q[c0].z) - Math.hypot(q[z].x - q[c0].x, q[z].z - q[c0].z))[0]);
    }
    framed.forEach((i) => { const r = body[i].wide * Math.max(q[i].scale, 0.3), H = body[i].tall * Math.max(q[i].scale, 0.3); pts.push(V(q[i].x - r, q[i].y, q[i].z), V(q[i].x + r, q[i].y + H + 0.25, q[i].z)); });
  }
  if (!pts.length) pts.push(V(-1, 0, 0), V(1, 1.8, 0));
  pts.forEach((v) => { v.x = Math.max(-7.5, Math.min(7.5, v.x)); v.z = Math.max(-3.5, Math.min(3.5, v.z)); });   // what leaves the place is let go
  const boxed = new THREE.Box3().setFromPoints(pts), c = boxed.getCenter(V(0, 0, 0)), size = boxed.getSize(V(0, 0, 0));
  const [yaw, pitch, back] = b.do === "orbit" ? [0.2, 0.5, 1.1] : ANGLES[(k * 2 + (close || near ? 1 : 0)) % ANGLES.length], half = HALF;
  // a close-up of a person is taken from their front, three-quarters, as far as the open side of the place allows
  const front = facing == null ? yaw : Math.max(-1.15, Math.min(1.15, Math.atan2(Math.cos(facing), -Math.sin(facing)) * 0.72));
  // titles sit at the top and captions at the bottom, so the picture is composed into the middle two thirds
  const dist = Math.max(1.7, (size.y / 2 / 0.6) / half, (Math.max(size.x, size.z) / 2 / 0.8) / (half * aspect)) * back + size.z / 2;
  const drift = 0.05 * (tb / Math.max(1, len) - 0.5), A = front + drift, D = dist * (1.05 - 0.07 * ease(clamp(tb / len)));
  return [c.x, c.y, c.z, A, pitch, D, c.y + size.y * 0.04 - (tall ? 0.1 * D * half : 0)];
};

// three passes of a moving average (close to a bell-shaped blur), centred, so the camera is never late: r frames each side
export const smooth = (track, r) => {
  let out = track;
  for (let pass = 0; pass < 3; pass++) out = out.map((_, n) => {
    const lo = Math.max(0, n - r), hi = Math.min(out.length - 1, n + r);
    return out[n].map((_, j) => { let sum = 0; for (let m = lo; m <= hi; m++) sum += out[m][j]; return sum / (hi - lo + 1); });
  });
  return out;
};

export const Play = ({e, w, h, frame, end}) => {
  const {fps} = useVideoConfig();
  const [handle] = useState(() => delayRender("story assets", {timeoutInMilliseconds: 180000}));
  const [assets, setAssets] = useState(null);
  useEffect(() => {
    Promise.all([loadWorld(), loadPeople([...new Set(e.cast.map((c) => c.person).filter(Boolean))])])
      .then(([world, people]) => setAssets({world, people}))
      .catch((err) => { console.error("story assets failed", err); setAssets({failed: true}); });
  }, []);   // eslint-disable-line react-hooks/exhaustive-deps
  const t0 = e.at ?? 0, total = Math.max(1, (end - t0) / fps), t = Math.max(0, frame - t0) / fps;
  const {beats, cast} = e;
  const key = JSON.stringify([e.place, e.mood, e.fx, cast.map((c) => [c.name, c.is, c.x, c.y, c.z]), beats, total]);
  const set = useMemo(() => {
    if (!assets || assets.failed) return null;
    const m = build(e, assets), body = m.body;
    const starts = schedule(beats.map((b) => (b.at == null ? null : (b.at - t0) / fps)), total);
    const film = act(body, beats, starts, total, e.place), raw = [];
    for (let n = 0; n <= Math.ceil(total * fps); n++) raw.push(shot({film, starts, body, beats, total}, n / fps, w / Math.max(1, h), h > w));
    return {...m, starts, film, track: smooth(raw, Math.round(0.22 * fps))};
  }, [assets, key, w, h]);   // eslint-disable-line react-hooks/exhaustive-deps

  const aspect = w / Math.max(1, h), cam = new THREE.PerspectiveCamera(32, aspect, 0.1, 400), tags = [];
  let k = 0;
  if (set) {
    const {film, starts, body, place, packets, trail, speed, force, cables, lamp} = set, s = moment(film, t);
    k = Math.max(0, starts.filter((x) => t >= x).length - 1);
    const b = beats[k], from = starts[k], len = (starts[k + 1] ?? total) - from, tb = t - from;
    const inIt = [b.who, b.what, b.to, b.with ?? -1].filter((i) => i >= 0), mid = (o, i, q = 0.5) => V(o.x, o.y + body[i].tall * q * Math.max(0.2, o.scale), o.z);
    if (place.tick) place.tick(t);
    set.look.tick(t);
    const lookAt = b.what >= 0 ? b.what : b.who, L = mid(s[lookAt], lookAt, body[lookAt].person ? 0.92 : 0.6);
    lamp.intensity = 0;
    set.cast.forEach((o, i) => {
      const q = s[i];
      if (o.c.person) {
        o.sizes = body.map((x) => x.wide);
        o.talls = body.map((x) => x.tall);
        act1(o, s, film, t, i, {since: tb, look: {i: lookAt, x: L.x, y: L.y, z: L.z}});
        return;
      }
      o.root.visible = q.scale > 0.01;
      o.root.position.set(q.x, q.y + (place.still || (body[i].y > 0 && !body[i].stand) ? 0.03 * Math.sin(t * 1.3 + i) * (q.air ? 0 : 1) : 0), q.z);
      o.root.scale.setScalar(Math.max(0.001, q.scale));
      o.tick(t, q);
      if (o.c.axle) o.pivot.rotation.set(0, 0, -q.turn);           // a wheel or a gear turns about its axle
      else o.pivot.rotation.set(0, ["spin", "heat"].includes(o.c.gauge) ? 0 : q.turn, 0);
      const v = Math.hypot(q.vx, q.vz);
      if (o.c.round && v > 0.02) o.axis = V(q.vz, 0, -q.vx).normalize();
      if (o.c.round && q.went > 0) {                                // rolls exactly as far as it travels
        const last = o.axis || V(0, 0, -1);
        o.pivot.quaternion.setFromAxisAngle(last, q.went / (o.c.tall / 2));
      } else o.pivot.rotation.z = q.spin || 0;                       // a thrown thing turns over as computed, and settles on its base
      const got = b.do === "send" && b.to === i ? clamp((tb - 1.1) / 0.3) * (0.75 + 0.25 * Math.sin(tb * 9)) : 0, lit = Math.max(q.glow, got);   // it lights up as things arrive
      o.skins.forEach(([m, was, k0]) => { m.emissive.copy(was).lerp(new THREE.Color(o.c.light ? o.c.color || "#ffc65a" : C.accent), lit * (o.c.light ? 0.9 : 0.3)); m.emissiveIntensity = Math.max(k0, (o.c.light ? 2.2 : 0.5) * lit); });
      o.halo.material.color.set(o.c.light && o.c.color ? o.c.color : "#ffffff");      // a red lamp gives red light
      o.halo.visible = lit > 0.02 && o.root.visible;
      o.halo.position.copy(mid(q, i, o.c.light ? 0.62 : 0.5)).add(V(0, 0, o.c.light ? 0.02 : -body[i].wide - 0.05));
      o.halo.scale.setScalar(Math.max(o.c.tall, body[i].wide * 2) * (o.c.light ? 2.8 : 2) * (0.6 + 0.4 * lit));
      o.halo.material.opacity = lit * (o.c.light ? 0.95 : 0.7);
      if (o.c.light && lit > 0.02) { lamp.position.copy(o.halo.position).add(V(0, 0, 0.3)); lamp.intensity = 9 * lit; lamp.color.set(o.c.color || "#ffd9a0"); }
    });
    // packets fly from who to whom, one after another, in an arc
    const sends = b.do === "send";
    packets.forEach((m, j) => {
      const u = (tb - 0.2 - j * 0.32) / 0.95, n = Math.floor(u / (packets.length * 0.32 / 0.95)), q = u - Math.max(0, n) * (packets.length * 0.32 / 0.95);
      m.visible = sends && q > 0 && q < 1;
      if (!m.visible) return;
      const line = cables[`${b.who}-${b.to}`];
      if (line) { m.position.copy(line.getPoint(ease(q))); return; }
      const a = mid(s[b.who], b.who, 0.65), z = mid(s[b.to], b.to, 0.6);
      m.position.copy(a.lerp(z, ease(q))).add(V(0, 0.5 * Math.sin(q * Math.PI), 0));
      m.rotation.set(t * 4, t * 3, 0);
    });
    // the path of what is in the air, and how fast and how hard things are pushed
    const flying = s.findIndex((q, i) => q.air && !body[i].person);
    trail.forEach((m, j) => {
      const past = flying >= 0 ? moment(film, Math.max(0, t - (j + 1) * 0.045))[flying] : null;
      m.visible = !!(past && past.air);
      if (m.visible) m.position.copy(mid(past, flying));
    });
    speed.g.visible = force.g.visible = false;
    const mover = b.what >= 0 && !body[b.what].person ? b.what : b.who;
    if (e.arrows && !body[mover].person) {
      const q = s[mover], v = V(q.vx, q.vy, q.vz), top = mid(q, mover, 1).add(V(0, 0.22, 0)), pull = s[b.who].force;
      speed.set(top, v.lengthSq() ? v : V(1, 0, 0), Math.min(1.6, v.length() * 0.32));
      if (speed.g.visible) tags.push({text: "velocity", at: top.clone().addScaledVector(v, 0.32).add(V(0, 0.12, 0)), c: "#37b6c9", small: true});
      if (pull) {
        const d = V(Math.cos(s[b.who].face), 0, -Math.sin(s[b.who].face)), a = mid(q, mover, 0.5).add(V(0, 0, body[mover].wide + 0.1));
        force.set(a, d, Math.min(1.3, pull / 130));
        tags.push({text: "force", at: a.clone().addScaledVector(d, pull / 130).add(V(0, 0.16, 0)), c: "#e8543f", small: true});
      }
    }
    // the shot comes from the camera path worked out for the whole story, smoothed: it moves, it never jumps
    const [cx, cy, cz, A, pitch, D, lookY] = set.track[clamp(Math.round(t * fps), 0, set.track.length - 1)];
    cam.position.set(cx + Math.sin(A) * Math.cos(pitch) * D, Math.max(0.35, cy + Math.sin(pitch) * D), cz + Math.cos(A) * Math.cos(pitch) * D);
    if (!place.outdoor && !place.black) cam.position.x = Math.max(-8.8, Math.min(8.8, cam.position.x));
    cam.lookAt(cx, lookY, cz);
    cam.updateMatrixWorld();
    // name tags over whoever is in this beat
    const plain = (c) => [c.name.toLowerCase(), c.name.toLowerCase().replace(/s$/, "")].includes(c.is);      // a gear called "gear" says nothing a viewer cannot see
    inIt.filter((i, j) => inIt.indexOf(i) === j && s[i].scale > 0.3 && cast[i].is !== "card" && !plain(cast[i])).forEach((i) => tags.push({text: cast[i].name, at: mid(s[i], i, 1).add(V(0, 0.2, 0)), c: C.text}));
  }
  const canvas = useCanvas({scene: set && set.scene, cam, hdr: set && set.place.outdoor ? assets.world.hdr : null, w, h,
                            light: !set ? 1 : set.place.black ? 0.12 : set.place.dim ? 0.55 : set.place.outdoor ? 0.7 : 0.45, exposure: 0.95 * (set ? set.look.exposure : 1)});
  useEffect(() => { if (assets) continueRender(handle); }, [assets, handle]);

  const fs = Math.max(24, Math.min(40, Math.min(w, h) / 27)), b = beats[k], p = ease(clamp((t - (set ? set.starts[k] : 0)) / 0.35));
  const shown = [];
  tags.forEach((g) => {                                             // on screen, and never on top of each other
    const v = g.at.clone().project(cam);
    if (v.z > 1 || Math.abs(v.x) > 0.96 || Math.abs(v.y) > 1.1) return;
    const size = g.small ? fs * 0.62 : fs * 0.74, wide = g.text.length * size * 0.58 + 36, tall = size * 1.7;
    const x = Math.max(wide / 2 + 20, Math.min(w - wide / 2 - 20, (v.x * 0.5 + 0.5) * w));
    let y = Math.max(h * 0.24, Math.min(h * (h > w ? 0.7 : 0.8), (0.5 - v.y * 0.5) * h));
    for (let n = 0; n < 6; n++) {
      const hit = shown.find((o) => Math.abs(o.x - x) < (o.wide + wide) / 2 && Math.abs(o.y - y) < (o.tall + tall) / 2 + 4);
      if (!hit) break;
      y = hit.y - (hit.tall + tall) / 2 - 6;
    }
    shown.push({...g, x, y, wide, tall, size});
  });
  const board = (e.board || []).filter((x) => frame >= x.at).pop(), since = board ? ease(clamp((frame - board.at) / 10)) : 0;      // the formula being explained
  const pill = {borderRadius: 18, background: alpha(C.bg, 0.82), fontFamily: FONT.body, alignSelf: "flex-start"};
  return (
    <div style={{position: "relative", width: w, height: h, opacity: ease((frame - t0) / 12)}}>
      <canvas ref={canvas} style={{width: w, height: h, filter: set && set.look.grade ? set.look.grade.filter : undefined}}/>
      {set && set.look.grade ? <div style={{position: "absolute", inset: 0, background: set.look.grade.over, mixBlendMode: set.look.grade.blend}}/> : null}
      {shown.map((g, j) => (
        <div key={j} style={{position: "absolute", left: g.x, top: g.y, transform: "translate(-50%, -50%)", opacity: p, whiteSpace: "nowrap", padding: `${g.size * 0.22}px 18px`,
                             borderRadius: 100, background: g.small ? g.c : alpha(C.bg, 0.8), color: g.small ? "#101216" : g.c, border: g.small ? "none" : `2px solid ${alpha(C.accent, 0.8)}`,
                             fontFamily: FONT.body, fontWeight: 700, fontSize: g.size}}>{g.text}</div>
      ))}
      <div style={{position: "absolute", left: 60, top: h > w ? 230 : 92, display: "flex", flexDirection: "column", gap: 14, maxWidth: w * 0.66}}>
        {b && b.say ? <div style={{...pill, padding: "10px 28px", fontWeight: 800, fontSize: fs * 1.15, color: C.accent, opacity: p}}>{b.say}</div> : null}
        {e.rule && !board ? <div style={{...pill, padding: "6px 22px", fontWeight: 600, fontSize: fs * 0.68, color: C.text}}>{e.rule}</div> : null}
        {board ? <div key={board.at} style={{...pill, padding: "14px 34px", border: `2px solid ${alpha(C.accent, 0.8)}`, opacity: since}}><FitTex tex={board.tex} color={C.text} size={fs * 1.4} max={w * 0.29}/></div> : null}
      </div>
    </div>
  );
};

export const PLAY3D = {play: Play};
