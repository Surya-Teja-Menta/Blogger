// More physics and chemistry run from the real equations: a pendulum wave and a chaotic double pendulum (Lagrange's
// equations, RK4), carts colliding with momentum kept (and energy kept or turned to heat), standing waves on a string,
// the Lorenz butterfly, matter melting and boiling in a Lennard-Jones molecular dynamics box, and atoms decaying one by
// one with a real half-life. Every simulation is seeded and cached, so a frame always draws the same.
import {React, box, clamp, ease, lerp, pop, timing, Txt, C, FONT, alpha, glowF, smoothPath, rng, Para} from "./kit";

const memo = new Map();
const cached = (key, make) => {
  if (!memo.has(key)) memo.set(key, make());
  return memo.get(key);
};
const FPS = 30;

// =================================================================================================================
// pendulum: wave (15 pendulums whose lengths give 51..65 swings a minute: they fall in and out of step) |
// chaos (two double pendulums started a thousandth of a radian apart)
// =================================================================================================================
const G = 9.81;
const dpDeriv = ([a1, a2, w1, w2]) => {                          // double pendulum, unit masses and arms
  const d = a1 - a2, den = 3 - Math.cos(2 * d);
  const w1d = (-3 * G * Math.sin(a1) - G * Math.sin(a1 - 2 * a2) - 2 * Math.sin(d) * (w2 * w2 + w1 * w1 * Math.cos(d))) / den;
  const w2d = (2 * Math.sin(d) * (2 * w1 * w1 + 2 * G * Math.cos(a1) + w2 * w2 * Math.cos(d))) / den;
  return [w1, w2, w1d, w2d];
};
const rk4 = (f, y, h) => {
  const k1 = f(y), k2 = f(y.map((v, i) => v + (h / 2) * k1[i])), k3 = f(y.map((v, i) => v + (h / 2) * k2[i])), k4 = f(y.map((v, i) => v + h * k3[i]));
  return y.map((v, i) => v + (h / 6) * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]));
};
const dpRun = (start) => cached(`dp${start}`, () => ({frames: [[start, 2.0, 0, 0]]}));
const dpAt = (start, frame) => {                                   // states per frame, extended as far as asked
  const run = dpRun(start);
  while (run.frames.length <= frame) {
    let y = run.frames[run.frames.length - 1];
    for (let s = 0; s < 20; s++) y = rk4(dpDeriv, y, 1 / FPS / 20);
    run.frames.push(y);
  }
  return run.frames;
};
export const Pendulum = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), fs = B.fs * 0.72, f = Math.max(0, T.t - 10);
  if (e.mode === "chaos") {
    const L = Math.min(B.H * 0.42, B.W * 0.2), P = [B.cx, B.y0 + B.H * 0.08 + fs], runs = [2.0, 2.001], cols = [C.accent, C.cool];
    const states = runs.map((s) => dpAt(s, f));
    const bob = (y) => {
      const x1 = P[0] + L * Math.sin(y[0]), y1 = P[1] + L * Math.cos(y[0]);
      return [[x1, y1], [x1 + L * Math.sin(y[1]), y1 + L * Math.cos(y[1])]];
    };
    const gap = Math.abs(states[0][f][0] - states[1][f][0]) + Math.abs(states[0][f][1] - states[1][f][1]);
    return (
      <g opacity={clamp(T.t / 10)}>
        {states.map((st, k) => {
          const trail = st.slice(Math.max(0, f - 90), f + 1).map((y) => bob(y)[1]);
          const [b1, b2] = bob(st[f]);
          return (
            <g key={k}>
              <path d={smoothPath(trail)} fill="none" stroke={alpha(cols[k], 0.55)} strokeWidth={3}/>
              <path d={`M${P[0]},${P[1]} L${b1[0]},${b1[1]} L${b2[0]},${b2[1]}`} fill="none" stroke={alpha(C.text, 0.8)} strokeWidth={4}/>
              <circle cx={b1[0]} cy={b1[1]} r={12} fill={cols[k]}/>
              <circle cx={b2[0]} cy={b2[1]} r={15} fill={cols[k]} style={{filter: glowF(cols[k], 0.7)}}/>
            </g>
          );
        })}
        <circle cx={P[0]} cy={P[1]} r={8} fill={C.text}/>
        <Para x={B.cx} y={B.y1 - fs * 0.4} size={fs} color={gap > 0.5 ? C.hot : C.text} maxW={B.W * 0.96}>
          {gap > 0.5 ? "started a thousandth of a radian apart: now nothing alike" : "two double pendulums, started a thousandth of a radian apart"}</Para>
      </g>
    );
  }
  // the pendulum wave: pendulum k swings 51 + k times a minute; seen from above, their bobs make moving patterns
  const N = 15, cycle = 60, speed = Math.max(1, (cycle / Math.max(1, (end - (e.at ?? 0)) / FPS)) * 0.95), t = (f / FPS) * speed;
  const x0 = B.x0 + B.W * 0.08, x1 = B.x1 - B.W * 0.08, mid = B.y0 + B.H * 0.42, A = B.H * 0.3;
  return (
    <g opacity={clamp(T.t / 10)}>
      <path d={`M${x0 - 20},${mid} L${x1 + 20},${mid}`} stroke={alpha(C.text, 0.2)} strokeWidth={2} strokeDasharray="6 8"/>
      {Array.from({length: N}, (_, k) => {
        const n = 51 + k, th = Math.cos((2 * Math.PI * n * t) / cycle), x = lerp(x0, x1, k / (N - 1)), y = mid + A * th;
        const c = [C.accent, C.cool, C.violet, C.hot][k % 4];
        return (
          <g key={k}>
            <path d={`M${x},${mid} L${x},${y}`} stroke={alpha(c, 0.25)} strokeWidth={3}/>
            <circle cx={x} cy={y} r={Math.min(18, (x1 - x0) / N / 2.6)} fill={c} style={{filter: glowF(c, 0.5)}}/>
          </g>
        );
      })}
      <Txt x={B.x0 + B.W * 0.02} y={B.y0 + fs * 0.4} size={fs * 0.8} color={C.muted} anchor="start" weight={700}>{`seen from above · ${Math.round(speed)}× speed`}</Txt>
      <Para x={B.cx} y={B.y1 - fs * 0.4} size={fs * 0.9} color={C.text} maxW={B.W * 0.96}>
        {"each a little shorter, so a little faster: 51 to 65 swings a minute, back in step every 60 seconds"}</Para>
    </g>
  );
};

// =================================================================================================================
// collision: two carts on a track; momentum is always kept, kinetic energy only in an elastic collision
// =================================================================================================================
export const Collision = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), fs = B.fs * 0.7;
  const m1 = e.m1, m2 = e.m2, v1 = e.v1, v2 = e.v2, elastic = e.kind !== "inelastic";
  const after = elastic ? [((m1 - m2) * v1 + 2 * m2 * v2) / (m1 + m2), ((m2 - m1) * v2 + 2 * m1 * v1) / (m1 + m2)]
    : [(m1 * v1 + m2 * v2) / (m1 + m2), (m1 * v1 + m2 * v2) / (m1 + m2)];
  const ke = (m, v) => 0.5 * m * v * v, keB = ke(m1, v1) + ke(m2, v2), keA = ke(m1, after[0]) + ke(m2, after[1]);
  const tx0 = B.x0 + B.W * 0.04, tx1 = B.x1 - B.W * 0.04, ty = B.y0 + B.H * 0.36, span = tx1 - tx0;
  const cw = B.W * (vertical ? 0.1 : 0.07), w1 = cw * Math.cbrt(m1), w2 = cw * Math.cbrt(m2);
  // track units (the track is 10 long); they start 4 apart and meet at time tc. The whole run is centred on the track;
  // if it is too long to fit, the camera rides along with the centre of mass (which never changes speed) and the
  // ground ticks scroll instead
  const tc = 4 / Math.max(0.1, v1 - v2), sec = (Math.max(0, T.t - 14) / Math.max(40, end - (e.at ?? 0) - 30)) * tc * 2;
  const vcm = (m1 * v1 + m2 * v2) / (m1 + m2), ends = (c) => [-(v1 - c) * tc, -(v2 - c) * tc, (after[0] - c) * tc, (after[1] - c) * tc];
  const cam = Math.max(...ends(0)) - Math.min(...ends(0)) > 8 ? vcm : 0, ext = ends(cam), xm = 5 - (Math.max(...ext) + Math.min(...ext)) / 2;
  const X = (u) => tx0 + span * (u / 10), ds = sec - tc;
  const p1 = xm + ((sec < tc ? v1 : after[0]) - cam) * ds, p2 = xm + ((sec < tc ? v2 : after[1]) - cam) * ds;
  const shift = (((-cam * ds) % 1) + 1) % 1;
  const hit = sec >= tc, flash = hit ? clamp(1 - (sec - tc) * 3) : 0;
  const cart = (p, w, m, c, right) => {
    const x = right ? X(p) : X(p) - w;
    return (
      <g>
        <rect x={x} y={ty - w * 0.9} width={w} height={w * 0.9} rx={8} fill={alpha(c, 0.9)}/>
        <circle cx={x + w * 0.25} cy={ty + 6} r={7} fill={C.text}/><circle cx={x + w * 0.75} cy={ty + 6} r={7} fill={C.text}/>
        <Txt x={x + w / 2} y={ty - w * 0.45} size={Math.max(24, fs * 0.7)} color="#111" halo={false}>{`${m} kg`}</Txt>
      </g>
    );
  };
  const bars = [["momentum", m1 * v1 + m2 * v2, m1 * after[0] + m2 * after[1]], ["motion energy", keB, keA]];
  const bx = B.x0 + B.W * 0.3, bw = B.W * 0.3, by = B.y0 + B.H * 0.58;
  return (
    <g opacity={clamp(T.t / 10)}>
      <defs><clipPath id={`track${e.at}`}><rect x={tx0} y={B.y0} width={span} height={ty - B.y0 + 30}/></clipPath></defs>
      <path d={`M${tx0},${ty + 14} L${tx1},${ty + 14}`} stroke={alpha(C.text, 0.4)} strokeWidth={3}/>
      {Array.from({length: 10}, (_, k) => <path key={k} d={`M${X(k + shift)},${ty + 14} l-10,16`} stroke={alpha(C.text, 0.3)} strokeWidth={2}/>)}
      {cam !== 0 && <Txt x={tx0} y={ty + 14 + fs * 1.3} size={fs * 0.6} color={C.muted} anchor="start" weight={600}>the camera rides along with them</Txt>}
      {flash > 0 && <circle cx={X(xm)} cy={ty - w1 * 0.45} r={60 * (1.4 - flash)} fill="none" stroke={C.accent} strokeWidth={4} opacity={flash}/>}
      <g clipPath={`url(#track${e.at})`}>
        {cart(p1, w1, m1, C.cool, false)}
        {cart(p2, w2, m2, C.hot, true)}
      </g>
      {bars.map(([name, b, a], k) => {
        const max = Math.max(Math.abs(b), Math.abs(a), 1e-9), y = by + k * fs * 2.4, now = hit ? a : b;
        return (
          <g key={name}>
            <Txt x={bx - 14} y={y} size={fs * 0.8} color={C.text} anchor="end">{name}</Txt>
            <rect x={bx} y={y - fs * 0.45} width={bw * Math.abs(b) / max} height={fs * 0.9} rx={6} fill="none" stroke={alpha(C.text, 0.4)} strokeWidth={2} strokeDasharray="6 5"/>
            <rect x={bx} y={y - fs * 0.45} width={bw * Math.abs(now) / max} height={fs * 0.9} rx={6} fill={k ? C.violet : C.accent}/>
            <Txt x={bx + bw + 14} y={y} size={fs * 0.75} color={C.muted} anchor="start" weight={700} op={hit ? clamp((sec - tc) * 2) : 0}>
              {k === 0 ? "the same after" : elastic ? "all kept (elastic)" : `${Math.round((1 - a / b) * 100)}% turned to heat and sound`}</Txt>
          </g>
        );
      })}
    </g>
  );
};

// =================================================================================================================
// standing: a string fixed at both ends vibrating in its harmonics; harmonic n has n loops, n - 1 still points
// (nodes) and n times the pitch; the last row adds them, the shape the string really makes
// =================================================================================================================
export const Standing = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), fs = B.fs * 0.7;
  const hs = (e.harmonics && e.harmonics.length ? e.harmonics : [1, 2, 3]).map((n) => clamp(Math.round(n), 1, 8));
  const rows = hs.length + (e.sum && hs.length > 1 ? 1 : 0), rh = (B.H * 0.92) / rows, x0 = B.x0 + B.W * (vertical ? 0.04 : 0.16), x1 = B.x1 - B.W * 0.04;
  const t = Math.max(0, T.t - 8) / FPS, w = 2 * Math.PI * 1.2;               // the first harmonic slowed to 1.2 swings a second
  const shape = (amp) => Array.from({length: 121}, (_, k) => [lerp(x0, x1, k / 120), amp(k / 120)]);
  return (
    <g opacity={clamp(T.t / 10)}>
      {Array.from({length: rows}, (_, r) => {
        const sum = r === hs.length, y = B.y0 + rh * (r + 0.5), A = rh * 0.36, c = sum ? C.accent : [C.cool, C.violet, C.hot, C.cool][r % 4];
        const amp = sum ? (u) => hs.reduce((s, n) => s + Math.sin(n * Math.PI * u) * Math.cos(n * w * t) / n, 0) / Math.max(1, hs.reduce((s, n) => s + 1 / n, 0) * 0.7)
          : (u) => Math.sin(hs[r] * Math.PI * u) * Math.cos(hs[r] * w * t);
        const pts = shape(amp).map(([x, v]) => [x, y - A * v]);
        return (
          <g key={r} opacity={pop(T.t - 6 - r * 6)}>
            <Txt x={B.x0 + B.W * 0.02} y={vertical ? y - A - fs * 0.5 : y} size={fs * 0.8} color={c} anchor="start">{sum ? "together" : hs[r] === 1 ? "1st: the note" : `${hs[r]}× the pitch`}</Txt>
            <path d={`M${x0},${y} L${x1},${y}`} stroke={alpha(C.text, 0.12)} strokeWidth={2}/>
            {!sum && <path d={smoothPath(shape((u) => Math.sin(hs[r] * Math.PI * u)).map(([x, v]) => [x, y - A * v]))} fill="none" stroke={alpha(c, 0.18)} strokeWidth={2}/>}
            {!sum && <path d={smoothPath(shape((u) => -Math.sin(hs[r] * Math.PI * u)).map(([x, v]) => [x, y - A * v]))} fill="none" stroke={alpha(c, 0.18)} strokeWidth={2}/>}
            <path d={smoothPath(pts)} fill="none" stroke={c} strokeWidth={5} style={{filter: glowF(c, 0.4)}}/>
            {!sum && Array.from({length: hs[r] + 1}, (_, k) => <circle key={k} cx={lerp(x0, x1, k / hs[r])} cy={y} r={7} fill={C.text}/>)}
            {sum && [x0, x1].map((x) => <circle key={x} cx={x} cy={y} r={7} fill={C.text}/>)}
          </g>
        );
      })}
    </g>
  );
};

// =================================================================================================================
// lorenz: the Lorenz equations (sigma 10, rho 28, beta 8/3); the butterfly drawn by one point, and a twin started
// a hundred-thousandth away that soon goes its own way
// =================================================================================================================
const lorenzRun = (x0) => cached(`lz${x0}`, () => {
  const f = ([x, y, z]) => [10 * (y - x), x * (28 - z) - y, x * y - (8 / 3) * z];
  let s = [x0, 1, 1.05];
  const out = [s];
  for (let k = 0; k < 9000; k++) { s = rk4(f, s, 0.005); out.push(s); }
  return out;
});
export const Lorenz = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), fs = B.fs * 0.7;
  const n = Math.floor(clamp((T.t - 8) / Math.max(40, (end - (e.at ?? 0)) * 0.85)) * 9000), rot = T.t * 0.006;
  const S = Math.min(B.W / 62, B.H / 56), O = [B.cx, B.y0 + B.H * 0.5];
  const P = ([x, y, z]) => {
    const xr = x * Math.cos(rot) - y * Math.sin(rot);
    return [O[0] + xr * S, O[1] - (z - 25) * S];
  };
  const runs = e.twin ? [0, 0.00001] : [0];
  const cols = [C.accent, C.cool];
  return (
    <g opacity={clamp(T.t / 10)}>
      {runs.map((x0, k) => {
        const pts = lorenzRun(x0).slice(0, n + 1), from = Math.max(0, n - 3000);
        const old = pts.slice(0, from + 1).filter((_, q) => q % 3 === 0), recent = pts.slice(from);
        const head = P(pts[pts.length - 1]);
        return (
          <g key={k}>
            {old.length > 1 && <path d={`M${old.map((p) => P(p).join(",")).join("L")}`} fill="none" stroke={alpha(cols[k], 0.25)} strokeWidth={1.5}/>}
            {recent.length > 1 && <path d={`M${recent.map((p) => P(p).join(",")).join("L")}`} fill="none" stroke={alpha(cols[k], 0.85)} strokeWidth={2.5}/>}
            <circle cx={head[0]} cy={head[1]} r={9} fill={cols[k]} style={{filter: glowF(cols[k], 1)}}/>
          </g>
        );
      })}
      {e.twin && <Para x={B.cx} y={B.y1 - fs * 0.4} size={fs * 0.9} color={C.text} maxW={B.W * 0.96} op={clamp((n - 2500) / 600)}>
        {"two starts a hundred-thousandth apart: same butterfly, completely different paths"}</Para>}
    </g>
  );
};

// =================================================================================================================
// states: 64 atoms with the Lennard-Jones force in a box with a little gravity, heated from solid to liquid to gas
// (velocity rescaling towards the rising temperature); each atom coloured by its speed
// =================================================================================================================
const mdRun = (frames) => cached(`md${frames}`, () => {
  const N = 64, W = 22, H = 15, g = 0.12, dt = 0.004, steps = 10, r = rng(29), out = [];
  const x = [], y = [], vx = [], vy = [];
  for (let k = 0; k < N; k++) { x.push(W / 2 - 4 + (k % 8) * 1.12 + 0.5); y.push(0.7 + Math.floor(k / 8) * 1.0); vx.push((r() - 0.5) * 0.3); vy.push((r() - 0.5) * 0.3); }
  const force = () => {
    const fx = new Array(N).fill(0), fy = new Array(N).fill(-g);
    for (let i = 0; i < N; i++) for (let j = i + 1; j < N; j++) {
      const dx = x[i] - x[j], dy = y[i] - y[j], r2 = dx * dx + dy * dy;
      if (r2 > 6.25) continue;
      const s2 = 1 / Math.max(r2, 0.64), s6 = s2 * s2 * s2, f = 24 * s2 * s6 * (2 * s6 - 1);
      fx[i] += f * dx; fy[i] += f * dy; fx[j] -= f * dx; fy[j] -= f * dy;
    }
    return [fx, fy];
  };
  let [fx, fy] = force();
  for (let fr = 0; fr < frames; fr++) {
    const target = 0.06 * Math.pow(2.4 / 0.06, Math.min(1, fr / (frames * 0.7)));   // temperature, rising
    for (let s = 0; s < steps; s++) {
      for (let i = 0; i < N; i++) { vx[i] += 0.5 * dt * fx[i]; vy[i] += 0.5 * dt * fy[i]; x[i] += dt * vx[i]; y[i] += dt * vy[i];
        if (x[i] < 0.5) { x[i] = 0.5; vx[i] = Math.abs(vx[i]); } if (x[i] > W - 0.5) { x[i] = W - 0.5; vx[i] = -Math.abs(vx[i]); }
        if (y[i] < 0.5) { y[i] = 0.5; vy[i] = Math.abs(vy[i]); } if (y[i] > H - 0.5) { y[i] = H - 0.5; vy[i] = -Math.abs(vy[i]); } }
      [fx, fy] = force();
      for (let i = 0; i < N; i++) { vx[i] += 0.5 * dt * fx[i]; vy[i] += 0.5 * dt * fy[i]; }
    }
    const temp = vx.reduce((s, v, i) => s + v * v + vy[i] * vy[i], 0) / (2 * N), k = Math.sqrt(1 + 0.15 * (target / Math.max(1e-6, temp) - 1));
    for (let i = 0; i < N; i++) { vx[i] *= k; vy[i] *= k; }
    out.push({x: x.slice(), y: y.slice(), sp: vx.map((v, i) => Math.hypot(v, vy[i])), temp: target});
  }
  return {out, W, H};
});
export const States = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), fs = B.fs * 0.72, frames = Math.max(60, Math.round(end - (e.at ?? 0)));
  const {out, W, H} = mdRun(frames), f = clamp(Math.round(T.t), 0, frames - 1), st = out[e.cool ? frames - 1 - f : f];   // cooling: the run backwards
  const S = Math.min((B.W * (vertical ? 0.84 : 0.7)) / W, (B.H * (vertical ? 0.6 : 0.86)) / H), bx = B.x0 + B.W * 0.04, by = B.y0 + B.H * 0.04, X = (u) => bx + u * S, Y = (v) => by + (H - v) * S;
  const phase = st.temp < 0.45 ? ["solid", "atoms shake in place, held by their neighbours"] : st.temp < 1.6 ? ["liquid", "they slide past each other but stay close"]
    : ["gas", "they fly apart and fill the box"];
  const tx = bx + W * S + B.W * 0.05, th = H * S * 0.8, ty = by + H * S * 0.9, lvl = Math.log(st.temp / 0.06) / Math.log(2.4 / 0.06);
  return (
    <g opacity={clamp(T.t / 10)}>
      <rect x={bx} y={by} width={W * S} height={H * S} rx={12} fill={alpha(C.panel, 0.6)} stroke={alpha(C.text, 0.35)} strokeWidth={3}/>
      {st.x.map((x, i) => {
        const hot = clamp(st.sp[i] / 2.5), c = hot > 0.6 ? C.hot : hot > 0.3 ? C.accent : C.cool;
        return <circle key={i} cx={X(x)} cy={Y(st.y[i])} r={S * 0.48} fill={c} opacity={0.92}/>;
      })}
      <rect x={tx} y={ty - th} width={18} height={th} rx={9} fill={alpha(C.text, 0.12)}/>
      <rect x={tx} y={ty - th * lvl} width={18} height={th * lvl} rx={9} fill={C.hot}/>
      <circle cx={tx + 9} cy={ty + 10} r={18} fill={C.hot}/>
      {vertical ? <g>
        <Txt x={bx} y={by + H * S + fs * 2} size={fs * 1.3} color={C.text} anchor="start">{phase[0]}</Txt>
        <Para x={bx + (W * S) / 2} y={by + H * S + fs * 3.6} size={fs * 0.75} color={C.muted} weight={600} maxW={W * S}>{phase[1]}</Para>
      </g> : <g>
        <Txt x={tx + 44} y={by + fs} size={fs * 1.3} color={C.text} anchor="start">{phase[0]}</Txt>
        <Para x={tx + 44 + (B.x1 - tx - 44) / 2} y={by + fs * 2.6} size={fs * 0.75} color={C.muted} weight={600} maxW={B.x1 - tx - 50}>{phase[1]}</Para>
      </g>}
      <Txt x={vertical ? tx + 9 : tx + 44} y={vertical ? ty + fs * 2 : ty} size={fs * 0.7} color={C.muted} anchor={vertical ? "end" : "start"} weight={600}>{e.cool ? "cooling down" : "heating up"}</Txt>
    </g>
  );
};

// =================================================================================================================
// halflife: a crowd of unstable atoms; each decays at its own random moment, and half are gone every half-life
// =================================================================================================================
export const ISOTOPES = {
  "carbon-14": [5730, "years", "nitrogen-14"], "uranium-238": [4.468e9, "years", "thorium-234"], "iodine-131": [8.02, "days", "xenon-131"],
  "radon-222": [3.82, "days", "polonium-218"], "cobalt-60": [5.27, "years", "nickel-60"], "caesium-137": [30.1, "years", "barium-137"],
  "potassium-40": [1.25e9, "years", "argon-40 or calcium-40"], "plutonium-239": [24110, "years", "uranium-235"], "tritium": [12.3, "years", "helium-3"],
};
const human = (v, unit) => (v >= 1e9 ? `${Number((v / 1e9).toPrecision(3))} billion ${unit}` : v >= 1e6 ? `${Number((v / 1e6).toPrecision(3))} million ${unit}`
  : `${Math.round(v) === v || v >= 100 ? Math.round(v).toLocaleString("en-US") : v} ${unit}`);
export const HalfLife = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), fs = B.fs * 0.7, iso = ISOTOPES[e.isotope] ? e.isotope : "carbon-14";
  const [half, unit, daughter] = ISOTOPES[iso], N = clamp(Math.round(e.count || 400), 100, 900);
  const when = cached(`hl${N}`, () => { const r = rng(N + 7); return Array.from({length: N}, () => -Math.log(1 - r()) / Math.LN2); });  // in half-lives
  const lives = 4, h = clamp((T.t - 14) / Math.max(40, (end - (e.at ?? 0)) * 0.78)) * lives, left = when.filter((w) => w > h).length;
  const cols = Math.ceil(Math.sqrt(N * 1.2)), rows = Math.ceil(N / cols), gw = vertical ? B.W * 0.96 : B.W * 0.46;
  const cell = Math.min(gw / cols, (vertical ? B.H * 0.5 : B.H * 0.86) / rows), gx = B.x0 + B.W * 0.02, gy = B.y0 + B.H * 0.04;
  const px0 = vertical ? B.x0 + B.W * 0.1 : B.x0 + B.W * 0.58, px1 = B.x1 - B.W * 0.03, py0 = vertical ? gy + rows * cell + fs * 2.2 : B.y0 + B.H * 0.12, py1 = B.y1 - fs * 1.6;
  const X = (v) => lerp(px0, px1, v / lives), Y = (n) => lerp(py1, py0, n / N);
  const steps = Array.from({length: 121}, (_, k) => (k / 120) * h);
  return (
    <g opacity={clamp(T.t / 10)}>
      {when.map((w, k) => {
        const gone = w <= h, x = gx + (k % cols + 0.5) * cell, y = gy + (Math.floor(k / cols) + 0.5) * cell, just = gone && h - w < 0.06;
        return <circle key={k} cx={x} cy={y} r={cell * (just ? 0.5 : 0.36)} fill={gone ? alpha(C.muted, 0.35) : C.accent}
                       style={just ? {filter: glowF(C.accent, 1)} : undefined}/>;
      })}
      <path d={`M${px0},${py0} L${px0},${py1} L${px1},${py1}`} fill="none" stroke={alpha(C.text, 0.4)} strokeWidth={2}/>
      <path d={`M${Array.from({length: 81}, (_, k) => [X((k / 80) * lives), Y(N * Math.pow(0.5, (k / 80) * lives))].join(",")).join("L")}`} fill="none" stroke={alpha(C.text, 0.35)} strokeWidth={2} strokeDasharray="7 6"/>
      <path d={`M${steps.map((v) => [X(v), Y(when.filter((w) => w > v).length)].join(",")).join("L")}`} fill="none" stroke={C.accent} strokeWidth={4}/>
      {[1, 2, 3, 4].map((k) => (
        <g key={k}>
          <path d={`M${X(k)},${py1} L${X(k)},${py1 + 8}`} stroke={C.muted} strokeWidth={2}/>
          <Txt x={X(k)} y={py1 + fs * 0.9} size={fs * 0.62} color={C.muted} weight={600}>{k === 1 ? human(half, unit) : `×${k}`}</Txt>
        </g>
      ))}
      <Txt x={px0} y={py0 - fs * 0.7} size={fs * 0.8} color={C.text} anchor="start">{`${iso}: ${left} of ${N} left`}</Txt>
      <Para x={(px0 + px1) / 2} y={py1 + fs * 2} size={fs * 0.62} color={C.muted} weight={600} maxW={px1 - px0}>{`each turns into ${daughter} at its own random moment; half are gone every half-life`}</Para>
    </g>
  );
};

export const SCIENCE3 = {pendulum: Pendulum, collision: Collision, standing: Standing, lorenz: Lorenz, states: States, halflife: HalfLife};
