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
  kitchen: (w) => {
    const g = room(floorOf("#d8cfc0", "#c9bda9"), "#f0e3cc", w.sky, [-2.6]), rnd = seeded(12), wood = "#a9713f", top = mat("#3a3d42", {roughness: 0.3});
    g.add(box(11.5, 0.88, 0.8, wood, -2, 0.44, -4.0), box(11.7, 0.07, 0.9, top, -2, 0.92, -4.0), box(1.5, 2.3, 0.9, mat("#dfe3e6", {metalness: 0.4, roughness: 0.3}), 5.4, 1.15, -4.0),
      box(0.05, 0.8, 0.06, "#6b7076", 4.8, 1.5, -3.52), box(1.3, 0.02, 0.62, "#15171a", 1.2, 0.965, -4.0), box(1.2, 0.6, 0.04, "#23262b", 1.2, 0.48, -3.59));
    for (let k = -4; k <= 1; k++) g.add(box(0.03, 0.8, 0.02, "#7c5029", -2 + k * 1.1, 0.44, -3.59), box(0.3, 0.03, 0.04, "#d8d8d8", -1.45 + k * 1.1, 0.72, -3.57));
    [-6.6, 1.2, 3.4].forEach((x) => g.add(box(1.7, 0.95, 0.42, wood, x, 2.55, -4.28), box(0.02, 0.9, 0.02, "#7c5029", x, 2.55, -4.06)));
    for (let k = 0; k < 7; k++) { const h = 0.18 + rnd() * 0.16; g.add(rod(0.08, h, mat(["#c4663a", "#e4c56a", "#5f8f5a", "#f1ece2"][k % 4]), -7 + k * 0.27, 0.955 + h / 2, -4.15)); }
    g.add(rod(0.2, 0.22, mat("#b9bdc2", {metalness: 0.9, roughness: 0.25}), 1.5, 1.08, -4.0));
    return {root: g, sky: new THREE.Color("#efe6d6")};
  },
  "living room": (w) => {
    const g = room(floorOf("", "", true), "#c9d3c6", w.sky, [-5.4, 5.4]), cloth = mat("#4d6a78", {roughness: 0.95}), rnd = seeded(21);
    g.add(box(3.4, 0.5, 1.0, cloth, 0, 0.35, -3.9, 0.12), box(3.4, 0.7, 0.3, cloth, 0, 0.85, -4.25, 0.1), box(0.3, 0.75, 1.0, cloth, -1.75, 0.45, -3.9, 0.1), box(0.3, 0.75, 1.0, cloth, 1.75, 0.45, -3.9, 0.1),
      box(0.5, 0.4, 0.16, mat("#d98c4a"), -1.1, 0.8, -3.95, 0.06), box(0.5, 0.4, 0.16, mat("#e5d3a8"), 1.1, 0.8, -3.95, 0.06), box(1.5, 0.95, 0.05, "#f4f1ea", 0, 2.5, -4.45), box(1.35, 0.8, 0.02, "#b9745a", 0, 2.5, -4.41));
    const rug = mesh(new THREE.CylinderGeometry(3.6, 3.6, 0.02, 64), mat("#b5654a", {roughness: 1}), 0, 0.01, 0);
    g.add(rug, box(1.5, 2.2, 0.4, "#7a4e2b", 8.2, 1.1, -4.2), rod(0.03, 1.7, mat("#2d3138"), -3.1, 0.85, -4.0), mesh(new THREE.ConeGeometry(0.34, 0.4, 24, 1, true), new THREE.MeshStandardMaterial({color: "#f6e3b4", emissive: "#f0c879", emissiveIntensity: 0.5, side: THREE.DoubleSide}), -3.1, 1.8, -4.0));
    for (let k = 0; k < 24; k++) g.add(box(0.09, 0.32 + rnd() * 0.1, 0.24, ["#a63d40", "#3f6c8f", "#d6a736", "#4f7a56"][k % 4], 7.6 + (k % 8) * 0.14, 0.65 + Math.floor(k / 8) * 0.55, -3.98));
    return {root: g, sky: new THREE.Color("#dfe4dc")};
  },
  workshop: (w) => {
    const g = room(floorOf("#8d8f90", "#838586"), "#a98f74", w.sky, [6]), wood = "#8a5a33", steel = mat("#9aa1a8", {metalness: 0.8, roughness: 0.35});
    g.add(box(8, 0.12, 0.9, wood, -2, 0.92, -4.0), box(5.6, 1.5, 0.06, "#d8b98c", -2, 2.35, -4.45));
    [-5.7, -2, 1.7].forEach((x) => g.add(box(0.14, 0.9, 0.7, wood, x, 0.45, -4.0)));
    for (let k = 0; k < 9; k++) g.add(box(0.05, 0.5 + (k % 3) * 0.14, 0.04, k % 2 ? "#b23a2e" : wood, -4.4 + k * 0.6, 2.3, -4.38), box(0.24 - (k % 3) * 0.06, 0.12, 0.05, steel, -4.4 + k * 0.6, 2.62 + (k % 3) * 0.07, -4.37));
    g.add(box(0.5, 0.26, 0.4, steel, 0.6, 1.1, -3.9), box(1.2, 1.1, 0.7, "#b23a2e", 3.4, 0.55, -4.0));
    for (let k = 0; k < 4; k++) g.add(box(1.1, 0.02, 0.02, "#2a2a2a", 3.4, 0.2 + k * 0.26, -3.64));
    return {root: g, sky: new THREE.Color("#cfc4b4")};
  },
  shop: (w) => {
    const g = room(floorOf("#e6e2da", "#dad5ca"), "#f2ead9", w.sky, []), rnd = seeded(33), hues = ["#c4483a", "#e0a42e", "#3f7f5c", "#3d6da3", "#e9e4d6", "#8b4f86"];
    [-6, -2, 2, 6].forEach((x) => {
      g.add(box(3.7, 2.6, 0.1, "#c9ba9c", x, 1.3, -4.4));
      for (let r = 0; r < 4; r++) {
        g.add(box(3.7, 0.05, 0.6, "#8c6b45", x, 0.2 + r * 0.65, -4.1));
        for (let k = 0; k < 11; k++) { const h = 0.26 + rnd() * 0.2; g.add(box(0.24, h, 0.26, hues[Math.floor(rnd() * 6)], x - 1.65 + k * 0.33, 0.225 + r * 0.65 + h / 2, -4.0)); }
      }
    });
    g.add(box(16, 0.5, 0.06, C.accent, 0, 3.4, -4.4));
    return {root: g, sky: new THREE.Color("#efe9dc")};
  },
  hospital: (w) => {
    const g = room(floorOf("#dfe8e8", "#d3dfdf"), "#d9ecea", w.sky, [-5.6]), white = mat("#f7f9f9"), steel = mat("#aeb7bc", {metalness: 0.8, roughness: 0.3});
    g.add(box(2.6, 0.24, 1.1, white, 4.6, 0.75, -3.7, 0.06), box(0.6, 0.14, 0.8, mat("#cfe3ee"), 5.5, 0.93, -3.7, 0.05), box(1.7, 0.06, 1.14, mat("#6fb0a8"), 4.2, 0.9, -3.7), box(0.06, 0.9, 1.1, steel, 5.95, 0.85, -3.7), rod(0.025, 2.1, steel, 2.7, 1.05, -4.0),
      box(0.22, 0.34, 0.08, mat("#d5edf5"), 2.7, 1.95, -3.95), box(0.8, 0.6, 0.1, "#1d2730", 0.4, 2.2, -4.42), box(0.3, 1.0, 0.04, "#d24a43", -1.8, 2.3, -4.45), box(1.0, 0.3, 0.04, "#d24a43", -1.8, 2.3, -4.445));
    [4, 5.2].forEach((x) => g.add(box(0.06, 0.65, 0.06, steel, x, 0.32, -3.3)));
    for (let k = 0; k < 12; k++) g.add(box(0.045, k % 4 === 2 ? 0.3 : 0.04, 0.01, mat("#59e0a0", {emissive: "#59e0a0", emissiveIntensity: 1.2}), 0.1 + k * 0.055, 2.2, -4.36));
    return {root: g, sky: new THREE.Color("#e4efee")};
  },
  mountain: (w) => {
    const rnd = seeded(71), g = group(ground(tiled(w, "grass", 26, "#a9b47a"))), rock = mat("#7d7a76", {roughness: 1, flatShading: true}), snow = mat("#f5f8fb", {roughness: 0.9, flatShading: true});
    for (let k = 0; k < 9; k++) {
      const h = 6 + rnd() * 7, r = h * (0.8 + rnd() * 0.25), x = -44 + k * 11 + rnd() * 5, z = -44 - rnd() * 14, turn = rnd() * 3;
      const peak = mesh(new THREE.ConeGeometry(r, h, 7, 1), rock, x, h / 2 - 0.5, z), cap = mesh(new THREE.ConeGeometry(r * 0.36, h * 0.35, 7, 1), snow, x, h * 0.84 - 0.45, z);
      peak.rotation.y = cap.rotation.y = turn;
      g.add(peak, cap);
    }
    for (let k = 0; k < 14; k++) { const s = 0.25 + rnd() * 0.8, o = mesh(new THREE.DodecahedronGeometry(s, 0), rock, -13 + k * 2 + rnd(), s * 0.35, -5.5 - rnd() * 5); o.rotation.set(rnd() * 3, rnd() * 3, 0); g.add(o); }
    return {root: g, sky: w.sky, outdoor: true};
  },
  beach: (w) => {
    const g = group(ground(mat("#e2c893", {roughness: 1}))), sea = mesh(new THREE.PlaneGeometry(160, 60), new THREE.MeshPhysicalMaterial({color: "#1f7f9c", roughness: 0.12, clearcoat: 1}), 0, 0.03, -37), foam = [];
    sea.rotation.x = -Math.PI / 2;
    g.add(sea);
    for (let k = 0; k < 3; k++) { foam.push(box(160, 0.03, 0.22, mat("#ffffff", {roughness: 1}), 0, 0.05, -7.5 - k * 2.4)); g.add(foam[k]); }
    [[-7.5, 4.2], [8, 3.6]].forEach(([x, h]) => {
      g.add(rod(0.13, h, mat("#8a6a45"), x, h / 2, -5.8));
      for (let k = 0; k < 7; k++) { const leaf = box(1.7, 0.03, 0.34, mat("#3f8a4a", {roughness: 0.9}), 0, 0, 0), arm = group(leaf); leaf.position.set(0.8, -0.18, 0); leaf.rotation.z = -0.35; arm.position.set(x, h, -5.8); arm.rotation.y = k * 0.9; g.add(arm); }
    });
    return {root: g, sky: w.sky, outdoor: true, tick: (t) => foam.forEach((f, k) => { f.position.z = -7.4 - k * 2.4 + 0.5 * Math.sin(t * 0.8 + k * 1.7); })};
  },
  "sports track": (w) => {
    const g = group(ground(tiled(w, "grass", 26, "#7fb85a"))), white = mat("#f6f4ee"), hues = ["#d9534a", "#e8b23e", "#3f77b5", "#f1ece2", "#4d9a68"], rnd = seeded(55);
    g.add(box(80, 0.02, 7, mat("#b5523a", {roughness: 1}), 0, 0.01, 0));
    for (let k = 0; k <= 5; k++) g.add(box(80, 0.01, 0.05, white, 0, 0.026, -3.4 + k * 1.36));
    for (let x = -8; x <= 8; x += 2) g.add(box(0.05, 0.01, 6.8, white, x, 0.027, 0));
    for (let r = 0; r < 5; r++) {
      g.add(box(30, 0.5, 1.1, "#a9b0b6", 0, 0.25 + r * 0.5, -8 - r * 1.1));
      for (let k = 0; k < 36; k++) if (rnd() > 0.25) g.add(box(0.36, 0.5, 0.3, hues[Math.floor(rnd() * 5)], -14 + k * 0.8, 0.75 + r * 0.5, -8 - r * 1.1, 0), mesh(new THREE.SphereGeometry(0.14, 10, 8), "#c58f6c", -14 + k * 0.8, 1.14 + r * 0.5, -8 - r * 1.1));
    }
    return {root: g, sky: w.sky, outdoor: true};
  },
  forest: (w) => {
    const rnd = seeded(29), g = group(ground(tiled(w, "grass", 26, "#5f8a45"))), rock = mat("#77736b", {roughness: 1, flatShading: true}), thatch = mat("#a98a4e", {roughness: 1});
    for (let k = 0; k < 30; k++) { const o = tree(rnd, -22 + (k % 15) * 3.1 + rnd() * 1.6, -5.6 - Math.floor(k / 15) * 5 - rnd() * 3.5); o.scale.setScalar(1.25 + rnd() * 0.6); g.add(o); }
    for (let k = 0; k < 9; k++) { const s = 0.18 + rnd() * 0.4, o = mesh(new THREE.DodecahedronGeometry(s, 0), rock, -9 + k * 2.3 + rnd(), s * 0.35, -4.4 - rnd()); o.rotation.set(rnd() * 3, rnd() * 3, 0); g.add(o); }
    g.add(rod(1.3, 1.7, mat("#8f6a43", {roughness: 1}), 6.4, 0.85, -5.4), mesh(new THREE.ConeGeometry(1.9, 1.5, 28), thatch, 6.4, 2.4, -5.4), box(0.7, 1.3, 0.1, "#3a2817", 6.2, 0.65, -4.08));      // a hermit's hut
    return {root: g, sky: w.sky, outdoor: true};
  },
  palace: () => {
    const g = group(ground(floorOf("#e9dcc3", "#c9a77a"), 40), box(24, 6, 0.2, mat("#c98f5a", {roughness: 0.9}), 0, 3, -4.9)), stone = mat("#f0dfc0", {roughness: 0.6}), gold = mat("#d9a441", {metalness: 0.8, roughness: 0.3}), red = mat("#8e1f35", {roughness: 0.95}), flame = mat("#ffb347", {emissive: "#ff9a2e", emissiveIntensity: 2.2});
    g.add(box(3, 0.02, 14, red, 0, 0.012, 1.5), box(0.1, 0.025, 14, gold, -1.42, 0.014, 1.5), box(0.1, 0.025, 14, gold, 1.42, 0.014, 1.5), box(24, 0.35, 0.5, gold, 0, 4.7, -4.6));
    [-8.4, -5, -1.9, 1.9, 5, 8.4].forEach((x, k) => {
      g.add(rod(0.3, 4.2, stone, x, 2.3, -4.1), box(0.9, 0.3, 0.9, stone, x, 0.15, -4.1), box(0.9, 0.3, 0.9, gold, x, 4.4, -4.1), mesh(new THREE.TorusGeometry(0.32, 0.05, 10, 32).rotateX(Math.PI / 2), gold, x, 0.6, -4.1), mesh(new THREE.TorusGeometry(0.32, 0.05, 10, 32).rotateX(Math.PI / 2), gold, x, 3.9, -4.1));
      if (k < 5) { const m = (x + [-8.4, -5, -1.9, 1.9, 5, 8.4][k + 1]) / 2; g.add(box(1.3, 2.5, 0.05, k % 2 ? red : mat("#d98a2b", {roughness: 0.95}), m, 2.9, -4.75), box(1.4, 0.08, 0.08, gold, m, 4.16, -4.72), mesh(new THREE.SphereGeometry(0.13, 16, 8, 0, 6.3, 1.57, 1.57), gold, m, 1.35, -4.3), mesh(new THREE.ConeGeometry(0.05, 0.18, 12), flame, m, 1.46, -4.3), rod(0.03, 1.25, gold, m, 0.62, -4.3)); }
    });
    return {root: g, sky: new THREE.Color("#d8b489")};
  },
  battlefield: (w) => {
    const rnd = seeded(63), g = group(ground(mat("#b08a5c", {roughness: 1}))), hill = mat("#94734f", {roughness: 1}), hues = ["#a3243b", "#d98a2b", "#2f5d8a", "#e8dcc0"], flags = [];
    for (let k = 0; k < 7; k++) { const o = mesh(new THREE.SphereGeometry(9 + rnd() * 6, 24, 12), hill, -45 + k * 15 + rnd() * 5, -4.5, -42 - rnd() * 10); o.scale.y = 0.75; g.add(o); }
    for (let k = 0; k < 12; k++) {
      const x = -13 + k * 2.4 + rnd(), z = -6 - rnd() * 7, h = 3 + rnd() * 1.4, cloth = mesh(new THREE.PlaneGeometry(1.2, 0.7, 8, 1).translate(0.6, 0, 0), new THREE.MeshStandardMaterial({color: hues[k % 4], side: THREE.DoubleSide, roughness: 0.9}), x, h - 0.4, z);
      g.add(rod(0.035, h, mat("#5a4332"), x, h / 2, z), cloth);
      flags.push(cloth);
    }
    [-9, 9.5].forEach((x, k) => g.add(mesh(new THREE.ConeGeometry(2, 2.6, 8), mat(["#e8dcc0", "#a3243b"][k], {roughness: 1, flatShading: true}), x, 1.3, -10), box(0.8, 1.3, 0.1, "#3a2817", x, 0.6, -8.55)));
    for (let k = 0; k < 10; k++) { const s = 0.12 + rnd() * 0.3; g.add(mesh(new THREE.DodecahedronGeometry(s, 0), hill, -11 + k * 2.4 + rnd(), s * 0.3, -4.2 - rnd() * 1.5)); }
    return {root: g, sky: w.sky, outdoor: true, tick: (t) => flags.forEach((f, k) => {      // cloth in a steady wind, held at the pole
      const p = f.geometry.attributes.position;
      for (let i = 0; i < p.count; i++) p.setZ(i, 0.13 * p.getX(i) * Math.sin(p.getX(i) * 5 - t * 6 + k));
      p.needsUpdate = true;
    })};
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
