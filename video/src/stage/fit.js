// One object of a 3D story, built from its parts and measured: its scale to its true height, and how much room it takes.
import * as THREE from "three";
import {build as model, pose} from "../viz/three";

export const fit = (c) => {
  if (c.is === "tree") return {wide: 0.5, deep: 0.5};              // the parks' own tree: its trunk
  const m = model({parts: c.parts, view: "still"});
  pose(m, null, 0);
  m.root.updateMatrixWorld(true);
  const b = new THREE.Box3().setFromObject(m.root), size = b.getSize(new THREE.Vector3()), k = c.tall / Math.max(0.01, size.y);
  return {m, k, mid: b.getCenter(new THREE.Vector3()), deep: (size.z * k) / 2, wide: (Math.max(size.x, size.z) * k) / 2};
};
