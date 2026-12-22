// stage: a 3D world that acts out a physical story, beat by beat, filmed like a short film. A rider stands in a bus
// full of passengers on a real street; the bus starts, cruises, brakes; a coin is tossed inside or out of the window.
// Bodies and coin move by stage/physics.mjs, never by hand; the camera cuts between aerial, side, close and inside
// shots. (blogwriter/vizlib.py declares the fields.)
import * as THREE from "three";
import {useEffect, useLayoutEffect, useMemo, useRef, useState} from "react";
import {continueRender, delayRender, useVideoConfig} from "remotion";
import {React, C, FONT, alpha, clamp, ease} from "../viz/kit";
import {FLIGHT, at, coin, simulate} from "./physics.mjs";
import {loadPeople, person} from "./people";
import {bus, loadWorld, mat, mesh, street} from "./world";

const WORDS = {
  start: ["The bus starts", "Feet move with the floor. The body wants to stay still, so it falls back."],
  cruise: ["Steady speed", "Bus and body move together. Nothing tips."],
  brake: ["The bus brakes", "Feet stop with the floor. The body wants to keep moving, so it lurches forward."],
  stop: ["The bus is still", "At rest, and staying at rest."],
  toss: ["Coin toss, inside", "The coin already has the bus's speed."],
  toss_window: ["Coin toss, out of the window", "Outside, still air drags the coin back."],
};
// a shot: where it starts in its beat, the camera and what it looks at (at the shot's start and end), the lens, and
// whether the near wall is taken off to look inside
const S = (from, eye, eye2, look, fov = 34, cut = true) => ({from, eye, eye2, look, fov, cut});
const AERIAL = S(0, [-19, 17, 21], [-9, 9, 15], [1, 1, -1], 36, false);
const SIDE = S(0.2, [0.6, 2.9, 9.6], [0.1, 2.7, 8.4], [0, 2.0, 0], 34);
const SHOTS = {
  start: [AERIAL, SIDE, S(0.72, [3.0, 2.6, 3.9], [2.5, 2.55, 3.5], [-0.1, 2.15, 0.2])],
  cruise: [S(0, [12, 2.0, 7.5], [9.5, 2.6, 6], [0.5, 1.8, 0], 32, false), S(0.5, [-3.9, 2.75, 0.75], [-3.0, 2.7, 0.75], [1.4, 2.0, 0.1], 58)],
  brake: [S(0, [0.6, 2.9, 9.6], [0.1, 2.7, 8.4], [0, 2.0, 0]), S(0.66, [7.5, 0.55, 5], [6.8, 0.7, 4.6], [1.5, 1.3, 0], 40, false),
          S(0.84, [3, 7, 11], [-6, 20, 24], [0, 1, -1], 36, false)],
  stop: [AERIAL],
  toss: [S(0, [1.3, 2.7, 5.6], [0.9, 2.65, 5.0], [0.2, 2.2, 0]), S(0.55, [2.3, 2.5, 3.0], [1.7, 2.6, 2.8], [0.25, 2.25, 0.2], 36)],
  toss_window: [S(0, [-5.2, 2.9, 6.4], [-4.4, 2.8, 5.8], [-0.2, 2.1, 0.6], 36), S(0.66, [-9, 8.5, 9], [-11, 10, 10], [-2, 1, 1], 36)],
};

const build = (assets, env, riders) => {
  const {world, people} = assets;
  const scene = new THREE.Scene();
  scene.background = world.sky;
  scene.fog = new THREE.Fog("#c3d3e2", 55, 140);
  const sun = new THREE.DirectionalLight("#fff0d6", 2.3);
  sun.position.set(9, 15, 11);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, {left: -16, right: 16, top: 14, bottom: -14, near: 1, far: 60});
  Object.assign(sun.shadow, {bias: -0.0004, normalBias: 0.02});
  const inside = new THREE.PointLight("#fff2dc", 5, 9, 1.6);           // the cabin lamps, so faces read under the roof
  inside.position.set(0.5, 2.9, 0.9);
  scene.add(sun, inside, new THREE.HemisphereLight("#dcecff", "#7c735f", 0.55));
  const ride = bus();
  const road = street(env, world, [person(people.f2), person(people.m3), person(people.f1)]);
  scene.add(road.root, ride.root);
  const hero = person(people.m1);
  hero.root.position.set(0.1, ride.floor, 0.25);
  scene.add(hero.root);
  const who = [people.f1, people.m2, people.f2, people.m3, people.f1];
  const others = [0, 1, 3, 4, 5].slice(0, riders).map((seat, k) => {
    const p = person(who[k]);
    p.sit(0.52);
    p.root.position.set(ride.seatX[seat] - 0.02, ride.floor, -0.86);
    scene.add(p.root);
    return p;
  });
  const driver = person(people.m2);
  driver.sit(0.56);
  driver.arm("L", [0.75, -0.6, -0.1], [1, 0.05, 0.12]);
  driver.arm("R", [0.75, -0.6, 0.1], [1, 0.05, -0.12]);
  driver.root.position.set(3.08, ride.floor, 0.4);
  scene.add(driver.root);
  const gold = mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.016, 28), mat("#ffd23f", {metalness: 0.75, roughness: 0.22, emissive: "#b87d00", emissiveIntensity: 0.6}), 0, -5, 0);
  const trail = Array.from({length: 24}, () => new THREE.Mesh(new THREE.SphereGeometry(0.012, 8, 6), mat("#fff2b0", {emissive: "#ffd23f", emissiveIntensity: 1.3})));
  scene.add(gold, ...trail);
  return {scene, road, ride, hero, others, gold, trail};
};

export const Stage = ({e, w, h, frame, end}) => {
  const ref = useRef(null), gl = useRef(null);
  const {fps} = useVideoConfig();
  const [handle] = useState(() => delayRender("stage assets", {timeoutInMilliseconds: 180000}));
  const [assets, setAssets] = useState(null);
  useEffect(() => {
    Promise.all([loadWorld(), loadPeople(["m1", "f1", "m2", "f2", "m3"])])
      .then(([world, people]) => setAssets({world, people}))
      .catch((err) => { console.error("stage assets failed", err); setAssets({failed: true}); });
  }, []);
  const t0 = e.at ?? 0;
  const beats = (e.beats || []).map((b) => b.do);
  if (!beats.length) beats.push("start", "brake");
  const len = Math.max(1, (end - t0) / fps) / beats.length;          // seconds each beat lasts
  const key = `${beats}|${len}`;
  const sim = useMemo(() => simulate(beats, len), [key]);            // eslint-disable-line react-hooks/exhaustive-deps
  const world = useMemo(() => (assets && !assets.failed ? build(assets, e.env, e.passengers) : null), [assets, e.env, e.passengers]);
  const t = Math.max(0, frame - t0) / fps, s = at(sim, t), act = sim.plan[s.i].act;
  const toss = act === "toss" || act === "toss_window", outside = act === "toss_window";
  const thrown = s.i * len + len * 0.3, tau = t - thrown;              // the flick, then the flight (shown in slow motion)
  const slow = Math.max(1, (len * 0.55) / FLIGHT), air = tau / slow;
  const shots = SHOTS[act], k = Math.max(0, shots.filter((x) => s.u >= x.from).length - 1), shot = shots[k];
  const through = clamp((s.u - shot.from) / ((shots[k + 1] ? shots[k + 1].from : 1) - shot.from));
  let back = 0;

  if (world) {
    const {road, ride, hero, others, gold, trail} = world;
    road.slide(s.x, t);
    ride.wheels.forEach((g) => { g.rotation.z = -s.x / 0.51; });
    ride.near.visible = !shot.cut;
    ride.root.position.y = s.v > 0.1 ? 0.008 * Math.sin(s.x * 5) : 0;
    const lean = Math.max(-0.38, Math.min(0.38, s.lean));
    const turn = toss ? ease(clamp((t - s.i * len) / (len * 0.18))) : 0;
    hero.root.position.z = 0.25 + (outside ? 0.55 * turn : 0);
    hero.root.rotation.y = outside ? (-Math.PI / 2) * turn : 0;       // turns to face the open side
    hero.stand();
    hero.tip.rotation.z = -lean;                                      // tipping about the feet
    const step = clamp(Math.abs(lean) * 2.6) * Math.sign(lean);       // a foot goes out to catch the fall
    hero.leg("R", [step * 0.7, -1, 0.04], [step * 0.25, -1, 0]);
    hero.leg("L", [-step * 0.35, -1, -0.04], [-step * 0.35, -1, 0]);
    hero.aim("Neck", "Head", -lean * 0.5, 1, 0);
    const flick = tau > 0 && tau < 0.35 ? Math.sin((tau / 0.35) * Math.PI) : 0;
    if (toss) {
      hero.arm("L", [0.05, -1, -0.16], [0.12, -1, -0.05]);
      if (outside) hero.arm("R", [1, -0.35 + 0.2 * flick, 0.12], [1, 0.05 + 0.6 * flick, 0]);
      else hero.arm("R", [0.25, -1, 0.2], [1, 0.05 + 0.65 * flick, -0.1]);
    } else {
      hero.arm("L", [0.3, 0.45, -0.6], [-0.05, 1, 0.25]);             // holding the rail
      hero.arm("R", [-lean * 1.6, -1, 0.3], [-lean * 2.4 + 0.1, -1, 0.1]);
    }
    others.forEach((p, i) => p.aim("Spine1", "Spine2", -lean * (0.45 + 0.08 * (i % 3)), 1, 0));
    const hand = hero.where("R_Finger2");
    const ground = hand.y + 0.06;                                     // the hand's height above the road
    const where = (a) => {
      const c = coin(sim, thrown, a, outside, ground);                // forward and up from where it left the hand
      return [hand.x + c.x, ground + c.y, hand.z];
    };
    gold.visible = toss;
    const flying = air > 0 && (air < FLIGHT || outside);
    if (flying) gold.position.set(...where(air));
    else if (air >= FLIGHT) gold.position.set(hand.x + coin(sim, thrown, FLIGHT, false).x, ground, hand.z);
    else gold.position.set(hand.x, ground, hand.z);
    gold.rotation.set(flying ? Math.min(air, 1.1) * 22 : 0, 0, flying ? Math.min(air, 1.1) * 9 : 0);
    trail.forEach((m, i) => {
      const a = (FLIGHT * (i + 1)) / trail.length;
      m.visible = toss && air > 0 && a <= air;
      if (m.visible) m.position.set(...where(a));
    });
    if (toss && air >= FLIGHT) back = coin(sim, thrown, FLIGHT, outside).x;
  }

  // the camera: cuts from shot to shot, and keeps drifting inside each
  const aspect = w / Math.max(1, h);
  const cam = new THREE.PerspectiveCamera(shot.fov * (aspect < 1 ? 1.55 : 1), aspect, 0.1, 400);
  const q = ease(through);
  cam.position.set(...shot.eye).lerp(new THREE.Vector3(...shot.eye2), q);
  cam.lookAt(...shot.look);

  useLayoutEffect(() => {
    const canvas = ref.current;
    if (!canvas || !world) return;
    if (!gl.current) {
      const r = new THREE.WebGLRenderer({canvas, antialias: true, preserveDrawingBuffer: true});
      r.toneMapping = THREE.ACESFilmicToneMapping;
      r.toneMappingExposure = 0.9;
      r.shadowMap.enabled = true;
      r.shadowMap.type = THREE.PCFSoftShadowMap;
      r.outputColorSpace = THREE.SRGBColorSpace;
      const pm = new THREE.PMREMGenerator(r);
      gl.current = {r, env: pm.fromEquirectangular(assets.world.hdr).texture};
      pm.dispose();
    }
    const {r, env} = gl.current;
    world.scene.environment = env;
    world.scene.environmentIntensity = 0.75;
    r.setPixelRatio(window.devicePixelRatio || 1);
    r.setSize(w, h, false);
    r.render(world.scene, cam);
  });
  useEffect(() => { if (assets) continueRender(handle); }, [assets, handle]);
  useLayoutEffect(() => () => { if (gl.current) gl.current.r.dispose(); }, []);

  const [title, line] = WORDS[act];
  const result = !(toss && air >= FLIGHT) ? line : Math.abs(back) < 0.12 ? "It comes straight back to the hand."
    : back < 0 ? (outside ? "It lands behind: the air slowed it, the hand moved on." : "The bus sped up, so it lands behind the hand.")
      : "The bus slowed, the coin did not: it lands ahead.";
  const fs = Math.max(24, Math.min(40, Math.min(w, h) / 27));
  const pill = {borderRadius: 18, background: alpha(C.bg, 0.78), fontFamily: FONT.body, color: C.text, alignSelf: "flex-start"};
  return (
    <div style={{position: "relative", width: w, height: h, opacity: ease((frame - t0) / 12)}}>
      <canvas ref={ref} style={{width: w, height: h}}/>
      <div style={{position: "absolute", left: 60, top: 56, display: "flex", flexDirection: "column", gap: 14, maxWidth: w * 0.62}}>
        <div style={{...pill, padding: "10px 28px", fontWeight: 800, fontSize: fs * 1.25, color: C.accent}}>{title}</div>
        <div style={{...pill, padding: "10px 28px", fontWeight: 600, fontSize: fs * 0.8, lineHeight: 1.35}}>{result}</div>
      </div>
    </div>
  );
};

export const STAGE3D = {stage: Stage};
