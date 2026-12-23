// The stage's world: a textured road under a photographed sky, the street around it, traffic, and the bus. The sky
// and ground textures are from Poly Haven (CC0, video/public/stage/world); everything else is built here. The bus
// faces +x; the usual camera side is +z. To add a thing to the world, add a builder that returns a THREE.Group.
import * as THREE from "three";
import {RGBELoader} from "three/examples/jsm/loaders/RGBELoader.js";
import {RoundedBoxGeometry} from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import {staticFile} from "remotion";

export const seeded = (seed) => () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
const mats = new Map();
export const mat = (color, more = {}) => {
  const key = color + JSON.stringify(more);
  if (!mats.has(key)) mats.set(key, new THREE.MeshStandardMaterial({color, roughness: 0.6, metalness: 0.05, ...more}));
  return mats.get(key);
};
const paint = (color) => new THREE.MeshPhysicalMaterial({color, roughness: 0.32, metalness: 0.15, clearcoat: 1, clearcoatRoughness: 0.12});
const glass = () => new THREE.MeshPhysicalMaterial({color: "#9fc3d8", roughness: 0.04, metalness: 0.1, transparent: true, opacity: 0.22, depthWrite: false});
export const mesh = (geo, m, x = 0, y = 0, z = 0) => {
  const o = new THREE.Mesh(geo, typeof m === "string" ? mat(m) : m);
  o.position.set(x, y, z);
  o.castShadow = o.receiveShadow = !(m && m.transparent);
  return o;
};
export const box = (w, h, d, m, x, y, z, r = 0) => mesh(r ? new RoundedBoxGeometry(w, h, d, 3, r) : new THREE.BoxGeometry(w, h, d), m, x, y, z);
export const rod = (r, len, m, x, y, z, along = "y") => {
  const o = mesh(new THREE.CylinderGeometry(r, r, len, 16), m, x, y, z);
  if (along === "x") o.rotation.z = Math.PI / 2;
  if (along === "z") o.rotation.x = Math.PI / 2;
  return o;
};
export const group = (...kids) => {
  const g = new THREE.Group();
  if (kids.length) g.add(...kids);
  return g;
};

export const loadWorld = async () => {
  const tex = new THREE.TextureLoader();
  const get = async (name, srgb) => {
    const t = await tex.loadAsync(staticFile(`stage/world/${name}.jpg`));
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = 8;
    if (srgb) t.colorSpace = THREE.SRGBColorSpace;
    return t;
  };
  const out = {};
  await Promise.all(["road", "grass", "walk", "wall"].flatMap((n) => [
    get(`${n}_c`, true).then((t) => { out[`${n}_c`] = t; }), get(`${n}_n`, false).then((t) => { out[`${n}_n`] = t; })]));
  out.sky = await tex.loadAsync(staticFile("stage/world/sky.jpg"));
  out.sky.colorSpace = THREE.SRGBColorSpace;
  out.sky.mapping = THREE.EquirectangularReflectionMapping;
  out.hdr = await new RGBELoader().loadAsync(staticFile("stage/world/sky.hdr"));
  out.hdr.mapping = THREE.EquirectangularReflectionMapping;
  return out;
};

// a clump of leaves, drawn once, hung on many small cards to make a tree's crown
let leafTex = null;
const leaves = () => {
  if (leafTex) return leafTex;
  const n = 256, cv = document.createElement("canvas"), g = cv.getContext("2d"), rnd = seeded(5);
  cv.width = cv.height = n;
  for (let k = 0; k < 260; k++) {
    const a = rnd() * 6.283, r = Math.sqrt(rnd()) * n * 0.42;
    g.save();
    g.translate(n / 2 + r * Math.cos(a), n / 2 + r * Math.sin(a));
    g.rotate(rnd() * 6.283);
    g.fillStyle = `hsl(${82 + rnd() * 40}, ${42 + rnd() * 25}%, ${20 + rnd() * 26}%)`;
    g.beginPath();
    g.ellipse(0, 0, 15, 7, 0, 0, 6.283);
    g.fill();
    g.restore();
  }
  leafTex = new THREE.CanvasTexture(cv);
  leafTex.colorSpace = THREE.SRGBColorSpace;
  return leafTex;
};

export const tree = (rnd, x, z) => {
  const h = 2.4 + rnd() * 1.6, r = 1.3 + rnd() * 0.8;
  const g = group(mesh(new THREE.CylinderGeometry(0.1, 0.2, h, 9), "#5a4332", 0, h / 2, 0));
  const cards = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1),
    new THREE.MeshStandardMaterial({map: leaves(), alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.9}), 110);
  const d = new THREE.Object3D();
  for (let k = 0; k < 110; k++) {
    const a = rnd() * 6.283, b = Math.acos(2 * rnd() - 1), q = Math.cbrt(rnd()) * r;
    d.position.set(q * Math.sin(b) * Math.cos(a), h + r * 0.6 + q * Math.cos(b) * 0.8, q * Math.sin(b) * Math.sin(a));
    d.rotation.set(rnd() * 3, rnd() * 3, rnd() * 3);
    d.scale.setScalar(0.65 + rnd() * 0.6);
    d.updateMatrix();
    cards.setMatrixAt(k, d.matrix);
  }
  cards.castShadow = true;
  g.add(cards);
  g.position.set(x, 0, z);
  return g;
};

// a building facing +z (turn it to face the other way): brick or plaster, framed windows that mirror the sky, a shop front
const building = (rnd, w, floors, wall, house) => {
  const g = group(), h = 1.2 + floors * 2.2, d = 4;
  const tint = ["#d9b9a0", "#c9d0da", "#e8dcc0", "#b7c7bd", "#d8a797", "#f0ece2"][Math.floor(rnd() * 6)];
  const brick = rnd() > 0.6;                        // the rest are painted plaster, so no two neighbours match
  const skin = new THREE.MeshStandardMaterial({color: tint, map: brick ? wall.c.clone() : null, normalMap: brick ? wall.n.clone() : null, roughness: 0.9});
  [skin.map, skin.normalMap].filter(Boolean).forEach((t) => { t.repeat.set(w / 2.2, h / 2.2); t.needsUpdate = true; });
  g.add(box(w, h, d, skin, 0, h / 2, -d / 2));
  const pane = mat("#4d6d86", {metalness: 0.85, roughness: 0.08}), frame = mat("#eef0ee"), sill = mat("#b9b5ad");
  const cols = Math.max(1, Math.floor(w / 1.5));
  for (let f = house ? 0 : 1; f < floors + (house ? 0 : 0); f++) for (let c = 0; c < cols; c++) {
    const x = -w / 2 + (w * (c + 0.5)) / cols, y = 1.55 + f * 2.2;
    g.add(box(0.9, 1.25, 0.08, frame, x, y, 0.02), box(0.76, 1.11, 0.06, pane, x, y, 0.06), box(0.05, 1.11, 0.04, frame, x, y, 0.1),
      box(1.04, 0.09, 0.2, sill, x, y - 0.68, 0.08));
  }
  if (house) {
    const roof = mesh(new THREE.ConeGeometry(w * 0.76, 1.8, 4), "#8f3f2c", 0, h + 0.9, -d / 2);
    roof.rotation.y = Math.PI / 4;
    roof.scale.z = d / w;
    g.add(roof);
  } else {
    g.add(box(w + 0.25, 0.25, d + 0.25, sill, 0, h + 0.1, -d / 2), box(w * 0.8, 1.6, 0.08, pane, 0, 0.95, 0.04),
      box(w * 0.86, 0.14, 0.9, ["#b7372f", "#1f6f8b", "#2f7a4a", "#c98a1e"][Math.floor(rnd() * 4)], 0, 2.02, 0.42));
  }
  return g;
};

export const car = (color) => {
  const body = paint(color), dark = mat("#111316", {roughness: 0.5});
  const g = group(box(3.9, 0.62, 1.7, body, 0, 0.66, 0, 0.24), box(2.1, 0.66, 1.56, body, -0.25, 1.18, 0, 0.28),
    box(1.9, 0.44, 1.6, mat("#1b2a38", {metalness: 0.9, roughness: 0.06}), -0.25, 1.2, 0, 0.12),
    box(0.08, 0.14, 1.3, mat("#fff4cc", {emissive: "#ffe9a0", emissiveIntensity: 0.7}), 1.94, 0.72, 0),
    box(0.08, 0.14, 1.3, mat("#c9241c", {emissive: "#8a1008", emissiveIntensity: 0.8}), -1.94, 0.76, 0));
  [-1.25, 1.25].forEach((x) => [-0.82, 0.82].forEach((z) => g.add(rod(0.34, 0.26, dark, x, 0.34, z, "z"), rod(0.17, 0.28, mat("#c7ccd2", {metalness: 0.9, roughness: 0.25}), x, 0.34, z, "z"))));
  return g;
};

export const SPAN = 60;
export const street = (env, t, people) => {
  const rnd = seeded(env === "city" ? 11 : env === "village" ? 23 : 37);
  const g = group();
  const ground = (name, w, d, repX, repZ, y, z, color = "#ffffff") => {
    const map = t[`${name}_c`].clone(), nm = t[`${name}_n`].clone();
    [map, nm].forEach((x) => { x.repeat.set(repX, repZ); x.needsUpdate = true; });
    const o = mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshStandardMaterial({color, map, normalMap: nm, roughness: 0.95}), 0, y, z);
    o.rotation.x = -Math.PI / 2;
    o.castShadow = false;
    g.add(o);
    return {map, nm, per: repX / w};
  };
  const slid = [ground("grass", 300, 200, 60, 40, -0.02, 0, "#7fae55"), ground("road", 300, 11, 75, 2.75, 0.01, -1.6, "#9a9a9a"),
                ground("walk", 300, 3, 150, 1.5, 0.03, 5.4), ground("walk", 300, 3, 150, 1.5, 0.03, -8.6)];
  const white = mat("#e9e7de", {roughness: 0.8}), yellow = mat("#e3b53a", {roughness: 0.8});
  const tile = () => {
    const one = group(box(SPAN, 0.02, 0.14, white, SPAN / 2, 0.03, 3.6), box(SPAN, 0.02, 0.14, white, SPAN / 2, 0.03, -6.8),
      box(SPAN, 0.16, 0.22, "#c8c6bf", SPAN / 2, 0.08, 3.92), box(SPAN, 0.16, 0.22, "#c8c6bf", SPAN / 2, 0.08, -7.12));
    for (let x = 0; x < SPAN; x += 4) one.add(box(1.9, 0.02, 0.13, yellow, x, 0.03, -1.9));
    for (let x = 2; x < SPAN; x += 10) {
      one.add(tree(rnd, x, -8.3));
      if (x % 20 === 2) one.add(tree(rnd, x + 5, 12 + rnd() * 3));
      one.add(rod(0.07, 5, "#3f444d", x + 3, 2.5, -7.6), box(0.1, 0.08, 1, "#3f444d", x + 3, 5, -7.15),
        box(0.34, 0.12, 0.5, mat("#fff0c0", {emissive: "#ffd57a", emissiveIntensity: 0.5}), x + 3, 4.95, -6.7));
    }
    const wall = {c: t.wall_c, n: t.wall_n};
    [[-11, 1], [24, -1]].forEach(([z, face]) => {
      for (let x = 0; x < SPAN;) {
        const house = env !== "city", w = house ? 4 + rnd() * 2 : 5 + rnd() * 4;
        if (env === "city" || (env === "village" && rnd() > 0.35)) {
          const b = building(rnd, w - 0.5, house ? 1 : 2 + Math.floor(rnd() * 3), wall, house);
          b.position.set(x + w / 2, 0, z);
          if (face < 0) b.rotation.y = Math.PI;
          one.add(b);
        } else one.add(tree(rnd, x + 1, z - 1), tree(rnd, x + 3.4, z - 3 * rnd()));
        x += w;
      }
    });
    return one;
  };
  const first = tile();
  const tiles = [first, first.clone(), first.clone()];
  g.add(...tiles);
  const traffic = ["#1f4e8c", "#d9d9d4", "#b8231f"].map((c, k) => {
    const o = car(c);
    o.rotation.y = Math.PI;                                       // the other lane, coming the other way
    o.position.z = -4.5;
    g.add(o);
    return {o, x: k * 23 - 10, v: 7 + k};
  });
  const walkers = people.slice(0, 3).map((p, k) => {             // waiting on the far pavement
    p.stand();
    p.root.position.set(-7 + k * 8, 0.03, -8.9);
    p.root.rotation.y = -Math.PI / 2 + (k - 1) * 0.4;
    g.add(p.root);
    return {o: p.root, x: -7 + k * 8};
  });
  const wrap = (x, span) => ((((x + span / 2) % span) + span) % span) - span / 2;
  return {root: g, slide: (x, time) => {
    slid.forEach((s) => { s.map.offset.x = s.nm.offset.x = (x * s.per) % 1; });
    tiles.forEach((o, k) => { o.position.x = (k - 1) * SPAN - (((x % SPAN) + SPAN) % SPAN) - SPAN / 2 + SPAN / 2; });
    traffic.forEach((c) => { c.o.position.x = wrap(c.x - x - c.v * time, 90); });
    walkers.forEach((w) => { w.o.position.x = wrap(w.x - x, SPAN * 2); });
  }};
};

const wheel = () => {
  const tyre = mat("#141519", {roughness: 0.85}), rim = mat("#cfd3d9", {metalness: 0.9, roughness: 0.22});
  const g = group(mesh(new THREE.TorusGeometry(0.36, 0.15, 16, 36), tyre), rod(0.27, 0.26, rim, 0, 0, 0, "z"), rod(0.09, 0.34, "#4a4f57", 0, 0, 0, "z"));
  for (let k = 0; k < 6; k++) g.add(box(0.055, 0.055, 0.29, "#4a4f57", 0.17 * Math.cos(k * 1.047), 0.17 * Math.sin(k * 1.047), 0));
  return g;
};

// the bus: floor 0.9 up, 8.4 m long, 2.6 wide. `near` is its camera-side wall, hidden when we look inside.
export const bus = (color = "#d7461c") => {
  const g = group(), F = 0.9, body = paint(color), cream = paint("#f1ead8"), trim = mat("#23262d", {roughness: 0.4}),
        steel = mat("#e3b04a", {metalness: 0.85, roughness: 0.25}), pane = glass();
  g.add(box(8.3, 0.14, 2.5, mat("#4a4f59", {roughness: 0.85}), 0, F - 0.07, 0));
  const roof = group(box(8.4, 0.3, 2.62, cream, 0, 3.3, 0, 0.14), box(2.4, 0.2, 1.6, "#d5d2c8", -1, 3.52, 0, 0.08),
    box(7.6, 0.03, 0.14, mat("#fffbe8", {emissive: "#fff4cc", emissiveIntensity: 0.9}), 0, 3.14, 0.5));
  g.add(roof);
  const side = (z) => {
    const s = group(box(8.4, 1.0, 0.1, body, 0, F + 0.36, z, 0.04), box(8.4, 0.12, 0.12, trim, 0, F + 0.9, z), box(8.4, 0.34, 0.1, body, 0, 3.02, z, 0.04),
      box(8.4, 0.1, 0.12, cream, 0, F + 0.2, z));
    for (let k = 0; k <= 6; k++) s.add(box(0.1, 1.1, 0.12, trim, -4.15 + k * 1.383, 2.36, z));
    s.add(box(8.2, 1.04, 0.02, pane, 0, 2.36, z));
    return s;
  };
  g.add(side(-1.26));
  const near = side(1.26);
  g.add(near);
  g.add(box(0.12, 1.05, 2.56, body, -4.16, F + 0.36, 0, 0.05), box(0.12, 0.9, 2.56, body, 4.16, F + 0.3, 0, 0.05),
    box(0.04, 1.45, 2.4, pane, 4.18, 2.36, 0), box(0.04, 1.0, 2.2, pane, -4.18, 2.4, 0), box(0.14, 0.36, 2.56, body, -4.16, 3.02, 0),
    box(0.16, 0.34, 1.7, mat("#10131a", {emissive: "#ffb52e", emissiveIntensity: 0.25}), 4.18, 3.02, 0),
    box(0.22, 0.24, 2.66, trim, 4.2, F - 0.12, 0, 0.08), box(0.22, 0.24, 2.66, trim, -4.2, F - 0.12, 0, 0.08));
  [-0.85, 0.85].forEach((z) => g.add(box(0.1, 0.2, 0.36, mat("#fff6d8", {emissive: "#ffe9a8", emissiveIntensity: 1.2}), 4.26, F + 0.12, z, 0.04),
    box(0.1, 0.34, 0.2, mat("#d5281d", {emissive: "#a0140a", emissiveIntensity: 0.9}), -4.24, F + 0.3, z, 0.04),
    box(0.1, 0.34, 0.2, trim, 4.4, 2.3, z * 1.75, 0.04), box(0.3, 0.05, 0.05, trim, 4.28, 2.45, z * 1.65)));
  g.add(rod(0.028, 7.6, steel, -0.2, F + 1.99, 0.06, "x"), rod(0.028, 7.6, steel, -0.2, F + 1.99, -0.55, "x"));
  [-1.55, 1.75].forEach((x) => g.add(rod(0.03, 2.25, steel, x, F + 1.12, -0.62)));
  const seatX = [-3.35, -2.4, -1.05, -0.1, 1.15, 2.2];
  const blue = mat("#1f4f7d", {roughness: 0.95});
  seatX.forEach((x) => g.add(box(0.52, 0.13, 0.56, blue, x, F + 0.45, -0.88, 0.05), box(0.12, 0.8, 0.56, blue, x - 0.3, F + 0.86, -0.88, 0.05),
    box(0.1, 0.4, 0.44, trim, x, F + 0.2, -0.88), rod(0.02, 0.5, steel, x - 0.3, F + 1.3, -0.62, "z")));
  g.add(box(0.5, 0.13, 0.56, trim, 3.1, F + 0.5, 0.4, 0.05), box(0.12, 0.8, 0.56, trim, 2.82, F + 0.9, 0.4, 0.05), box(0.4, 0.75, 2.3, trim, 3.95, F + 0.36, 0, 0.08));
  const steering = mesh(new THREE.TorusGeometry(0.24, 0.025, 10, 30), trim, 3.6, F + 0.95, 0.4);
  steering.rotation.set(0, Math.PI / 2, 0);
  steering.rotateX(0.7);
  g.add(steering);
  const wheels = [-2.7, 2.75].flatMap((x) => [-1.18, 1.18].map((z) => {
    const holder = group(wheel());
    holder.position.set(x, 0.5, z);
    g.add(holder, box(1.3, 0.14, 0.12, trim, x, 1.08, z * 1.08, 0.05));
    return holder;
  }));
  return {root: g, floor: F, wheels, seatX, near, roof};
};
