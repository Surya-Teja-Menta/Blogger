// The WebGL canvas both 3D films (Stage, Play) are drawn on: one renderer per shot, lit by the sky or by a studio room.
import * as THREE from "three";
import {RoomEnvironment} from "three/examples/jsm/environments/RoomEnvironment.js";
import {useLayoutEffect, useRef} from "react";

// software WebGL pays for every pixel: the 3D is drawn at most this wide and scaled up; titles and labels stay sharp
const WIDEST = 1600;

export const useCanvas = ({scene, cam, hdr, w, h, light = 0.75, exposure = 0.9}) => {
  const ref = useRef(null), gl = useRef(null);
  useLayoutEffect(() => {
    const canvas = ref.current;
    if (!canvas || !scene) return;
    if (!gl.current) {
      const r = new THREE.WebGLRenderer({canvas, antialias: true, preserveDrawingBuffer: true});
      r.toneMapping = THREE.ACESFilmicToneMapping;
      r.localClippingEnabled = true;                               // a broken thing is its model cut in two
      r.shadowMap.enabled = true;
      r.shadowMap.type = THREE.PCFSoftShadowMap;
      r.outputColorSpace = THREE.SRGBColorSpace;
      const pm = new THREE.PMREMGenerator(r);
      gl.current = {r, env: (hdr ? pm.fromEquirectangular(hdr) : pm.fromScene(new RoomEnvironment(), 0.04)).texture};
      pm.dispose();
    }
    const {r, env} = gl.current;
    r.toneMappingExposure = exposure;
    scene.environment = env;
    scene.environmentIntensity = light;
    r.setPixelRatio(Math.min(window.devicePixelRatio || 1, WIDEST / Math.max(w, h)));
    r.setSize(w, h, false);
    r.render(scene, cam);
  });
  // the context is given back at once: left to the browser, three stories in a row used up the graphics memory and the render died
  useLayoutEffect(() => () => { if (gl.current) { gl.current.r.dispose(); gl.current.r.forceContextLoss(); } }, []);
  return ref;
};
