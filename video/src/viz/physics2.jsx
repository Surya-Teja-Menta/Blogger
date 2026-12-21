// Physics with the real laws, each picture computed rather than drawn to look right: electric field lines integrated from
// Coulomb's law, circuits solved by Ohm's law (bulbs glow by the power they really take), a magnet's changing flux through a
// coil giving the induced voltage (Faraday), ripples that add up wave by wave, rays traced through lenses, prisms and
// mirrors by Snell's law, projectiles with and without air drag, light clocks that slow by the Lorentz factor, a damped
// spring, floating by Archimedes' principle and heat spreading along bars by the heat equation with real material values.
// Every one is a pure function of the frame (computations are seeded and cached), so every render of a frame is identical.
import {React, box, clamp, ease, lerp, pal, pop, timing, Txt, C, alpha, glowF, smoothPath, Para} from "./kit";

const memo = new Map();
const cached = (key, make) => {
  if (!memo.has(key)) memo.set(key, make());
  return memo.get(key);
};
const fmtN = (v, d = 2) => (Math.abs(v) >= 100 ? String(Math.round(v)) : String(Number(v.toPrecision(d + 1))));

// =================================================================================================================
// efield: field lines of 1-4 point charges, traced from Coulomb's law, over the electric potential
// =================================================================================================================
const fieldAt = (ch, x, y) => {
  let ex = 0, ey = 0;
  for (const c of ch) {
    const dx = x - c.x, dy = y - c.y, r2 = dx * dx + dy * dy + 1e-6, r3 = r2 * Math.sqrt(r2);
    ex += (c.q * dx) / r3; ey += (c.q * dy) / r3;
  }
  return [ex, ey];
};
const potAt = (ch, x, y) => ch.reduce((s, c) => s + c.q / Math.max(0.04, Math.hypot(x - c.x, y - c.y)), 0);
const traceLines = (ch, W, H) => {
  const lines = [], src = ch.some((c) => c.q > 0) ? ch.filter((c) => c.q > 0) : ch.filter((c) => c.q < 0);
  const dir = src[0] && src[0].q > 0 ? 1 : -1;
  for (const c of src) {
    const n = Math.round(10 * Math.min(3, Math.abs(c.q)));
    for (let k = 0; k < n; k++) {
      const a = (2 * Math.PI * (k + 0.5)) / n;
      let x = c.x + 0.06 * Math.cos(a), y = c.y + 0.06 * Math.sin(a);
      const pts = [[x, y]];
      for (let s = 0; s < 900; s++) {
        let [ex, ey] = fieldAt(ch, x, y);
        let m = Math.hypot(ex, ey) || 1;
        const hx = x + dir * 0.006 * ex / m, hy = y + dir * 0.006 * ey / m;           // midpoint step (RK2)
        [ex, ey] = fieldAt(ch, hx, hy); m = Math.hypot(ex, ey) || 1;
        x += dir * 0.012 * ex / m; y += dir * 0.012 * ey / m;
        pts.push([x, y]);
        if (Math.abs(x) > W || Math.abs(y) > H) break;
        if (ch.some((o) => o.q * dir < 0 && Math.hypot(x - o.x, y - o.y) < 0.05)) break;
      }
      lines.push(pts);
    }
  }
  return lines;
};

export const EField = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end);
  const ch = (e.charges || []).map((c) => ({q: c.q || 1, x: c.x, y: vertical ? c.y * 1.6 : c.y}));
  const Wd = 1.7, Hd = vertical ? 1.7 : 0.95;
  const sc = Math.min(B.W / (2 * Wd), (B.H - B.fs * 1.6) / (2 * Hd)), cx = B.cx, cy = B.cy - B.fs * 0.6;
  const X = (v) => cx + v * sc, Y = (v) => cy - v * sc;
  const lines = cached(`ef${JSON.stringify(ch)}${vertical}`, () => traceLines(ch, Wd, Hd));
  const G = 44, gh = Math.round(G * Hd / Wd), cw = (2 * Wd * sc) / G;
  const grid = cached(`efp${JSON.stringify(ch)}${vertical}`, () => Array.from({length: G * gh}, (_, k) => {
    const i = k % G, j = Math.floor(k / G);
    return potAt(ch, -Wd + ((i + 0.5) / G) * 2 * Wd, Hd - ((j + 0.5) / gh) * 2 * Hd);
  }));
  const draw = clamp((T.t - 10) / 70), bg = clamp((T.t - 4) / 30);
  const pos = pal(e, 2), neg = pal(e, 1);
  // a small test charge let go near the first source, carried along its field line
  const path = lines[0] || [];
  const tt = clamp((T.k + 10) / Math.max(40, T.tail - 10));
  const tp = path.length ? path[Math.min(path.length - 1, Math.floor(ease(tt) ** 1.6 * (path.length - 1)))] : null;
  return (
    <g opacity={clamp(T.t / 10)}>
      {grid.map((v, k) => {
        const i = k % G, j = Math.floor(k / G), s = Math.tanh(v / 3);
        return <rect key={k} x={X(-Wd) + i * cw} y={Y(Hd) + j * cw} width={cw + 0.5} height={cw + 0.5} fill={s > 0 ? pos : neg} opacity={bg * 0.32 * Math.abs(s)}/>;
      })}
      {lines.map((pts, k) => (
        <path key={k} d={smoothPath(pts.filter((_, q) => q % 3 === 0 || q === pts.length - 1).map(([x, y]) => [X(x), Y(y)]))} fill="none"
              stroke={alpha(C.text, 0.75)} strokeWidth={2.6} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw}/>
      ))}
      {lines.map((pts, k) => {       // arrowheads half-way along each line, once it has drawn
        const m = Math.floor(pts.length * 0.45);
        if (pts.length < 12 || draw < 0.6) return null;
        const [x1, y1] = pts[m], [x2, y2] = pts[m + 2], ang = Math.atan2(-(y2 - y1), x2 - x1) * 180 / Math.PI;
        return <path key={`a${k}`} d="M-9,-7 L7,0 L-9,7 Z" fill={C.text} opacity={clamp((draw - 0.6) * 3) * 0.8} transform={`translate(${X(x1)},${Y(y1)}) rotate(${ang})`}/>;
      })}
      {ch.map((c, k) => {
        const col = c.q > 0 ? pos : neg, r = B.fs * (0.55 + 0.12 * Math.abs(c.q)), p = pop(T.t - k * 4);
        return (
          <g key={k} transform={`translate(${X(c.x)},${Y(c.y)}) scale(${p})`}>
            <circle r={r} fill={col} style={{filter: glowF(col, 0.9)}}/>
            <Txt x={0} y={2} size={r * 1.3} color={C.bg} halo={false}>{c.q > 0 ? "+" : "−"}</Txt>
          </g>
        );
      })}
      {tp && T.k > -10 && <circle cx={X(tp[0])} cy={Y(tp[1])} r={B.fs * 0.28} fill={C.accent} stroke={C.bg} strokeWidth={3} style={{filter: glowF(C.accent, 1)}}/>}
      <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - B.fs * 0.3} size={B.fs * 0.78} color={C.muted}>
        {T.k > -10 ? "a small positive charge, let go, follows the field line" : "field lines leave + and end on −; closer lines, stronger field"}
      </Para>
    </g>
  );
};

// =================================================================================================================
// circuit: a battery and 1-3 bulbs in series or parallel, solved by Ohm's law; brightness is the power each takes
// =================================================================================================================
export const Circuit = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), V = e.volts, R = e.resistors.length ? e.resistors : [10];
  const par = e.layout === "parallel", n = R.length;
  const I = par ? R.map((r) => V / r) : R.map(() => V / R.reduce((a, b) => a + b, 0));
  const P = I.map((i, k) => i * i * R[k]), Pmax = Math.max(...P, 1e-9), Itot = par ? I.reduce((a, b) => a + b, 0) : I[0];
  const on = clamp((T.t - 30) / 10);                  // the switch closes
  const x0 = B.x0 + B.W * 0.1, x1 = B.x1 - B.W * 0.1, y0 = B.y0 + B.H * 0.16, y1 = B.y1 - B.H * 0.2;
  const col = pal(e, 0), wire = alpha(C.text, 0.8), t = Math.max(0, T.t - 34);
  // bulb positions: on the top wire in series, on rungs between top and bottom in parallel
  const bx = (k) => lerp(x0 + (x1 - x0) * 0.3, x1 - (x1 - x0) * 0.08, n === 1 ? 0.5 : k / (n - 1));
  const loop = (pts, speed, k0) => {             // charges flowing around a closed path, speed by the current
    const L = pts.slice(1).reduce((s, p, q) => s + Math.hypot(p[0] - pts[q][0], p[1] - pts[q][1]), 0), m = Math.round(L / 46);
    return Array.from({length: m}, (_, q) => {
      let d = ((q / m) * L + t * speed) % L, k = 0;
      while (k < pts.length - 2 && d > Math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1])) { d -= Math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]); k++; }
      const seg = Math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]) || 1, u = Math.min(1, d / seg);
      return <circle key={`${k0}${q}`} cx={lerp(pts[k][0], pts[k + 1][0], u)} cy={lerp(pts[k][1], pts[k + 1][1], u)} r={6} fill={C.cool} opacity={on * 0.95}/>;
    });
  };
  const sp = (i) => 1.2 + 9 * clamp(i / Math.max(...I, 1e-9)) * clamp(Itot / 2);
  const Bulb = ({x, y, k}) => {
    const b = on * clamp(P[k] / Pmax), r = B.fs * 0.85;
    return (
      <g transform={`translate(${x},${y})`}>
        <circle r={r * (1.6 + b)} fill={C.accent} opacity={0.35 * b} style={{filter: `blur(${12 + 20 * b}px)`}}/>
        <circle r={r} fill={b > 0.02 ? alpha(C.accent, 0.25 + 0.7 * b) : alpha(C.panel, 1)} stroke={C.text} strokeWidth={3}/>
        <path d={`M${-r * 0.45},${r * 0.2} q${r * 0.15},${-r * 0.6} ${r * 0.3},0 q${r * 0.15},${-r * 0.6} ${r * 0.3},0 q${r * 0.15},${-r * 0.6} ${r * 0.3},0`} fill="none" stroke={b > 0.1 ? "#fff6d0" : C.muted} strokeWidth={3}/>
        {e.show && <Txt x={0} y={r + B.fs * 0.9} size={B.fs * 0.6} color={C.muted}>{`${fmtN(R[k])} Ω · ${fmtN(I[k] * on)} A`}</Txt>}
      </g>
    );
  };
  const by = par ? (y0 + y1) / 2 : y0;
  const paths = par ? R.map((_, k) => [[x0, y1], [x0, y0], [bx(k), y0], [bx(k), y1], [x0, y1]]) : [[[x0, y1], [x0, y0], [x1, y0], [x1, y1], [x0, y1]]];
  return (
    <g opacity={clamp(T.t / 10)}>
      {par ? <>
        <path d={`M${x0},${y1} L${x0},${y0} L${bx(n - 1)},${y0} M${x0},${y1} L${bx(n - 1)},${y1}`} fill="none" stroke={wire} strokeWidth={5}/>
        {R.map((_, k) => <line key={k} x1={bx(k)} y1={y0} x2={bx(k)} y2={y1} stroke={wire} strokeWidth={5}/>)}
      </> : <rect x={x0} y={y0} width={x1 - x0} height={y1 - y0} fill="none" stroke={wire} strokeWidth={5}/>}
      {paths.map((p, k) => <g key={k}>{loop(p, sp(I[par ? k : 0]), k)}</g>)}
      {/* battery on the left wire: long plate +, short plate − */}
      <g transform={`translate(${x0},${(y0 + y1) / 2})`}>
        <rect x={-B.fs * 1.1} y={-B.fs * 0.9} width={B.fs * 2.2} height={B.fs * 1.8} fill={C.bg}/>
        <line x1={-B.fs} y1={-B.fs * 0.35} x2={B.fs} y2={-B.fs * 0.35} stroke={col} strokeWidth={6}/>
        <line x1={-B.fs * 0.55} y1={B.fs * 0.35} x2={B.fs * 0.55} y2={B.fs * 0.35} stroke={col} strokeWidth={10}/>
        <Txt x={-B.fs * 1.6} y={0} size={B.fs * 0.75} anchor="end" color={C.text}>{e.show ? `${fmtN(V)} V` : "battery"}</Txt>
      </g>
      {/* the switch on the bottom wire */}
      <g transform={`translate(${(x0 + x1) / 2 - B.W * 0.12},${y1})`}>
        <rect x={-B.fs * 1.2} y={-8} width={B.fs * 2.4} height={16} fill={C.bg}/>
        <circle cx={-B.fs} r={7} fill={C.text}/><circle cx={B.fs} r={7} fill={C.text}/>
        <line x1={-B.fs} y1={0} x2={-B.fs + 2 * B.fs * Math.cos(0.6 * (1 - on))} y2={-2 * B.fs * Math.sin(0.6 * (1 - on))} stroke={C.text} strokeWidth={6} strokeLinecap="round"/>
      </g>
      {R.map((_, k) => <Bulb key={k} k={k} x={bx(k)} y={by}/>)}
      <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - B.fs * 0.1} size={B.fs * 0.75} color={C.muted}>
        {on < 1 ? "close the switch…" : par ? "in parallel each bulb gets the full voltage: all shine fully" : n > 1 ? "in series the same current passes every bulb, so each glows dimmer" : "current flows the moment the loop is closed"}
      </Para>
    </g>
  );
};

// =================================================================================================================
// induction: a bar magnet pushed into a coil and pulled out; the induced voltage is minus the rate of change of flux
// =================================================================================================================
export const Induction = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), sp = e.speed;
  const t = Math.max(0, T.t - 12) / 30;                          // seconds
  const pos = (s) => 1.6 * Math.cos(sp * 1.3 * s);              // magnet centre, coil at 0 (units of coil radius)
  const flux = (x) => 1 / Math.pow(1 + x * x, 1.5);             // on-axis dipole field through the coil
  const emf = (s) => -(flux(pos(s + 0.01)) - flux(pos(s - 0.01))) / 0.02;
  const peak = 1.4 * sp;
  // a tall box keeps the meter beside the coil (above the trace) with a smaller coil, so the magnet's swing fits
  const cy = B.y0 + B.H * 0.3, cx = B.x0 + B.W * (vertical ? 0.33 : 0.36), u = Math.min(B.W * (vertical ? 0.1 : 0.11), B.H * (vertical ? 0.12 : 0.16));
  const mx = cx + pos(t) * u * 1.9 + (e.poles === "S first" ? 0 : 0), N = e.poles === "S first" ? C.cool : C.hot, S = e.poles === "S first" ? C.hot : C.cool;
  const v = emf(t), needle = clamp(v / peak, -1, 1) * 55;
  const gx = B.x0 + B.W * (vertical ? 0.84 : 0.82), gy = cy, gr = u * (vertical ? 0.95 : 1.15);
  const gW = vertical ? B.W * 0.86 : B.W * 0.84, gX = vertical ? B.x0 + B.W * 0.07 : B.x0 + B.W * 0.08, gY = vertical ? B.y1 - B.H * 0.16 : B.y1 - B.H * 0.16, gH = B.H * (vertical ? 0.16 : 0.12);
  const span = 6, hist = Array.from({length: 120}, (_, k) => t - span + (k / 119) * span).filter((s) => s >= 0);
  const coilTurns = 9;
  return (
    <g opacity={clamp(T.t / 10)}>
      {/* coil: turns drawn back half first, the magnet, then the front half */}
      {Array.from({length: coilTurns}, (_, k) => { const x = cx - u * 0.9 + (k / (coilTurns - 1)) * u * 1.8;
        return <path key={k} d={`M${x},${cy - u} A${u * 0.3},${u} 0 0 0 ${x},${cy + u}`} fill="none" stroke={alpha(C.accent, 0.45)} strokeWidth={6}/>; })}
      <g transform={`translate(${mx},${cy})`}>
        <rect x={-u * 1.2} y={-u * 0.32} width={u * 1.2} height={u * 0.64} rx={6} fill={N}/>
        <rect x={0} y={-u * 0.32} width={u * 1.2} height={u * 0.64} rx={6} fill={S}/>
        <Txt x={-u * 0.6} y={2} size={u * 0.4} color={C.bg} halo={false}>{e.poles === "S first" ? "S" : "N"}</Txt>
        <Txt x={u * 0.6} y={2} size={u * 0.4} color={C.bg} halo={false}>{e.poles === "S first" ? "N" : "S"}</Txt>
      </g>
      {Array.from({length: coilTurns}, (_, k) => { const x = cx - u * 0.9 + (k / (coilTurns - 1)) * u * 1.8;
        return <path key={k} d={`M${x},${cy - u} A${u * 0.3},${u} 0 0 1 ${x},${cy + u}`} fill="none" stroke={C.accent} strokeWidth={7} style={{filter: Math.abs(v) > peak * 0.3 ? glowF(C.accent, clamp(Math.abs(v) / peak)) : undefined}}/>; })}
      {/* wires to the meter */}
      <path d={`M${cx + u * 0.9},${cy + u} L${cx + u * 0.9},${cy + u * 1.5} L${gx},${cy + u * 1.5} L${gx},${gy + gr * 0.5}`} fill="none" stroke={alpha(C.text, 0.6)} strokeWidth={4}/>
      {/* the meter: a needle that swings with the induced voltage */}
      <g transform={`translate(${gx},${gy})`}>
        <circle r={gr} fill={C.panel} stroke={C.text} strokeWidth={4}/>
        <path d={`M${-gr * 0.7},${-gr * 0.1} A${gr * 0.8},${gr * 0.8} 0 0 1 ${gr * 0.7},${-gr * 0.1}`} fill="none" stroke={C.muted} strokeWidth={3}/>
        <line x1={0} y1={gr * 0.45} x2={gr * 0.85 * Math.sin(needle * Math.PI / 180)} y2={gr * 0.45 - gr * 0.85 * Math.cos(needle * Math.PI / 180)} stroke={C.hot} strokeWidth={6} strokeLinecap="round"/>
        <circle cy={gr * 0.45} r={9} fill={C.text}/>
        <Txt x={0} y={gr + B.fs * 0.8} size={B.fs * 0.65} color={C.muted}>voltage</Txt>
      </g>
      {/* the voltage over time */}
      <line x1={gX} y1={gY} x2={gX + gW} y2={gY} stroke={alpha(C.muted, 0.6)} strokeWidth={2}/>
      <path d={hist.map((s, k) => `${k ? "L" : "M"}${(gX + gW - ((t - s) / span) * gW).toFixed(1)},${(gY - (emf(s) / peak) * gH).toFixed(1)}`).join(" ")} fill="none" stroke={C.hot} strokeWidth={5}/>
      <Txt x={gX} y={gY - gH - B.fs * 0.3} size={B.fs * 0.6} anchor="start" color={C.muted}>{Math.abs(v) < peak * 0.08 ? "magnet still for a moment: no voltage" : v > 0 ? "flux falling: current one way" : "flux rising: current the other way"}</Txt>
    </g>
  );
};

// =================================================================================================================
// ripple: waves from one or two sources adding up (interference), or a moving source bunching its waves (Doppler, sonic boom)
// =================================================================================================================
export const Ripple = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical, true), T = timing(e, frame, end), t = Math.max(0, T.t - 6);
  const lam = e.wavelength;
  const col = pal(e, 0), cool = pal(e, 1);
  if (e.kind === "moving") {
    const c = 2.2, v = c * e.speed, H = B.H - B.fs * 1.4, y = B.y0 + H / 2, sx = (s) => B.x0 + B.W * 0.12 + v * s;
    const now = t, xs = sx(now) > B.x1 - B.W * 0.06 ? null : sx(now);
    const fronts = Array.from({length: 24}, (_, q) => q * 8).filter((te) => te < now);
    return (
      <g opacity={clamp(T.t / 10)}>
        <defs><clipPath id={`rp${e.at}`}><rect x={B.x0} y={B.y0} width={B.W} height={H}/></clipPath></defs>
        <g clipPath={`url(#rp${e.at})`}>
          {fronts.map((te) => <circle key={te} cx={sx(te)} cy={y} r={c * (now - te)} fill="none" stroke={col} strokeWidth={3.5} opacity={0.25 + 0.75 * (1 - (now - te) / 200)}/>)}
          {xs && <circle cx={xs} cy={y} r={B.fs * 0.45} fill={C.hot} style={{filter: glowF(C.hot, 1)}}/>}
        </g>
        <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - B.fs * 0.2} size={B.fs * 0.8} color={C.muted}>
          {e.speed >= 1 ? "faster than its own waves: they pile into a cone, the shock wave of a sonic boom" : "ahead, waves bunch up (higher pitch); behind, they spread out (lower)"}
        </Para>
      </g>
    );
  }
  const two = e.kind === "two", G = vertical ? 70 : 124, H = B.H - B.fs * 1.4, cw = B.W / G, gh = Math.floor(H / cw);
  const src = two ? [[G * 0.08, gh * 0.5 - G * 0.06 / 1], [G * 0.08, gh * 0.5 + G * 0.06]] : [[G * 0.5, gh * 0.5]];
  if (two && vertical) { src[0] = [G * 0.5 - G * 0.1, gh * 0.06]; src[1] = [G * 0.5 + G * 0.1, gh * 0.06]; }
  const lc = 1.6 * lam * G / 124, grow = t * 1.1 * G / 124;      // wavelength in cells; how far the wave has travelled
  return (
    <g opacity={clamp(T.t / 10)}>
      {Array.from({length: G * gh}, (_, q) => {
        const i = q % G, j = Math.floor(q / G);
        let a = 0;
        for (const [sx, sy] of src) {
          const r = Math.hypot(i - sx, j - sy);
          if (r > grow) continue;
          a += Math.sin((2 * Math.PI * (r - grow)) / lc) * Math.min(1, 3 / Math.sqrt(1 + r / lc));
        }
        const s = clamp(a / (two ? 1.4 : 1), -1, 1);
        return <rect key={q} x={B.x0 + i * cw} y={B.y0 + j * cw} width={cw + 0.6} height={cw + 0.6} fill={s > 0 ? col : cool} opacity={Math.abs(s) * 0.85}/>;
      })}
      {src.map(([sx, sy], q) => <circle key={q} cx={B.x0 + sx * cw} cy={B.y0 + sy * cw} r={B.fs * 0.3} fill={C.text} style={{filter: glowF(C.text, 0.8)}}/>)}
      <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - B.fs * 0.2} size={B.fs * 0.8} color={C.muted}>
        {two ? "where crest meets crest the waves add up; where crest meets trough they cancel (dark lines)" : "a wave spreading out: crests and troughs travel, the water itself only bobs"}
      </Para>
    </g>
  );
};

// =================================================================================================================
// optics: rays traced by the real laws (thin lens, Snell's law with dispersion, total internal reflection, a curved mirror)
// =================================================================================================================
const refract = (dx, dy, nx, ny, n1, n2) => {          // unit ray d hits a surface with unit normal n (against d)
  const cosi = -(dx * nx + dy * ny), r = n1 / n2, k = 1 - r * r * (1 - cosi * cosi);
  if (k < 0) return null;                                // total internal reflection
  const c = r * cosi - Math.sqrt(k);
  return [r * dx + c * nx, r * dy + c * ny];
};
const reflect = (dx, dy, nx, ny) => { const d = dx * nx + dy * ny; return [dx - 2 * d * nx, dy - 2 * d * ny]; };
const SPECTRUM = [[680, "#ff3b30"], [620, "#ff9500"], [580, "#ffd60a"], [530, "#34c759"], [480, "#30b0ff"], [440, "#5e5ce6"], [410, "#bf5af2"]];
const nGlass = (nm) => 1.62 + 13600 / (nm * nm);        // Cauchy's equation for dense flint glass (spreads colours most)

export const Optics = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), kind = e.kind;
  const H = B.H - B.fs * 1.5, cx = B.cx, cy = B.y0 + H / 2, u = Math.min(B.W / 10, H / 5.2);
  const draw = clamp((T.t - 8) / 50), ray = (pts, c, k, wdt = 4, dash) => (
    <path key={k} d={pts.map(([x, y], q) => `${q ? "L" : "M"}${(cx + x * u).toFixed(1)},${(cy - y * u).toFixed(1)}`).join(" ")} fill="none" stroke={c}
          strokeWidth={wdt} pathLength={1} strokeDasharray={dash ? "0.02 0.015" : 1} strokeDashoffset={dash ? 0 : 1 - draw} opacity={dash ? draw : 1}
          style={{filter: glowF(c, 0.4)}} strokeLinecap="round"/>
  );
  let body = null, rays = [], note = "";
  if (kind === "convex" || kind === "concave") {
    const f = kind === "convex" ? 2 : -2, d = e.object * Math.abs(f), h = 1.1, ox = -d;
    const di = 1 / (1 / f - 1 / d), hi = -h * di / d, ix = di;           // image distance and height (real if di > 0)
    const L = 4.8, lens = kind === "convex"
      ? `M${cx},${cy - 2.3 * u} Q${cx + 0.9 * u},${cy} ${cx},${cy + 2.3 * u} Q${cx - 0.9 * u},${cy} ${cx},${cy - 2.3 * u}`
      : `M${cx - 0.45 * u},${cy - 2.3 * u} L${cx + 0.45 * u},${cy - 2.3 * u} Q${cx + 0.05 * u},${cy} ${cx + 0.45 * u},${cy + 2.3 * u} L${cx - 0.45 * u},${cy + 2.3 * u} Q${cx - 0.05 * u},${cy} ${cx - 0.45 * u},${cy - 2.3 * u}`;
    body = <g>
      <line x1={cx - L * u} y1={cy} x2={cx + L * u} y2={cy} stroke={alpha(C.muted, 0.5)} strokeWidth={2}/>
      <path d={lens} fill={alpha(C.cool, 0.18)} stroke={C.cool} strokeWidth={3}/>
      {[f, -f].map((x, q) => <g key={q}><circle cx={cx + x * u} cy={cy} r={6} fill={C.text}/><Txt x={cx + x * u} y={cy + B.fs * 0.8} size={B.fs * 0.6} color={C.muted}>F</Txt></g>)}
      <line x1={cx + ox * u} y1={cy} x2={cx + ox * u} y2={cy - h * u} stroke={C.accent} strokeWidth={7}/>
      <path d={`M${cx + ox * u - 12},${cy - h * u + 14} L${cx + ox * u},${cy - h * u} L${cx + ox * u + 12},${cy - h * u + 14}`} fill="none" stroke={C.accent} strokeWidth={6}/>
      {Math.abs(di) < 40 && draw > 0.9 && <g opacity={clamp((draw - 0.9) * 10)}>
        <line x1={cx + ix * u} y1={cy} x2={cx + ix * u} y2={cy - hi * u} stroke={C.hot} strokeWidth={7} strokeDasharray={di < 0 ? "10 8" : undefined}/>
        <Txt x={cx + ix * u} y={cy - hi * u + (hi > 0 ? -B.fs * 0.6 : B.fs * 0.9)} size={B.fs * 0.6} color={C.hot}>{di > 0 ? "real image" : "virtual image"}</Txt>
      </g>}
    </g>;
    const tip = [ox, h], far = (p, q, x) => [x, p[1] + ((q[1] - p[1]) / (q[0] - p[0])) * (x - p[0])];
    const r1a = [[ox, h], [0, h]], r1b = f > 0 ? far([0, h], [f, 0], L) : far([-Math.abs(f), 0], [0, h], L);
    const r2 = [tip, [0, 0], far(tip, [0, 0], L)];
    rays = [ray([...r1a, r1b], C.accent, 1), ray(r2, C.violet, 2)];
    if (di < 0 && Math.abs(di) < 40) rays.push(ray([[0, h], [ix, hi]], alpha(C.accent, 0.6), 3, 3, true), ray([[0, 0], [ix, hi]], alpha(C.violet, 0.6), 4, 3, true));
    note = kind === "convex" ? (d > Math.abs(f) ? "rays bend inward and meet: a real, upside-down image" : "inside the focal point: the rays spread, so the eye sees a bigger, upright image") : "a diverging lens spreads rays: the image is always smaller, upright and virtual";
  } else if (kind === "prism") {
    const A = [[-1.9, -1.4], [1.9, -1.4], [0, 1.9]];
    body = <path d={`M${A.map(([x, y]) => `${cx + x * u},${cy - y * u}`).join(" L")} Z`} fill={alpha(C.cool, 0.14)} stroke={C.cool} strokeWidth={3}/>;
    const inter = (p, d, a, b) => {           // ray p + s d against segment a-b
      const ex = b[0] - a[0], ey = b[1] - a[1], den = d[0] * ey - d[1] * ex;
      if (Math.abs(den) < 1e-9) return null;
      const s = ((a[0] - p[0]) * ey - (a[1] - p[1]) * ex) / den, q = ((a[0] - p[0]) * d[1] - (a[1] - p[1]) * d[0]) / den;
      return s > 1e-6 && q >= 0 && q <= 1 ? [p[0] + s * d[0], p[1] + s * d[1]] : null;
    };
    const nrm = (a, b) => { const ex = b[0] - a[0], ey = b[1] - a[1], m = Math.hypot(ex, ey); return [ey / m, -ex / m]; };   // outward for this winding
    const p0 = [-4.8, -1.25], d0 = [Math.cos(0.3), Math.sin(0.3)], hit = inter(p0, d0, A[0], A[2]);
    rays.push(ray([p0, hit], "#ffffff", 0, 6));
    SPECTRUM.forEach(([nm, c], q) => {
      const n = nGlass(nm), [nx, ny] = nrm(A[0], A[2]), d1 = refract(d0[0], d0[1], -nx, -ny, 1, n) || d0;
      const pin = inter(hit, d1, A[1], A[2]) || inter(hit, d1, A[0], A[1]);
      if (!pin) return;
      const [mx, my] = nrm(A[1], A[2]), d2 = refract(d1[0], d1[1], -mx, -my, n, 1);
      const out = d2 ? [pin[0] + d2[0] * 5.5, pin[1] + d2[1] * 5.5] : pin;
      rays.push(ray([hit, pin], alpha(c, 0.55), `i${q}`, 2.5), ray([pin, out], c, `o${q}`, 4));
    });
    note = "each colour bends by a different amount (violet most, red least), so white light fans into a rainbow";
  } else if (kind === "mirror") {
    const R = 4.2, c0 = [R - 1.6, 0];            // the mirror is part of a circle centred at c0, its face at x = -1.6
    const arc = Array.from({length: 41}, (_, q) => { const a = Math.PI - 0.62 + (q / 40) * 1.24; return [c0[0] + R * Math.cos(a), R * Math.sin(a)]; });
    body = <g><line x1={cx - 4.8 * u} y1={cy} x2={cx + 4.8 * u} y2={cy} stroke={alpha(C.muted, 0.5)} strokeWidth={2}/>
      <path d={arc.map(([x, y], q) => `${q ? "L" : "M"}${cx + x * u},${cy - y * u}`).join(" ")} fill="none" stroke={C.text} strokeWidth={9}/>
      <circle cx={cx + (c0[0] - R / 2) * u} cy={cy} r={7} fill={C.hot}/><Txt x={cx + (c0[0] - R / 2) * u} y={cy + B.fs * 0.85} size={B.fs * 0.6} color={C.hot}>focus</Txt></g>;
    // parallel rays come in from the right; each reflects about the mirror's normal (which points at the circle's centre)
    rays = [-1.9, -1.3, -0.65, 0.65, 1.3, 1.9].map((h, q) => {
      const x = c0[0] - Math.sqrt(R * R - h * h), nx = (x - c0[0]) / R, ny = h / R, [rx, ry] = reflect(-1, 0, nx, ny);
      return ray([[4.6, h], [x, h], [x + rx * 5, h + ry * 5]], q % 2 ? C.accent : C.cool, q, 3.5);
    });
    note = "a curved mirror sends parallel light to one point: how telescopes and satellite dishes gather it";
  } else {                                      // refraction or tir at a flat surface: glass below (refraction) or above (tir)
    const tir = kind === "tir", n = e.n, crit = Math.asin(Math.min(1, 1 / n)) * 180 / Math.PI;
    const ang = tir ? lerp(20, 70, clamp((T.t - 10) / Math.max(60, end - (e.at ?? 0) - 40))) : e.angle;
    const a = ang * Math.PI / 180, L = 3.6;
    body = <g>
      <rect x={cx - 4.8 * u} y={cy} width={9.6 * u} height={2.4 * u} fill={alpha(C.cool, 0.16)}/>
      <line x1={cx - 4.8 * u} y1={cy} x2={cx + 4.8 * u} y2={cy} stroke={C.cool} strokeWidth={3}/>
      <line x1={cx} y1={cy - 2.4 * u} x2={cx} y2={cy + 2.4 * u} stroke={alpha(C.muted, 0.7)} strokeWidth={2} strokeDasharray="10 8"/>
      <Txt x={cx + 4.6 * u} y={cy + 1.9 * u} size={B.fs * 0.65} anchor="end" color={C.cool}>{n > 1.4 ? "glass" : "water"}</Txt>
      <Txt x={cx + 4.6 * u} y={cy - 1.9 * u} size={B.fs * 0.65} anchor="end" color={C.muted}>air</Txt>
    </g>;
    if (!tir) {
      const din = [Math.sin(a), -Math.cos(a)], d2 = refract(din[0], din[1], 0, 1, 1, n), r = reflect(din[0], din[1], 0, 1);
      rays = [ray([[-L * Math.sin(a), L * Math.cos(a)], [0, 0], [d2[0] * L, d2[1] * L]], C.accent, 0, 5), ray([[0, 0], [r[0] * L * 0.8, r[1] * L * 0.8]], alpha(C.accent, 0.35), 1, 3)];
      note = `light slows in ${n > 1.4 ? "glass" : "water"} and bends toward the dashed normal line (Snell's law)`;
    } else {
      const din = [Math.sin(a), Math.cos(a)], d2 = refract(din[0], din[1], 0, -1, n, 1), r = reflect(din[0], din[1], 0, -1), out = !!d2;
      rays = [ray([[-L * Math.sin(a), -L * Math.cos(a)], [0, 0], ...(out ? [[d2[0] * L, d2[1] * L]] : [[r[0] * L, r[1] * L]])], C.accent, 0, 5)];
      if (out) rays.push(ray([[0, 0], [r[0] * L, r[1] * L]], alpha(C.accent, 0.3 + 0.6 * clamp((ang - crit + 8) / 8)), 1, 3));
      note = out ? "steeper and steeper: the escaping ray bends toward the surface…" : "past the critical angle no light escapes: all of it reflects (how optical fibres carry light)";
    }
  }
  return (
    <g opacity={clamp(T.t / 10)}>
      {body}{rays}
      <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - B.fs * 0.2} size={B.fs * 0.75} color={C.muted}>{note}</Para>
    </g>
  );
};

// =================================================================================================================
// projectile: launches at 1-4 angles; with drag on, air resistance (quadratic) shortens and skews every path
// =================================================================================================================
const fly = (v0, deg, drag) => {
  const g = 9.81, k = drag ? 0.012 : 0, dt = 0.01;
  let x = 0, y = 0, vx = v0 * Math.cos(deg * Math.PI / 180), vy = v0 * Math.sin(deg * Math.PI / 180), t = 0;
  const pts = [[0, 0, 0]];
  while (y >= 0 && t < 60) {
    const v = Math.hypot(vx, vy);
    vx += -k * v * vx * dt; vy += (-g - k * v * vy) * dt;
    x += vx * dt; y += vy * dt; t += dt;
    if (Math.round(t / dt) % 4 === 0 || y < 0) pts.push([x, Math.max(0, y), t]);
  }
  return pts;
};
export const Projectile = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), angs = e.angles.slice(0, 4), v0 = e.speed;
  const paths = cached(`pj${angs}${v0}${e.drag}`, () => angs.flatMap((a) => (e.drag ? [fly(v0, a, false), fly(v0, a, true)] : [fly(v0, a, false)])));
  const maxX = Math.max(...paths.map((p) => p[p.length - 1][0])), maxY = Math.max(...paths.flatMap((p) => p.map((q) => q[1]))), maxT = Math.max(...paths.map((p) => p[p.length - 1][2]));
  const gx0 = B.x0 + B.fs * 1.5, gy0 = B.y1 - B.fs * 2.2, sx = (B.W - B.fs * 3) / maxX, sy = Math.min(sx, (gy0 - B.y0 - B.fs) / maxY), s = Math.min(sx, sy * 1.0);
  const tt = clamp((T.t - 10) / Math.max(60, end - (e.at ?? 0) - 50)) * maxT;
  return (
    <g opacity={clamp(T.t / 10)}>
      <line x1={B.x0} y1={gy0} x2={B.x1} y2={gy0} stroke={C.muted} strokeWidth={4}/>
      {paths.map((p, k) => {
        const a = angs[e.drag ? k >> 1 : k], air = e.drag && k % 2 === 1, c = pal(e, e.drag ? k >> 1 : k);
        const seen = p.filter((q) => q[2] <= tt), last = seen[seen.length - 1], done = last === p[p.length - 1];
        return (
          <g key={k}>
            <path d={seen.map(([x, y], q) => `${q ? "L" : "M"}${(gx0 + x * s).toFixed(1)},${(gy0 - y * s).toFixed(1)}`).join(" ")} fill="none" stroke={c}
                  strokeWidth={air ? 6 : 4} strokeDasharray={e.drag && !air ? "12 10" : undefined} opacity={e.drag && !air ? 0.6 : 1}/>
            {last && !done && <circle cx={gx0 + last[0] * s} cy={gy0 - last[1] * s} r={B.fs * 0.3} fill={c} style={{filter: glowF(c, 0.8)}}/>}
            {done && !(e.drag && !air) && <Txt x={gx0 + last[0] * s} y={gy0 + B.fs * (0.95 + 0.8 * (e.drag ? k >> 1 : k))} size={B.fs * 0.6} color={c}>{e.show ? `${a}° · ${Math.round(last[0])} m` : `${a}°`}</Txt>}
          </g>
        );
      })}
      <Txt x={B.x1} y={B.y0 + B.fs * 0.6} size={B.fs * 0.72} anchor="end" color={C.muted}>{e.drag ? "dashed: no air · solid: with air resistance" : angs.includes(45) ? "with no air, 45° goes furthest" : "same speed, different angles"}</Txt>
    </g>
  );
};

// =================================================================================================================
// lightclock: a clock that ticks by bouncing light between two mirrors; moving, its light must travel further,
// so it ticks slower by the Lorentz factor (time dilation)
// =================================================================================================================
export const LightClock = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), v = e.speed, gam = 1 / Math.sqrt(1 - v * v);
  const t = Math.max(0, T.t - 10), per = 34;                      // frames for one tick of the clock at rest
  const Hc = B.H * (vertical ? 0.26 : 0.52), w = B.fs * 2.2;
  const restX = vertical ? B.cx : B.x0 + B.W * 0.14, y0 = vertical ? B.y0 + B.fs * 1.2 : B.y0 + B.fs * 1.6;
  const lane0 = vertical ? B.x0 + B.W * 0.12 : B.x0 + B.W * 0.32, lane1 = B.x1 - B.W * 0.06, laneY = vertical ? y0 + Hc + B.fs * 4.2 : y0;
  const speedPx = (v * Hc) / (per * Math.sqrt(1 - v * v));        // the moving clock covers v * (light's time) while light crosses
  const tri = (ph) => (ph < 0.5 ? ph * 2 : 2 - ph * 2);           // 0 -> 1 -> 0, the photon up and down
  const restP = tri((t / per) % 1), movT = t / (per * gam), moveP = tri(movT % 1);
  const travel = (t * speedPx) % Math.max(1, lane1 - lane0 - w), mx = lane0 + travel;
  const trail = Array.from({length: 40}, (_, q) => t - q * 1.2).filter((s) => s >= 0 && (s * speedPx) % Math.max(1, lane1 - lane0 - w) <= travel)
    .map((s) => [lane0 + (s * speedPx) % Math.max(1, lane1 - lane0 - w) + w / 2, laneY + Hc - tri((s / (per * gam)) % 1) * Hc]);
  const Clock = ({x, y, p, ticks, label}) => (
    <g>
      <rect x={x} y={y - 8} width={w} height={10} rx={4} fill={C.text}/>
      <rect x={x} y={y + Hc - 2} width={w} height={10} rx={4} fill={C.text}/>
      <circle cx={x + w / 2} cy={y + Hc - p * Hc} r={B.fs * 0.3} fill={C.accent} style={{filter: glowF(C.accent, 1)}}/>
      <Txt x={x + w / 2} y={y + Hc + B.fs * 1.0} size={B.fs * 0.62} color={C.muted}>{label}</Txt>
      <Txt x={x + w / 2} y={y + Hc + B.fs * 1.9} size={B.fs * 0.8} color={C.text}>{`${ticks} tick${ticks === 1 ? "" : "s"}`}</Txt>
    </g>
  );
  return (
    <g opacity={clamp(T.t / 10)}>
      <Clock x={restX - w / 2} y={y0} p={restP} ticks={Math.floor(t / per)} label="at rest"/>
      {trail.length > 1 && <path d={trail.map(([x, y], q) => `${q ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ")} fill="none" stroke={alpha(C.accent, 0.5)} strokeWidth={3}/>}
      <Clock x={mx} y={laneY} p={moveP} ticks={Math.floor(movT)} label={e.show ? `moving at ${Math.round(v * 100)}% of light speed` : "moving fast"}/>
      <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - B.fs * 0.2} size={B.fs * 0.75} color={C.muted}>
        {e.show ? `the moving clock's light runs a longer zig-zag: it ticks ${fmtN(gam)}× slower` : "the moving clock's light runs a longer zig-zag, so it ticks slower"}
      </Para>
    </g>
  );
};

// =================================================================================================================
// spring: a mass on a spring (simple harmonic motion, with damping), its position traced over time and its energy swapping
// =================================================================================================================
export const Spring = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), m = e.mass, kk = e.stiffness, z = e.damping;
  const w0 = clamp(Math.sqrt(kk / m), 1.5, 8), wd = w0 * Math.sqrt(Math.max(1e-4, 1 - z * z)), A = 1;
  const x = (s) => A * Math.exp(-z * w0 * s) * Math.cos(wd * s), vel = (s) => (x(s + 0.005) - x(s - 0.005)) / 0.01;
  const t = Math.max(0, T.t - 14) / 30, span = 8;
  const ax = vertical ? B.cx : B.x0 + B.W * 0.14, top = B.y0 + B.fs * 0.4, rest = B.y0 + B.H * (vertical ? 0.26 : 0.42), amp = B.H * (vertical ? 0.12 : 0.22);
  const my = rest + x(t) * amp, coils = 12, sw = B.fs * 0.9;
  const spr = Array.from({length: coils * 2 + 1}, (_, q) => [ax + (q === 0 || q === coils * 2 ? 0 : q % 2 ? sw : -sw), top + ((my - top - B.fs) * q) / (coils * 2)]);
  const gX = vertical ? B.x0 + B.W * 0.06 : B.x0 + B.W * 0.3, gW = vertical ? B.W * 0.88 : B.W * 0.66, gY = vertical ? B.y0 + B.H * 0.66 : rest;
  const pts = Array.from({length: 160}, (_, q) => (q / 159) * Math.min(t, span)).map((s) => [gX + (s / span) * gW, gY + x(s) * amp]);
  const KE = 0.5 * m * vel(t) ** 2, PE = 0.5 * kk * x(t) ** 2, E0 = 0.5 * kk * A * A;
  const ex = vertical ? B.x0 + B.W * 0.3 : B.x1 - B.W * 0.04, eb = vertical ? B.y1 - B.fs * 1.8 : B.y1 - B.fs * 2.4, eh = B.H * 0.22;
  return (
    <g opacity={clamp(T.t / 10)}>
      <line x1={ax - sw * 2} y1={top} x2={ax + sw * 2} y2={top} stroke={C.text} strokeWidth={8}/>
      <path d={spr.map(([a, b], q) => `${q ? "L" : "M"}${a.toFixed(1)},${b.toFixed(1)}`).join(" ")} fill="none" stroke={C.muted} strokeWidth={4} strokeLinejoin="round"/>
      <rect x={ax - B.fs * 1.1} y={my - B.fs} width={B.fs * 2.2} height={B.fs * 2} rx={8} fill={C.accent} style={{filter: glowF(C.accent, 0.5)}}/>
      {e.show && <Txt x={ax} y={my + 2} size={B.fs * 0.6} color={C.bg} halo={false}>{`${fmtN(m)} kg`}</Txt>}
      <line x1={gX} y1={gY} x2={gX + gW} y2={gY} stroke={alpha(C.muted, 0.5)} strokeWidth={2} strokeDasharray="8 8"/>
      <line x1={ax + B.fs * 1.2} y1={my} x2={pts.length ? pts[pts.length - 1][0] : gX} y2={my} stroke={alpha(C.accent, 0.35)} strokeWidth={2}/>
      <path d={pts.map(([a, b], q) => `${q ? "L" : "M"}${a.toFixed(1)},${b.toFixed(1)}`).join(" ")} fill="none" stroke={C.accent} strokeWidth={5}/>
      <Txt x={gX + gW} y={gY - amp - B.fs * 0.4} size={B.fs * 0.6} anchor="end" color={C.muted}>{z > 0.02 ? "friction drains the swing a little each time" : "position over time: a perfect sine wave"}</Txt>
      {[["motion", KE, C.hot], ["spring", PE, C.cool]].map(([lab, v, c], q) => {
        const bx = vertical ? ex + q * B.fs * 3 : ex - B.fs * 1.6 - (1 - q) * B.fs * 2.4, h = eh * clamp(v / E0);
        return (
          <g key={lab}>
            <rect x={bx} y={eb - h} width={B.fs * 1.6} height={h} rx={4} fill={c}/>
            <Txt x={bx + B.fs * 0.8} y={eb + B.fs * 0.8} size={B.fs * 0.5} color={C.muted}>{lab}</Txt>
          </g>
        );
      })}
    </g>
  );
};

// =================================================================================================================
// buoyancy: objects dropped in a liquid settle where the liquid they push aside weighs as much as they do (Archimedes)
// =================================================================================================================
export const Buoyancy = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), rho = e.fluid, items = e.objects.slice(0, 4);
  const tankX = B.x0 + B.W * 0.05, tankW = B.W * 0.9, surf = B.y0 + B.H * 0.3, bottom = B.y1 - B.fs * 1.6, side = Math.min(tankW / (items.length * 2.1), B.H * 0.22);
  const t = Math.max(0, T.t - 12) / 30;
  return (
    <g opacity={clamp(T.t / 10)}>
      <rect x={tankX} y={surf} width={tankW} height={bottom - surf} fill={alpha(C.cool, 0.22)}/>
      <line x1={tankX} y1={surf} x2={tankX + tankW} y2={surf} stroke={C.cool} strokeWidth={4}/>
      <path d={`M${tankX},${surf - side * 0.6} L${tankX},${bottom} L${tankX + tankW},${bottom} L${tankX + tankW},${surf - side * 0.6}`} fill="none" stroke={C.text} strokeWidth={5}/>
      {items.map((it, k) => {
        const f = it.density / rho, sinks = f >= 1;
        // final: the fraction f below the surface, or resting on the bottom; reached by a damped bob after the drop
        const target = sinks ? bottom - side : surf - side + f * side, start = B.y0 - side * 0.2;
        const tk = Math.max(0, t - k * 0.35), fall = Math.min(1, tk / 0.5);
        const y = tk < 0.5 ? lerp(start, surf - side * 0.5, fall * fall) : target + (surf - side * 0.5 - target) * Math.exp(-2.2 * (tk - 0.5)) * Math.cos(5 * (tk - 0.5));
        const x = tankX + tankW * ((k + 0.5) / items.length) - side / 2, c = pal(e, k);
        return (
          <g key={k}>
            <rect x={x} y={Math.min(y, bottom - side)} width={side} height={side} rx={8} fill={c} stroke={C.bg} strokeWidth={3}/>
            <Txt x={x + side / 2} y={B.y0 + B.fs * 0.5} size={B.fs * 0.62} color={C.text}>{it.text}</Txt>
            {e.show && <Txt x={x + side / 2} y={B.y0 + B.fs * 1.35} size={B.fs * 0.5} color={C.muted}>{`${fmtN(it.density)} kg/m³`}</Txt>}
            {tk > 2.4 && <Txt x={x + side / 2} y={bottom + B.fs * 0.95} size={B.fs * 0.55} color={sinks ? C.hot : C.muted}>{sinks ? "sinks" : `${Math.round(f * 100)}% under`}</Txt>}
          </g>
        );
      })}
    </g>
  );
};

// =================================================================================================================
// heat: one end of each bar is held hot; heat creeps along by the heat equation with each material's real diffusivity
// =================================================================================================================
const DIFFUSIVITY = {copper: 1.11e-4, aluminium: 9.7e-5, aluminum: 9.7e-5, gold: 1.27e-4, silver: 1.66e-4, iron: 2.3e-5, steel: 1.2e-5,
  "stainless steel": 4.2e-6, brick: 5.2e-7, glass: 3.4e-7, water: 1.43e-7, wood: 1.5e-7, rubber: 1.0e-7, air: 2.2e-5, ice: 1.2e-6, concrete: 7.5e-7};
export const HEAT_MATERIALS = Object.keys(DIFFUSIVITY);
const heatRun = (alphaD, L, secs, frames) => {          // explicit finite differences, left end at 100, right end insulated
  const N = 40, dx = L / N, dt = Math.min(0.4 * dx * dx / alphaD, secs / 400), steps = Math.ceil(secs / dt), every = Math.max(1, Math.floor(steps / frames));
  let u = new Array(N + 1).fill(20); u[0] = 100;
  const out = [u.slice()];
  for (let s = 1; s <= steps; s++) {
    const n = u.slice();
    for (let i = 1; i < N; i++) n[i] = u[i] + alphaD * dt / (dx * dx) * (u[i + 1] - 2 * u[i] + u[i - 1]);
    n[N] = n[N - 1]; n[0] = 100; u = n;
    if (s % every === 0) out.push(u.slice());
  }
  return out;
};
const heatCol = (T) => { const q = clamp((T - 20) / 80); return `hsl(${Math.round(230 - 230 * q)}, ${70 + 20 * q}%, ${30 + 25 * q}%)`; };
export const Heat = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), mats = e.materials.slice(0, 3), secs = e.seconds, L = 0.1;
  const runs = mats.map((m) => cached(`ht${m}${secs}`, () => heatRun(DIFFUSIVITY[m] || 1e-5, L, secs, 200)));
  const p = clamp((T.t - 14) / Math.max(60, end - (e.at ?? 0) - 40)), barX = B.x0 + B.W * (vertical ? 0.1 : 0.2), barW = B.W * (vertical ? 0.84 : 0.74);
  const rowH = (B.H - B.fs * 2.4) / mats.length, bh = Math.min(rowH * 0.42, B.fs * 1.6);
  return (
    <g opacity={clamp(T.t / 10)}>
      {mats.map((m, k) => {
        const snap = runs[k][Math.min(runs[k].length - 1, Math.floor(p * (runs[k].length - 1)))], y = B.y0 + B.fs * 0.6 + k * rowH + (rowH - bh) / 2, n = snap.length;
        return (
          <g key={k}>
            <Txt x={vertical ? barX : barX - bh * 1.3} y={vertical ? y - B.fs * 0.6 : y + bh / 2} size={B.fs * 0.75} anchor={vertical ? "start" : "end"} color={C.text}>{m}</Txt>
            <circle cx={barX - bh * 0.4} cy={y + bh / 2} r={bh * 0.55} fill={C.hot} style={{filter: glowF(C.hot, 0.9)}}/>
            {snap.map((v, i) => <rect key={i} x={barX + (i / n) * barW} y={y} width={barW / n + 0.8} height={bh} fill={heatCol(v)}/>)}
            <rect x={barX} y={y} width={barW} height={bh} rx={6} fill="none" stroke={alpha(C.text, 0.6)} strokeWidth={2}/>
            {e.show && <Txt x={barX + barW + B.fs * 0.2} y={y + bh / 2} size={B.fs * 0.55} anchor="start" color={C.muted}>{`${Math.round(snap[n - 1])}°`}</Txt>}
          </g>
        );
      })}
      <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - B.fs * 0.2} size={B.fs * 0.72} color={C.muted}>{`the left ends held at 100°; ${Math.round(p * secs / 60)} minutes later`}</Para>
    </g>
  );
};

export const PHYSICS2 = {efield: EField, ecircuit: Circuit, induction: Induction, ripple: Ripple, optics: Optics, projectile: Projectile,
  lightclock: LightClock, spring: Spring, buoyancy: Buoyancy, heat: Heat};
