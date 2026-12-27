// model3d: a real 3D model built by the diagram designer from parts, rendered with three.js (WebGL; software WebGL on
// machines without a graphics card, so the render jobs pass --gl=swangle). Anything can be built from the parts: boxes,
// cylinders, spheres, cones, capsules, rings, gears, tubes along a path, springs, lathe profiles (bottles, rockets,
// pistons) and extruded outlines (brackets, wings, walls). Where accuracy matters the motion is computed, not
// animated: a piston follows its crank by the exact crank-slider equation (its connecting rod is drawn for it), gears
// mesh tooth into gap at the ratio of their tooth counts and are placed at the sum of their radii, particles flow
// along a pipe. Views: orbit, push-in, exploded, cut-away (the near half of the casing slides away), x-ray (the casing
// turns to glass) and still. A part named in the narration lights up on its word and gets a label with a leader line.
// Every frame is a pure function of the frame number, so all render machines draw the same picture.
// (blogwriter/vizlib.py declares the fields and checks them.)
import * as THREE from "three";
import {RoomEnvironment} from "three/examples/jsm/environments/RoomEnvironment.js";
import {mergeGeometries} from "three/examples/jsm/utils/BufferGeometryUtils.js";
import {RoundedBoxGeometry} from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import {useLayoutEffect, useMemo, useRef} from "react";
import {useVideoConfig} from "remotion";
import {React, C, FONT, alpha, clamp, ease} from "./kit";

// real materials: colour (sRGB), metalness, roughness, then what makes each read as itself (clear coat, sheen of wet
// tissue, glow, see-through) and its surface grain ("fine" noise, "brushed" metal, "coarse" stone and castings)
// (keep the names in step with PART3D["material"] in blogwriter/vizlib.py)
const MATS = {
  "steel": {c: "#8d949b", m: 1, r: 0.32, grain: "brushed"},
  "aluminium": {c: "#c8ccd1", m: 1, r: 0.28, grain: "brushed"},
  "chrome": {c: "#eceef0", m: 1, r: 0.06},
  "cast iron": {c: "#4b4c4f", m: 0.85, r: 0.62, grain: "coarse"},
  "titanium": {c: "#8b8782", m: 1, r: 0.38, grain: "brushed"},
  "brass": {c: "#c9a05a", m: 1, r: 0.28, grain: "fine"},
  "copper": {c: "#c4744a", m: 1, r: 0.3, grain: "fine"},
  "gold": {c: "#e3b442", m: 1, r: 0.18},
  "rubber": {c: "#1c1d1f", m: 0, r: 0.88, grain: "fine"},
  "black plastic": {c: "#232529", m: 0, r: 0.42, cc: 0.3},
  "white plastic": {c: "#e6e4df", m: 0, r: 0.38, cc: 0.3},
  "red paint": {c: "#9c1a1d", m: 0, r: 0.35, cc: 1},
  "blue paint": {c: "#1d4b94", m: 0, r: 0.35, cc: 1},
  "yellow paint": {c: "#d8a316", m: 0, r: 0.35, cc: 1},
  "green paint": {c: "#2c6638", m: 0, r: 0.35, cc: 1},
  "white paint": {c: "#ecebe6", m: 0, r: 0.35, cc: 1},
  "glass": {c: "#cfe3ea", m: 0, r: 0.04, cc: 1, see: 0.28},
  "ceramic": {c: "#eee8dc", m: 0, r: 0.22, cc: 0.7},
  "muscle": {c: "#5e1216", m: 0, r: 0.5, cc: 0.35, sheen: "#ff8a8a", grain: "fine"},
  "artery": {c: "#8c1c22", m: 0, r: 0.45, cc: 0.35, sheen: "#ff9a9a", grain: "fine"},
  "vein": {c: "#34406e", m: 0, r: 0.45, cc: 0.35, sheen: "#a0b0ff", grain: "fine"},
  "fat": {c: "#d4b26a", m: 0, r: 0.55, cc: 0.3, grain: "fine"},
  "bone": {c: "#e0d6c0", m: 0, r: 0.6, grain: "coarse"},
  "skin": {c: "#d39b7c", m: 0, r: 0.55, sheen: "#ffd0b8", grain: "fine"},
  "wood": {c: "#8a5a33", m: 0, r: 0.7, grain: "brushed"},
  "concrete": {c: "#9a9893", m: 0, r: 0.92, grain: "coarse"},
  "stone": {c: "#7b7770", m: 0, r: 0.85, grain: "coarse"},
  "soil": {c: "#5a3f2a", m: 0, r: 0.95, grain: "coarse"},
  "water": {c: "#2a6f8f", m: 0, r: 0.05, cc: 1, see: 0.45},
  "fire": {c: "#ff7a1a", m: 0, r: 0.5, glow: 2.2},
  "plasma": {c: "#7fd4ff", m: 0, r: 0.5, glow: 2.2},
  "light": {c: "#fff4dc", m: 0, r: 0.5, glow: 2.5},
};
const look = (p) => MATS[p.material] || MATS.steel;

// surface grain, made once from a seeded noise so every render machine draws the same surface
const GRAIN = {};
const grain = (kind) => {
  if (GRAIN[kind] || typeof document === "undefined") return GRAIN[kind];
  const n = 256, cv = document.createElement("canvas"), g = cv.getContext("2d"), img = g.createImageData(n, n);
  let s = 12345;
  const rnd = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
  const base = Array.from({length: n * n}, rnd);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    let v = 0;                                    // brushed: smeared along x; coarse: blotches plus pits; fine: speckle
    if (kind === "brushed") for (let k = -6; k <= 6; k++) v += base[y * n + ((x + k + n) % n)] / 13;
    else if (kind === "coarse") v = 0.6 * base[((y >> 2) * n + (x >> 2)) % (n * n)] + 0.4 * base[y * n + x];
    else v = base[y * n + x];
    const q = 190 + 65 * v, i = 4 * (y * n + x);
    img.data[i] = img.data[i + 1] = img.data[i + 2] = q;
    img.data[i + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(cv);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(kind === "coarse" ? 2 : 4, kind === "coarse" ? 2 : 4);
  return (GRAIN[kind] = t);
};
const AXES = {x: new THREE.Vector3(1, 0, 0), y: new THREE.Vector3(0, 1, 0), z: new THREE.Vector3(0, 0, 1)};
const DEG = Math.PI / 180;
const turnAxis = (p) => (p.kind === "gear" ? "z" : p.kind === "rotor" ? "y" : p.axis);   // gears and rotors turn on their axle
const triples = (v, n = 99) => {
  const out = [];
  for (let k = 0; k + 2 < (v || []).length && out.length < n; k += 3) out.push(new THREE.Vector3(v[k], v[k + 1], v[k + 2]));
  return out;
};

// ---- geometry of one part ------------------------------------------------------------------------------------------
const gearShape = (n, r) => {                     // teeth centred on angles 2*pi*k/n, pitch radius r
  const m = (2 * r) / n, root = r - 1.25 * m, tip = r + m, pitch = (2 * Math.PI) / n, s = new THREE.Shape();
  for (let k = 0; k < n; k++) {
    const a = k * pitch;
    [[root, -0.5], [root, -0.3], [tip, -0.14], [tip, 0.14], [root, 0.3]].forEach(([q, f], j) => {
      const x = Math.cos(a + f * pitch) * q, y = Math.sin(a + f * pitch) * q;
      if (k === 0 && j === 0) s.moveTo(x, y); else s.lineTo(x, y);
    });
  }
  s.closePath();
  const hole = new THREE.Path();
  hole.absarc(0, 0, r * 0.18, 0, Math.PI * 2, true);
  s.holes.push(hole);
  return s;
};

const geometry = (p) => {
  const [a = 1, b = a, c = a] = p.size;
  switch (p.kind) {
    case "cylinder": {                            // turned with softly rounded edges: sharp CG edges read as a toy
      const e = Math.min(a, b / 2) * 0.08, y = b / 2;
      return new THREE.LatheGeometry([[0, -y], [a - e, -y], [a - e * 0.3, -y + e * 0.3], [a, -y + e], [a, y - e], [a - e * 0.3, y - e * 0.3],
                                      [a - e, y], [0, y]].map(([x, z]) => new THREE.Vector2(x, z)), 64);
    }
    case "cone": return new THREE.ConeGeometry(a, b, 48);
    case "sphere": return new THREE.SphereGeometry(a, 48, 32);
    case "capsule": return new THREE.CapsuleGeometry(a, b, 8, 24);
    case "torus": return new THREE.TorusGeometry(a, Math.min(b, a * 0.9), 24, 72);
    case "gear": {
      const g = new THREE.ExtrudeGeometry(gearShape(p.count, a), {depth: b, bevelEnabled: true, bevelSize: a * 0.015, bevelThickness: a * 0.015, bevelSegments: 1, curveSegments: 4});
      g.translate(0, 0, -b / 2);
      return g;
    }
    case "tube": {
      const pts = triples(p.path);
      if (pts.length < 2) return new THREE.CylinderGeometry(a, a, 1, 24);
      return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 24 * pts.length, a, 16, false);
    }
    case "spring": {                              // coil radius a, length b, wire c, p.count turns
      const turns = Math.max(2, p.count), pts = [];
      for (let k = 0; k <= turns * 24; k++) {
        const t = k / 24;
        pts.push(new THREE.Vector3(Math.cos(t * 2 * Math.PI) * a, -b / 2 + (b * k) / (turns * 24), Math.sin(t * 2 * Math.PI) * a));
      }
      return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), turns * 48, Math.min(c, a * 0.4), 10, false);
    }
    case "rotor": {                               // fan / propeller / turbine stage: tip radius a, depth b along y, hub radius c
      const hub = c < a ? c : a * 0.25, depth = Math.min(b, a * 0.6), out = [new THREE.CylinderGeometry(hub, hub, depth * 1.1, 32)];
      for (let k = 0; k < Math.max(2, p.count); k++) {
        const blade = new THREE.BoxGeometry(a - hub * 0.9, depth * 0.9, Math.max(0.01, a * 0.03));
        blade.rotateX(35 * DEG);                  // the blade's pitch
        blade.translate((a + hub * 0.9) / 2, 0, 0);
        blade.rotateY((2 * Math.PI * k) / Math.max(2, p.count));
        out.push(blade);
      }
      return mergeGeometries(out);
    }
    case "lathe": {                               // height a, p.path = radii from the bottom to the top
      const r = (p.path || []).filter((x) => x >= 0);
      const prof = (r.length >= 2 ? r : [1, 1]).map((q, k, all) => new THREE.Vector2(Math.max(0.001, q), -a / 2 + (a * k) / (all.length - 1)));
      return new THREE.LatheGeometry(prof, 64);
    }
    case "extrude": {                             // depth a, p.path = an outline x, y, x, y ...
      const v = p.path || [], s = new THREE.Shape();
      for (let k = 0; k + 1 < v.length; k += 2) (k ? s.lineTo(v[k], v[k + 1]) : s.moveTo(v[k], v[k + 1]));
      if (v.length < 6) { s.moveTo(-0.5, -0.5); s.lineTo(0.5, -0.5); s.lineTo(0.5, 0.5); s.lineTo(-0.5, 0.5); }
      const bv = a * 0.06, g = new THREE.ExtrudeGeometry(s, {depth: Math.max(0.01, a - 2 * bv), bevelEnabled: true, bevelSize: bv, bevelThickness: bv, bevelSegments: 2});
      g.translate(0, 0, -a / 2 + bv);
      return g;
    }
    default: return new RoundedBoxGeometry(a, b, c, 3, Math.min(a, b, c) * 0.06);
  }
};

const material = (p, shell, view) => {
  const L = look(p), col = new THREE.Color(p.tint || L.c), tex = L.grain && grain(L.grain);      // tint: the colour the words give it
  const m = new THREE.MeshPhysicalMaterial({color: col, metalness: L.m, roughness: L.r, side: shell ? THREE.DoubleSide : THREE.FrontSide,
                                            clearcoat: L.cc || 0, clearcoatRoughness: 0.12, envMapIntensity: L.m ? 1.25 : 0.9});
  if (tex) Object.assign(m, {roughnessMap: tex, bumpMap: tex, bumpScale: L.grain === "coarse" ? 1.6 : 0.6});
  if (L.sheen) Object.assign(m, {sheen: 0.6, sheenRoughness: 0.4, sheenColor: new THREE.Color(L.sheen)});
  if (L.see || (shell && view === "xray")) Object.assign(m, {transparent: true, opacity: L.see || 0.16, depthWrite: false});
  if (L.glow) Object.assign(m, {emissive: col, emissiveIntensity: L.glow});
  return m;
};

// ---- the model: built once per picture -----------------------------------------------------------------------------
export const build = (e) => {
  const scene = new THREE.Scene(), root = new THREE.Group(), parts = [];
  scene.add(root);
  e.parts.forEach((p, k) => {
    const shell = !!p.shell;
    const mesh = new THREE.Mesh(geometry(p), material(p, shell, e.view));
    const holder = new THREE.Group();             // holder: placement and motion; mesh: the part's own shape
    holder.add(mesh);
    mesh.castShadow = mesh.receiveShadow = !(shell && e.view === "xray");
    if (shell && e.view === "xray") mesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(mesh.geometry, 25),
                                                                    new THREE.LineBasicMaterial({color: look(p).c, transparent: true, opacity: 0.55})));
    const base = new THREE.Euler(...(p.rot || [0, 0, 0]).map((d) => d * DEG));
    const pos = new THREE.Vector3(...p.pos);
    parts.push({p, k, holder, mesh, base, pos: pos.clone(), home: pos.clone(), shell, angle: 0});
  });
  parts.forEach((q) => ((q.p.parent >= 0 && parts[q.p.parent] ? parts[q.p.parent].holder : root).add(q.holder)));
  // gears driven by a gear sit at the sum of the two pitch radii, along the direction the designer gave
  parts.forEach((q) => {
    const d = parts[q.p.drive];
    if (q.p.motion !== "mesh" || !d || d.p.kind !== "gear" || q.p.kind !== "gear") return;
    const inv = new THREE.Quaternion().setFromEuler(d.base).invert();
    const off = q.home.clone().sub(d.home).applyQuaternion(inv);
    off.z = 0;
    if (off.lengthSq() < 1e-6) off.set(1, 0, 0);
    off.setLength(d.p.size[0] + q.p.size[0]);
    q.phi = Math.atan2(off.y, off.x);
    q.home = d.home.clone().add(off.applyQuaternion(new THREE.Quaternion().setFromEuler(d.base)));
  });
  // a piston: its connecting rod and the crank pin are drawn for it
  parts.forEach((q) => {
    if (q.p.motion !== "crank" || !parts[q.p.drive]) return;
    const r = Math.max(0.05, q.p.amount);
    q.rod = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.13, r * 0.13, 1, 20), material({material: "steel"}, false, e.view));
    q.pin = new THREE.Mesh(new THREE.SphereGeometry(r * 0.2, 20, 14), material({material: "steel"}, false, e.view));
    q.rod.castShadow = q.pin.castShadow = true;
    (q.p.parent >= 0 && parts[q.p.parent] ? parts[q.p.parent].holder : root).add(q.rod, q.pin);
  });
  // particles along a pipe
  parts.forEach((q) => {
    const tube = q.p.kind === "tube" ? q : parts[q.p.drive];
    if (q.p.motion !== "flow" || !tube || tube.p.kind !== "tube" || triples(tube.p.path).length < 2) return;
    q.curve = new THREE.CatmullRomCurve3(triples(tube.p.path));
    q.dots = Array.from({length: Math.max(3, Math.min(40, q.p.count))}, () => new THREE.Mesh(
      new THREE.SphereGeometry(tube.p.size[0] * 0.55, 14, 10), new THREE.MeshStandardMaterial({color: look(q.p).c, emissive: look(q.p).c, emissiveIntensity: 1.2})));
    q.dots.forEach((dt) => tube.holder.add(dt));
  });
  // light like a product shoot: a studio room for reflections, a warm key that casts soft shadows (placed once the
  // model's size is known), a cool fill, a rim in the video's accent colour, and a floor that only shows the shadow
  scene.add(new THREE.HemisphereLight("#fff6ea", "#1a1d24", 0.35));
  const key = new THREE.DirectionalLight("#fff1de", 2.2);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.radius = 6;
  const fill = new THREE.DirectionalLight("#cfe0ff", 0.5);
  const rim = new THREE.DirectionalLight(C.accent, 0.9);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.ShadowMaterial({opacity: 0.45}));
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(key, key.target, fill, rim, floor);
  return {scene, root, parts, key, fill, rim, floor};
};

// ---- the pose at one frame -----------------------------------------------------------------------------------------
export const pose = (m, e, t) => {
  const {parts} = m;
  parts.forEach((q) => {                          // own motions first (cranks and drive gears)
    const {p} = q, w = 2 * Math.PI * p.speed, ph = p.phase * DEG, axis = AXES[turnAxis(p)];
    q.holder.position.copy(q.home);
    q.holder.quaternion.setFromEuler(q.base);
    q.holder.scale.setScalar(1);
    if (p.motion === "spin") q.angle = w * t + ph;
    if (p.motion === "swing") q.angle = p.amount * DEG * 10 * Math.sin(w * t + ph);
    if (p.motion === "spin" || p.motion === "swing") q.holder.rotateOnAxis(axis, q.angle);
    if (p.motion === "slide") q.holder.translateOnAxis(axis, p.amount * Math.sin(w * t + ph));
    if (p.motion === "pulse") q.holder.scale.setScalar(1 + 0.15 * Math.min(1, p.amount) * Math.max(0, Math.sin(w * t + ph)) ** 3);
    if (p.motion === "orbit") q.holder.position.copy(q.home.clone().applyAxisAngle(AXES[p.axis], w * t + ph));
  });
  parts.forEach((q) => {                          // then what they drive
    const {p} = q, d = parts[p.drive];
    if (p.motion === "mesh" && d && q.phi != null) {
      const n1 = d.p.count, n2 = p.count;
      q.angle = q.phi + Math.PI + Math.PI / n2 - (n1 / n2) * (d.angle - q.phi);
      q.holder.rotateOnAxis(AXES.z, q.angle);
    }
    if (p.motion === "crank" && d) {              // the exact crank-slider: x = r cos(th) + sqrt(L^2 - r^2 sin^2(th))
      const A = AXES[turnAxis(d.p)].clone().applyEuler(d.base);
      const U = AXES[p.axis].clone().applyEuler(q.base);
      U.sub(A.clone().multiplyScalar(U.dot(A))).normalize();
      const V = A.clone().cross(U), r = Math.max(0.05, p.amount), th = d.angle + p.phase * DEG;
      const L = Math.max(1.6 * r, Math.abs(q.home.clone().sub(d.home).dot(U)));
      const pin = d.home.clone().add(U.clone().multiplyScalar(r * Math.cos(th))).add(V.clone().multiplyScalar(r * Math.sin(th)));
      const x = r * Math.cos(th) + Math.sqrt(Math.max(0, L * L - (r * Math.sin(th)) ** 2));
      q.holder.position.copy(d.home.clone().add(U.clone().multiplyScalar(x)));
      const span = q.holder.position.clone().sub(pin);
      q.rod.position.copy(pin.clone().add(span.clone().multiplyScalar(0.5)));
      q.rod.scale.set(1, span.length(), 1);
      q.rod.quaternion.setFromUnitVectors(AXES.y, span.clone().normalize());
      q.pin.position.copy(pin);
    }
    if (q.dots) q.dots.forEach((dt, j) => dt.position.copy(q.curve.getPointAt(((j / q.dots.length + p.speed * 0.25 * t) % 1 + 1) % 1)));
  });
};

const FOV = 30, LIFT = 0.36;
const camera = (c, r, yaw, dist, aspect) => {
  const cam = new THREE.PerspectiveCamera(FOV, aspect, r * 0.05, r * 40);
  cam.position.set(c.x + Math.sin(yaw) * Math.cos(LIFT) * dist, c.y + Math.sin(LIFT) * dist, c.z + Math.cos(yaw) * Math.cos(LIFT) * dist);
  cam.lookAt(c);
  cam.updateMatrixWorld();
  return cam;
};

// the camera distance that keeps the whole model in view (clear of the label columns) from every angle the shot turns to
const centre = (m, yaws, explode, aspect) => {
  m.root.updateMatrixWorld(true);
  const b = new THREE.Box3().setFromObject(m.root), c = b.getCenter(new THREE.Vector3());
  const r = Math.max(0.5, b.getSize(new THREE.Vector3()).length() / 2) * (1 + explode), d0 = r / Math.sin((FOV / 2) * DEG);
  if (explode) {                                  // measured fully exploded: the parts at their furthest
    m.parts.forEach((q) => q.p.parent < 0 && q.holder.position.add(q.home.clone().sub(c).multiplyScalar(explode)));
    m.root.updateMatrixWorld(true);
  }
  const pts = [];                                 // the model's own surface points: a box's corners overshoot round things
  m.root.traverse((o) => {
    const v = o.isMesh && o.geometry.attributes.position;
    for (let k = 0, step = v ? Math.max(1, Math.floor(v.count / 300)) : 1; v && k < v.count; k += step) {
      pts.push(new THREE.Vector3().fromBufferAttribute(v, k).applyMatrix4(o.matrixWorld));
    }
  });
  let k = 1;
  for (let pass = 0; pass < 2; pass++) {          // perspective is not linear in distance: a second pass settles it
    let worst = 0.3;
    yaws.forEach((yaw) => {
      const cam = camera(c, r, yaw, d0 * k, aspect);
      pts.forEach((v) => { const p = v.clone().project(cam); worst = Math.max(worst, Math.abs(p.x) / 0.7, Math.abs(p.y) / 0.88); });
    });
    k *= worst;
  }
  return {c, r, dist: d0 * k, low: Math.min(...pts.map((v) => v.y))};
};

// ---- the component -------------------------------------------------------------------------------------------------
export const Model3D = ({e, w, h, frame, end}) => {
  const ref = useRef(null), gl = useRef(null);
  const {fps} = useVideoConfig();
  const model = useMemo(() => build(e), [JSON.stringify({parts: e.parts, view: e.view})]);    // eslint-disable-line react-hooks/exhaustive-deps
  const t0 = e.at ?? 0, t = Math.max(0, frame - t0) / fps;
  const turns = e.view === "orbit" || e.view === "exploded" || e.view === "cutaway" || e.view === "xray";
  const yawAt = (s) => 0.4 + (turns ? 0.07 * s : 0.05 * Math.sin(s * 0.4));   // a slow partial turn keeps the model large
  const fit = useMemo(() => {
    pose(model, e, 0);
    const span = Math.max(1, (end - t0) / fps);
    const f = centre(model, Array.from({length: 9}, (_, k) => yawAt((span * k) / 8)), e.view === "exploded" ? 0.9 : 0, w / Math.max(1, h));
    const {key, fill, rim, floor} = model, R = f.r, at = (x, y, z) => f.c.clone().add(new THREE.Vector3(x, y, z).multiplyScalar(R * 2));
    key.position.copy(at(-0.6, 1.4, 0.9));        // the lights stay put while the camera turns, as in a studio
    key.target.position.copy(f.c);
    Object.assign(key.shadow.camera, {left: -R * 1.4, right: R * 1.4, top: R * 1.4, bottom: -R * 1.4, near: R * 0.1, far: R * 8});
    key.shadow.camera.updateProjectionMatrix();
    Object.assign(key.shadow, {bias: -0.0004, normalBias: R * 0.004});
    fill.position.copy(at(1.2, 0.4, 0.8));
    rim.position.copy(at(0.8, 0.9, -1.4));
    floor.position.set(f.c.x, f.low - R * 0.01, f.c.z);
    floor.scale.setScalar(R * 8);
    return f;
  }, [model, w, h, end]);  // eslint-disable-line
  const labels = [];

  // the frame: motion, the view's own move, the parts lit on their words
  pose(model, e, t);
  const explode = e.view === "exploded" ? 0.9 * ease((frame - t0 - 25) / 60) : 0;
  model.parts.forEach((q) => {
    if (explode && q.p.parent < 0) q.holder.position.add(q.home.clone().sub(fit.c).multiplyScalar(explode));
    const at = q.p.at ?? null, lit = at == null ? 0 : clamp((frame - at) / 8) * Math.exp(-Math.max(0, frame - at) / 30);   // a flash, then its true colour
    const mat = q.mesh.material;
    if (!look(q.p).glow) { mat.emissive = new THREE.Color(C.accent); mat.emissiveIntensity = 0.55 * lit; }
  });
  model.root.updateMatrixWorld(true);
  const enter = ease((frame - t0) / 24);
  model.root.scale.setScalar(0.88 + 0.12 * enter);
  const cam = camera(fit.c, fit.r, yawAt(t), fit.dist * (e.view === "push" ? 1.3 - 0.3 * ease(t / 8) : 1), w / Math.max(1, h));
  // the cut-away: a plane facing the camera slides from in front of the model to its centre, through the casing only
  const toCam = cam.position.clone().sub(fit.c).normalize();
  const cut = e.view === "cutaway" ? fit.r * (1.1 - 1.1 * ease((frame - t0 - 20) / 50)) : null;
  model.parts.forEach((q) => {
    q.mesh.material.clippingPlanes = cut != null && q.shell ? [new THREE.Plane(toCam.clone().negate(), toCam.dot(fit.c) + cut)] : [];
    if (q.p.label) {                              // a label with a line to its part, once the part is named (or its turn comes)
      const at = q.p.at ?? t0 + 30 + q.k * 12, p = clamp((frame - at) / 12);
      const v = q.mesh.getWorldPosition(new THREE.Vector3()).project(cam);
      if (p > 0) labels.push({k: q.k, text: q.p.label, x: (v.x * 0.5 + 0.5) * w, y: (0.5 - v.y * 0.5) * h, p, c: C.accent});
    }
  });

  useLayoutEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    if (!gl.current) {
      try {
        const r = new THREE.WebGLRenderer({canvas, antialias: true, alpha: true, preserveDrawingBuffer: true});
        r.localClippingEnabled = true;
        r.toneMapping = THREE.ACESFilmicToneMapping;
        r.shadowMap.enabled = true;
        r.shadowMap.type = THREE.PCFSoftShadowMap;
        r.outputColorSpace = THREE.SRGBColorSpace;
        const pm = new THREE.PMREMGenerator(r);
        gl.current = {r, env: pm.fromScene(new RoomEnvironment(), 0.04).texture};
        pm.dispose();
      } catch (err) {
        gl.current = {failed: true};
      }
    }
    if (gl.current.failed) return;
    const {r, env} = gl.current;
    model.scene.environment = env;
    r.setPixelRatio((window.devicePixelRatio || 1) * 1.4);   // the shot may zoom in on it: drawn sharper than its box
    r.setSize(w, h, false);
    r.render(model.scene, cam);
  });
  // the context is given back at once: left to the browser, three stories in a row used up the graphics memory and the render died
  useLayoutEffect(() => () => { if (gl.current && gl.current.r) { gl.current.r.dispose(); gl.current.r.forceContextLoss(); } }, []);

  // labels in two columns beside the model, each with a line to its part (they never sit on the model or on each other)
  const fs = Math.max(20, Math.min(34, h / 22)), sides = [[], []];
  labels.forEach((l) => sides[l.x < w / 2 ? 0 : 1].push(l));
  sides.forEach((s) => s.sort((a, b) => a.y - b.y));
  const placed = sides.flatMap((s, side) => s.map((l, j) => ({...l, side, ly: h * 0.12 + ((h * 0.76) * (j + 0.5)) / Math.max(1, s.length)})));
  return (
    <div style={{position: "relative", width: w, height: h, opacity: enter}}>
      <canvas ref={ref} style={{position: "absolute", left: 0, top: 0, width: w, height: h}}/>
      <svg width={w} height={h} style={{position: "absolute", left: 0, top: 0, overflow: "visible"}}>
        {placed.map((l) => {
          const lx = l.side ? w * 0.86 : w * 0.14;
          return <path key={l.k} d={`M${lx},${l.ly} L${(lx + l.x) / 2},${l.ly} L${l.x},${l.y}`} fill="none" stroke={alpha(l.c, 0.8)}
                       strokeWidth={2.5} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - l.p}/>;
        })}
        {placed.map((l) => <circle key={`d${l.k}`} cx={l.x} cy={l.y} r={6 * l.p} fill={l.c}/>)}
      </svg>
      {placed.map((l) => (
        <div key={`t${l.k}`} style={{position: "absolute", top: l.ly, ...(l.side ? {left: w * 0.86 + 10} : {right: w - w * 0.14 + 10}),
                                     transform: "translateY(-50%)", opacity: l.p, whiteSpace: "nowrap", padding: "6px 16px", borderRadius: 100,
                                     background: alpha(C.panel || C.bg, 0.85), border: `1.5px solid ${alpha(l.c, 0.7)}`,
                                     fontFamily: FONT.body, fontWeight: 700, fontSize: fs, color: C.text}}>{l.text}</div>
      ))}
    </div>
  );
};

export const THREE3D = {model3d: Model3D, object3d: Model3D};     // object3d arrives as a model3d (vizlib)
