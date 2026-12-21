// Patterns that come out of simple rules, computed: the Mandelbrot set zoomed thousands of times, the Koch snowflake
// (perimeter without end around a finite area), the chaos game drawing Sierpinski's triangle, Fibonacci squares
// curling into the golden spiral as their ratio closes on phi, and Pascal's triangle, whose odd numbers make
// Sierpinski's triangle again. Every one is a pure function of the frame (random choices are seeded).
import {React, box, clamp, ease, lerp, pop, timing, Txt, C, FONT, alpha, glowF, rng, Para} from "./kit";

const memo = new Map();
const cached = (key, make) => {
  if (!memo.has(key)) memo.set(key, make());
  return memo.get(key);
};
const hex = (h) => [1, 3, 5].map((i) => parseInt(String(h).slice(i, i + 2), 16) || 0);
const mix = (a, b, t) => `rgb(${hex(a).map((v, i) => Math.round(lerp(v, hex(b)[i], t))).join(",")})`;

// =================================================================================================================
// fractal: mandelbrot (a zoom into the seahorse valley; z -> z² + c coloured by how fast it escapes) |
// koch (each side's middle third pushed out, step by step) | sierpinski (the chaos game)
// =================================================================================================================
const Mandelbrot = ({B, T, end, e, fs}) => {
  const p = ease(clamp((T.t - 10) / Math.max(60, (end - (e.at ?? 0)) * 0.85))), width = 3.2 * Math.pow(10, -4 * p);
  const cols = 240, rows = Math.round((cols * B.H) / B.W), cell = B.W / cols, iters = Math.round(80 + 900 * p);
  const cx = -0.743643887037151, cy = 0.13182590420533, h = (width * rows) / cols;
  const pal = [C.violet, C.cool, C.accent, C.text, C.hot, C.violet];
  const bands = 24, paths = Array.from({length: bands}, () => []), inside = [], NU = new Float64Array(rows * cols);
  let lo = Infinity;
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    const x0 = cx - width / 2 + (width * (c + 0.5)) / cols, y0 = cy + h / 2 - (h * (r + 0.5)) / rows;
    let x = 0, y = 0, n = 0;
    while (n < iters && x * x + y * y < 16) { const t = x * x - y * y + x0; y = 2 * x * y + y0; x = t; n++; }
    const nu = n >= iters ? -1 : Math.max(1, n + 1 - Math.log2(Math.max(1e-9, Math.log2(Math.sqrt(x * x + y * y)))));
    NU[r * cols + c] = nu;
    if (nu > 0) lo = Math.min(lo, nu);
  }
  // colour on a log scale stretched from the fastest escape in view to the slowest possible: smooth bands, no cycling
  const span = Math.log(iters / Math.min(lo, iters - 1));
  for (let r = 0; r < rows; r++) {
    let run = null;
    const flush = () => { if (run) (run.b < 0 ? inside : paths[run.b]).push(`M${B.x0 + run.c0 * cell},${B.y0 + r * cell}h${(run.c1 - run.c0 + 1) * cell}v${cell}h${-(run.c1 - run.c0 + 1) * cell}z`); };
    for (let c = 0; c < cols; c++) {
      const nu = NU[r * cols + c], bb = nu < 0 ? -1 : clamp(Math.floor((Math.log(nu / lo) / span) * bands * 1.6), 0, bands - 1);
      if (run && run.b === bb) run.c1 = c; else { flush(); run = {b: bb, c0: c, c1: c}; }
    }
    flush();
  }
  const zoom = 3.2 / width;
  return (
    <g>
      {paths.map((d, k) => (d.length ? <path key={k} d={d.join("")} fill={mix(pal[Math.floor((k / bands) * 5)], pal[Math.floor((k / bands) * 5) + 1], ((k / bands) * 5) % 1)}/> : null))}
      {inside.length > 0 && <path d={inside.join("")} fill="#05060a"/>}
      <Txt x={B.x0 + 16} y={B.y0 + fs * 0.9} size={fs} color={C.text} anchor="start">{`zoomed ×${zoom < 10 ? zoom.toFixed(1) : Math.round(zoom).toLocaleString("en-US")}`}</Txt>
      <Txt x={B.x0 + 16} y={B.y0 + fs * 2.2} size={fs * 0.75} color={C.text} anchor="start" weight={600}>the same rule all the way down: z → z² + c</Txt>
    </g>
  );
};
const koch = (n) => cached(`koch${n}`, () => {
  let pts = [[0, 0], [1, 0], [0.5, -Math.sqrt(3) / 2]].map(([x, y]) => [x, -y]);
  pts = [...pts, pts[0]];
  for (let k = 0; k < n; k++) {
    const out = [];
    for (let i = 0; i < pts.length - 1; i++) {
      const [ax, ay] = pts[i], [bx, by] = pts[i + 1], dx = (bx - ax) / 3, dy = (by - ay) / 3;
      const p1 = [ax + dx, ay + dy], p2 = [ax + 2 * dx, ay + 2 * dy], s = Math.sqrt(3) / 2;
      out.push([ax, ay], p1, [p1[0] + dx * 0.5 + dy * s, p1[1] + dy * 0.5 - dx * s], p2);
    }
    out.push(pts[pts.length - 1]);
    pts = out;
  }
  return pts;
});
const Koch = ({B, T, end, e, fs, vertical}) => {
  const n = Math.min(5, Math.floor(clamp((T.t - 10) / Math.max(60, (end - (e.at ?? 0)) * 0.8)) * 6));
  const pts = koch(n), S = vertical ? Math.min(B.W * 0.8, (B.H * 0.6) / 1.16) : Math.min(B.W * 0.55, (B.H * 0.95) / 1.16);
  const ox = vertical ? B.cx - S / 2 : B.x0 + B.W * 0.06, oy = B.y0 + (vertical ? S * 0.3 : B.H * 0.24);
  return (
    <g>
      <path d={`M${pts.map(([x, y]) => `${ox + x * S},${oy + y * S}`).join("L")}Z`} fill={alpha(C.cool, 0.18)} stroke={C.cool} strokeWidth={2.5} style={{filter: glowF(C.cool, 0.4)}}/>
      <g transform={`translate(${vertical ? B.x0 + B.W * 0.04 : B.x0 + B.W * 0.66},${vertical ? oy + S * 1.05 : B.y0 + B.H * 0.25})`}>
        <Txt x={0} y={0} size={fs * 1.1} color={C.text} anchor="start">{`step ${n}`}</Txt>
        <Txt x={0} y={fs * 1.5} size={fs * 0.8} color={C.accent} anchor="start">{`edge: ×${(4 / 3) ** n < 10 ? ((4 / 3) ** n).toFixed(2) : Math.round((4 / 3) ** n)} longer`}</Txt>
        <Txt x={0} y={fs * 2.7} size={fs * 0.8} color={C.cool} anchor="start">{`area: ×${(1 + (3 / 5) * (1 - (4 / 9) ** n)).toFixed(3)}`}</Txt>
        <Para x={vertical ? B.W * 0.46 : B.W * 0.15} y={fs * 4.4} size={fs * 0.68} color={C.muted} weight={600} maxW={B.W * (vertical ? 0.9 : 0.32)}>{"forever: the edge grows without end, the area never passes 1.6 times the triangle"}</Para>
      </g>
    </g>
  );
};
const Sierpinski = ({B, T, end, e, fs, vertical}) => {
  const S = vertical ? Math.min(B.W * 0.9, (B.H * 0.62) / 0.87) : Math.min(B.W * 0.6, (B.H * 0.92) / 0.87), cx = vertical ? B.cx : B.x0 + B.W * 0.36, top = B.y0 + B.H * 0.04;
  const V = [[cx, top], [cx - S / 2, top + S * 0.87], [cx + S / 2, top + S * 0.87]];
  const pts = cached(`chaos${S}${cx}${top}`, () => {
    const r = rng(41), out = [];
    let p = [V[1][0] + S * 0.2, V[1][1] - S * 0.1];
    for (let k = 0; k < 14000; k++) { const v = V[Math.floor(r() * 3)]; p = [(p[0] + v[0]) / 2, (p[1] + v[1]) / 2]; out.push(p); }
    return out;
  });
  const q = clamp((T.t - 12) / Math.max(60, (end - (e.at ?? 0)) * 0.8)), n = Math.max(1, Math.floor(q * q * q * 14000));
  const dot = Math.max(1.6, S / 260), d = pts.slice(0, n).map(([x, y]) => `M${x.toFixed(1)},${y.toFixed(1)}h${dot}v${dot}h${-dot}z`).join("");
  const last = pts[n - 1], prev = n > 1 ? pts[n - 2] : null;
  return (
    <g>
      {V.map(([x, y], k) => <circle key={k} cx={x} cy={y} r={10} fill={C.accent}/>)}
      <path d={d} fill={C.cool}/>
      {n < 60 && prev && <path d={`M${prev[0]},${prev[1]} L${last[0]},${last[1]}`} stroke={C.accent} strokeWidth={3} strokeDasharray="6 5"/>}
      <circle cx={last[0]} cy={last[1]} r={8} fill={C.accent} style={{filter: glowF(C.accent, 1)}}/>
      <g transform={`translate(${vertical ? B.x0 + B.W * 0.04 : B.x0 + B.W * 0.72},${vertical ? top + S * 0.87 + fs * 1.6 : B.y0 + B.H * 0.3})`}>
        <Txt x={0} y={0} size={fs * 1.1} color={C.text} anchor="start">{`${n.toLocaleString("en-US")} jumps`}</Txt>
        <Para x={vertical ? B.W * 0.46 : B.W * 0.12} y={fs * 1.6} size={fs * 0.72} color={C.muted} weight={600} maxW={B.W * (vertical ? 0.9 : 0.26)}>{"rule: pick a corner at random, jump halfway to it, mark the spot"}</Para>
      </g>
    </g>
  );
};
export const Fractal = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), fs = B.fs * 0.72, kind = e.kind || "mandelbrot";
  const P = kind === "koch" ? Koch : kind === "sierpinski" ? Sierpinski : Mandelbrot;
  return <g opacity={clamp(T.t / 10)}><P B={B} T={T} end={end} e={e} fs={fs} vertical={vertical}/></g>;
};

// =================================================================================================================
// golden: Fibonacci squares, each the two before added, curling outwards; quarter circles through them make the
// golden spiral, and the ratio of neighbours closes on phi = 1.618...
// =================================================================================================================
const fibLayout = cached("fib", () => {
  const F = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55], dirs = ["down", "right", "up", "left"], sq = [];
  let bb = [0, 0, 1, 1];
  sq.push({x: 0, y: 0, s: 1, d: "down"});
  for (let k = 1; k < F.length; k++) {
    const s = F[k], d = dirs[k % 4];
    const at = d === "right" ? [bb[2], bb[1]] : d === "up" ? [bb[0], bb[1] - s] : d === "left" ? [bb[0] - s, bb[1]] : [bb[0], bb[3]];
    sq.push({x: at[0], y: at[1], s, d});
    bb = [Math.min(bb[0], at[0]), Math.min(bb[1], at[1]), Math.max(bb[2], at[0] + s), Math.max(bb[3], at[1] + s)];
  }
  // each square's quarter circle: centre corner and the corners it runs between (they join square to square)
  const corner = ({x, y, s}, c) => ({TL: [x, y], TR: [x + s, y], BL: [x, y + s], BR: [x + s, y + s]})[c];
  const ARC = {right: ["TL", "BL", "TR"], up: ["BL", "BR", "TL"], left: ["BR", "TR", "BL"], down: ["TR", "TL", "BR"]};
  sq.forEach((q) => {
    const [c, a, b] = ARC[q.d].map((k) => corner(q, k)), a0 = Math.atan2(a[1] - c[1], a[0] - c[0]);
    let a1 = Math.atan2(b[1] - c[1], b[0] - c[0]) - a0;
    while (a1 > Math.PI) a1 -= 2 * Math.PI;
    while (a1 < -Math.PI) a1 += 2 * Math.PI;
    q.arc = Array.from({length: 17}, (_, k) => [c[0] + q.s * Math.cos(a0 + (a1 * k) / 16), c[1] + q.s * Math.sin(a0 + (a1 * k) / 16)]);
  });
  return {sq, bb, F};
});
export const Golden = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), fs = B.fs * 0.72, n = clamp(Math.round(e.terms || 10), 5, 10);
  const {sq: all, F} = fibLayout, sq = all.slice(0, n), bb = sq.reduce((b, q) => [Math.min(b[0], q.x), Math.min(b[1], q.y), Math.max(b[2], q.x + q.s), Math.max(b[3], q.y + q.s)], [0, 0, 1, 1]);
  const per = Math.max(8, (end - (e.at ?? 0) - 50) / sq.length), shown = clamp(Math.floor((T.t - 8) / per) + 1, 0, sq.length);
  const room = vertical ? [B.W * 0.96, B.H * 0.62] : [B.W * 0.62, B.H * 0.96];
  const S = Math.min(room[0] / (bb[2] - bb[0]), room[1] / (bb[3] - bb[1])), ox = B.x0 + (vertical ? (B.W - (bb[2] - bb[0]) * S) / 2 : B.W * 0.02) - bb[0] * S, oy = B.y0 - bb[1] * S;
  const P = ([x, y]) => [ox + x * S, oy + y * S];
  const cols = [C.cool, C.violet, C.accent, C.hot];
  const tx = vertical ? B.x0 + B.W * 0.04 : B.x0 + B.W * 0.7, ty = vertical ? B.y0 + B.H * 0.68 : B.y0 + B.H * 0.1;
  return (
    <g opacity={clamp(T.t / 10)}>
      {sq.slice(0, shown).map((q, k) => {
        const [x, y] = P([q.x, q.y]), w = q.s * S, u = ease(clamp((T.t - 8 - k * per) / 12));
        return (
          <g key={k} opacity={u}>
            <rect x={x} y={y} width={w} height={w} fill={alpha(cols[k % 4], 0.16)} stroke={alpha(cols[k % 4], 0.8)} strokeWidth={2}/>
            {w > 40 && <Txt x={x + w / 2} y={y + w / 2} size={Math.min(fs * 1.4, w * 0.3)} color={alpha(C.text, 0.85)} halo={false}>{String(q.s)}</Txt>}
            <path d={`M${q.arc.slice(0, Math.max(2, Math.round(u * 17))).map((p) => P(p).join(",")).join("L")}`} fill="none" stroke={C.accent} strokeWidth={4}/>
          </g>
        );
      })}
      <g transform={`translate(${tx},${ty})`}>
        {F.slice(1, shown).map((f, k) => (
          <Txt key={k} x={vertical ? (k % 2) * B.W * 0.48 : 0} y={(vertical ? Math.floor(k / 2) : k) * fs * 1.15} size={fs * 0.75} color={k === shown - 2 ? C.accent : C.muted} anchor="start" weight={700}>
            {`${F[k + 2] ?? "…"} ÷ ${f} = ${F[k + 2] ? (F[k + 2] / f).toFixed(4) : ""}`}</Txt>
        )).slice(0, sq.length - 2)}
        <Txt x={0} y={(vertical ? Math.ceil((n - 2) / 2) + 0.6 : n - 1) * fs * 1.15} size={fs} color={C.accent} anchor="start" op={clamp((shown - sq.length + 1) * 1)}>φ = 1.6180…</Txt>
      </g>
    </g>
  );
};

// =================================================================================================================
// pascal: each number the sum of the two above; the odd ones coloured, and Sierpinski's triangle appears
// =================================================================================================================
export const Pascal = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), R = clamp(Math.round(e.rows || 16), 5, 64), fs = B.fs * 0.7;
  const shown = clamp(Math.floor((T.t - 8) / Math.max(1.5, (end - (e.at ?? 0) - 50) / R)) + 1, 0, R);
  const cw = Math.min(B.W * 0.94 / R, (B.H * 0.84) / (R * 0.87)), ch = cw * 0.87, top = B.y0 + cw * 0.5;
  const val = cached(`pas${R}`, () => {
    const rows = [[1]];
    for (let r = 1; r < R; r++) rows.push(Array.from({length: r + 1}, (_, k) => (k === 0 || k === r ? 1 : rows[r - 1][k - 1] + rows[r - 1][k])));
    return rows;
  });
  return (
    <g opacity={clamp(T.t / 10)}>
      {Array.from({length: shown}, (_, r) => Array.from({length: r + 1}, (_, k) => {
        const odd = (k & (r - k)) === 0, x = B.cx + (k - r / 2) * cw, y = top + r * ch, v = val[r][k];
        const size = Math.min(fs, (cw * 0.9) / (String(val[r][r >> 1]).length * 0.72)) * 0.85;   // the row's widest number sets it: all or none
        return (
          <g key={`${r}.${k}`} opacity={pop(T.t - 8 - r * Math.max(1.5, (end - (e.at ?? 0) - 50) / R) - k * 0.3)}>
            <circle cx={x} cy={y} r={cw * 0.46} fill={odd ? alpha(C.accent, 0.85) : alpha(C.text, 0.08)}/>
            {size >= 24 && v < 1e15 && <text x={x} y={y + 1} fontSize={size} fontFamily={FONT.body} fontWeight={800} textAnchor="middle" dominantBaseline="central" fill={odd ? "#111" : C.muted}>{v}</text>}
          </g>
        );
      }))}
      <Para x={B.cx} y={B.y1 - fs * 0.4} size={fs * 0.8} color={C.text} maxW={B.W * 0.96} op={clamp((shown - 6) / 4)}>
        {R >= 16 ? "each number is the two above added; colour the odd ones and Sierpinski's triangle appears" : "each number is the two above it added together"}</Para>
    </g>
  );
};

export const MATHS3 = {fractal: Fractal, golden: Golden, pascal: Pascal};
