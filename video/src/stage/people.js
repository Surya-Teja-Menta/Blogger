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
    const skin = (map, normalMap) => new THREE.MeshStandardMaterial({map, normalMap, roughness: 0.72, metalness: 0});
    const mats = {helmet: new THREE.MeshStandardMaterial({color: "#f2f2ee", roughness: 0.4}), body: skin(bc, bn), head: skin(hc, hn),
                  opacity: new THREE.MeshStandardMaterial({map: op, transparent: true, alphaTest: 0.12, roughness: 0.8, side: THREE.DoubleSide, visible: !!op})};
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

export const person = (source) => {
  const model = clone(source);
  model.scale.setScalar(0.01);                       // the files are in centimetres and face +z
  model.rotation.y = Math.PI / 2;                    // now facing +x
  const tip = new THREE.Group(), root = new THREE.Group();
  tip.add(model);
  root.add(tip);
  const bones = {};
  model.traverse((o) => { if (o.isBone) bones[o.name.replace(/^Bip01_?/, "")] = o; });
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
  return {root, tip, bones, aim, arm, leg, stand, sit, where, face, curl, bend, reach, step};
};
