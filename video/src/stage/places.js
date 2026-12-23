// The places a 3D story can happen in. Each returns {root, sky, outdoor, fog}: the ground is at y = 0, the story plays
// around the origin, the camera stays on the +z side, so nothing tall stands there. To add a place, add a builder.
import * as THREE from "three";
import {C} from "../viz/kit";
import {box, group, mat, mesh, rod, seeded, street, tree} from "./world";

const canvasTexture = (w, h, draw) => {
  const cv = document.createElement("canvas");
  cv.width = w;
  cv.height = h;
  draw(cv.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
};
const ground = (m, size = 120) => {
  const o = mesh(new THREE.PlaneGeometry(size, size), m);
  o.rotation.x = -Math.PI / 2;
  o.castShadow = false;
  return o;
};
const tiled = (t, name, n, color) => {
  const map = t[`${name}_c`].clone(), normalMap = t[`${name}_n`].clone();
  [map, normalMap].forEach((x) => { x.repeat.set(n, n); x.needsUpdate = true; });
  return new THREE.MeshStandardMaterial({color, map, normalMap, roughness: 0.95});
};
const floorOf = (a, b, planks) => {
  const t = canvasTexture(512, 512, (g) => {
    const rnd = seeded(9);
    for (let i = 0; i < 8; i++) for (let j = planks ? -1 : 0; j < (planks ? 2 : 8); j++) {
      g.fillStyle = planks ? `hsl(${26 + rnd() * 6}, 38%, ${36 + rnd() * 9}%)` : (i + j) % 2 ? a : b;
      if (planks) g.fillRect(i * 64, j * 256 + (i % 2) * 90, 63, 255); else g.fillRect(i * 64, j * 64, 63, 63);
    }
  });
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(10, 10);
  return new THREE.MeshStandardMaterial({map: t, roughness: planks ? 0.55 : 0.35});
};
// a room open towards the camera: floor, back and side walls, skirting, windows looking out on the sky
const room = (floor, wall, sky, windows) => {
  const paint = mat(wall, {roughness: 0.95}), white = mat("#f4f1ea");
  const g = group(ground(floor, 40), box(19, 4.6, 0.2, paint, 0, 2.3, -4.6), box(0.2, 4.6, 16, paint, -9.4, 2.3, 3), box(0.2, 4.6, 16, paint, 9.4, 2.3, 3),
    box(19, 0.14, 0.05, white, 0, 0.07, -4.47));
  windows.forEach((x) => {
    const out = sky.clone();
    out.mapping = THREE.UVMapping;
    out.repeat.set(0.12, 0.2);
    out.offset.set(0.3 + x * 0.01, 0.52);
    out.needsUpdate = true;
    g.add(box(2.1, 1.7, 0.08, white, x, 2.35, -4.48), mesh(new THREE.PlaneGeometry(1.9, 1.5), new THREE.MeshBasicMaterial({map: out}), x, 2.35, -4.43),
      box(0.06, 1.5, 0.05, white, x, 2.35, -4.41), box(2.3, 0.08, 0.3, white, x, 1.46, -4.38));
  });
  return g;
};
const stars = (n, rnd) => {
  const at = new Float32Array(n * 3);
  for (let k = 0; k < n; k++) {
    const a = rnd() * 6.283, u = rnd() * 2 - 1, r = 90, q = Math.sqrt(1 - u * u);
    at.set([r * q * Math.cos(a), r * u, r * q * Math.sin(a)], k * 3);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(at, 3));
  return new THREE.Points(geo, new THREE.PointsMaterial({color: "#ffffff", size: 0.35, fog: false}));
};
const earthrise = () => {
  const t = canvasTexture(512, 256, (g) => {
    const rnd = seeded(31);
    g.fillStyle = "#1c5a9c";
    g.fillRect(0, 0, 512, 256);
    for (let k = 0; k < 46; k++) {
      g.fillStyle = k < 26 ? `hsl(${95 + rnd() * 30}, 35%, 32%)` : "rgba(255,255,255,0.5)";
      g.beginPath();
      g.ellipse(rnd() * 512, 30 + rnd() * 196, 14 + rnd() * 46, 6 + rnd() * 16, rnd() * 3, 0, 6.3);
      g.fill();
    }
  });
  return mesh(new THREE.SphereGeometry(5, 48, 32), new THREE.MeshStandardMaterial({map: t, roughness: 0.6, fog: false}), -20, 17, -52);
};

export const PLACES = {
  park: (w) => {
    const rnd = seeded(17), g = group(ground(tiled(w, "grass", 26, "#8fbf62"))), path = mesh(new THREE.PlaneGeometry(120, 2), tiled(w, "walk", 1, "#ffffff"), 0, 0.012, -4.6);
    path.material.map.repeat.set(60, 1);
    path.material.normalMap.repeat.set(60, 1);
    path.rotation.x = -Math.PI / 2;
    g.add(path);
    for (let k = 0; k < 16; k++) g.add(tree(rnd, -21 + k * 2.8 + rnd() * 1.4, -7.5 - rnd() * 9));
    [-5, 5.5].forEach((x) => g.add(box(1.7, 0.07, 0.45, "#8a5a33", x, 0.46, -5.9), box(1.7, 0.4, 0.06, "#8a5a33", x, 0.8, -6.1),
      box(0.07, 0.46, 0.4, "#2d3138", x - 0.7, 0.23, -5.9), box(0.07, 0.46, 0.4, "#2d3138", x + 0.7, 0.23, -5.9)));
    return {root: g, sky: w.sky, outdoor: true};
  },
  street: (w) => {
    const s = street("city", w, []);
    s.slide(17, 0);
    s.root.position.set(0, -0.03, -5.4);                          // the story plays on the near pavement
    return {root: s.root, sky: w.sky, outdoor: true, tick: (t) => s.slide(17, t)};
  },
  classroom: (w) => {
    const g = room(floorOf("", "", true), "#d9cfb8", w.sky, [-6.6, 6.6]);
    g.add(box(5.6, 2, 0.08, "#6b4527", 0, 2.35, -4.46), box(5.3, 1.75, 0.04, mat("#23483a", {roughness: 0.9}), 0, 2.35, -4.4), box(5.3, 0.06, 0.16, "#6b4527", 0, 1.4, -4.34));
    return {root: g, sky: new THREE.Color("#cfd8df")};
  },
  lab: (w) => {
    const g = room(floorOf("#aebac0", "#9dabb2"), "#c3d0d5", w.sky, [0]), rnd = seeded(3);
    [-5.6, 5.6].forEach((x) => {
      g.add(box(4.2, 0.9, 0.8, "#f3f5f6", x, 0.45, -4.0), box(4.3, 0.06, 0.86, "#2f3840", x, 0.93, -4.0), box(4.0, 0.05, 0.34, "#b9c4ca", x, 2.1, -4.3), box(4.0, 0.05, 0.34, "#b9c4ca", x, 2.75, -4.3));
      for (let k = 0; k < 9; k++) for (const y of [2.13, 2.78]) {
        const c = ["#2f8f83", "#c4663a", "#d6a736", "#476fa8"][Math.floor(rnd() * 4)], tall = 0.18 + rnd() * 0.2;
        g.add(rod(0.06 + rnd() * 0.03, tall, mat(c, {roughness: 0.15, transparent: true, opacity: 0.8}), x - 1.8 + k * 0.45, y + tall / 2, -4.3));
      }
    });
    return {root: g, sky: new THREE.Color("#dfe7ea")};
  },
  "server room": () => {
    const g = group(ground(floorOf("#262b33", "#2e343d"), 40), box(24, 5, 0.2, "#1b2027", 0, 2.5, -4.8)), rnd = seeded(8);
    const led = ["#4fd1c5", "#7bd389", "#ffb454"].map((c) => mat(c, {emissive: c, emissiveIntensity: 1.6}));
    for (let k = -7; k <= 7; k++) {
      g.add(box(1.02, 2.5, 0.8, "#14181e", k * 1.1, 1.25, -4.2));
      for (let j = 0; j < 9; j++) g.add(box(0.86, 0.17, 0.03, "#2b323b", k * 1.1, 0.3 + j * 0.25, -3.79), box(0.05, 0.03, 0.02, led[Math.floor(rnd() * 3)], k * 1.1 + 0.3 - rnd() * 0.12, 0.3 + j * 0.25, -3.765));
    }
    [-4, 0, 4].forEach((x) => g.add(box(2.6, 0.05, 0.16, mat("#dff3ff", {emissive: "#cfeaff", emissiveIntensity: 1.4}), x, 3.6, -3)));
    return {root: g, sky: new THREE.Color("#10141a"), dim: true};
  },
  studio: () => {                                                 // a plain sweep in the video's own colours, for ideas
    const sky = canvasTexture(16, 512, (g) => {
      const q = g.createLinearGradient(0, 0, 0, 512), base = new THREE.Color(C.bg), mix = (k) => `#${base.clone().lerp(new THREE.Color(C.accent), k).getHexString()}`;
      q.addColorStop(0, mix(0.02));
      q.addColorStop(0.62, mix(0.09));
      q.addColorStop(1, mix(0.03));
      g.fillStyle = q;
      g.fillRect(0, 0, 16, 512);
    });
    const tone = new THREE.Color(C.bg).lerp(new THREE.Color(C.accent), 0.05), disc = mesh(new THREE.CylinderGeometry(7, 7.1, 0.12, 96), new THREE.MeshStandardMaterial({color: tone, roughness: 0.45, metalness: 0.2}), 0, -0.06, 0);
    const edge = mesh(new THREE.TorusGeometry(7.05, 0.025, 8, 120), mat(C.accent, {emissive: C.accent, emissiveIntensity: 0.8}), 0, 0, 0);
    edge.rotation.x = Math.PI / 2;
    return {root: group(disc, edge), sky, dim: true};
  },
  moon: () => {
    const rnd = seeded(44), geo = new THREE.PlaneGeometry(120, 120, 150, 150), p = geo.attributes.position, holes = [];
    for (let k = 0; k < 60; k++) holes.push([rnd() * 110 - 55, rnd() * 110 - 55, 0.8 + rnd() * 5]);
    for (let k = 0; k < p.count; k++) {
      const x = p.getX(k), y = p.getY(k), far = clampStep((Math.hypot(x, y) - 6) / 6);       // level where the story plays
      let z = 0.25 * Math.sin(x * 0.4) * Math.cos(y * 0.33);
      holes.forEach(([a, b, r]) => { const d = Math.hypot(x - a, y - b) / r; if (d < 1.4) z += d < 1 ? -0.22 * r * (1 - d * d) : 0.08 * r * (1.4 - d); });
      p.setZ(k, z * far);
    }
    geo.computeVertexNormals();
    const dust = mesh(geo, mat("#8f8d88", {roughness: 1}));
    dust.rotation.x = -Math.PI / 2;
    return {root: group(dust, stars(900, rnd), earthrise()), sky: new THREE.Color("#020307"), black: true};
  },
  space: () => ({root: group(stars(1500, seeded(5))), sky: new THREE.Color("#03040a"), black: true, still: true}),
};
const clampStep = (v) => Math.max(0, Math.min(1, v));
