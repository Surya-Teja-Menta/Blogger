// The motion of the stage, computed: the bus from its beats, how far a standing body tips as the bus changes speed,
// and where a tossed coin goes. Pure functions (no React, no three.js), so they are tested with plain node.
export const DT = 1 / 120;
export const TOP = 6;            // cruising speed of the bus, m/s
export const G = 9.8;
export const FLIGHT = 0.9;       // seconds a tossed coin is in the air (thrown up at G * FLIGHT / 2)
const DRAG = 0.55;               // air's grip on a coin outside the window, 1/s

// the bus speed each beat starts and ends at
const ends = (act, v) => (act === "start" ? [0, TOP] : act === "brake" ? [v || TOP, 0] : act === "stop" ? [0, 0] : [v || TOP, v || TOP]);

// when each beat starts, in seconds: on its narration word where it has one (`cues`, else null), and the others
// spread evenly between their neighbours; a beat is never shorter than MIN_BEAT while there is room for that
export const MIN_BEAT = 1.5;
export const schedule = (cues, total) => {
  const n = cues.length, room = Math.min(MIN_BEAT, total / Math.max(1, n));
  const starts = cues.map((c, i) => (i === 0 ? 0 : c));
  for (let i = 1; i < n; i++) {
    if (starts[i] != null) continue;
    let j = i + 1;
    while (j < n && starts[j] == null) j++;
    const end = j < n ? starts[j] : total;
    for (let k = i; k < j; k++) starts[k] = starts[i - 1] + ((end - starts[i - 1]) * (k - i + 1)) / (j - i + 1);
  }
  for (let i = 1; i < n; i++) starts[i] = Math.max(starts[i], starts[i - 1] + room);
  for (let i = n - 1; i > 0; i--) starts[i] = Math.min(starts[i], (i + 1 < n ? starts[i + 1] : total) - room);
  return starts;
};

// beats ["start", "toss", ...] with their start times -> samples every DT of time, speed, distance and the body's tip
export const simulate = (beats, starts, total) => {
  let v = 0;
  const plan = beats.map((act) => {
    const [a, b] = ends(act, v);
    v = b;
    return {act, a, b};
  });
  const out = [];
  let x = 0, lean = 0, rate = 0, prev = plan.length ? plan[0].a : 0;
  const n = Math.ceil(total / DT) + 1;
  let i = 0;
  for (let k = 0; k < n; k++) {
    const t = k * DT;
    while (i < plan.length - 1 && t >= starts[i + 1]) i++;
    const p = plan[i], len = (i + 1 < plan.length ? starts[i + 1] : total) - starts[i];
    const tb = t - starts[i], u = Math.min(1, tb / len);
    // the jolt comes right after the word that names it; 6 m/s over 1.8 s is what a real bus does (about 0.35 g)
    const r = Math.min(1, Math.max(0, (tb - 0.1) / 1.8));
    const speed = p.a + (p.b - p.a) * r;
    const acc = (speed - prev) / DT;
    prev = speed;
    // a body on its feet: a damped spring, pushed the opposite way to the bus's acceleration
    rate += (-acc * 2.8 - 34 * lean - 6 * rate) * DT;
    lean += rate * DT;
    x += speed * DT;
    out.push({t, i, u, tb, len, v: speed, x, acc, lean});          // lean > 0 tips the head forward (the way the bus goes)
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
