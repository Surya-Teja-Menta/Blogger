// The exam pictures of JEE physics, maths and chemistry, each computed from the real law: a block on a rough incline
// with its forces, a gas taken round a PV cycle, a substitution mechanism with curly arrows, a conic section swept by
// its eccentricity, and complex multiplication as a turn and a stretch.
import {React, box, clamp, ease, lerp, pal, timing, Txt, C, alpha, glowF} from "./kit";

const G = 9.8;
const step = (t, from, len = 18) => ease(clamp((t - from) / len));
const path = (pts) => pts.map(([x, y], k) => `${k ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");

// an arrow drawn on from (x1,y1) to (x2,y2), optionally bowed (a curly electron arrow)
const Arrow = ({x1, y1, x2, y2, c, p, bend = 0, w = 7, dash}) => {
  if (p <= 0.01) return null;
  const mx = (x1 + x2) / 2 - (y2 - y1) * bend, my = (y1 + y2) / 2 + (x2 - x1) * bend;
  const at = (t) => [(1 - t) ** 2 * x1 + 2 * t * (1 - t) * mx + t * t * x2, (1 - t) ** 2 * y1 + 2 * t * (1 - t) * my + t * t * y2];
  const pts = Array.from({length: 25}, (_, k) => at((p * k) / 24));
  const [ex, ey] = pts[24], [px, py] = pts[22];
  const a = Math.atan2(ey - py, ex - px), h = w * 3;
  return (
    <g style={{filter: glowF(c, 0.3)}}>
      <path d={path(pts)} fill="none" stroke={c} strokeWidth={w} strokeLinecap="round" strokeDasharray={dash}/>
      <path d={path([[ex - h * Math.cos(a - 0.45), ey - h * Math.sin(a - 0.45)], [ex, ey],
                     [ex - h * Math.cos(a + 0.45), ey - h * Math.sin(a + 0.45)]])} fill="none" stroke={c} strokeWidth={w} strokeLinecap="round"/>
    </g>
  );
};

// ---------------------------------------------------------------- incline: forces on a block, then what it does
export const Incline = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end);
  const th = (e.angle * Math.PI) / 180, mu = e.mu;
  const slides = Math.tan(th) > mu, acc = slides ? G * (Math.sin(th) - mu * Math.cos(th)) : 0;
  const run = Math.min(B.W * 0.82, (B.H * 0.52) / Math.tan(th)), rise = run * Math.tan(th);
  const gx = B.cx - run / 2, gy = B.y1 - B.fs * 4.6;
  const down = [-Math.cos(th), Math.sin(th)], out = [-Math.sin(th), -Math.cos(th)];     // ramp rises to the right
  const len = Math.hypot(run, rise), s = Math.min(B.H * 0.17, B.fs * 2.6);
  const moving = slides ? ease(clamp(T.k / T.tail)) ** 2 : 0;
  const dist = len * (0.8 - 0.32 * moving);
  const cx = gx + (dist * run) / len + out[0] * s / 2, cy = gy - (dist * rise) / len + out[1] * s / 2;
  const F = Math.min(B.H * 0.27, B.fs * 5);                                             // length of the weight arrow
  const vec = (dx, dy, m, c, from, label, dash, lift = 0) => {
    const p = step(T.t, from);
    const ex = cx + dx * m, ey = cy + dy * m;
    return m < 4 ? null : (
      <g>
        <Arrow x1={cx} y1={cy} x2={ex} y2={ey} c={c} p={p} dash={dash} w={dash ? 4 : 7}/>
        <g opacity={p}><Txt x={ex + dx * B.fs * 0.9} y={ey + dy * B.fs * 0.9 - lift * B.fs} size={B.fs * 0.78} color={c}>{label}</Txt></g>
      </g>
    );
  };
  const parts = step(T.k, -6);
  const N = Math.cos(th), fr = slides ? mu * Math.cos(th) : Math.sin(th);
  return (
    <g opacity={clamp(T.t / 10)}>
      <path d={path([[gx, gy], [gx + run, gy], [gx + run, gy - rise]]) + "Z"} fill={alpha(C.muted, 0.14)} stroke={C.muted} strokeWidth={4}/>
      <Txt x={gx + Math.min(run * 0.22, B.fs * 4)} y={gy - B.fs * 0.55} size={B.fs * 0.72} color={C.muted}>{e.show ? `θ = ${e.angle}°` : "θ"}</Txt>
      <rect x={-s / 2} y={-s / 2} width={s} height={s} rx={8} fill={alpha(C.accent, 0.3)} stroke={C.accent} strokeWidth={4}
            transform={`translate(${cx},${cy}) rotate(${-e.angle})`}/>
      {vec(0, 1, F, pal(e, 2), 12, "mg")}
      {vec(out[0], out[1], F * N, pal(e, 1), 26, "N")}
      {vec(-down[0], -down[1], F * fr, C.violet, 40, "friction", undefined, 1.1)}
      <g opacity={parts}>
        {vec(down[0], down[1], F * Math.sin(th), C.text, T.key - T.at, "mg sinθ", "10 9")}
        {vec(-out[0], -out[1], F * Math.cos(th), C.text, T.key - T.at + 6, "mg cosθ", "10 9")}
      </g>
      <g opacity={step(T.k, 14)}>
        <Txt x={B.cx} y={B.y1 - B.fs * 0.5} size={B.fs * 0.86} color={slides ? C.hot : C.accent}>
          {slides ? (e.show ? `slides: a = g(sinθ − μcosθ) = ${acc.toFixed(1)} m/s²` : "slides: a = g(sinθ − μcosθ)")
                  : "stays put: tanθ ≤ μ, friction cancels mg sinθ"}
        </Txt>
      </g>
    </g>
  );
};

// ---------------------------------------------------------------- pvcycle: a gas traced round a cycle, work as area
const GAMMA = 5 / 3;
const leg = (kind, a, b) => Array.from({length: 40}, (_, k) => {                     // from state a = [V, P] to b
  const t = k / 39, V = lerp(a[0], b[0], t);
  if (kind === "isothermal") return [V, (a[1] * a[0]) / V];
  if (kind === "adiabatic") return [V, a[1] * (a[0] / V) ** GAMMA];
  return [V, lerp(a[1], b[1], t)];
});
const cycleLegs = (kind) => {
  if (kind === "otto") {
    const A = [3, 1], Bs = [1, 3 ** GAMMA], Cs = [1, 3 ** GAMMA * 1.7], D = [3, 1.7];
    return [["adiabatic", A, Bs, "adiabatic squeeze"], ["line", Bs, Cs, "heat in"], ["adiabatic", Cs, D, "adiabatic push"], ["line", D, A, "heat out"]];
  }
  const A = [1, 6], Bs = [2, 3], vc = 3.2, Cs = [vc, 3 * (2 / vc) ** GAMMA], vd = 1.6, D = [vd, (Cs[1] * vc) / vd];
  return [["isothermal", A, Bs, "isothermal: heat in"], ["adiabatic", Bs, Cs, "adiabatic: cools"],
          ["isothermal", Cs, D, "isothermal: heat out"], ["adiabatic", D, A, "adiabatic: warms"]];
};

export const PVCycle = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end);
  const legs = cycleLegs(e.cycle).map(([kind, a, b, name]) => ({pts: leg(kind, a, b), name}));
  const all = legs.flatMap((l) => l.pts);
  const vmax = Math.max(...all.map((p) => p[0])) * 1.12, pmax = Math.max(...all.map((p) => p[1])) * 1.1;
  const x0 = B.x0 + B.fs * 2, y0 = B.y1 - B.fs * 2.4, w = B.W - B.fs * 4, h = B.H - B.fs * 4;
  const P = ([V, p]) => [x0 + (V / vmax) * w, y0 - (p / pmax) * h];
  const u = clamp((T.t - 12) / Math.max(60, (end - T.at) * 0.6)) * 4, on = Math.min(3, Math.floor(u));
  const shown = legs.map((l, k) => l.pts.slice(0, Math.max(0, Math.round(clamp(u - k) * 39) + (u > k ? 1 : 0))));
  const tip = shown[on].length ? P(shown[on][shown[on].length - 1]) : P(legs[0].pts[0]);
  const work = step(T.t, 12 + Math.max(60, (end - T.at) * 0.6), 20);
  const mid = all.reduce((m, p) => [m[0] + P(p)[0] / all.length, m[1] + P(p)[1] / all.length], [0, 0]);
  return (
    <g opacity={clamp(T.t / 10)}>
      <Arrow x1={x0} y1={y0} x2={x0 + w + B.fs} y2={y0} c={C.muted} p={1} w={4}/>
      <Arrow x1={x0} y1={y0} x2={x0} y2={y0 - h - B.fs * 0.6} c={C.muted} p={1} w={4}/>
      <Txt x={x0 + w + B.fs * 0.6} y={y0 + B.fs} size={B.fs * 0.8} color={C.muted}>V</Txt>
      <Txt x={x0 - B.fs} y={y0 - h} size={B.fs * 0.8} color={C.muted}>P</Txt>
      <path d={path(all.map(P)) + "Z"} fill={alpha(C.accent, 0.28 * work)}/>
      {shown.map((pts, k) => pts.length > 1 && <path key={k} d={path(pts.map(P))} fill="none" stroke={pal(e, k)} strokeWidth={8} strokeLinecap="round"/>)}
      {u < 4 && <circle cx={tip[0]} cy={tip[1]} r={B.fs * 0.34} fill={C.text} style={{filter: glowF(pal(e, on), 1)}}/>}
      <Txt x={B.cx} y={B.y1 - B.fs * 0.5} size={B.fs * 0.86} color={u < 4 ? pal(e, on) : C.accent}>
        {u < 4 ? legs[on].name : "area inside the loop = net work done"}
      </Txt>
      <g opacity={work}><Txt x={mid[0]} y={mid[1]} size={B.fs * 0.95} color={C.text}>W</Txt></g>
    </g>
  );
};

// ---------------------------------------------------------------- substitution: SN2 or SN1 with curly arrows
export const Substitution = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), sn2 = e.mech !== "sn1";
  const nu = e.nucleophile || "OH⁻", lg = e.leaving || "Br";
  const r = Math.min(B.H * 0.11, B.W * 0.055), L = r * 2.7;
  const cx = B.cx, cy = B.cy - B.fs * 0.4;
  const span = Math.max(90, (end - T.at) * 0.8), u = clamp((T.t - 14) / span);      // 0 reactants .. 1 products
  // SN2 happens at once; SN1 loses the leaving group first and is attacked afterwards
  const leave = sn2 ? ease(clamp((u - 0.3) / 0.45)) : ease(clamp((u - 0.1) / 0.3));
  const come = sn2 ? ease(clamp((u - 0.1) / 0.65)) : ease(clamp((u - 0.62) / 0.3));
  const flip = sn2 ? ease(clamp((u - 0.3) / 0.45)) : (come > 0 ? come : 0);
  const flat = sn2 ? 0 : leave * (1 - come);
  const nx = lerp(B.x0 + r * 1.3, cx - L, come), lx = lerp(cx + L, B.x1 - r * 1.3, sn2 ? ease(clamp((u - 0.55) / 0.4)) : leave);
  const hx = lerp(lerp(-0.45, 0.45, flip), 0, flat) * L;                             // the three H groups turn inside out
  const Hs = [[hx, -L * 0.95], [hx * 1.8 - flat * L * 0.8, L * 0.55], [hx * 0.3 + flat * L * 0.8, L * (1.12 - 0.32 * flat)]];
  const bond = (x1, y1, x2, y2, o, dashed) => <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={C.text} strokeWidth={7}
    strokeLinecap="round" opacity={o} strokeDasharray={dashed ? "14 12" : undefined}/>;
  const atom = (x, y, label, c, big = 1) => (
    <g>
      <circle cx={x} cy={y} r={r * big} fill={alpha(c, 0.28)} stroke={c} strokeWidth={5}/>
      <Txt x={x} y={y} size={Math.min(B.fs, r * big * 0.95)} color={C.text}>{label}</Txt>
    </g>
  );
  const half = sn2 && u > 0.3 && u < 0.72;
  const stage = sn2 ? (u < 0.3 ? "nucleophile attacks from the back" : half ? "transition state: one bond forms as one breaks" : "inversion: the three groups flip")
                    : (u < 0.4 ? "step 1 (slow): the leaving group goes" : u < 0.62 ? "flat carbocation: open on both faces" : "step 2: the nucleophile attacks, either face");
  return (
    <g opacity={clamp(T.t / 10)}>
      {Hs.map(([dx, dy], k) => <g key={k}>{bond(cx, cy, cx + dx, cy + dy, 1)}{atom(cx + dx, cy + dy, "H", C.muted, 0.62)}</g>)}
      {bond(cx, cy, lx, cy, 1 - leave, half)}
      {bond(nx, cy, cx, cy, come, half || come < 0.95)}
      {atom(cx, cy, "C", pal(e, 0))}
      {atom(lx, cy, leave > 0.6 ? `${lg}⁻` : lg, pal(e, 2), 1.1)}
      {atom(nx, cy, come > 0.95 ? nu.replace("⁻", "") : nu, pal(e, 1), 1.1)}
      {sn2 && u < 0.45 && <Arrow x1={nx + r * 0.6} y1={cy - r * 1.3} x2={cx - r * 0.9} y2={cy - r * 0.9} c={C.accent} p={step(T.t, 18)} bend={-0.35} w={6}/>}
      {u < (sn2 ? 0.6 : 0.3) && <Arrow x1={cx + L * 0.45} y1={cy - r * 0.35} x2={cx + L} y2={cy - r * 1.35} c={C.accent} p={step(T.t, sn2 ? 28 : 16)} bend={-0.4} w={6}/>}
      {!sn2 && flat > 0.5 && <Txt x={cx + r * 1.2} y={cy - r * 1.2} size={B.fs} color={pal(e, 2)}>+</Txt>}
      <Txt x={B.cx} y={B.y1 - B.fs * 0.5} size={B.fs * 0.86} color={C.accent}>{`${sn2 ? "SN2" : "SN1"} · ${stage}`}</Txt>
    </g>
  );
};

// ---------------------------------------------------------------- conic: one eccentricity slider makes all the curves
export const Conic = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end);
  const ecc = e.ecc * ease(clamp((T.t - 8) / Math.max(60, (end - T.at) * 0.6)));      // circle -> the asked curve
  const l = Math.min(B.H * 0.19, B.W * 0.11);                                          // semi-latus rectum
  const fx = B.cx + l * 0.6 * Math.min(1, ecc), fy = B.cy - B.fs * 0.3;               // the focus
  const pt = (t) => { const r = l / (1 + ecc * Math.cos(t)); return [fx + r * Math.cos(t), fy + r * Math.sin(t)]; };
  const inside = ([x, y]) => x > B.x0 && x < B.x1 && y > B.y0 && y < B.y1 - B.fs * 1.4;
  const runs = [[]];
  for (let k = 0; k <= 360; k++) {
    const t = (k / 360) * 2 * Math.PI, ok = 1 + ecc * Math.cos(t) > 0.03 && inside(pt(t));
    if (ok) runs[runs.length - 1].push(pt(t));
    else if (runs[runs.length - 1].length) runs.push([]);
  }
  const lim = ecc > 1 ? Math.acos(-1 / ecc) * 0.75 : Math.PI;
  const tp = ecc > 0.98 ? Math.sin((T.t - 20) / 30) * lim : (T.t - 20) / 30;
  const P = pt(tp), dir = ecc > 0.04 ? fx + l / ecc : null;                            // directrix, right of the focus
  const name = ecc < 0.04 ? "circle" : ecc < 0.98 ? "ellipse" : ecc <= 1.02 ? "parabola" : "hyperbola";
  return (
    <g opacity={clamp(T.t / 10)}>
      {dir && dir < B.x1 && <g>
        <line x1={dir} y1={B.y0 + B.fs} x2={dir} y2={B.y1 - B.fs * 1.6} stroke={C.violet} strokeWidth={5} strokeDasharray="16 12"/>
        <Txt x={dir} y={B.y0 + B.fs * 0.4} size={B.fs * 0.7} color={C.violet}>directrix</Txt>
        {inside(P) && <line x1={P[0]} y1={P[1]} x2={dir} y2={P[1]} stroke={C.violet} strokeWidth={4}/>}
      </g>}
      {runs.map((r, k) => r.length > 1 && <path key={k} d={path(r)} fill="none" stroke={pal(e, 0)} strokeWidth={8} style={{filter: glowF(pal(e, 0), 0.4)}}/>)}
      <circle cx={fx} cy={fy} r={B.fs * 0.3} fill={C.hot}/>
      <Txt x={fx} y={fy + B.fs * 0.9} size={B.fs * 0.72} color={C.hot}>focus</Txt>
      {inside(P) && <g>
        <line x1={fx} y1={fy} x2={P[0]} y2={P[1]} stroke={C.hot} strokeWidth={4}/>
        <circle cx={P[0]} cy={P[1]} r={B.fs * 0.34} fill={C.text} style={{filter: glowF(C.accent, 1)}}/>
      </g>}
      <Txt x={B.cx} y={B.y1 - B.fs * 0.5} size={B.fs * 0.9} color={C.accent}>{`e = ${ecc.toFixed(2)} · ${name} · PF = e × distance to directrix`}</Txt>
    </g>
  );
};

// ---------------------------------------------------------------- argand: multiplying complex numbers turns and stretches
const cnum = (a, b) => `${a}${b < 0 ? " − " : " + "}${Math.abs(b) === 1 ? "" : Math.abs(b)}i`;
export const Argand = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end);
  const z = [e.ar, e.ai], w = [e.br, e.bi];
  const prod = [z[0] * w[0] - z[1] * w[1], z[0] * w[1] + z[1] * w[0]];
  const ang = (v) => Math.atan2(v[1], v[0]), mag = (v) => Math.hypot(v[0], v[1]);
  const seen = [[0, 0], w, [1, 0], [-1, 0], [0, 1], ...Array.from({length: 11}, (_, q) => {
    const m = mag(z) * lerp(1, mag(w), q / 10), a = ang(z) + (ang(w) * q) / 10;
    return [m * Math.cos(a), m * Math.sin(a)];
  })];
  const xs = seen.map((v) => v[0]), ys = seen.map((v) => v[1]);
  const [lo, hi, bot, top] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const s = Math.min((B.W - B.fs * 6) / (hi - lo), (B.H - B.fs * 4.4) / (top - bot));
  const ox = B.cx - ((lo + hi) / 2) * s, oy = B.y0 + B.fs * 1.2 + top * s;
  const P = (v) => [ox + v[0] * s, oy - v[1] * s];
  const k = ease(clamp(T.k / Math.max(30, T.tail * 0.6)));                             // z swings onto the product
  const m = mag(z) * lerp(1, mag(w), k), a = ang(z) + ang(w) * k;
  const moving = [m * Math.cos(a), m * Math.sin(a)];
  const vec = (v, c, p, label) => {
    const [x, y] = P(v), d = mag(v) || 1;
    return (
      <g>
        <Arrow x1={ox} y1={oy} x2={x} y2={y} c={c} p={p}/>
        <g opacity={p}><Txt x={x + (v[0] / d) * B.fs * 1.2} y={y - (v[1] / d) * B.fs * 0.9} size={B.fs * 0.82} color={c}>{label}</Txt></g>
      </g>
    );
  };
  const arc = Array.from({length: 30}, (_, q) => {
    const t = ang(z) + (ang(w) * k * q) / 29, rr = mag(z) * s * 0.34;
    return [ox + rr * Math.cos(t), oy - rr * Math.sin(t)];
  });
  return (
    <g opacity={clamp(T.t / 10)}>
      <line x1={ox + lo * s - B.fs} y1={oy} x2={ox + hi * s + B.fs} y2={oy} stroke={C.muted} strokeWidth={3}/>
      <line x1={ox} y1={oy - top * s - B.fs} x2={ox} y2={oy - bot * s + B.fs} stroke={C.muted} strokeWidth={3}/>
      <Txt x={ox + hi * s + B.fs * 1.8} y={oy} size={B.fs * 0.7} color={C.muted}>Re</Txt>
      <Txt x={ox + B.fs} y={oy - top * s - B.fs * 0.6} size={B.fs * 0.7} color={C.muted}>Im</Txt>
      <circle cx={ox} cy={oy} r={s} fill="none" stroke={alpha(C.muted, 0.35)} strokeWidth={3} strokeDasharray="8 10"/>
      {vec(w, pal(e, 1), step(T.t, 24), "w")}
      {k > 0.02 && <path d={path(arc)} fill="none" stroke={C.hot} strokeWidth={5}/>}
      {vec(moving, k > 0.02 ? C.hot : pal(e, 0), step(T.t, 8), k > 0.95 ? "zw" : "z")}
      <Txt x={B.cx} y={B.y1 - B.fs * 0.5} size={B.fs * 0.84} color={C.accent}>
        {k < 0.95 ? "multiply by w: turn by its angle, stretch by its length"
                  : e.show ? `(${cnum(...z)})(${cnum(...w)}) = ${cnum(...prod.map((x) => Math.round(x * 100) / 100))}` : "angles add, lengths multiply"}
      </Txt>
    </g>
  );
};

export const JEE = {incline: Incline, pvcycle: PVCycle, substitution: Substitution, conic: Conic, argand: Argand};
