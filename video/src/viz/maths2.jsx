// Maths you can watch being true: proofs that move (Pythagoras by rearrangement, a triangle's angles torn off onto a
// line, a circle cut into slices that become a rectangle, the inscribed angle), the unit circle unrolling into sine and
// cosine, a secant turning into the tangent and Riemann rectangles closing in on the exact area, Fourier epicycles
// drawing a shape, a 2x2 matrix bending the plane and the sieve of Eratosthenes. Every value drawn is computed.
// Every one is a pure function of the frame.
import {React, box, clamp, ease, lerp, pop, timing, Txt, C, FONT, alpha, glowF, smoothPath, Para} from "./kit";
import {compile} from "../expr";

const memo = new Map();
const cached = (key, make) => {
  if (!memo.has(key)) memo.set(key, make());
  return memo.get(key);
};
const fmt = (v) => (Math.abs(v) >= 100 ? String(Math.round(v)) : String(Number(v.toFixed(Math.abs(v) >= 10 ? 1 : 2))));
const poly = (pts) => `M${pts.map((p) => p.join(",")).join("L")}Z`;
const deg = (r) => Math.round((r * 180) / Math.PI);

// =================================================================================================================
// proof: pythagoras | anglesum | circlearea | inscribed
// =================================================================================================================
const Pythagoras = ({B, T, a, b, per}) => {
  const s = a + b, side = Math.min(B.H * 0.78, B.W * 0.36), k = side / s, ox = B.cx - side / 2, oy = B.y0 + B.H * 0.08;
  const P = ([x, y]) => [ox + x * k, oy + y * k];
  // four right triangles (legs a and b) around a tilted square of side c; each slides by a pure translation to make
  // two rectangles, leaving a square of side a and one of side b
  const tris = [
    {pts: [[0, 0], [a, 0], [0, b]], to: [0, a]},
    {pts: [[s, 0], [a, 0], [s, a]], to: [0, 0]},
    {pts: [[s, s], [s, a], [b, s]], to: [-b, 0]},
    {pts: [[0, s], [b, s], [0, b]], to: [a, -b]},
  ];
  const u = ease(clamp((T.t - per) / (per * 0.8)));
  const fs = B.fs * 0.85;
  return (
    <g>
      <rect x={ox} y={oy} width={side} height={side} fill="none" stroke={alpha(C.text, 0.5)} strokeWidth={3}/>
      <g opacity={1 - u}>
        <path d={poly([[a, 0], [s, a], [b, s], [0, b]].map(P))} fill={alpha(C.violet, 0.45)}/>
        <Txt x={B.cx} y={oy + side / 2} size={fs * 1.2} color={C.text}>c²</Txt>
      </g>
      <g opacity={u}>
        <rect x={ox} y={oy} width={a * k} height={a * k} fill={alpha(C.cool, 0.45)}/>
        <rect x={ox + a * k} y={oy + a * k} width={b * k} height={b * k} fill={alpha(C.hot, 0.45)}/>
        <Txt x={ox + (a * k) / 2} y={oy + (a * k) / 2} size={fs * 1.1} color={C.text}>a²</Txt>
        <Txt x={ox + a * k + (b * k) / 2} y={oy + a * k + (b * k) / 2} size={fs * 1.1} color={C.text}>b²</Txt>
      </g>
      {tris.map((t, j) => {
        const pts = t.pts.map(([x, y]) => P([x + t.to[0] * u, y + t.to[1] * u]));
        return <path key={j} d={poly(pts)} fill={alpha(C.accent, 0.85)} stroke={C.bg} strokeWidth={3} opacity={pop(T.t - 4 - j * 3)}/>;
      })}
      <Txt x={ox + (a * k) / 2} y={oy - fs * 0.6} size={fs * 0.8} color={C.muted}>a</Txt>
      <Txt x={ox + a * k + (b * k) / 2} y={oy - fs * 0.6} size={fs * 0.8} color={C.muted}>b</Txt>
      <Txt x={ox + side + fs * 0.7} y={oy + (a * k) / 2} size={fs * 0.8} color={C.muted}>a</Txt>
      <Txt x={ox + side + fs * 0.7} y={oy + a * k + (b * k) / 2} size={fs * 0.8} color={C.muted}>b</Txt>
      <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - fs * 0.4} size={fs * 0.85} color={C.text} op={clamp((T.t - per * 1.9) / 12)}>same square, same four triangles: a² + b² = c²</Para>
    </g>
  );
};

const AngleSum = ({B, T, per}) => {
  const fs = B.fs * 0.8, w = Math.min(B.W * 0.5, B.H * 1.3), h = w * 0.55;
  const A = [B.cx - w / 2, B.y0 + B.H * 0.1 + h], Bp = [B.cx + w / 2, B.y0 + B.H * 0.1 + h], Cp = [B.cx - w * 0.12, B.y0 + B.H * 0.1];
  const V = [A, Bp, Cp], r = w * 0.13, cols = [C.accent, C.cool, C.hot], names = ["α", "β", "γ"];
  const ang = (p, q) => Math.atan2(q[1] - p[1], q[0] - p[0]);
  // each corner's wedge, between its two sides (start, size), measured in screen angles (y down)
  const wedges = V.map((p, j) => {
    let a1 = ang(p, V[(j + 1) % 3]), a2 = ang(p, V[(j + 2) % 3]), d = a2 - a1;
    while (d > Math.PI) d -= 2 * Math.PI;
    while (d < -Math.PI) d += 2 * Math.PI;
    return d > 0 ? {p, start: a1, size: d} : {p, start: a2, size: -d};
  });
  const O = [B.cx, B.y1 - B.H * 0.12];
  let cum = -Math.PI;
  return (
    <g>
      <path d={poly(V)} fill={alpha(C.text, 0.06)} stroke={alpha(C.text, 0.7)} strokeWidth={3}/>
      <path d={`M${O[0] - w * 0.4},${O[1]} L${O[0] + w * 0.4},${O[1]}`} stroke={alpha(C.text, 0.5)} strokeWidth={3} opacity={clamp((T.t - per) / 10)}/>
      {wedges.map((g, j) => {
        const u = ease(clamp((T.t - per - j * per * 0.35) / (per * 0.6))), target = cum;
        cum += g.size;
        const rot = lerp(0, target - g.start, u), x = lerp(g.p[0], O[0], u), y = lerp(g.p[1], O[1], u);
        const e1 = [r * Math.cos(g.start), r * Math.sin(g.start)], e2 = [r * Math.cos(g.start + g.size), r * Math.sin(g.start + g.size)];
        const mid = g.start + g.size / 2;
        return (
          <g key={j} transform={`translate(${x},${y}) rotate(${(rot * 180) / Math.PI})`} opacity={pop(T.t - 6 - j * 4)}>
            <path d={`M0,0 L${e1[0]},${e1[1]} A${r},${r} 0 0 1 ${e2[0]},${e2[1]} Z`} fill={alpha(cols[j], 0.8)} stroke={C.bg} strokeWidth={2}/>
            <text x={r * 0.62 * Math.cos(mid)} y={r * 0.62 * Math.sin(mid)} fontSize={fs * 0.8} fontFamily={FONT.body} fontWeight={800}
                  textAnchor="middle" dominantBaseline="central" fill="#111" transform={`rotate(${(-rot * 180) / Math.PI} ${r * 0.62 * Math.cos(mid)} ${r * 0.62 * Math.sin(mid)})`}>{names[j]}</text>
          </g>
        );
      })}
      <Txt x={B.cx} y={O[1] + fs * 1.1} size={fs} color={C.text} op={clamp((T.t - per * 2.2) / 12)}>α + β + γ = a straight line = 180°</Txt>
    </g>
  );
};

const CircleArea = ({B, T, per}) => {
  const fs = B.fs * 0.8, r = Math.min(B.H * 0.3, B.W * 0.12), stage = T.t < per * 2.2 ? 0 : T.t < per * 3 ? 1 : 2, n = [8, 16, 32][stage];
  const w = (2 * Math.PI) / n, arc = r * w, stripW = (n / 2) * arc + arc / 2;
  const cO = [B.x0 + B.W * 0.2, B.cy - fs * 0.4], sx = B.x0 + B.W * 0.42, sy = B.cy - r / 2 - fs * 0.4;
  const u = stage ? 1 : ease(clamp((T.t - per) / (per * 0.9)));
  const sector = (k) => {
    const up = k % 2 === 0, j = Math.floor(k / 2);
    const apex = up ? [sx + j * arc + arc / 2, sy] : [sx + j * arc + arc, sy + r];
    const from = (k + 0.5) * w, to = up ? Math.PI / 2 : -Math.PI / 2;
    let d = to - from;
    while (d > Math.PI) d -= 2 * Math.PI;
    while (d < -Math.PI) d += 2 * Math.PI;
    return {x: lerp(cO[0], apex[0], u), y: lerp(cO[1], apex[1], u), rot: d * u, from};
  };
  return (
    <g>
      {Array.from({length: n}, (_, k) => {
        const s = sector(k), a1 = k * w, a2 = (k + 1) * w;
        return (
          <g key={k} transform={`translate(${s.x},${s.y}) rotate(${(s.rot * 180) / Math.PI})`}>
            <path d={`M0,0 L${r * Math.cos(a1)},${r * Math.sin(a1)} A${r},${r} 0 0 1 ${r * Math.cos(a2)},${r * Math.sin(a2)} Z`}
                  fill={alpha(k % 2 ? C.cool : C.accent, 0.8)} stroke={C.bg} strokeWidth={1.5}/>
          </g>
        );
      })}
      <g opacity={clamp((T.t - per * 2) / 12)}>
        <path d={`M${sx},${sy + r + fs * 0.7} L${sx + stripW},${sy + r + fs * 0.7}`} stroke={C.muted} strokeWidth={2}/>
        <Txt x={sx + stripW / 2} y={sy + r + fs * 1.4} size={fs * 0.8} color={C.muted}>half the circumference: π r</Txt>
        <Txt x={sx + stripW + fs * 0.6} y={sy + r / 2} size={fs * 0.8} color={C.muted} anchor="start">r</Txt>
        <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - fs * 0.4} size={fs} color={C.text} op={clamp((T.t - per * 3.2) / 12)}>more slices, a truer rectangle: area = π r × r = π r²</Para>
      </g>
    </g>
  );
};

const Inscribed = ({B, T, end, e}) => {
  const fs = B.fs * 0.8, R = Math.min(B.H * 0.38, B.W * 0.2), O = [B.x0 + B.W * 0.32, B.cy - fs * 0.3];
  const at = (a) => [O[0] + R * Math.cos(a), O[1] + R * Math.sin(a)];
  const a1 = Math.PI * 0.2, a2 = Math.PI * 0.8, A = at(a1), Bq = at(a2);
  const sweep = (T.t / Math.max(60, end - (e.at ?? 0))) * 2.2 * Math.PI;
  const pa = Math.PI + 0.25 + ((Math.sin(sweep) + 1) / 2) * (Math.PI - 0.5), P = at(pa);
  const inc = Math.abs(Math.atan2(Math.sin(Math.atan2(A[1] - P[1], A[0] - P[0]) - Math.atan2(Bq[1] - P[1], Bq[0] - P[0])),
                                  Math.cos(Math.atan2(A[1] - P[1], A[0] - P[0]) - Math.atan2(Bq[1] - P[1], Bq[0] - P[0]))));
  const cen = a2 - a1;
  return (
    <g>
      <circle cx={O[0]} cy={O[1]} r={R} fill="none" stroke={alpha(C.text, 0.5)} strokeWidth={3}/>
      <path d={`M${A[0]},${A[1]} L${O[0]},${O[1]} L${Bq[0]},${Bq[1]}`} fill={alpha(C.cool, 0.15)} stroke={C.cool} strokeWidth={4}/>
      <path d={`M${A[0]},${A[1]} L${P[0]},${P[1]} L${Bq[0]},${Bq[1]}`} fill="none" stroke={C.accent} strokeWidth={4}/>
      {[A, Bq].map((p, k) => <circle key={k} cx={p[0]} cy={p[1]} r={8} fill={C.text}/>)}
      <circle cx={P[0]} cy={P[1]} r={11} fill={C.accent} style={{filter: glowF(C.accent, 0.8)}}/>
      <circle cx={O[0]} cy={O[1]} r={6} fill={C.cool}/>
      <g transform={`translate(${B.x0 + B.W * 0.6},${B.cy - fs * 1.6})`}>
        <Txt x={0} y={0} size={fs} color={C.accent} anchor="start">{`angle at the edge: ${deg(inc)}°`}</Txt>
        <Txt x={0} y={fs * 1.5} size={fs} color={C.cool} anchor="start">{`angle at the centre: ${deg(cen)}°`}</Txt>
        <Txt x={0} y={fs * 3.2} size={fs * 0.85} color={C.text} anchor="start" op={clamp((T.t - 60) / 15)}>wherever it moves: always half</Txt>
      </g>
    </g>
  );
};

export const Proof = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), per = Math.max(30, (end - (e.at ?? 0)) / 4);
  const kind = e.proof || "pythagoras";
  return (
    <g opacity={clamp(T.t / 10)}>
      {kind === "pythagoras" && <Pythagoras B={B} T={T} a={e.a || 3} b={e.b || 4} per={per}/>}
      {kind === "anglesum" && <AngleSum B={B} T={T} per={per}/>}
      {kind === "circlearea" && <CircleArea B={B} T={T} per={per}/>}
      {kind === "inscribed" && <Inscribed B={B} T={T} end={end} e={e}/>}
    </g>
  );
};

// =================================================================================================================
// unitcircle: a point going round the unit circle; its height draws the sine wave, its across the cosine
// =================================================================================================================
const NICE = [[0, "0"], [1 / 6, "π/6"], [1 / 4, "π/4"], [1 / 3, "π/3"], [1 / 2, "π/2"], [2 / 3, "2π/3"], [3 / 4, "3π/4"], [5 / 6, "5π/6"],
  [1, "π"], [7 / 6, "7π/6"], [5 / 4, "5π/4"], [4 / 3, "4π/3"], [3 / 2, "3π/2"], [5 / 3, "5π/3"], [7 / 4, "7π/4"], [11 / 6, "11π/6"]];
export const UnitCircle = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), turns = e.turns || 1.25, waves = e.waves || "both";
  const R = Math.min(B.H * 0.36, B.W * 0.15), O = [B.x0 + B.W * 0.17, B.cy], fs = B.fs * 0.72;
  const th = ease(clamp((T.t - 10) / Math.max(40, end - (e.at ?? 0) - 30))) * turns * 2 * Math.PI;
  const P = [O[0] + R * Math.cos(th), O[1] - R * Math.sin(th)];
  const gx0 = O[0] + R * 1.5, gx1 = B.x1 - B.W * 0.03, span = turns * 2 * Math.PI, X = (a) => lerp(gx0, gx1, a / span);
  const curve = (f) => smoothPath(Array.from({length: 121}, (_, k) => (k / 120) * th).map((a) => [X(a), O[1] - R * f(a)]));
  const frac = ((th / Math.PI) % 2), nice = NICE.find(([v]) => Math.abs(frac - v) < 0.01);
  const sinOn = waves !== "cosine", cosOn = waves !== "sine";
  return (
    <g opacity={clamp(T.t / 10)}>
      <path d={`M${O[0] - R * 1.25},${O[1]} L${O[0] + R * 1.25},${O[1]} M${O[0]},${O[1] - R * 1.25} L${O[0]},${O[1] + R * 1.25}`} stroke={alpha(C.text, 0.3)} strokeWidth={2}/>
      <circle cx={O[0]} cy={O[1]} r={R} fill="none" stroke={alpha(C.text, 0.6)} strokeWidth={3}/>
      <path d={`M${gx0},${O[1]} L${gx1},${O[1]}`} stroke={alpha(C.text, 0.3)} strokeWidth={2}/>
      {[1, 2, 3, 4, 5, 6].filter((q) => (q * Math.PI) / 2 <= span + 1e-6).map((q) => (
        <Txt key={q} x={X((q * Math.PI) / 2)} y={O[1] + R + fs * 0.9} size={fs * 0.7} color={C.muted} weight={600}>{["π/2", "π", "3π/2", "2π", "5π/2", "3π"][q - 1]}</Txt>
      ))}
      <path d={`M${O[0] + R * 0.25},${O[1]} A${R * 0.25},${R * 0.25} 0 ${th % (2 * Math.PI) > Math.PI ? 1 : 0} 0 ${O[0] + R * 0.25 * Math.cos(th)},${O[1] - R * 0.25 * Math.sin(th)}`} fill="none" stroke={C.violet} strokeWidth={3}/>
      <path d={`M${O[0]},${O[1]} L${P[0]},${P[1]}`} stroke={C.text} strokeWidth={4}/>
      {sinOn && <path d={`M${P[0]},${P[1]} L${P[0]},${O[1]}`} stroke={C.accent} strokeWidth={5}/>}
      {cosOn && <path d={`M${O[0]},${O[1]} L${P[0]},${O[1]}`} stroke={C.cool} strokeWidth={5}/>}
      {sinOn && <path d={curve(Math.sin)} fill="none" stroke={C.accent} strokeWidth={4} style={{filter: glowF(C.accent, 0.5)}}/>}
      {cosOn && <path d={curve(Math.cos)} fill="none" stroke={C.cool} strokeWidth={4} opacity={0.9}/>}
      {sinOn && <path d={`M${P[0]},${P[1]} L${X(th)},${P[1]}`} stroke={alpha(C.accent, 0.5)} strokeWidth={2} strokeDasharray="6 6"/>}
      {sinOn && <circle cx={X(th)} cy={O[1] - R * Math.sin(th)} r={8} fill={C.accent}/>}
      {cosOn && <circle cx={X(th)} cy={O[1] - R * Math.cos(th)} r={8} fill={C.cool}/>}
      <circle cx={P[0]} cy={P[1]} r={10} fill={C.text}/>
      <Txt x={O[0]} y={B.y0 + fs * 0.3} size={fs * 0.85} color={C.violet}>{`angle ${deg(th % (2 * Math.PI))}°${nice ? ` = ${nice[1]}` : ""}`}</Txt>
      {sinOn && <Txt x={gx1} y={B.y0 + fs * 0.3} size={fs * 0.85} color={C.accent} anchor="end">{`sin = ${fmt(Math.sin(th))}`}</Txt>}
      {cosOn && <Txt x={gx1} y={B.y0 + fs * (sinOn ? 1.5 : 0.3)} size={fs * 0.85} color={C.cool} anchor="end">{`cos = ${fmt(Math.cos(th))}`}</Txt>}
    </g>
  );
};

// =================================================================================================================
// calculus: derivative (the secant through two points closing into the tangent) | integral (Riemann rectangles)
// =================================================================================================================
const Axes = ({X, Y, lo, hi, ylo, yhi, fs}) => (
  <g>
    <path d={`M${X(lo)},${Y(clamp(0, ylo, yhi))} L${X(hi)},${Y(clamp(0, ylo, yhi))}`} stroke={alpha(C.text, 0.45)} strokeWidth={2}/>
    {lo <= 0 && hi >= 0 && <path d={`M${X(0)},${Y(ylo)} L${X(0)},${Y(yhi)}`} stroke={alpha(C.text, 0.45)} strokeWidth={2}/>}
    {[lo, hi].map((x) => <Txt key={x} x={X(x)} y={Y(clamp(0, ylo, yhi)) + fs * 0.8} size={fs * 0.7} color={C.muted} weight={600}>{fmt(x)}</Txt>)}
  </g>
);
export const Calculus = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), fs = B.fs * 0.75;
  let f;
  try { f = compile(e.expr || "x^2"); } catch { return null; }
  const lo = e.lo ?? 0, hi = e.hi ?? 3, x0 = clamp(e.x0 ?? (lo + hi) / 2, lo, hi), integral = e.mode === "integral";
  const ys = Array.from({length: 201}, (_, k) => f(lo + ((hi - lo) * k) / 200)).filter(Number.isFinite);
  let ylo = Math.min(...ys, integral ? 0 : Infinity), yhi = Math.max(...ys, integral ? 0 : -Infinity);
  const pad = (yhi - ylo) * 0.12 || 1; ylo -= pad; yhi += pad;
  // beside the plot in a wide box; above it, in two columns, in a tall one
  const gx0 = B.x0 + B.W * 0.06, gx1 = B.x1 - B.W * (vertical ? 0.04 : 0.34), gy0 = B.y0 + (vertical ? fs * 4.4 : B.H * 0.04), gy1 = B.y1 - B.H * 0.1;
  const X = (x) => lerp(gx0, gx1, (x - lo) / (hi - lo)), Y = (y) => lerp(gy1, gy0, (y - ylo) / (yhi - ylo));
  const curve = smoothPath(Array.from({length: 161}, (_, k) => lo + ((hi - lo) * k) / 160).map((x) => [X(x), Y(f(x))]).filter((p) => Number.isFinite(p[1])));
  const run = clamp((T.t - 14) / Math.max(40, (end - (e.at ?? 0)) * 0.75));
  const at = (k) => (vertical ? [k < 3 ? B.x0 + B.W * 0.04 : B.cx, B.y0 + fs * (0.6 + 1.3 * (k % 3))] : [gx1 + B.W * 0.04, gy0 + fs * [0.6, 2, 3.3, 4.8, 6.1][k]]);
  const clip = `cl${Math.round(B.x0)}${Math.round(B.y0)}`;
  if (!integral) {
    const h0 = (hi - lo) * 0.55 * (x0 + (hi - lo) * 0.55 <= hi ? 1 : -1), h = h0 * Math.pow(0.002, run);
    const y0 = f(x0), y1 = f(x0 + h), m = (y1 - y0) / h, exact = (f(x0 + 1e-5) - f(x0 - 1e-5)) / 2e-5;
    const L = (x) => [X(x), Y(y0 + m * (x - x0))];
    const near = Math.abs(h) < (hi - lo) * 0.01;
    return (
      <g opacity={clamp(T.t / 10)}>
        <defs><clipPath id={clip}><rect x={gx0} y={gy0} width={gx1 - gx0} height={gy1 - gy0}/></clipPath></defs>
        <Axes X={X} Y={Y} lo={lo} hi={hi} ylo={ylo} yhi={yhi} fs={fs}/>
        <path d={curve} fill="none" stroke={C.text} strokeWidth={4} clipPath={`url(#${clip})`}/>
        <g clipPath={`url(#${clip})`}>
          <path d={`M${L(lo)[0]},${L(lo)[1]} L${L(hi)[0]},${L(hi)[1]}`} stroke={near ? C.accent : C.cool} strokeWidth={4} style={near ? {filter: glowF(C.accent, 0.8)} : undefined}/>
          {!near && <path d={`M${X(x0)},${Y(y0)} L${X(x0 + h)},${Y(y0)} L${X(x0 + h)},${Y(y1)}`} fill="none" stroke={alpha(C.violet, 0.9)} strokeWidth={3} strokeDasharray="7 6"/>}
        </g>
        <circle cx={X(x0)} cy={Y(y0)} r={10} fill={C.accent}/>
        {!near && <circle cx={X(x0 + h)} cy={Y(y1)} r={9} fill={C.cool}/>}
        <Txt x={at(0)[0]} y={at(0)[1]} size={fs * 0.8} color={C.muted} anchor="start" weight={700}>{`y = ${e.expr || "x^2"}`}</Txt>
        <Txt x={at(1)[0]} y={at(1)[1]} size={fs * 0.8} color={C.violet} anchor="start">{`gap = ${Number(Math.abs(h).toPrecision(2))}`}</Txt>
        <Txt x={at(2)[0]} y={at(2)[1]} size={fs} color={near ? C.accent : C.cool} anchor="start">{`slope = ${fmt(near ? exact : m)}`}</Txt>
        <Txt x={at(3)[0]} y={at(3)[1]} size={fs * 0.8} color={C.text} anchor="start" op={near ? 1 : 0}>the gap closes:</Txt>
        <Txt x={at(4)[0]} y={at(4)[1]} size={fs * 0.8} color={C.text} anchor="start" op={near ? 1 : 0}>{`the tangent at x = ${fmt(x0)}`}</Txt>
      </g>
    );
  }
  const steps = [2, 4, 8, 16, 32, 64, 128], n = steps[Math.min(steps.length - 1, Math.floor(run * steps.length))], dx = (hi - lo) / n;
  let sum = 0;
  const bars = Array.from({length: n}, (_, k) => {
    const x = lo + k * dx, y = f(x);
    sum += y * dx;
    return {x, y};
  });
  const exact = cached(`int${e.expr}${lo}${hi}`, () => {          // Simpson's rule, 4000 slices
    const N = 4000, d = (hi - lo) / N;
    let s = f(lo) + f(hi);
    for (let k = 1; k < N; k++) s += f(lo + k * d) * (k % 2 ? 4 : 2);
    return (s * d) / 3;
  });
  return (
    <g opacity={clamp(T.t / 10)}>
      {bars.map((b, k) => (
        <rect key={k} x={X(b.x)} y={Math.min(Y(b.y), Y(0))} width={Math.max(1, X(b.x + dx) - X(b.x) - (n < 64 ? 2 : 0))} height={Math.abs(Y(b.y) - Y(0))}
              fill={alpha(b.y >= 0 ? C.cool : C.hot, 0.55)} stroke={n < 32 ? alpha(C.cool, 0.9) : "none"} strokeWidth={1.5}/>
      ))}
      <Axes X={X} Y={Y} lo={lo} hi={hi} ylo={ylo} yhi={yhi} fs={fs}/>
      <path d={curve} fill="none" stroke={C.text} strokeWidth={4}/>
      <Txt x={at(0)[0]} y={at(0)[1]} size={fs * 0.8} color={C.muted} anchor="start" weight={700}>{`y = ${e.expr || "x^2"}`}</Txt>
      <Txt x={at(1)[0]} y={at(1)[1]} size={fs * 0.85} color={C.cool} anchor="start">{`${n} rectangles`}</Txt>
      <Txt x={at(2)[0]} y={at(2)[1]} size={fs} color={C.cool} anchor="start">{`area ≈ ${fmt(sum)}`}</Txt>
      <Txt x={at(3)[0]} y={at(3)[1]} size={fs} color={C.accent} anchor="start" op={clamp((run - 0.6) * 4)}>{`exact: ${fmt(exact)}`}</Txt>
      <Txt x={at(4)[0]} y={at(4)[1]} size={fs * 0.75} color={C.muted} anchor="start" weight={600} op={clamp((run - 0.6) * 4)}>{`off by ${fmt(Math.abs(sum - exact))}`}</Txt>
    </g>
  );
};

// =================================================================================================================
// epicycles: circles on circles adding up a Fourier series; waves (square, sawtooth, triangle) or closed shapes
// (heart, star, infinity) from the discrete Fourier transform of their outline
// =================================================================================================================
const WAVE = {
  square: (k) => (k % 2 ? 4 / (Math.PI * k) : 0),
  sawtooth: (k) => ((k % 2 ? 1 : -1) * 2) / (Math.PI * k),
  triangle: (k) => (k % 2 ? ((((k - 1) / 2) % 2 ? -1 : 1) * 8) / (Math.PI * Math.PI * k * k) : 0),
};
const outline = (shape) => {
  const N = 256, pts = [];
  for (let n = 0; n < N; n++) {
    const t = (2 * Math.PI * n) / N;
    if (shape === "heart") pts.push([16 * Math.sin(t) ** 3 / 17, -(13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t)) / 17]);
    else if (shape === "infinity") { const d = 1 + Math.sin(t) ** 2; pts.push([Math.cos(t) / d, (Math.sin(t) * Math.cos(t)) / d]); }
    else {                                         // a five-pointed star, walked along its edges at even speed
      const u = (n / N) * 10, k = Math.floor(u), f = u - k;
      const v = (j) => { const r = j % 2 ? 0.4 : 1, a = -Math.PI / 2 + (j * Math.PI) / 5; return [r * Math.cos(a), r * Math.sin(a)]; };
      const a = v(k), b = v(k + 1);
      pts.push([lerp(a[0], b[0], f), lerp(a[1], b[1], f)]);
    }
  }
  return pts;
};
const dft = (shape) => cached(`dft${shape}`, () => {
  const z = outline(shape), N = z.length, out = [];
  for (let k = -N / 2; k < N / 2; k++) {
    let re = 0, im = 0;
    for (let n = 0; n < N; n++) {
      const a = (-2 * Math.PI * k * n) / N;
      re += z[n][0] * Math.cos(a) - z[n][1] * Math.sin(a); im += z[n][0] * Math.sin(a) + z[n][1] * Math.cos(a);
    }
    out.push({k, re: re / N, im: im / N, amp: Math.hypot(re, im) / N});
  }
  return out.sort((a, b) => b.amp - a.amp);
});
export const Epicycles = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), shape = e.shape || "square", fs = B.fs * 0.72;
  const wave = !!WAVE[shape], total = e.terms || (wave ? 9 : 40);
  const terms = Math.max(1, Math.min(total, Math.round(lerp(1, total, ease(clamp((T.t - 10) / Math.max(30, (end - (e.at ?? 0)) * 0.45)))))));
  const t = (T.t / 90) * 2 * Math.PI;
  if (wave) {
    const R = Math.min(B.H * 0.28, B.W * 0.12), O = [B.x0 + B.W * 0.2, B.cy], ks = [];
    for (let k = 1; ks.length < terms && k < 400; k++) if (WAVE[shape](k)) ks.push(k);
    const tip = (tt, draw) => {
      let x = O[0], y = O[1];
      const rings = [];
      for (const k of ks) {
        const r = R * WAVE[shape](k), nx = x + r * Math.cos(k * tt), ny = y - r * Math.sin(k * tt);
        if (draw) rings.push([x, y, Math.abs(r), nx, ny]);
        x = nx; y = ny;
      }
      return {x, y, rings};
    };
    const now = tip(t, true), gx = O[0] + R * 1.9, len = B.x1 - B.W * 0.03 - gx;
    const trace = Array.from({length: 160}, (_, j) => [gx + (j / 159) * len, tip(t - (j / 159) * 2 * Math.PI * 1.5, false).y]);
    return (
      <g opacity={clamp(T.t / 10)}>
        {now.rings.map(([x, y, r, nx, ny], j) => (
          <g key={j}>
            <circle cx={x} cy={y} r={r} fill="none" stroke={alpha(C.text, j ? 0.25 : 0.45)} strokeWidth={j ? 1.5 : 2.5}/>
            <path d={`M${x},${y} L${nx},${ny}`} stroke={alpha(C.cool, 0.8)} strokeWidth={2.5}/>
          </g>
        ))}
        <path d={`M${now.x},${now.y} L${gx},${now.y}`} stroke={alpha(C.accent, 0.6)} strokeWidth={2} strokeDasharray="6 6"/>
        <path d={smoothPath(trace)} fill="none" stroke={C.accent} strokeWidth={4} style={{filter: glowF(C.accent, 0.5)}}/>
        <circle cx={now.x} cy={now.y} r={7} fill={C.accent}/>
        <Txt x={B.x0 + B.W * 0.03} y={B.y0 + fs * 0.4} size={fs * 0.9} color={C.text} anchor="start">{`${terms} circle${terms > 1 ? "s" : ""} → a ${shape} wave`}</Txt>
      </g>
    );
  }
  const co = dft(shape).slice(0, terms), S = Math.min(B.H * 0.42, B.W * 0.22), O = [B.cx, B.cy];
  const at = (tt, draw) => {
    let x = O[0], y = O[1];
    const rings = [];
    for (const c of co) {
      const a = c.k * tt, nx = x + S * (c.re * Math.cos(a) - c.im * Math.sin(a)), ny = y + S * (c.re * Math.sin(a) + c.im * Math.cos(a));
      if (draw) rings.push([x, y, S * c.amp, nx, ny]);
      x = nx; y = ny;
    }
    return {x, y, rings};
  };
  const tt = t * 0.5, now = at(tt, true), back = Math.min(tt, 2 * Math.PI * 0.98);
  const trace = Array.from({length: 240}, (_, j) => { const p = at(tt - (j / 239) * back, false); return [p.x, p.y]; });
  return (
    <g opacity={clamp(T.t / 10)}>
      {now.rings.map(([x, y, r, nx, ny], j) => (
        <g key={j}>
          {r > 1.5 && <circle cx={x} cy={y} r={r} fill="none" stroke={alpha(C.text, j < 3 ? 0.35 : 0.18)} strokeWidth={1.5}/>}
          <path d={`M${x},${y} L${nx},${ny}`} stroke={alpha(C.cool, 0.7)} strokeWidth={2}/>
        </g>
      ))}
      <path d={`M${trace.map((p) => p.join(",")).join("L")}`} fill="none" stroke={C.accent} strokeWidth={4} style={{filter: glowF(C.accent, 0.5)}}/>
      <circle cx={now.x} cy={now.y} r={7} fill={C.accent}/>
      <Txt x={B.x0 + B.W * 0.03} y={B.y0 + fs * 0.4} size={fs * 0.9} color={C.text} anchor="start">{`${terms} spinning circles draw a ${shape}`}</Txt>
    </g>
  );
};

// =================================================================================================================
// transform: a 2x2 matrix [[a, b], [c, d]] bending the grid; i-hat and j-hat land on its columns, area scales by det
// =================================================================================================================
export const Transform = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), m = (e.matrix && e.matrix.length === 4 ? e.matrix : [2, 1, 0, 1]);
  const u = ease(clamp((T.t - 20) / Math.max(30, (end - (e.at ?? 0)) * 0.45)));
  const [a, b, c, d] = [lerp(1, m[0], u), lerp(0, m[1], u), lerp(0, m[2], u), lerp(1, m[3], u)];
  const U = vertical ? Math.min(B.H / 11, B.W / 9) : Math.min(B.H / 8, B.W / 14), O = vertical ? [B.cx, B.y0 + B.H * 0.34] : [B.cx - B.W * 0.1, B.cy], fs = B.fs * 0.75;
  const P = (x, y) => [O[0] + U * (a * x + b * y), O[1] - U * (c * x + d * y)];
  const clip = `tf${Math.round(B.x0)}${Math.round(B.y0)}`, N = 8, det = m[0] * m[3] - m[1] * m[2];
  // real eigenvectors of the final matrix, if any
  const tr = m[0] + m[3], disc = tr * tr - 4 * det, eig = [];
  if (disc > 1e-9 && u >= 1) {
    for (const s of [1, -1]) {
      const l = (tr + s * Math.sqrt(disc)) / 2, v = Math.abs(m[1]) > 1e-9 ? [m[1], l - m[0]] : Math.abs(m[2]) > 1e-9 ? [l - m[3], m[2]] : s > 0 ? [1, 0] : [0, 1];
      const n = Math.hypot(...v);
      eig.push({l, v: [v[0] / n, v[1] / n]});
    }
  }
  const arrow = (x, y, col, label) => {
    const [px, py] = P(x, y), ang = Math.atan2(py - O[1], px - O[0]), hx = px - 16 * Math.cos(ang), hy = py - 16 * Math.sin(ang);
    return (
      <g>
        <path d={`M${O[0]},${O[1]} L${hx},${hy}`} stroke={col} strokeWidth={6}/>
        <path d={`M${px},${py} L${hx + 9 * Math.sin(ang)},${hy - 9 * Math.cos(ang)} L${hx - 9 * Math.sin(ang)},${hy + 9 * Math.cos(ang)} Z`} fill={col}/>
        <Txt x={px + 18 * Math.cos(ang)} y={py + 18 * Math.sin(ang) - 6} size={fs} color={col}>{label}</Txt>
      </g>
    );
  };
  return (
    <g opacity={clamp(T.t / 10)}>
      <defs><clipPath id={clip}><rect x={B.x0} y={B.y0} width={vertical ? B.W : B.W * 0.72} height={vertical ? B.H * 0.68 : B.H} rx={14}/></clipPath></defs>
      <g clipPath={`url(#${clip})`}>
        {Array.from({length: 2 * N + 1}, (_, k) => k - N).map((q) => (
          <g key={q}>
            <path d={`M${P(-N, q).join(",")} L${P(N, q).join(",")}`} stroke={alpha(q ? C.cool : C.text, q ? 0.25 : 0.6)} strokeWidth={q ? 1.5 : 2.5}/>
            <path d={`M${P(q, -N).join(",")} L${P(q, N).join(",")}`} stroke={alpha(q ? C.cool : C.text, q ? 0.25 : 0.6)} strokeWidth={q ? 1.5 : 2.5}/>
          </g>
        ))}
        <path d={poly([P(0, 0), P(1, 0), P(1, 1), P(0, 1)])} fill={alpha(C.violet, 0.4)}/>
        {eig.map((g, k) => (
          <path key={k} d={`M${O[0] - U * 9 * g.v[0]},${O[1] + U * 9 * g.v[1]} L${O[0] + U * 9 * g.v[0]},${O[1] - U * 9 * g.v[1]}`}
                stroke={C.hot} strokeWidth={3} strokeDasharray="10 8" opacity={clamp((T.t - 20) / 10) * 0.9}/>
        ))}
      </g>
      {arrow(1, 0, C.accent, "î")}
      {arrow(0, 1, C.cool, "ĵ")}
      <g transform={vertical ? `translate(${B.x0 + B.W * 0.04},${B.y0 + B.H * 0.74})` : `translate(${B.x0 + B.W * 0.76},${B.y0 + B.H * 0.12})`}>
        {e.show && <Txt x={0} y={0} size={fs * 1.05} color={C.text} anchor="start" mono>{`[ ${fmt(m[0])}  ${fmt(m[1])} ]`}</Txt>}
        {e.show && <Txt x={0} y={fs * 1.3} size={fs * 1.05} color={C.text} anchor="start" mono>{`[ ${fmt(m[2])}  ${fmt(m[3])} ]`}</Txt>}
        <Txt x={0} y={fs * 3} size={fs * 0.8} color={C.violet} anchor="start">{`area × ${fmt(a * d - b * c)}`}</Txt>
        {det < 0 && u >= 1 && <Txt x={0} y={fs * 4.2} size={fs * 0.7} color={C.muted} anchor="start" weight={600}>flipped over</Txt>}
        {eig.length > 0 && <Txt x={0} y={fs * 5.4} size={fs * 0.7} color={C.hot} anchor="start" weight={700}>dashed: lines that only stretch</Txt>}
      </g>
    </g>
  );
};

// =================================================================================================================
// sieve: Eratosthenes; each prime in turn crosses out its multiples, what is left is prime
// =================================================================================================================
export const Sieve = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), N = e.n || 100;
  const plan = cached(`sieve${N}`, () => {
    const struck = new Map(), steps = [], primes = [];
    for (let p = 2; p * p <= N; p++) {
      if (struck.has(p)) continue;
      steps.push({p, kill: null});
      for (let q = p * p; q <= N; q += p) if (!struck.has(q)) { struck.set(q, p); steps.push({p, kill: q}); }
    }
    for (let q = 2; q <= N; q++) if (!struck.has(q)) primes.push(q);
    return {steps, struck, primes};
  });
  const cols = N <= 60 ? 10 : N <= 120 ? (vertical ? 10 : 15) : 20, rows = Math.ceil(N / cols);
  const cw = vertical ? Math.min((B.W * 0.98) / cols, (B.H * 0.8) / rows) : Math.min((B.W * 0.78) / cols, (B.H * 0.92) / rows);
  const gx = vertical ? B.cx - (cw * cols) / 2 : B.x0 + B.W * 0.02, gy = vertical ? B.y0 : B.y0 + (B.H - cw * rows) / 2;
  const avail = Math.max(40, (end - (e.at ?? 0)) * 0.75 - 20), done = Math.floor(clamp((T.t - 16) / avail) * plan.steps.length);
  const killedAt = new Map(), active = new Set();
  plan.steps.slice(0, done).forEach((s, k) => { if (s.kill) killedAt.set(s.kill, s.p); else active.add(s.p); });
  const cur = done > 0 ? plan.steps[Math.min(done, plan.steps.length) - 1].p : 0, finished = done >= plan.steps.length;
  const PCOL = {2: C.cool, 3: C.violet, 5: C.hot, 7: "#3ccf6e", 11: "#ff8c3a", 13: "#e07a5f"};
  const fs = cw * 0.38;
  return (
    <g opacity={clamp(T.t / 10)}>
      {Array.from({length: N}, (_, k) => {
        const v = k + 1, x = gx + (k % cols) * cw, y = gy + Math.floor(k / cols) * cw, by = killedAt.get(v);
        const prime = v > 1 && !plan.struck.has(v), lit = prime && (active.has(v) || finished || (v * v > N && done > 0 && finished));
        const col = by ? PCOL[by] || C.muted : lit ? C.accent : alpha(C.text, 0.85);
        return (
          <g key={v} opacity={pop(T.t - 4 - k * 0.08)}>
            <rect x={x + 2} y={y + 2} width={cw - 4} height={cw - 4} rx={6} fill={lit ? alpha(C.accent, 0.25) : by ? alpha(col, 0.12) : alpha(C.text, 0.05)}
                  stroke={v === cur && !finished ? C.text : "none"} strokeWidth={3} style={lit ? {filter: glowF(C.accent, 0.4)} : undefined}/>
            <text x={x + cw / 2} y={y + cw / 2} fontSize={fs} fontFamily={FONT.body} fontWeight={800} textAnchor="middle" dominantBaseline="central"
                  fill={col} opacity={by ? 0.55 : v === 1 ? 0.35 : 1}>{v}</text>
            {by && <path d={`M${x + cw * 0.22},${y + cw * 0.78} L${x + cw * 0.78},${y + cw * 0.22}`} stroke={col} strokeWidth={3}/>}
          </g>
        );
      })}
      <g transform={vertical ? `translate(${gx},${gy + rows * cw + B.fs * 0.8})` : `translate(${gx + cols * cw + B.W * 0.03},${B.y0 + B.H * 0.2})`}>
        {cur > 0 && !finished && <Txt x={0} y={0} size={B.fs * 0.75} color={PCOL[cur] || C.text} anchor="start">{`crossing out multiples of ${cur}`}</Txt>}
        {finished && <Txt x={0} y={0} size={B.fs * 0.8} color={C.accent} anchor="start">{`${plan.primes.length} primes up to ${N}`}</Txt>}
        {finished && <Txt x={0} y={B.fs * 1.2} size={B.fs * 0.6} color={C.muted} anchor="start" weight={600}>{`sieving stopped at √${N}`}</Txt>}
      </g>
    </g>
  );
};

export const MATHS2 = {proof: Proof, unitcircle: UnitCircle, calculus: Calculus, epicycles: Epicycles, transform: Transform, sieve: Sieve};
