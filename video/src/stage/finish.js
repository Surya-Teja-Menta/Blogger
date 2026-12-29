// THE FINISH of a 3D story: the light of the scene (mood) and the cheap effects that make a flat render feel like a place: mist in the air,
// dust or fireflies drifting through the light, glowing things that bloom, a glossy floor that mirrors the lights, rippling water.
// The renderer is software WebGL, so every effect is a few sprites or one Points cloud (no post-processing pass, no second render).
// The writer chooses `mood` and `fx` (blogwriter/vizlib.py); with nothing chosen a place still gets its quiet default.
import * as THREE from "three";

export const MOODS = {
  day: {},
  golden: {tint: "#ff9d4a", tintK: 0.9, sun: "#ffb067", sunK: 1.5, rim: "#ff9a62", hemi: "#ffd9b0", fog: "#f0c08a", dens: 0.016, exposure: 1.0, sky: 1, mote: "#ffd9a0", glow: "#ffb45a"},
  dusk: {tint: "#8a6bd0", tintK: 0.55, sun: "#ff8f7a", sunK: 0.75, rim: "#7a6bff", hemi: "#b9a6e8", fog: "#4a3a6a", dens: 0.03, exposure: 1.05, sky: 0.55, mote: "#ffc7a0", glow: "#ff9a4a"},
  night: {tint: "#4a62c8", tintK: 0.45, sun: "#8ea8ff", sunK: 0.45, rim: "#5b7cff", hemi: "#6c7fc7", fog: "#141a38", dens: 0.034, exposure: 1.15, sky: 0.22, mote: "#cfe0ff", glow: "#ffcf80"},
  dawn: {tint: "#ffb6a0", tintK: 0.6, sun: "#ffd1b0", sunK: 0.9, rim: "#ff9fb0", hemi: "#d8e3ff", fog: "#e8d4e0", dens: 0.026, exposure: 1.0, sky: 0.9, mote: "#fff0d8", glow: "#ffc89a"},
  neon: {tint: "#7a5cff", tintK: 0.8, sun: "#a78bff", sunK: 0.55, rim: "#26e0ff", hemi: "#7a7dff", fog: "#1a1038", dens: 0.03, exposure: 1.1, sky: 0.3, mote: "#ff7ad9", glow: "#4ff0ff"},
  overcast: {sun: "#dfe6ee", sunK: 0.7, rim: "#cfd8e6", hemi: "#dfe6f0", fog: "#c9d2dc", dens: 0.022, exposure: 1.0, sky: 0.85, mote: "#ffffff", glow: "#ffe0a0"},
};
Object.assign(MOODS, {
  storm: {tint: "#5a6a88", tintK: 0.5, sun: "#aab8d8", sunK: 0.45, rim: "#b8ccff", hemi: "#8593ad", fog: "#38424f", dens: 0.034, exposure: 1.05, sky: 0.3, mote: "#dfe8ff", glow: "#ffd08a"},
  underwater: {tint: "#1f8fb8", tintK: 0.9, sun: "#9fe8ff", sunK: 0.8, rim: "#5fd8ff", hemi: "#6fc8e0", fog: "#0c4a66", dens: 0.05, exposure: 1.0, sky: 0.25, mote: "#c8f6ff", glow: "#8ff0ff"},
  candlelit: {tint: "#ff8a3a", tintK: 0.4, sun: "#ff9f55", sunK: 0.6, rim: "#ffb060", hemi: "#8a6a58", fog: "#1e120c", dens: 0.03, exposure: 1.1, sky: 0.18, mote: "#ffd9a0", glow: "#ffb050"},
});
// the open sky of each hour, from the horizon up: the photographed sky is a day sky, and dimming it only made grey clouds
const SKIES = {golden: ["#ffd08a", "#f2a070", "#7a86b8"], dusk: ["#ff9a6a", "#a0588e", "#2a2458"], night: ["#2c3f7a", "#131c48", "#050818"], dawn: ["#ffd9b8", "#e8a9b8", "#7f93cc"], neon: ["#a03cc8", "#3a1c78", "#0a0620"],
  storm: ["#6f7b8c", "#434c5c", "#20262f"], underwater: ["#1f8fb0", "#0e5a80", "#052a44"], candlelit: ["#3a2230", "#1c1426", "#08060f"]};
// the light words change the three lamps of the scene: strength, colour, and where the sun stands
const LIGHTS = {
  rim_light: {sunK: 0.85, rimK: 5, rim: "#ffd08a"},
  backlight: {sunK: 0.35, rimK: 7, hemiK: 0.8},
  side_light: {sunK: 1.5, hemiK: 0.35, at: [12, 6, 2]},
  soft_light: {sunK: 0.75, hemiK: 1.7, soft: 9},
  warm_cool: {sunK: 1.0, sun: "#ffb070", rimK: 4.5, rim: "#4f7dff", at: [10, 8, 6]},
  underlight: {sunK: 0.5, hemiK: 0.5, up: "#ff3c1c"},
  dappled: {sunK: 0.3, hemiK: 0.7, net: "leaves"},
  caustics: {sunK: 0.3, hemiK: 0.6, net: "water"},
};
// the grade words: a CSS filter on the 3D canvas and one colour laid over it (labels and captions stay clean)
export const GRADES = {
  teal_amber: {filter: "contrast(1.08) saturate(1.05)", over: "linear-gradient(#ffb0701f, #00708a33)", blend: "soft-light"},
  honey: {filter: "sepia(0.14) contrast(1.04)", over: "#ffb3473d", blend: "soft-light"},
  indigo: {filter: "contrast(1.07) saturate(0.95)", over: "#2438b84d", blend: "soft-light"},
  rose: {filter: "contrast(1.02)", over: "linear-gradient(#ff9ab84d, #7a5cff33)", blend: "soft-light"},
  emerald: {filter: "contrast(1.07)", over: "linear-gradient(#ffe08a26, #0a7a4a40)", blend: "soft-light"},
  pearl: {filter: "saturate(0.72) brightness(1.05)", over: "#f4f1ff26", blend: "soft-light"},
  vintage: {filter: "sepia(0.32) saturate(0.95) contrast(1.06)", over: "#7a4a1f33", blend: "soft-light"},
  crimson: {filter: "contrast(1.12) saturate(1.05)", over: "#c0101040", blend: "soft-light"},
};
export const FX = ["mist", "motes", "fireflies", "bloom", "reflections", "ripples", "god_rays", "lanterns", "petals", "leaves", "snow", "rain", "embers", "sparkle", "puddles", "flowers", "candles",
  "stars", "moon", "aurora", ...Object.keys(LIGHTS), ...Object.keys(GRADES)];
const AIRY = ["mist", "motes", "god_rays", "fireflies", "lanterns", "petals", "leaves", "snow", "rain", "embers", "sparkle"];

const picture = (w, h, draw) => {
  const cv = document.createElement("canvas");
  cv.width = w; cv.height = h;
  draw(cv.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
};
// a shaft of light: bright at its top and middle, gone at its foot and sides
const shaftTex = () => picture(64, 256, (g, w, h) => {
  const im = g.createImageData(w, h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const a = Math.pow(Math.sin(Math.PI * (x + 0.5) / w), 2) * Math.pow(1 - y / h, 1.1) * Math.min(1, y / 16);
    im.data.set([255, 255, 255, 255 * a], (y * w + x) * 4);
  }
  g.putImageData(im, 0, 0);
});
// what a lamp throws through leaves, or water throws on the sand
const netTex = (kind) => picture(256, 256, (g, w, h) => {
  const r = rnd(kind === "water" ? 77 : 78), pts = Array.from({length: kind === "water" ? 64 : 90}, () => [r() * w, r() * h, 6 + r() * 20]);
  if (kind === "leaves") {
    g.fillStyle = "#ffffff"; g.fillRect(0, 0, w, h); g.fillStyle = "#000000";
    pts.forEach(([x, y, s]) => [-w, 0, w].forEach((dx) => [-h, 0, h].forEach((dy) => { g.beginPath(); g.ellipse(x + dx, y + dy, s, s * 0.55, x, 0, 6.3); g.fill(); })));
    return;
  }
  const im = g.createImageData(w, h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let a = 1e9, b = 1e9;
    for (const [px, py] of pts) {
      const dx = Math.min(Math.abs(x - px), w - Math.abs(x - px)), dy = Math.min(Math.abs(y - py), h - Math.abs(y - py)), d = Math.hypot(dx, dy);
      if (d < a) { b = a; a = d; } else if (d < b) b = d;
    }
    const v = 255 * Math.pow(Math.max(0, 1 - (b - a) / 8), 2);
    im.data.set([v, v, v, 255], (y * w + x) * 4);
  }
  g.putImageData(im, 0, 0);
});

let soft;
const softTex = () => {
  if (soft) return soft;
  const cv = document.createElement("canvas"), g = cv.getContext("2d");
  cv.width = cv.height = 128;
  const q = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  [[0, "rgba(255,255,255,1)"], [0.35, "rgba(255,255,255,0.45)"], [1, "rgba(255,255,255,0)"]].forEach(([k, c]) => q.addColorStop(k, c));
  g.fillStyle = q;
  g.fillRect(0, 0, 128, 128);
  soft = new THREE.CanvasTexture(cv);
  soft.colorSpace = THREE.SRGBColorSpace;
  return soft;
};
const rnd = (seed) => { let s = seed; return () => ((s = (s * 16807) % 2147483647) - 1) / 2147483646; };     // the same cloud in every frame of a shot

export const finish = (scene, place, look, rig) => {
  const m = MOODS[look.mood] || MOODS.day, rand = rnd(7919);
  const fx = new Set((look.fx || []).filter((k) => FX.includes(k)));
  if (!AIRY.some((k) => fx.has(k)) && !fx.has("bloom")) (place.outdoor ? ["mist", "bloom"] : ["motes", "bloom"]).forEach((k) => fx.add(k));
  if (m.sun) {
    rig.sun.color.set(m.sun); rig.sun.intensity *= m.sunK; rig.rim.color.set(m.rim); rig.hemi.color.set(m.hemi);
    if (scene.background && scene.background.isTexture) scene.backgroundIntensity = m.sky;
    else if (scene.background && scene.background.isColor) scene.background = scene.background.clone().multiplyScalar(m.sky);
  }
  // volumetric fog: depth that thickens with distance, tinted by the mood (the outdoor places keep their own far fog)
  if (m.fog || fx.has("mist")) scene.fog = new THREE.FogExp2(m.fog || "#dfe6ee", (m.dens || 0.012) * (fx.has("mist") ? 1.5 : 1));
  if (m.tint) scene.add(new THREE.AmbientLight(m.tint, m.tintK));      // the colour of the hour over everything the room's own light covers
  if (place.outdoor && SKIES[look.mood]) {
    const map = picture(4, 512, (g, w, h) => {
      const q = g.createLinearGradient(0, h * 0.5, 0, 0);
      [[0, 0], [0.16, 0], [0.42, 1], [1, 2]].forEach(([k, i]) => q.addColorStop(k, SKIES[look.mood][i]));
      g.fillStyle = q; g.fillRect(0, 0, w, h);
      g.fillStyle = SKIES[look.mood][0]; g.fillRect(0, h * 0.5, w, h * 0.5);
    });
    const dome = new THREE.Mesh(new THREE.SphereGeometry(190, 32, 48), new THREE.MeshBasicMaterial({map, side: THREE.BackSide, fog: false, depthWrite: false, toneMapped: false}));
    dome.renderOrder = -10;
    scene.add(dome);
  }
  const live = [], out = place.outdoor, dark = m.sky != null && m.sky < 0.6;
  const L = LIGHTS[Object.keys(LIGHTS).find((k) => fx.has(k))];
  if (L) {
    rig.sun.intensity *= L.sunK ?? 1; rig.rim.intensity *= L.rimK ?? 1; rig.hemi.intensity *= L.hemiK ?? 1;
    if (L.sun) rig.sun.color.set(L.sun);
    if (L.rim) rig.rim.color.set(L.rim);
    if (L.at) rig.sun.position.set(...L.at);
    if (L.soft) rig.sun.shadow.radius = L.soft;
    if (L.up) { const u = new THREE.PointLight(L.up, 26, 14, 1.4); u.position.set(0, 0.25, 3.2); scene.add(u); }
    if (L.net) {
      const map = netTex(L.net), s = new THREE.SpotLight(L.net === "water" ? "#b8f2ff" : m.sun || "#fff0cf", out ? 1500 : 420, 60, 0.75, 0.5, 1.6);
      map.wrapS = map.wrapT = THREE.RepeatWrapping;
      s.map = map;
      s.castShadow = true;                                              // a lamp's picture is only thrown by a lamp with shadows
      s.shadow.mapSize.set(1024, 1024);
      s.shadow.bias = -0.0006;
      s.position.set(3.5, out ? 11 : 3.5, 6);
      s.target.position.set(0, 0.4, -0.6);
      scene.add(s, s.target);
      live.push((t) => { s.target.position.x = 0.35 * Math.sin(t * (L.net === "water" ? 0.8 : 0.45)); s.target.position.z = -0.6 + 0.25 * Math.cos(t * 0.6); });
    }
  }
  place.root.updateMatrixWorld(true);
  const floors = [];
  place.root.traverse((o) => {
    if (o.isMesh && o.geometry.type === "PlaneGeometry" && o.material && !Array.isArray(o.material) && Math.abs(o.rotation.x + Math.PI / 2) < 0.05
        && (o.geometry.parameters.width || 0) >= 12) floors.push(o);
  });
  const glossy = fx.has("reflections") || ["night", "neon", "dusk", "candlelit"].includes(look.mood);
  if (glossy) floors.forEach((f) => { f.material.roughness = Math.min(f.material.roughness ?? 1, 0.3); f.material.envMapIntensity = 1.6; f.material.needsUpdate = true; });
  if (fx.has("ripples")) floors.forEach((f) => { if (f.material.normalMap) live.push((t) => f.material.normalMap.offset.set(t * 0.012, t * 0.007)); });
  // bloom: every bright emissive thing of the place gets a soft additive halo, and on a glossy floor a pool of the same light beneath it
  if (fx.has("bloom")) {
    const lights = [];
    place.root.traverse((o) => {
      const k = o.isMesh && o.material && !Array.isArray(o.material) && o.material.emissive && o.material.emissiveIntensity;
      if (k > 0.7 && o.material.emissive.getHex() > 0) lights.push(o);
    });
    lights.slice(0, 12).forEach((o) => {
      const box = new THREE.Box3().setFromObject(o), c = box.getCenter(new THREE.Vector3()), size = Math.min(2.4, Math.max(0.5, 4.2 * box.getSize(new THREE.Vector3()).length() / 3));
      const sprite = (y, sx, sy, op) => {
        const s = new THREE.Sprite(new THREE.SpriteMaterial({map: softTex(), color: o.material.emissive, transparent: true, opacity: op, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false}));
        s.position.set(c.x, y, c.z);
        s.scale.set(sx, sy, 1);
        scene.add(s);
        return s;
      };
      const halo = sprite(c.y, size, size, 0.5);
      live.push((t) => { halo.material.opacity = 0.42 + 0.08 * Math.sin(t * 1.7 + c.x * 3); });
      if (glossy) sprite(0.03, size * 1.5, size * 0.45, 0.28);
    });
  }
  // mist: a few big soft clouds low in the air, drifting
  if (fx.has("mist")) {
    const tint = new THREE.Color(m.fog || "#e8eef5").lerp(new THREE.Color("#ffffff"), 0.35);
    Array.from({length: 7}, (_, i) => {
      const s = new THREE.Sprite(new THREE.SpriteMaterial({map: softTex(), color: tint, transparent: true, opacity: 0.16, depthWrite: false, fog: false}));
      const x = -8 + rand() * 16, y = 0.35 + rand() * 0.9, z = -4 + rand() * 6, w = 5 + rand() * 4;
      s.position.set(x, y, z);
      s.scale.set(w, w * 0.34, 1);
      scene.add(s);
      live.push((t) => { s.position.x = x + Math.sin(t * 0.07 + i) * 1.4; s.material.opacity = 0.13 + 0.05 * Math.sin(t * 0.2 + i * 2); });
    });
  }
  // motes (dust turning in the light) and fireflies (a few that pulse): one Points cloud each
  const cloud = (n, size, color, box, op) => {
    const pos = new Float32Array(n * 3), seed = Array.from({length: n}, () => [rand() * 6.28, rand() * 6.28, 0.3 + rand()]);
    for (let i = 0; i < n; i++) pos.set([box[0] + rand() * box[3], box[1] + rand() * box[4], box[2] + rand() * box[5]], i * 3);
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.PointsMaterial({map: softTex(), size, color, transparent: true, opacity: op, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false});
    const pts = new THREE.Points(geo, mat);
    pts.frustumCulled = false;
    scene.add(pts);
    const base = pos.slice();
    return {pts, mat, move: (t, rise, sway) => {
      for (let i = 0; i < n; i++) {
        const [a, b, k] = seed[i];
        pos[i * 3] = base[i * 3] + Math.sin(t * 0.3 * k + a) * sway;
        pos[i * 3 + 1] = box[1] + ((base[i * 3 + 1] - box[1] + t * rise * k) % box[4] + box[4]) % box[4] + Math.sin(t * 0.5 + b) * 0.05;
        pos[i * 3 + 2] = base[i * 3 + 2] + Math.cos(t * 0.25 * k + b) * sway;
      }
      geo.attributes.position.needsUpdate = true;
    }};
  };
  const glowMat = (map, color, opacity) => new THREE.MeshBasicMaterial({map, color, transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false, toneMapped: false});
  const roof = out ? 9 : 4.2;
  if (fx.has("god_rays")) {
    const map = shaftTex();
    for (let k = 0; k < 6; k++) {
      const w = 0.7 + rand() * 1.1, p = new THREE.Mesh(new THREE.PlaneGeometry(w, roof * 1.35), glowMat(map, m.sun || "#fff0c8", dark ? 0.2 : 0.3)), a = p.material.opacity;
      p.position.set(-6 + k * 2.1 + rand(), roof * 0.5, -3.6 + rand() * 1.8);
      p.rotation.z = 0.42 + rand() * 0.06;
      scene.add(p);
      live.push((t) => { p.material.opacity = a * (0.75 + 0.25 * Math.sin(t * 0.5 + k * 1.9)); });
    }
  }
  // many of one small thing, each drifting its own way: petals, leaves, snow, rain, lanterns share one instanced mesh each
  const swarm = (n, geo, mat, box, fall, sway, size, spin) => {
    const im = new THREE.InstancedMesh(geo, mat, n), o = new THREE.Object3D(), q = Array.from({length: n}, () => [rand(), rand(), rand(), rand() * 6.28, 0.6 + rand() * 0.8]);
    im.frustumCulled = false;
    scene.add(im);
    live.push((t) => {
      q.forEach(([a, b, c, s, k], i) => {
        const y = (((b * box[4] - fall * k * t) % box[4]) + box[4]) % box[4];
        o.position.set(box[0] + a * box[3] + Math.sin(t * 0.7 * k + s) * sway, box[1] + y, box[2] + c * box[5] + Math.cos(t * 0.5 * k + s) * sway);
        o.rotation.set(spin * (t * k + s), spin * (t * 0.7 * k + s), spin * s);
        o.scale.setScalar(size * k);
        o.updateMatrix();
        im.setMatrixAt(i, o.matrix);
      });
      im.instanceMatrix.needsUpdate = true;
    });
    return im;
  };
  const leaf = () => { const g = new THREE.CircleGeometry(1, 7); g.scale(1, 0.6, 1); return g; };
  if (fx.has("petals")) swarm(90, leaf(), new THREE.MeshStandardMaterial({color: "#ff9fb8", emissive: "#ff6f96", emissiveIntensity: 0.18, side: THREE.DoubleSide, roughness: 0.7}), [-8, 0, -4, 16, 6, 8], 0.45, 0.4, 0.055, 1);
  if (fx.has("leaves") && out) swarm(70, leaf(), new THREE.MeshStandardMaterial({color: "#c9722a", emissive: "#6a2c08", emissiveIntensity: 0.25, side: THREE.DoubleSide, roughness: 0.8}), [-8, 0, -5, 16, 7, 9], 0.6, 0.6, 0.085, 1);
  if (fx.has("snow") && out) swarm(420, new THREE.IcosahedronGeometry(1, 1), new THREE.MeshBasicMaterial({color: "#ffffff", transparent: true, opacity: 0.85}), [-10, 0, -10, 20, 8, 11], 0.8, 0.25, 0.017, 0);
  if (fx.has("rain") && out) swarm(420, new THREE.BoxGeometry(0.008, 0.55, 0.008), new THREE.MeshBasicMaterial({color: "#cfe0ff", transparent: true, opacity: 0.42, depthWrite: false}), [-10, 0, -7, 20, 9, 12], 13, 0, 1, 0);
  if (fx.has("lanterns") && out) {
    const g = new THREE.CylinderGeometry(0.17, 0.125, 0.42, 12), h = 13, paper = new THREE.MeshBasicMaterial({color: "#ffb552", toneMapped: false, fog: false});
    const c = new Float32Array(g.attributes.position.count * 3), low = new THREE.Color("#fff2c0"), high = new THREE.Color("#f0791c");
    for (let i = 0; i < g.attributes.position.count; i++) low.clone().lerp(high, g.attributes.position.getY(i) / 0.42 + 0.5).toArray(c, i * 3);
    g.setAttribute("color", new THREE.BufferAttribute(c, 3));
    paper.vertexColors = true;
    paper.color.set("#ffffff");
    const n = 130, im = swarm(n, g, paper, [-17, 0.9, -28, 34, h, 23], -0.22, 0.3, 1, 0), pos = new Float32Array(n * 3), halo = new THREE.BufferGeometry(), M = new THREE.Matrix4();
    halo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const pts = new THREE.Points(halo, new THREE.PointsMaterial({map: softTex(), size: 1.7, color: "#ff9a3c", transparent: true, opacity: 0.55, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false}));
    pts.frustumCulled = false;
    scene.add(pts);
    live.push(() => { for (let i = 0; i < n; i++) { im.getMatrixAt(i, M); pos.set([M.elements[12], M.elements[13], M.elements[14]], i * 3); } halo.attributes.position.needsUpdate = true; });
    const warm = new THREE.PointLight("#ffa648", 22, 26, 1.4);
    warm.position.set(0, 5, -5);
    scene.add(warm);
  }
  if (fx.has("flowers") && out) {
    ["#ffffff", "#ffc83d", "#ff6f91"].forEach((c) => {
      const n = 260, im = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.03, 1), new THREE.MeshStandardMaterial({color: c, emissive: c, emissiveIntensity: dark ? 0.5 : 0.12, roughness: 0.7}), n), o = new THREE.Object3D();
      for (let i = 0; i < n; i++) { o.position.set(-9 + rand() * 18, 0.05 + rand() * 0.13, -6.8 + rand() * 4.4); o.scale.set(1, 0.6, 1).multiplyScalar(0.7 + rand() * 0.8); o.updateMatrix(); im.setMatrixAt(i, o.matrix); }
      scene.add(im);
    });
  }
  if (fx.has("candles")) {
    const n = 46, wax = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.035, 0.04, 0.12, 10), new THREE.MeshStandardMaterial({color: "#f3e6cc", roughness: 0.6}), n);
    const fire = new THREE.InstancedMesh(new THREE.SphereGeometry(0.02, 8, 8), new THREE.MeshBasicMaterial({color: "#ffd98a", toneMapped: false, fog: false}), n), o = new THREE.Object3D();
    const at = Array.from({length: n}, (_, i) => [(i % 2 ? 1 : -1) * (0.6 + rand() * 7), -3.9 + rand() * 1.7, rand() * 6]);
    at.forEach(([x, z], i) => { o.position.set(x, 0.06, z); o.scale.setScalar(1); o.updateMatrix(); wax.setMatrixAt(i, o.matrix); });
    scene.add(wax, fire);
    live.push((t) => {
      at.forEach(([x, z, s], i) => { o.position.set(x, 0.155, z); o.scale.set(1, 1.9 + 0.35 * Math.sin(t * 11 + s) + 0.2 * Math.sin(t * 19 + s), 1); o.updateMatrix(); fire.setMatrixAt(i, o.matrix); });
      fire.instanceMatrix.needsUpdate = true;
    });
    at.slice(0, 16).forEach(([x, z]) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({map: softTex(), color: "#ffa648", transparent: true, opacity: 0.5, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false})); s.position.set(x, 0.18, z); s.scale.setScalar(0.75); scene.add(s); });
    const warm = new THREE.PointLight("#ff9a40", 12, 12, 1.5);
    warm.position.set(0, 0.7, -2.4);
    scene.add(warm);
    live.push((t) => { warm.intensity = 12 * (1 + 0.1 * Math.sin(t * 9) + 0.06 * Math.sin(t * 15.7)); });
  }
  if (fx.has("puddles") && out) {
    for (let k = 0; k < 7; k++) {
      const w = 0.6 + rand() * 1.2, g = new THREE.CircleGeometry(w, 40), p = g.attributes.position, s = rand() * 6;
      for (let i = 1; i < p.count; i++) { const a = Math.atan2(p.getY(i), p.getX(i)), f = 1 + 0.2 * Math.sin(a * 2 + s) + 0.12 * Math.sin(a * 5 + s); p.setXY(i, p.getX(i) * f, p.getY(i) * f * 0.55); }
      const water = new THREE.Mesh(g, new THREE.MeshPhysicalMaterial({color: "#141c26", roughness: 0.03, metalness: 0.55, clearcoat: 1, envMapIntensity: dark ? 1.2 : 1.8}));
      water.rotation.x = -Math.PI / 2;
      water.position.set(-6.5 + k * 2.1 + rand(), 0.016 + k * 0.0007, -2.4 + rand() * 4.6);
      water.receiveShadow = true;
      scene.add(water);
    }
  }
  if (out && fx.has("stars")) {
    const n = 2600, pos = new Float32Array(n * 3), col = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      const band = i % 2, a = Math.PI * (1.02 + rand() * 0.96), up = band ? 0.08 + 0.42 * Math.sin((a - Math.PI) * 1.1) + (rand() + rand() + rand() - 1.5) * 0.16 : 0.05 + rand() * 1.2;
      pos.set([Math.cos(a) * 120 * Math.cos(up), 120 * Math.sin(up), Math.sin(a) * 120 * Math.cos(up)], i * 3);
      const b = 0.35 + 0.65 * rand() * rand();
      col.set([b, b * 0.95, b], i * 3);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.setAttribute("color", new THREE.BufferAttribute(col, 3));
    scene.add(new THREE.Points(g, new THREE.PointsMaterial({size: 0.62, map: softTex(), vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false})));
  }
  if (out && fx.has("moon")) {
    const face = picture(256, 256, (g) => {
      const r = rnd(5), q = g.createRadialGradient(110, 100, 10, 128, 128, 126);
      q.addColorStop(0, "#fffdf4"); q.addColorStop(1, "#d5dcec");
      g.fillStyle = q; g.beginPath(); g.arc(128, 128, 126, 0, 6.3); g.fill(); g.clip();
      for (let i = 0; i < 34; i++) { g.fillStyle = `rgba(120,134,168,${0.08 + r() * 0.14})`; g.beginPath(); g.arc(r() * 256, r() * 256, 6 + r() * 34, 0, 6.3); g.fill(); }
    });
    const disc = new THREE.Mesh(new THREE.CircleGeometry(8, 64), new THREE.MeshBasicMaterial({map: face, transparent: true, fog: false, toneMapped: false})), ring = new THREE.Sprite(new THREE.SpriteMaterial({map: softTex(), color: "#9db4ff", transparent: true, opacity: 0.5, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, toneMapped: false}));
    disc.position.set(16, 14, -88);
    disc.lookAt(0, 2, 10);
    ring.position.set(16, 14, -90);
    ring.scale.setScalar(40);
    scene.add(ring, disc);
  }
  if (out && fx.has("aurora")) {
    [["#35ffb0", "#4a62ff"], ["#52d8ff", "#b052ff"], ["#7dffb8", "#ff66b8"]].forEach(([c, d], k) => {
      const map = picture(1024, 128, (g, w, h) => {
        const r = rnd(40 + k);
        for (let x = 0; x < w; x += 2) {
          const q = g.createLinearGradient(0, h, 0, 0), a = 0.25 + 0.75 * Math.pow(0.5 + 0.5 * Math.sin(x * 0.05 + 2 * Math.sin(x * 0.013 + k)), 2) * (0.6 + 0.4 * r());
          q.addColorStop(0, c + "00"); q.addColorStop(0.1, c + Math.round(230 * a).toString(16).padStart(2, "0")); q.addColorStop(0.5, d + Math.round(90 * a).toString(16).padStart(2, "0")); q.addColorStop(1, d + "00");
          g.fillStyle = q; g.fillRect(x, 0, 2, h);
        }
      });
      map.wrapS = THREE.RepeatWrapping;
      const g = new THREE.PlaneGeometry(260, 26, 120, 1), p = g.attributes.position, fade = new Float32Array(p.count * 3);
      for (let i = 0; i < p.count; i++) { const x = p.getX(i); p.setZ(i, 6 * Math.sin(x * 0.05 + k * 2) + x * x * 0.004); fade.fill(Math.pow(Math.cos(x / 130 * Math.PI / 2), 0.8), i * 3, i * 3 + 3); p.setY(i, p.getY(i) + 4 * Math.sin(x * 0.045 + k)); }
      g.setAttribute("color", new THREE.BufferAttribute(fade, 3));                  // the curtain thins out to both sides: no cut edge
      const s = new THREE.Mesh(g, glowMat(map, "#ffffff", 0.62));
      s.material.vertexColors = true;
      s.position.set(0, 14 + k * 4, -84 - k * 5);
      scene.add(s);
      live.push((t) => { map.offset.x = t * 0.004 * (k % 2 ? -1 : 1); s.material.opacity = 0.5 + 0.14 * Math.sin(t * 0.4 + k * 2); });
    });
  }
  if (fx.has("embers")) {
    const c = cloud(130, 0.09, "#ff7a24", [-8, 0.1, -4, 16, 4.6, 7], 1);
    live.push((t) => c.move(t, 0.55, 0.35));
  }
  if (fx.has("sparkle")) {
    [0, 1, 2].forEach((k) => { const c = cloud(34, 0.13, "#fff4d0", [-7, 0.4, -3, 14, 3.2, 5], 0); live.push((t) => { c.move(t, 0.02, 0.1); c.mat.opacity = Math.pow(Math.max(0, Math.sin(t * 1.7 + k * 2.09)), 4); }); });
  }
  if (fx.has("motes")) {
    const c = cloud(200, 0.11, m.mote || "#fff1d0", [-8, 0.2, -4, 16, 3.6, 7], 0.55);
    live.push((t) => c.move(t, 0.04, 0.25));
  }
  if (fx.has("fireflies")) {
    const c = cloud(34, 0.2, m.glow || "#e6ff8a", [-8, 0.3, -4, 16, 2.2, 7], 0.95);
    live.push((t) => { c.move(t, 0.015, 0.8); c.mat.opacity = 0.55 + 0.4 * Math.sin(t * 2.3); });
  }
  return {exposure: m.exposure || 1, grade: GRADES[Object.keys(GRADES).find((k) => fx.has(k))] || null, tick: (t) => live.forEach((f) => f(t))};
};
