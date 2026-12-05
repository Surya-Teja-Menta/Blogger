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
import {useLayoutEffect, useMemo, useRef} from "react";
import {useVideoConfig} from "remotion";
import {React, C, FONT, alpha, clamp, ease} from "./kit";

const NEUTRAL = {steel: "#9aa3ad", brass: "#b8925a", copper: "#b8734a", dark: "#2c3038", white: "#e9e6df"};
const colour = (name) => ({accent: C.accent, cool: C.cool, hot: C.hot, violet: C.violet, text: C.text, muted: C.muted}[name] || NEUTRAL[name] || C.accent);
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
    case "cylinder": return new THREE.CylinderGeometry(a, a, b, 48);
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
      const g = new THREE.ExtrudeGeometry(s, {depth: a, bevelEnabled: false});
      g.translate(0, 0, -a / 2);
      return g;
    }
    default: return new THREE.BoxGeometry(a, b, c);
  }
};

const material = (p, shell, view) => {
  const col = new THREE.Color(colour(p.color));
  const f = {metal: [0.85, 0.28], satin: [0.35, 0.45], matte: [0.0, 0.85], glass: [0.1, 0.05], glow: [0.0, 0.4]}[p.finish] || [0.35, 0.45];
  const m = new THREE.MeshStandardMaterial({color: col, metalness: f[0], roughness: f[1], side: shell ? THREE.DoubleSide : THREE.FrontSide,
                                            envMapIntensity: 1.1});
  if (p.finish === "glass" || (shell && view === "xray")) Object.assign(m, {transparent: true, opacity: p.finish === "glass" ? 0.35 : 0.16, depthWrite: false});
  if (p.finish === "glow") Object.assign(m, {emissive: col, emissiveIntensity: 0.8});
  return m;
};

// ---- the model: built once per picture -----------------------------------------------------------------------------
const build = (e) => {
  const scene = new THREE.Scene(), root = new THREE.Group(), parts = [];
  scene.add(root);
  e.parts.forEach((p, k) => {
    const shell = !!p.shell;
    const mesh = new THREE.Mesh(geometry(p), material(p, shell, e.view));
    const holder = new THREE.Group();             // holder: placement and motion; mesh: the part's own shape
    holder.add(mesh);
    if (shell && e.view === "xray") mesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(mesh.geometry, 25),
                                                                    new THREE.LineBasicMaterial({color: colour(p.color), transparent: true, opacity: 0.55})));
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
    q.rod = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.13, r * 0.13, 1, 20), material({color: "steel", finish: "metal"}, false, e.view));
    q.pin = new THREE.Mesh(new THREE.SphereGeometry(r * 0.2, 20, 14), material({color: "steel", finish: "metal"}, false, e.view));
    (q.p.parent >= 0 && parts[q.p.parent] ? parts[q.p.parent].holder : root).add(q.rod, q.pin);
  });
  // particles along a pipe
  parts.forEach((q) => {
    const tube = q.p.kind === "tube" ? q : parts[q.p.drive];
    if (q.p.motion !== "flow" || !tube || tube.p.kind !== "tube" || triples(tube.p.path).length < 2) return;
    q.curve = new THREE.CatmullRomCurve3(triples(tube.p.path));
    q.dots = Array.from({length: Math.max(3, Math.min(40, q.p.count))}, () => new THREE.Mesh(
      new THREE.SphereGeometry(tube.p.size[0] * 0.55, 14, 10), new THREE.MeshStandardMaterial({color: colour(q.p.color), emissive: colour(q.p.color), emissiveIntensity: 0.9})));
    q.dots.forEach((dt) => tube.holder.add(dt));
  });
  // light: a soft studio room for reflections, a key light, a warm rim in the video's accent colour
  scene.add(new THREE.HemisphereLight("#ffffff", "#20232b", 0.6));
  const key = new THREE.DirectionalLight("#ffffff", 1.6);
  key.position.set(-4, 7, 6);
  const rim = new THREE.DirectionalLight(C.accent, 1.2);
  rim.position.set(5, 3, -6);
  scene.add(key, rim);
  return {scene, root, parts};
};

// ---- the pose at one frame -----------------------------------------------------------------------------------------
const pose = (m, e, t) => {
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
  return {c, r, dist: d0 * k};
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
    return centre(model, Array.from({length: 9}, (_, k) => yawAt((span * k) / 8)), e.view === "exploded" ? 0.9 : 0, w / Math.max(1, h));
  }, [model, w, h, end]);  // eslint-disable-line
  const labels = [];

  // the frame: motion, the view's own move, the parts lit on their words
  pose(model, e, t);
  const explode = e.view === "exploded" ? 0.9 * ease((frame - t0 - 25) / 60) : 0;
  model.parts.forEach((q) => {
    if (explode && q.p.parent < 0) q.holder.position.add(q.home.clone().sub(fit.c).multiplyScalar(explode));
    const at = q.p.at ?? null, lit = at == null ? 0 : clamp((frame - at) / 8) * (0.3 + 0.7 * Math.exp(-Math.max(0, frame - at) / 30));
    const mat = q.mesh.material;
    if (q.p.finish !== "glow") { mat.emissive = new THREE.Color(colour(q.p.color)); mat.emissiveIntensity = 0.9 * lit; }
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
      if (p > 0) labels.push({k: q.k, text: q.p.label, x: (v.x * 0.5 + 0.5) * w, y: (0.5 - v.y * 0.5) * h, p, c: colour(q.p.color)});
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
  useLayoutEffect(() => () => { if (gl.current && gl.current.r) gl.current.r.dispose(); }, []);

  // labels in two columns beside the model, each with a line to its part (they never sit on the model or on each other)
  const fs = Math.max(20, Math.min(34, h / 22)), sides = [[], []];
  labels.forEach((l) => sides[l.x < w / 2 ? 0 : 1].push(l));
  sides.forEach((s) => s.sort((a, b) => a.y - b.y));
  const placed = sides.flatMap((s, side) => s.map((l, j) => ({...l, side, ly: h * 0.12 + ((h * 0.76) * (j + 0.5)) / Math.max(1, s.length)})));
  return (
    <div style={{position: "relative", width: w, height: h, opacity: enter}}>
      <div style={{position: "absolute", left: "18%", right: "18%", bottom: "4%", height: "10%", borderRadius: "50%",
                   background: `radial-gradient(closest-side, ${alpha("#000000", 0.45)}, transparent)`}}/>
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

export const THREE3D = {model3d: Model3D};
