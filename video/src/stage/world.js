// The things on the stage, built from simple solids: people with joints, a cut-away bus, a road and its street.
// Everything is made in code, so there is nothing to download and nothing to license. The bus faces +x; the camera
// side is +z. To add a thing to the world, add a builder here that returns a THREE.Group.
import * as THREE from "three";

const mats = new Map();
export const mat = (color, more = {}) => {
  const key = color + JSON.stringify(more);
  if (!mats.has(key)) mats.set(key, new THREE.MeshStandardMaterial({color, roughness: 0.65, metalness: 0.05, ...more}));
  return mats.get(key);
};
export const mesh = (geo, color, x = 0, y = 0, z = 0, more) => {
  const m = new THREE.Mesh(geo, mat(color, more));
  m.position.set(x, y, z);
  m.castShadow = m.receiveShadow = true;
  return m;
};
const box = (w, h, d, color, x, y, z, more) => mesh(new THREE.BoxGeometry(w, h, d), color, x, y, z, more);
const ball = (r, color, x, y, z, more) => mesh(new THREE.SphereGeometry(r, 24, 16), color, x, y, z, more);
const rod = (r, len, color, x, y, z, more) => mesh(new THREE.CylinderGeometry(r, r, len, 16), color, x, y, z, more);
const limb = (r, len, color) => mesh(new THREE.CapsuleGeometry(r, Math.max(0.01, len - r), 6, 14), color, 0, -len / 2, 0);
const group = (...kids) => {
  const g = new THREE.Group();
  if (kids.length) g.add(...kids);
  return g;
};
const seeded = (seed) => () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);

// a person about 1.7 m tall, feet at the origin, facing +x. Joints are groups: set their rotation.z to pose them
// (positive swings a hanging limb forward).
export const person = ({shirt = "#e0a020", pants = "#2b3a55", skin = "#c98f6b", hair = "#1d1512"} = {}) => {
  const root = group(), tip = group();                  // tip: the whole body tips about the ankles
  root.add(tip);
  const leg = (side) => {
    const hip = group(), knee = group();
    hip.position.set(0, 0.86, side * 0.11);
    knee.position.y = -0.43;
    hip.add(limb(0.085, 0.43, pants), knee);
    knee.add(limb(0.07, 0.4, pants), box(0.24, 0.09, 0.13, "#20242b", 0.05, -0.42, 0));
    tip.add(hip);
    return {hip, knee};
  };
  const legs = [leg(-1), leg(1)];
  const chest = group();
  chest.position.y = 0.86;
  tip.add(chest);
  chest.add(mesh(new THREE.CapsuleGeometry(0.17, 0.34, 8, 20), shirt, 0, 0.3, 0), rod(0.06, 0.1, skin, 0, 0.6, 0));
  const head = group(ball(0.16, skin, 0, 0, 0),
    mesh(new THREE.SphereGeometry(0.172, 24, 16, 0, Math.PI * 2, 0, Math.PI * 0.52), hair, -0.012, 0.012, 0),
    ball(0.022, "#14100e", 0.145, 0.015, -0.055), ball(0.022, "#14100e", 0.145, 0.015, 0.055), ball(0.028, skin, 0.165, -0.025, 0));
  head.position.y = 0.76;
  chest.add(head);
  const arm = (side) => {
    const shoulder = group(), elbow = group(), hand = group(ball(0.062, skin, 0, 0, 0));
    shoulder.position.set(0, 0.48, side * 0.23);
    elbow.position.y = -0.3;
    hand.position.y = -0.3;
    shoulder.add(limb(0.06, 0.3, shirt), elbow);
    elbow.add(limb(0.048, 0.28, skin), hand);
    chest.add(shoulder);
    return {shoulder, elbow, hand};
  };
  const arms = [arm(-1), arm(1)];
  return {root, tip, chest, head, legs, arms};
};

export const sit = (p) => {                              // on a seat 0.5 m high
  p.tip.position.y = -0.34;
  p.legs.forEach(({hip, knee}) => { hip.rotation.z = 1.5; knee.rotation.z = -1.5; });
  p.arms.forEach(({shoulder, elbow}) => { shoulder.rotation.z = 0.35; elbow.rotation.z = 0.9; });
};

const wheel = () => {
  const g = group(mesh(new THREE.CylinderGeometry(0.46, 0.46, 0.3, 28), "#17181c", 0, 0, 0),
    mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.32, 20), "#b9bec6", 0, 0, 0, {metalness: 0.8, roughness: 0.35}),
    box(0.36, 0.33, 0.06, "#70767f", 0, 0, 0), box(0.06, 0.33, 0.36, "#70767f", 0, 0, 0));
  g.rotation.x = Math.PI / 2;
  return g;
};

// the bus, its near side cut away: floor 0.9 up, 7 m long, 2.5 wide, roof at 3.2
export const bus = (paint = "#d9481f") => {
  const g = group(), F = 0.9;
  g.add(box(7, 0.14, 2.5, "#3a3f49", 0, F - 0.07, 0), box(7.1, 0.16, 2.6, paint, 0, 3.22, 0));
  g.add(box(7, 0.95, 0.08, paint, 0, F + 0.4, -1.25), box(7, 0.3, 0.08, paint, 0, 3.0, -1.25));     // far wall
  for (let k = 0; k <= 5; k++) g.add(box(0.12, 1.3, 0.08, paint, -3.45 + k * 1.38, 2.2, -1.25));
  g.add(box(6.9, 1.2, 0.02, "#bfe6ff", 0, 2.25, -1.27, {transparent: true, opacity: 0.16}));
  g.add(box(7, 0.34, 0.08, paint, 0, F - 0.12, 1.25));                                              // near skirt
  [-3.45, 3.45].forEach((x) => g.add(box(0.1, 2.25, 0.1, paint, x, 2.04, 1.25)));
  g.add(box(0.1, 0.95, 2.5, paint, -3.5, F + 0.4, 0), box(0.1, 0.8, 2.5, paint, 3.5, F + 0.33, 0));
  g.add(box(0.06, 1.3, 2.4, "#bfe6ff", 3.5, 2.35, 0, {transparent: true, opacity: 0.2}));
  g.add(box(0.14, 0.16, 0.3, "#fff2c2", 3.57, F + 0.1, 0.8, {emissive: "#ffdd88", emissiveIntensity: 1.4}));
  g.add(box(0.14, 0.16, 0.3, "#ff5548", -3.57, F + 0.1, 0.8, {emissive: "#ff3322", emissiveIntensity: 1}));
  const rail = rod(0.03, 6.6, "#e8b64a", 0, 2.85, -0.35, {metalness: 0.7, roughness: 0.3});
  rail.rotation.z = Math.PI / 2;
  g.add(rail);
  [-1.6, 1.9].forEach((x) => g.add(rod(0.03, 2.3, "#e8b64a", x, 2.0, -0.8, {metalness: 0.7, roughness: 0.3})));
  const seatX = [-2.8, -1.95, -1.1, 1.3, 2.15];
  seatX.forEach((x) => g.add(box(0.55, 0.12, 0.62, "#2f5d8a", x, F + 0.45, -0.86), box(0.12, 0.75, 0.62, "#2f5d8a", x - 0.27, F + 0.86, -0.86),
    box(0.1, 0.45, 0.5, "#555b66", x, F + 0.2, -0.86)));
  const wheels = [-2.35, 2.35].flatMap((x) => [-1.15, 1.15].map((z) => {
    const holder = group(wheel());
    holder.position.set(x, 0.46, z);
    g.add(holder);
    return holder;
  }));
  return {root: g, floor: F, wheels, seatX};
};

// a stretch of road with its roadside, repeated every `span` metres so it can slide past for ever
export const street = (env = "city", span = 48) => {
  const rnd = seeded(env === "city" ? 11 : env === "village" ? 23 : 37);
  const g = group();
  const ground = env === "highway" ? "#8a7a55" : "#4f7a3a";
  g.add(box(200, 0.1, 80, ground, 0, -0.1, -24), box(200, 0.1, 7, "#2d3037", 0, -0.04, 0.4));
  g.add(box(200, 0.06, 1.4, "#8d8f94", 0, 0.01, -3.7), box(200, 0.02, 0.12, "#e8e6df", 0, 0.02, -2.6), box(200, 0.02, 0.12, "#e8e6df", 0, 0.02, 3.4));
  const tile = () => {
    const t = group();
    for (let x = 0; x < span; x += 4) t.add(box(1.8, 0.02, 0.14, "#f2c94c", x, 0.02, 2.1));
    for (let x = 1; x < span; x += env === "city" ? 6 : 3.4) {
      const z = -6 - rnd() * 4;
      if (env === "city") {
        const h = 3 + rnd() * 7, w = 3 + rnd() * 2.2, c = ["#b7765a", "#8f9bb3", "#d8c7a0", "#6f8f8a", "#a5677a"][Math.floor(rnd() * 5)];
        t.add(box(w, h, 3, c, x, h / 2, z - 2.5));
        for (let fy = 1.1; fy < h - 0.6; fy += 1.2) for (let fx = -w / 2 + 0.6; fx < w / 2 - 0.3; fx += 0.95)
          t.add(box(0.5, 0.65, 0.05, "#ffe9a8", x + fx, fy, z - 0.98, {emissive: "#ffcf66", emissiveIntensity: rnd() > 0.55 ? 0.7 : 0.05}));
      } else if (env === "village" && rnd() > 0.55) {
        const roof = mesh(new THREE.ConeGeometry(2, 1.3, 4), "#a8442e", x, 2.65, z - 1);
        roof.rotation.y = Math.PI / 4;
        t.add(box(2.6, 2, 2.2, "#e7d3ad", x, 1, z - 1), roof, box(0.6, 1.1, 0.05, "#6a4528", x, 0.55, z + 0.12));
      } else if (rnd() > (env === "highway" ? 0.6 : 0)) {
        const h = 1.4 + rnd() * 1.4;
        t.add(rod(0.14, h, "#6b4a2f", x, h / 2, z), ball(0.7 + rnd() * 0.6, rnd() > 0.5 ? "#3f7d3a" : "#5c9448", x, h + 0.5, z));
      }
    }
    for (let x = 3; x < span; x += 12) t.add(rod(0.06, 4, "#555a63", x, 2, -3.2), box(0.5, 0.14, 0.24, "#fff0c0", x + 0.2, 4, -3.2,
      {emissive: "#ffd57a", emissiveIntensity: 1}));
    return t;
  };
  const one = tile();
  const tiles = [one, one.clone(), one.clone()];
  g.add(...tiles);
  return {root: g, slide: (x) => tiles.forEach((t, k) => { t.position.x = (k - 1) * span - (x % span) - span / 2; })};
};
