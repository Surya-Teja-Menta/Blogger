// Real rigged people: Microsoft Rocketbox avatars (MIT, video/public/stage/people), posed bone by bone. A pose is
// written as the direction each limb should point, in the person's own frame: x forward, y up, z to their right.
import * as THREE from "three";
import {FBXLoader} from "three/examples/jsm/loaders/FBXLoader.js";
import {clone} from "three/examples/jsm/utils/SkeletonUtils.js";
import {staticFile} from "remotion";

const BLANK = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==";

export const loadPeople = async (ids) => {
  const manager = new THREE.LoadingManager();
  manager.setURLModifier((url) => (url.endsWith(".fbx") ? url : BLANK));     // the textures are set below, not from the FBX
  const tex = new THREE.TextureLoader();
  const load = (id, name, srgb = true) => tex.loadAsync(staticFile(`stage/people/${id}/${name}`)).then((t) => {
    if (srgb) t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 8;
    return t;
  }, () => null);
  const out = {};
  await Promise.all(ids.map(async (id) => {
    const model = await new FBXLoader(manager).loadAsync(staticFile(`stage/people/${id}/body.fbx`));
    const [bc, bn, hc, hn, op] = await Promise.all([load(id, "body_color.jpg"), load(id, "body_normal.jpg", false),
      load(id, "head_color.jpg"), load(id, "head_normal.jpg", false), ["m3", "f3", "f4", "m5", "m6"].includes(id) ? null : load(id, "opacity_color.png")]);
    const skin = (map, normalMap) => new THREE.MeshPhysicalMaterial({map, normalMap, roughness: 0.72, metalness: 0, sheen: 0.7, sheenRoughness: 0.5, sheenColor: new THREE.Color("#ff9a7a")});      // a warm glow at the edges, as light passes through skin
    const mats = {helmet: new THREE.MeshStandardMaterial({color: "#f2f2ee", roughness: 0.4}), body: skin(bc, bn), head: skin(hc, hn),
                  opacity: new THREE.MeshStandardMaterial({map: op, transparent: true, alphaTest: 0.12, roughness: 0.8, side: THREE.DoubleSide, visible: !!op})};
    mats.body.name = "body";
    model.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = o.receiveShadow = true;
      o.frustumCulled = false;
      o.material = [].concat(o.material).map((m) => mats[(/(body|head|opacity|helmet)/.exec(m.name) || [])[1]] || mats.body);
    });
    out[id] = model;
  }));
  return out;
};

// clothes of an old story over the same bodies: the cloth of the body picture takes one colour (skin stays skin), a long wrap from the waist, a sash, and what
// is worn on the head. Fixed to the bones, so it moves with them.
const WEAR = {
  prince: {cloth: "#e2a133", wrap: "#f0dfb4", sash: "#a3243b", crown: 0.1},
  king: {cloth: "#8e1f35", wrap: "#d9a441", sash: "#e8c46a", crown: 0.15},
  warrior: {cloth: "#4a4038", wrap: "#7c2b22", sash: "#b08d57", helmet: true},
  sage: {cloth: "#d9762b", wrap: "#d9762b", sash: "#f1e3c6", beard: true},
  princess: {cloth: "#b8234f", wrap: "#b8234f", sash: "#e8c46a", crown: 0.08, wide: 0.4},
  queen: {cloth: "#5b2a6e", wrap: "#5b2a6e", sash: "#e8c46a", crown: 0.1, wide: 0.4},
};
const dyed = new Map();
const dye = (map, color) => {
  const key = map.uuid + color;
  if (dyed.has(key)) return dyed.get(key);
  const cv = document.createElement("canvas"), g = cv.getContext("2d"), to = new THREE.Color(color).convertLinearToSRGB();
  cv.width = map.image.width;
  cv.height = map.image.height;
  g.drawImage(map.image, 0, 0);
  const d = g.getImageData(0, 0, cv.width, cv.height), p = d.data;
  for (let i = 0; i < p.length; i += 4) {
    const [r, gr, b] = [p[i], p[i + 1], p[i + 2]], sat = (r - b) / Math.max(1, r);
    if (r > 105 && r > gr && gr >= b * 0.97 && sat > 0.2 && sat < 0.68 && (r - gr) / Math.max(1, r) > 0.13) continue;      // skin
    const l = 0.62 + 0.55 * ((0.3 * r + 0.59 * gr + 0.11 * b) / 255);
    p[i] = Math.min(255, 255 * to.r * l); p[i + 1] = Math.min(255, 255 * to.g * l); p[i + 2] = Math.min(255, 255 * to.b * l);
  }
  g.putImageData(d, 0, 0);
  const t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace;
  t.flipY = map.flipY;
  t.anisotropy = 8;
  dyed.set(key, t);
  return t;
};
const dress = (w, model, bones, root, tip) => {
  model.traverse((o) => {
    if (o.isSkinnedMesh || o.isMesh) o.material = [].concat(o.material).map((m) => (m.map && m.normalMap && m.name === "body" ? Object.assign(m.clone(), {map: dye(m.map, w.cloth)}) : m));
  });
  root.updateMatrixWorld(true);
  const at = (b) => bones[b].getWorldPosition(new THREE.Vector3()), head = at("Head"), hip = at("Pelvis"), chest = at("Spine1"), top = new THREE.Box3().setFromObject(model).max.y;
  const cloth = (c) => new THREE.MeshStandardMaterial({color: c, roughness: 0.85, side: THREE.DoubleSide}), gold = new THREE.MeshStandardMaterial({color: "#e0b04a", metalness: 0.85, roughness: 0.3, side: THREE.DoubleSide});
  const put = (geo, m, x, y, z, bone) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; root.add(o); o.updateMatrixWorld(true); if (bone) bones[bone].attach(o); else tip.attach(o); return o; };
  // the wrap: folds all round, wider at the feet
  const long = hip.y - 0.1, geo = new THREE.CylinderGeometry(0.185, w.wide || 0.3, long, 72, 10, true), v = geo.attributes.position;
  for (let i = 0; i < v.count; i++) {
    const a = Math.atan2(v.getZ(i), v.getX(i)), down = 0.5 - v.getY(i) / long, f = 1 + 0.09 * down * Math.sin(a * 16);
    v.setX(i, v.getX(i) * f * 0.86);
    v.setZ(i, v.getZ(i) * f);
  }
  geo.computeVertexNormals();
  const wrap = put(geo, cloth(w.wrap), hip.x, 0.1 + long / 2 + 0.03, hip.z);
  const belt = put(new THREE.TorusGeometry(0.17, 0.018, 10, 40), cloth(w.sash), hip.x, hip.y + 0.035, hip.z);
  belt.rotation.x = Math.PI / 2;
  belt.scale.set(0.96, 1.08, 1.7);
  // a broad collar over the shoulders, where a shirt would show
  const neck = at("Neck"), rim = put(new THREE.CylinderGeometry(0.07, 0.185, 0.1, 48, 1, true), cloth(w.sash), neck.x + 0.012, neck.y - 0.012, neck.z, "Neck"), hem = new THREE.Mesh(new THREE.TorusGeometry(0.185, 0.008, 8, 48).rotateX(Math.PI / 2), gold);
  hem.position.y = -0.05;
  rim.add(hem);
  rim.scale.x *= 0.82;
  const by = top - 0.075, front = head.x + 0.02;
  if (w.crown) {
    const c = put(new THREE.CylinderGeometry(0.122, 0.105, w.crown * 0.55, 40, 1, true), gold, head.x + 0.012, by + w.crown * 0.2, head.z, "Head");
    for (let k = 0; k < 9; k++) {
      const a = (k / 9) * 2 * Math.PI, tall = w.crown * (k === 0 ? 0.8 : 0.45), s = new THREE.Mesh(new THREE.ConeGeometry(0.03, tall, 4), gold);
      s.position.set(0.114 * Math.cos(a), w.crown * 0.27 + tall / 2, 0.114 * Math.sin(a));
      c.add(s);
    }
    const gem = new THREE.Mesh(new THREE.SphereGeometry(0.016, 14, 10), new THREE.MeshStandardMaterial({color: "#b3123a", roughness: 0.15}));
    gem.position.set(0.118, 0, 0);
    c.add(gem);
  }
  if (w.helmet) {
    const c = put(new THREE.SphereGeometry(0.128, 32, 16, 0, Math.PI * 2, 0, Math.PI * 0.46), gold, head.x + 0.005, top - 0.105, head.z, "Head"), spike = new THREE.Mesh(new THREE.ConeGeometry(0.02, 0.12, 12), gold);
    spike.position.y = 0.18;
    c.add(spike);
  }
  if (w.beard) {
    const white = new THREE.MeshStandardMaterial({color: "#4a3626", roughness: 1}), b = put(new THREE.ConeGeometry(0.058, 0.24, 20), white, front + 0.062, top - 0.315, head.z, "Head"), bun = put(new THREE.SphereGeometry(0.052, 20, 14), white, head.x - 0.02, top + 0.02, head.z, "Head");
    b.rotation.z += Math.PI;
    b.scale.x *= 0.7;
    bun.scale.y *= 0.9;
  }
  return {wrap, chest};
};

export const person = (source, wear) => {
  const model = clone(source);
  model.scale.setScalar(0.01);                       // the files are in centimetres and face +z
  model.rotation.y = Math.PI / 2;                    // now facing +x
  const tip = new THREE.Group(), root = new THREE.Group();
  tip.add(model);
  root.add(tip);
  const bones = {};
  model.traverse((o) => { if (o.isBone) bones[o.name.replace(/^Bip01_?/, "")] = o; });
  const worn = WEAR[wear] && dress(WEAR[wear], model, bones, root, tip);
  const rest = Object.values(bones).map((b) => [b, b.quaternion.clone()]);
  const relax = () => rest.forEach(([b, q]) => b.quaternion.copy(q));
  // turn `bone` so that the line to its `child` points along (x, y, z) of the person's frame
  const aim = (bone, child, x, y, z) => {
    const b = bones[bone], c = bones[child];
    if (!b || !c) return;
    root.updateMatrixWorld(true);
    const have = c.getWorldPosition(new THREE.Vector3()).sub(b.getWorldPosition(new THREE.Vector3())).normalize();
    const want = new THREE.Vector3(x, y, z).normalize().applyQuaternion(root.getWorldQuaternion(new THREE.Quaternion()));
    const turn = new THREE.Quaternion().setFromUnitVectors(have, want);
    const world = b.getWorldQuaternion(new THREE.Quaternion()).premultiply(turn);
    b.quaternion.copy(b.parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(world));
  };
  const where = (bone) => {
    root.updateMatrixWorld(true);
    return bones[bone].getWorldPosition(new THREE.Vector3());
  };
  const world = () => root.getWorldQuaternion(new THREE.Quaternion());
  // turn a bone away from where it is now (yaw: to their left, pitch: up, roll: to their right), keeping its natural
  // curve; used for spine, neck and head, which must never be forced straight
  const bend = (name, yaw = 0, pitch = 0, roll = 0) => {
    const b = bones[name];
    if (!b) return;
    root.updateMatrixWorld(true);
    const turn = world().multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(roll, yaw, pitch, "YZX"))).multiply(world().invert());
    const now = b.getWorldQuaternion(new THREE.Quaternion()).premultiply(turn);
    b.quaternion.copy(b.parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(now));
  };
  // put the end of a two-part limb on a point of the world; the middle joint bends toward `pole` (person's frame)
  const limb = (a, b, c, target, pole) => {
    const from = where(a), mid = where(b), tipAt = where(c);
    const l1 = from.distanceTo(mid), l2 = mid.distanceTo(tipAt);
    const to = target.clone().sub(from);
    const d = Math.max(Math.abs(l1 - l2) + 0.001, Math.min(l1 + l2 - 0.001, to.length()));
    const dir = to.normalize();
    const side = new THREE.Vector3(...pole).applyQuaternion(world());
    side.addScaledVector(dir, -side.dot(dir)).normalize();
    const along = (l1 * l1 - l2 * l2 + d * d) / (2 * d);
    const joint = from.clone().addScaledVector(dir, along).addScaledVector(side, Math.sqrt(Math.max(0, l1 * l1 - along * along)));
    const own = (v) => v.applyQuaternion(world().invert()).toArray();
    aim(a, b, ...own(joint.clone().sub(from)));
    aim(b, c, ...own(from.clone().addScaledVector(dir, d).sub(joint)));
  };
  const out = (side) => (side === "L" ? -1 : 1);
  const reach = (side, target, pole = [-0.4, -0.6, 0.7 * out(side)]) =>
    limb(`${side}_UpperArm`, `${side}_Forearm`, `${side}_Hand`, target, pole);
  const step = (side, target) => {                    // the ankle goes to `target`, the knee bends forward, the sole stays flat
    const foot = bones[`${side}_Foot`];
    root.updateMatrixWorld(true);
    const flat = world().invert().multiply(foot.getWorldQuaternion(new THREE.Quaternion()));
    limb(`${side}_Thigh`, `${side}_Calf`, `${side}_Foot`, target, [1, 0, 0.05 * out(side)]);
    root.updateMatrixWorld(true);
    foot.quaternion.copy(foot.parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(world().multiply(flat)));
  };
  const leg = (side, thigh, calf) => {
    aim(`${side}_Thigh`, `${side}_Calf`, ...thigh);
    aim(`${side}_Calf`, `${side}_Foot`, ...calf);
  };
  const arm = (side, upper, fore) => {                // side "L" or "R"
    aim(`${side}_UpperArm`, `${side}_Forearm`, ...upper);
    aim(`${side}_Forearm`, `${side}_Hand`, ...fore);
  };
  const stand = () => {
    relax();
    arm("L", [0, -1, -0.13], [0.16, -1, -0.04]);
    arm("R", [0, -1, 0.13], [0.16, -1, 0.04]);
  };
  const sit = (seat = 0.5) => {                       // on a seat `seat` metres above where the root stands
    relax();
    model.position.y = seat - 0.8;
    leg("L", [1, -0.04, -0.1], [0.06, -1, 0]);
    leg("R", [1, -0.04, 0.1], [0.06, -1, 0]);
    ["L", "R"].forEach((s) => {                       // hands resting on the thighs
      const on = where(`${s}_Thigh`).lerp(where(`${s}_Calf`), 0.6);
      on.y += 0.1;
      reach(s, on);
    });
  };
  // expressions: ARKit blendshape names ("EyeBlinkLeft", "MouthSmileLeft"...) -> 0..1; "v:aa", "v:O" are mouth shapes
  const faces = [];
  model.traverse((o) => {
    if (!o.isMesh || !o.morphTargetDictionary) return;
    const index = {};
    Object.entries(o.morphTargetDictionary).forEach(([name, i]) => {
      const m = /AK_\d+_(\w+)$/.exec(name), v = /AA_VI_\d+_(\w+)$/.exec(name);
      if (m) index[m[1]] = i;
      if (v) index[`v:${v[1]}`] = i;
    });
    faces.push([o, index]);
  });
  const face = (weights) => faces.forEach(([o, index]) => {
    o.morphTargetInfluences.fill(0);
    Object.entries(weights).forEach(([k, v]) => {
      for (const name of index[k] !== undefined ? [k] : [`${k}Left`, `${k}Right`]) {     // "EyeBlink" means both eyes
        if (index[name] !== undefined) o.morphTargetInfluences[index[name]] = Math.max(0, Math.min(1, v));
      }
    });
  });
  // close the fingers round something
  const curl = (side, amount) => Object.entries(bones).forEach(([name, b]) => {
    if (new RegExp(`^${side}_Finger[1-4]`).test(name)) b.rotateZ(-amount);
  });
  return {root, tip, worn, bones, aim, arm, leg, stand, sit, where, face, curl, bend, reach, step};
};
