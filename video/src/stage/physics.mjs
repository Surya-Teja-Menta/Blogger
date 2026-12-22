// The motion of the stage, computed: the bus from its beats, how far a standing body tips as the bus changes speed,
// and where a tossed coin goes. Pure functions (no React, no three.js), so they are tested with plain node.
export const DT = 1 / 120;
export const TOP = 6;            // cruising speed of the bus, m/s
export const G = 9.8;
export const FLIGHT = 0.9;       // seconds a tossed coin is in the air (thrown up at G * FLIGHT / 2)
const DRAG = 0.55;               // air's grip on a coin outside the window, 1/s

// the bus speed each beat starts and ends at
const ends = (act, v) => (act === "start" ? [0, TOP] : act === "brake" ? [v || TOP, 0] : act === "stop" ? [0, 0] : [v || TOP, v || TOP]);

// beats ["start", "toss", ...] of `len` seconds each -> samples every DT of time, speed, distance and the body's tip
export const simulate = (beats, len) => {
  let v = 0;
  const plan = beats.map((act) => {
    const [a, b] = ends(act, v);
    v = b;
    return {act, a, b};
  });
  const out = [];
  let x = 0, lean = 0, rate = 0, prev = plan.length ? plan[0].a : 0;
  const n = Math.ceil((plan.length * len) / DT) + 1;
  for (let k = 0; k < n; k++) {
    const t = k * DT, i = Math.min(plan.length - 1, Math.floor(t / len)), u = Math.min(1, t / len - i);
    const p = plan[i];
    // the speed changes over the middle of its beat, so the viewer first sees the calm and then the jolt
    const r = Math.min(1, Math.max(0, (u - 0.25) / 0.25));
    const speed = p.a + (p.b - p.a) * r;
    const acc = (speed - prev) / DT;
    prev = speed;
    // a body on its feet: a damped spring, pushed the opposite way to the bus's acceleration
    rate += (-acc * 1.8 - 34 * lean - 6 * rate) * DT;
    lean += rate * DT;
    x += speed * DT;
    out.push({t, i, u, v: speed, x, acc, lean});          // lean > 0 tips the head forward (the way the bus goes)
  }
  return {plan, out};
};

export const at = (sim, t) => sim.out[Math.min(sim.out.length - 1, Math.max(0, Math.round(t / DT)))];

// `drop` is how far the road lies below the hand: outside, the coin falls all the way and then stays on the road
// the coin thrown at time t0, `tau` seconds later, relative to the thrower's hand (bus frame): x forward, y up
export const coin = (sim, t0, tau, outside, drop = 2) => {
  const s0 = at(sim, t0), s = at(sim, t0 + tau);
  const up = (G * FLIGHT) / 2;
  // inside, the air rides with the bus and the coin keeps the speed it left with; outside, still air drags it back
  const fly = outside ? Math.min(tau, (up + Math.sqrt(up * up + 2 * G * drop)) / G) : tau;
  const own = outside ? (s0.v / DRAG) * (1 - Math.exp(-DRAG * fly)) : s0.v * fly;
  return {x: own - (s.x - s0.x), y: up * fly - (G * fly * fly) / 2};
};
