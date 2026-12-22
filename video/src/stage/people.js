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
      load(id, "head_color.jpg"), load(id, "head_normal.jpg", false), id === "m3" ? null : load(id, "opacity_color.png")]);
    const skin = (map, normalMap) => new THREE.MeshStandardMaterial({map, normalMap, roughness: 0.72, metalness: 0});
    const mats = {body: skin(bc, bn), head: skin(hc, hn),
                  opacity: new THREE.MeshStandardMaterial({map: op, transparent: true, alphaTest: 0.35, roughness: 0.8, side: THREE.DoubleSide, visible: !!op})};
    model.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = o.receiveShadow = true;
      o.frustumCulled = false;
      o.material = [].concat(o.material).map((m) => mats[(/(body|head|opacity)/.exec(m.name) || [])[1]] || mats.body);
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
  const arm = (side, upper, fore) => {                // side "L" or "R"
    aim(`${side}_UpperArm`, `${side}_Forearm`, ...upper);
    aim(`${side}_Forearm`, `${side}_Hand`, ...fore);
  };
  const leg = (side, thigh, calf) => {
    aim(`${side}_Thigh`, `${side}_Calf`, ...thigh);
    aim(`${side}_Calf`, `${side}_Foot`, ...calf);
  };
  const stand = () => {
    relax();
    arm("L", [0.02, -1, -0.16], [0.14, -1, -0.04]);
    arm("R", [0.02, -1, 0.16], [0.14, -1, 0.04]);
  };
  const sit = (seat = 0.5) => {                       // on a seat `seat` metres above where the root stands
    relax();
    model.position.y = seat - 0.8;
    leg("L", [1, -0.04, -0.1], [0.06, -1, 0]);
    leg("R", [1, -0.04, 0.1], [0.06, -1, 0]);
    arm("L", [0.3, -1, -0.12], [1, -0.35, 0.12]);
    arm("R", [0.3, -1, 0.12], [1, -0.35, -0.12]);
  };
  const where = (bone) => {
    root.updateMatrixWorld(true);
    return bones[bone].getWorldPosition(new THREE.Vector3());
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
  return {root, tip, bones, aim, arm, leg, stand, sit, where, face, curl};
};
