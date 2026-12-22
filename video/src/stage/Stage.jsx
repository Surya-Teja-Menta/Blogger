// stage: a little 3D world that acts out a physical story, beat by beat. A rider stands in a bus full of passengers
// on a real street; the bus starts, cruises, brakes; a coin is tossed inside or out of the window. Bodies and coin
// move by stage/physics.mjs, never by hand. (blogwriter/vizlib.py declares the fields.)
import * as THREE from "three";
import {useLayoutEffect, useMemo, useRef} from "react";
import {useVideoConfig} from "remotion";
import {React, C, FONT, alpha, clamp, ease} from "../viz/kit";
import {FLIGHT, at, coin, simulate} from "./physics.mjs";
import {bus, mat, mesh, person, sit, street} from "./world";

const SKY = {city: "#8fb9e8", village: "#a9d4f5", highway: "#f4c58c"};
const WORDS = {
  start: ["The bus starts", "Feet move with the floor. The body wants to stay still, so it falls BACK."],
  cruise: ["Steady speed", "Bus and body move together. Nothing tips."],
  brake: ["The bus brakes", "Feet stop with the floor. The body wants to keep moving, so it lurches FORWARD."],
  stop: ["The bus is still", "At rest, and happy to stay at rest."],
  toss: ["Coin toss, inside", "The coin already has the bus's speed."],
  toss_window: ["Coin toss, out of the window", "Outside, still air drags the coin back."],
};
// where the camera stands and looks for each kind of beat: [eye, target]
const SHOTS = {
  wide: [[0.9, 3.0, 8.9], [0.1, 1.85, 0]],
  close: [[1.8, 2.5, 5.4], [0.2, 2.05, 0]],
  window: [[-3.6, 2.8, 6.0], [-0.4, 2.1, 0.5]],
};
const shotFor = (act) => (act === "toss" ? "close" : act === "toss_window" ? "window" : "wide");

const build = (env, riders) => {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(SKY[env] || SKY.city);
  scene.fog = new THREE.Fog(scene.background, 24, 60);
  const sun = new THREE.DirectionalLight("#fff3dd", 2.4);
  sun.position.set(5, 9, 7);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, {left: -12, right: 12, top: 10, bottom: -6});
  sun.shadow.bias = -0.0005;
  scene.add(sun, new THREE.HemisphereLight("#dceeff", "#5b5a46", 1.5));
  const fill = new THREE.DirectionalLight("#ffffff", 1.1);             // into the open side, so faces read under the roof
  fill.position.set(1, 2.5, 8);
  scene.add(fill);
  // over the rider's head: which way the body tips
  const arrow = new THREE.Group();
  const glow = {emissive: "#ffcf33", emissiveIntensity: 0.9};
  const shaft = mesh(new THREE.CylinderGeometry(0.045, 0.045, 0.6, 12), "#ffd23f", 0, 0, 0, glow);
  const tipCone = mesh(new THREE.ConeGeometry(0.13, 0.26, 16), "#ffd23f", 0.42, 0, 0, glow);
  shaft.rotation.z = tipCone.rotation.z = -Math.PI / 2;
  arrow.add(shaft, tipCone);
  scene.add(arrow);
  const road = street(env), ride = bus();
  scene.add(road.root, ride.root);
  const hero = person();
  hero.root.position.set(0.1, ride.floor, 0.25);
  scene.add(hero.root);
  const looks = [["#7a4fb5", "#333"], ["#1f8a70", "#24324a"], ["#c2455b", "#40342a"], ["#3c78c2", "#2a2a30"], ["#8a8f99", "#3b2f4a"]];
  const others = ride.seatX.slice(0, riders).map((x, k) => {
    const p = person({shirt: looks[k][0], pants: looks[k][1], skin: ["#c98f6b", "#8d5a3b", "#e0b08c"][k % 3]});
    sit(p);
    p.root.position.set(x, ride.floor, -0.82);
    scene.add(p.root);
    return p;
  });
  const gold = mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.03, 28), "#ffd23f", 0, -5, 0, {metalness: 0.7, roughness: 0.25, emissive: "#c98a00", emissiveIntensity: 0.55});
  const trail = Array.from({length: 26}, () => new THREE.Mesh(new THREE.SphereGeometry(0.028, 10, 8), mat("#fff2b0", {emissive: "#ffd23f", emissiveIntensity: 1.2})));
  scene.add(gold, ...trail);
  return {scene, road, ride, hero, others, gold, trail, arrow};
};

export const Stage = ({e, w, h, frame, end}) => {
  const ref = useRef(null), gl = useRef(null);
  const {fps} = useVideoConfig();
  const t0 = e.at ?? 0;
  const beats = (e.beats || []).map((b) => b.do);
  if (!beats.length) beats.push("start", "brake");
  const len = Math.max(1, (end - t0) / fps) / beats.length;          // seconds each beat lasts
  const key = `${beats}|${len}`;
  const sim = useMemo(() => simulate(beats, len), [key]);            // eslint-disable-line react-hooks/exhaustive-deps
  const world = useMemo(() => build(e.env, e.passengers), [e.env, e.passengers]);
  const t = Math.max(0, frame - t0) / fps, s = at(sim, t), act = sim.plan[s.i].act;
  const {road, ride, hero, others, gold, trail, arrow} = world;

  road.slide(s.x);
  ride.wheels.forEach((g) => { g.rotation.z = -s.x / 0.46; });
  ride.root.position.y = 0.012 * Math.sin(s.x * 5) * (s.v > 0.1 ? 1 : 0);
  // the rider tips about the ankles; the passengers, seated and held, tip much less
  const lean = Math.max(-0.42, Math.min(0.42, s.lean));
  hero.tip.rotation.z = -lean;
  hero.head.rotation.z = -lean * 0.35;
  others.forEach((p, k) => { p.chest.rotation.z = -lean * (0.5 + 0.08 * (k % 3)); });

  arrow.visible = Math.abs(lean) > 0.05;
  arrow.position.set(0.1, ride.floor + 2.05, 0.25);
  arrow.rotation.y = lean > 0 ? 0 : Math.PI;
  arrow.scale.setScalar(clamp(Math.abs(lean) * 5));
  const toss = act === "toss" || act === "toss_window", outside = act === "toss_window";
  const thrown = s.i * len + len * 0.3, tau = t - thrown;              // the flick, then the flight (shown in slow motion)
  const slow = Math.max(1, (len * 0.6) / FLIGHT), air = tau / slow;
  const step = toss ? ease(clamp((t - s.i * len) / (len * 0.18))) : 0;
  hero.root.position.z = 0.25 + (outside ? 0.65 * step : 0);
  hero.root.rotation.y = outside ? -Math.PI / 2 * step : 0;             // turns to face the open side
  const [left, right] = hero.arms, flick = tau > 0 && tau < 0.3 ? Math.sin((tau / 0.3) * Math.PI) : 0;
  left.shoulder.rotation.z = toss ? 0.1 : 2.85;                         // holding the rail
  left.elbow.rotation.z = toss ? 0.2 : 0.25;
  right.shoulder.rotation.z = toss ? (outside ? 1.35 : 0.45) + 0.25 * flick : -lean * 1.2;
  right.elbow.rotation.z = toss ? (outside ? 0.15 : 1.15) + 0.2 * flick : 0.15;
  world.scene.updateMatrixWorld(true);
  const hand = right.hand.getWorldPosition(new THREE.Vector3());

  const flying = toss && air > 0 && air < FLIGHT;
  const ground = hand.y + 0.08;                                          // the hand's height above the road
  const where = (a) => {
    const c = coin(sim, thrown, a, outside, ground);                            // forward and up from where it left the hand
    return [hand.x + c.x, hand.y + 0.08 + c.y, hand.z];
  };
  gold.visible = toss;
  if (flying || (outside && air >= FLIGHT)) {
    gold.position.set(...where(air));
    gold.rotation.set(Math.min(air, 1.1) * 22, 0, Math.min(air, 1.1) * 9);
  } else if (air >= FLIGHT) {                                           // landed: stays where physics put it
    const c = coin(sim, thrown, FLIGHT, outside);
    gold.position.set(hand.x + c.x, hand.y + 0.08, hand.z);
    gold.rotation.set(0, 0, 0);
  } else {
    gold.position.set(hand.x, hand.y + 0.08, hand.z);
    gold.rotation.set(0, 0, 0);
  }
  trail.forEach((m, k) => {
    const a = (FLIGHT * (k + 1)) / trail.length;
    m.visible = toss && air > 0 && a <= air;
    if (m.visible) m.position.set(...where(a));
  });

  // the camera: glides from the shot of the last beat to the shot of this one
  const cam = new THREE.PerspectiveCamera(34, w / Math.max(1, h), 0.1, 120);
  const from = SHOTS[shotFor(sim.plan[Math.max(0, s.i - 1)].act)], to = SHOTS[shotFor(act)];
  const m = ease(clamp((s.u * len) / 0.9));
  const mix = (k) => new THREE.Vector3(...from[k]).lerp(new THREE.Vector3(...to[k]), m);
  cam.position.copy(mix(0));
  cam.position.x += 0.35 * Math.sin(t * 0.35);
  cam.lookAt(mix(1));

  useLayoutEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    if (!gl.current) {
      try {
        const r = new THREE.WebGLRenderer({canvas, antialias: true, preserveDrawingBuffer: true});
        r.toneMapping = THREE.ACESFilmicToneMapping;
        r.shadowMap.enabled = true;
        r.shadowMap.type = THREE.PCFSoftShadowMap;
        r.outputColorSpace = THREE.SRGBColorSpace;
        gl.current = {r};
      } catch (err) {
        gl.current = {failed: true};
      }
    }
    if (gl.current.failed) return;
    gl.current.r.setPixelRatio((window.devicePixelRatio || 1) * 1.4);
    gl.current.r.setSize(w, h, false);
    gl.current.r.render(world.scene, cam);
  });
  useLayoutEffect(() => () => { if (gl.current && gl.current.r) gl.current.r.dispose(); }, []);

  const landed = toss && air >= FLIGHT;
  const back = landed ? coin(sim, thrown, FLIGHT, outside).x : 0;
  const [title, line] = WORDS[act];
  const result = !landed ? line : Math.abs(back) < 0.12 ? "It comes straight back to the hand."
    : back < 0 ? (outside ? "It lands BEHIND: the air slowed it, the hand moved on." : "The bus sped up, so it lands BEHIND the hand.")
      : "The bus slowed, the coin did not: it lands AHEAD.";
  const fs = Math.max(22, Math.min(36, h / 17));
  const pill = {position: "absolute", left: "50%", transform: "translateX(-50%)", whiteSpace: "nowrap", borderRadius: 100,
                background: alpha(C.bg, 0.82), fontFamily: FONT.body, color: C.text};
  return (
    <div style={{position: "relative", width: w, height: h, opacity: ease((frame - t0) / 15)}}>
      <canvas ref={ref} style={{width: w, height: h, borderRadius: 28}}/>
      <div style={{...pill, top: 16, padding: "6px 24px", fontWeight: 800, fontSize: fs, color: C.accent}}>{title}</div>
      <div style={{...pill, bottom: 16, padding: "8px 26px", fontWeight: 700, fontSize: fs * 0.82}}>{result}</div>
    </div>
  );
};

export const STAGE3D = {stage: Stage};
