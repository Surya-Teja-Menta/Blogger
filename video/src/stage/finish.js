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
export const FX = ["mist", "motes", "fireflies", "bloom", "reflections", "ripples"];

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
  if (!fx.size) (place.outdoor ? ["mist", "bloom"] : ["motes", "bloom"]).forEach((k) => fx.add(k));
  if (m.sun) {
    rig.sun.color.set(m.sun); rig.sun.intensity *= m.sunK; rig.rim.color.set(m.rim); rig.hemi.color.set(m.hemi);
    if (scene.background && scene.background.isTexture) scene.backgroundIntensity = m.sky;
    else if (scene.background && scene.background.isColor) scene.background = scene.background.clone().multiplyScalar(m.sky);
  }
  // volumetric fog: depth that thickens with distance, tinted by the mood (the outdoor places keep their own far fog)
  if (m.fog || fx.has("mist")) scene.fog = new THREE.FogExp2(m.fog || "#dfe6ee", (m.dens || 0.012) * (fx.has("mist") ? 1.5 : 1));
  if (m.tint) scene.add(new THREE.AmbientLight(m.tint, m.tintK));      // the colour of the hour over everything the room's own light covers
  const live = [];
  place.root.updateMatrixWorld(true);
  const floors = [];
  place.root.traverse((o) => {
    if (o.isMesh && o.geometry.type === "PlaneGeometry" && o.material && !Array.isArray(o.material) && Math.abs(o.rotation.x + Math.PI / 2) < 0.05
        && (o.geometry.parameters.width || 0) >= 12) floors.push(o);
  });
  const glossy = fx.has("reflections") || ["night", "neon", "dusk"].includes(look.mood);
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
  if (fx.has("motes")) {
    const c = cloud(200, 0.11, m.mote || "#fff1d0", [-8, 0.2, -4, 16, 3.6, 7], 0.55);
    live.push((t) => c.move(t, 0.04, 0.25));
  }
  if (fx.has("fireflies")) {
    const c = cloud(34, 0.2, m.glow || "#e6ff8a", [-8, 0.3, -4, 16, 2.2, 7], 0.95);
    live.push((t) => { c.move(t, 0.015, 0.8); c.mat.opacity = 0.55 + 0.4 * Math.sin(t * 2.3); });
  }
  return {exposure: m.exposure || 1, tick: (t) => live.forEach((f) => f(t))};
};
