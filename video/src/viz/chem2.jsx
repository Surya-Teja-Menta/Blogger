// Chemistry from the real data and the real rules (blogwriter/chem.py computes them): the periodic table with each element in
// its true place, atoms with their real electron shells (exceptions like copper included), hydrogen orbitals sampled from
// the actual wavefunctions, equations balanced exactly with every atom carried across, a titration curve solved from the
// acid's real constant, bonds formed by the electrons each atom really has, molecules in their true 3D shape (RDKit's force
// field) and a reaction's energy hill. Pure functions of the frame: seeded and cached, every render of a frame is identical.
import {React, box, clamp, ease, lerp, pal, pop, timing, Txt, C, FONT, alpha, glowF, smoothPath, Para} from "./kit";

const tint = (c, a) => (c[0] === "#" ? alpha(c, a) : c.replace("hsl(", "hsla(").replace(")", `, ${a})`));     // hex or hsl

const mulberry = (seed) => {
  let a = (seed >>> 0) || 1;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};
const memo = new Map();
const cached = (key, make) => {
  if (!memo.has(key)) memo.set(key, make());
  return memo.get(key);
};
const SUP = {0: "⁰", 1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶", 7: "⁷", 8: "⁸", 9: "⁹", "+": "⁺", "-": "⁻"};
const SUB = {0: "₀", 1: "₁", 2: "₂", 3: "₃", 4: "₄", 5: "₅", 6: "₆", 7: "₇", 8: "₈", 9: "₉"};
const sup = (s) => String(s).split("").map((c) => SUP[c] || c).join("");
const subs = (f) => String(f).replace(/\d/g, (d) => SUB[d]);
// element colours (the chemists' CPK convention, lifted for a dark screen)
const CPK = {H: "#f2f2f2", C: "#9aa0aa", N: "#5b86ff", O: "#ff6a5f", S: "#f0c040", Cl: "#46d160", P: "#ff9a3c", F: "#8ad66a", Br: "#c0504d",
  I: "#a259d9", Na: "#b57cff", K: "#9b5de5", Ca: "#7fd88a", Mg: "#8affb0", Fe: "#e07b39", Cu: "#e0a060", Al: "#c8b8b8", Zn: "#8c96c8",
  Li: "#cc80ff", He: "#d9ffff", Ne: "#b3e3f5", Ar: "#80d1e3", Si: "#f0c8a0", B: "#ffb5b5", Ag: "#d0d0e0", Au: "#ffd123"};
const cpk = (s) => CPK[s] || "#c0a0ff";
const RADIUS = {H: 0.55};

// =================================================================================================================
// periodic: the whole table, tiles arriving in order of atomic number, coloured by kind or by a real trend
// =================================================================================================================
const KINDS = ["alkali metal", "alkaline earth", "transition metal", "post-transition metal", "metalloid", "nonmetal", "halogen", "noble gas", "lanthanide", "actinide"];
const KIND_COL = ["#ff6b6b", "#ffa94d", "#ffd43b", "#a9e34b", "#63e6be", "#4dabf7", "#748ffc", "#da77f2", "#f783ac", "#e599f7"];
export const Periodic = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical, true), T = timing(e, frame, end), tab = e.table || [];
  const cols = 18, rows = 9.5, s = Math.min(B.W / (cols + 0.4), (B.H - B.fs * 1.8) / rows), x0 = B.cx - (cols * s) / 2, y0 = B.y0 + B.fs * 0.2;
  const focus = new Set(e.focus || []), any = focus.size > 0 || e.group > 0 || e.period > 0;
  const lit = (el, k) => focus.has(el[0]) || (e.group > 0 && el[3] === e.group) || (e.period > 0 && el[2] === e.period && el[3] > 0);
  const rank = (i) => { const v = tab.map((t) => t[i]).sort((a, b) => a - b); return (x) => v.indexOf(x) / Math.max(1, v.length - 1); };
  const rR = rank(6), rM = rank(5);
  let lan = 0, act = 0;
  const spot = tab.map((el) => {
    if (el[3] > 0) return [el[3] - 1, el[2] - 1];
    return el[2] === 6 ? [2 + lan++, 7.5] : [2 + act++, 8.5];
  });
  const colour = (el) => (e.color_by === "radius" ? `hsl(${Math.round(220 - 215 * rR(el[6]))}, 80%, 58%)`
    : e.color_by === "mass" ? `hsl(${Math.round(220 - 215 * rM(el[5]))}, 75%, 58%)` : KIND_COL[Math.max(0, KINDS.indexOf(el[4]))]);
  const reveal = (k) => clamp((T.t - 6 - k * 0.42) / 8), focusP = clamp((T.k + 6) / 18);
  return (
    <g opacity={clamp(T.t / 8)}>
      {tab.map((el, k) => {
        const [c, r] = spot[k], x = x0 + c * s, y = y0 + r * s, on = lit(el, k), p = reveal(k), col = colour(el);
        const dim = any && !on ? 1 - 0.7 * focusP : 1, grow = on ? 1 + 0.12 * focusP : 1;
        return (
          <g key={k} opacity={p * dim} transform={`translate(${x + s / 2},${y + s / 2}) scale(${(0.6 + 0.4 * p) * grow})`}>
            <rect x={-s * 0.46} y={-s * 0.46} width={s * 0.92} height={s * 0.92} rx={s * 0.12} fill={tint(col, on ? 0.9 : 0.28)} stroke={col} strokeWidth={on ? 3 : 1.5}
                  style={{filter: on && focusP > 0.5 ? glowF(col, focusP) : undefined}}/>
            <text x={0} y={s * 0.06} fontSize={s * 0.4} fontWeight={800} textAnchor="middle" dominantBaseline="central" fill={on ? C.bg : C.text} fontFamily={FONT.body}>{el[0]}</text>
            <text x={-s * 0.36} y={-s * 0.3} fontSize={s * 0.17} fontWeight={600} fill={on ? C.bg : alpha(C.text, 0.7)} dominantBaseline="central" fontFamily={FONT.body}>{k + 1}</text>
          </g>
        );
      })}
      {e.color_by === "kind" && !any && KINDS.map((kn, q) => (
        <g key={kn} opacity={clamp((T.t - 70 - q * 2) / 10)}>
          <rect x={x0 + (2.3 + (q % 4) * 2.45) * s} y={y0 + (0.15 + Math.floor(q / 4) * 0.62) * s} width={s * 0.36} height={s * 0.36} rx={4} fill={KIND_COL[q]}/>
          <text x={x0 + (2.8 + (q % 4) * 2.45) * s} y={y0 + (0.33 + Math.floor(q / 4) * 0.62) * s} fontSize={Math.max(15, s * 0.3)} fill={alpha(C.text, 0.85)} dominantBaseline="central" fontFamily={FONT.body}>{kn}</text>
        </g>
      ))}
      <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - B.fs * 0.3} size={B.fs * 0.72} color={C.muted}>
        {e.color_by === "radius" ? "atoms grow down a column and shrink across a row (blue small, red large)" : e.color_by === "mass" ? "heavier atoms further down the table"
          : e.group > 0 ? `group ${e.group}: one column, the same outer electrons, so they behave alike` : e.period > 0 ? `period ${e.period}: one row, filling the same outer shell`
          : focus.size ? [...focus].map((sy) => (tab.find((t) => t[0] === sy) || [sy, sy])[1]).join(" · ") : "every element in order of its protons; columns share their chemistry"}
      </Para>
    </g>
  );
};

// =================================================================================================================
// atom: the Bohr picture with the real shell filling, electrons arriving one by one, and the configuration written out
// =================================================================================================================
export const Atom = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), el = e.el || {shells: [1], sym: "H", name: "hydrogen", z: 1, config: [["1s", 1]]};
  const sh = el.shells, n = sh.length, R = Math.min(B.W * (vertical ? 0.44 : 0.3), (B.H - B.fs * (vertical ? 7.8 : 3.2)) / 2), cx = vertical ? B.cx : B.x0 + B.W * 0.34, cy = B.y0 + B.fs * 0.4 + R;
  const ring = (k) => R * (0.28 + (0.72 * (k + 1)) / n), total = el.z, t = Math.max(0, T.t - 10);
  const arrived = Math.min(total, Math.floor(t / Math.max(0.8, 60 / total)));          // electrons placed so far
  let seen = 0;
  const outer = n - 1;
  return (
    <g opacity={clamp(T.t / 8)}>
      <circle cx={cx} cy={cy} r={R * 0.2} fill={alpha(C.hot, 0.25)} style={{filter: `blur(${R * 0.06}px)`}}/>
      {Array.from({length: Math.min(24, el.z * 2)}, (_, q) => {                     // a nucleus: protons and neutrons, packed
        const a = q * 2.4, rr = R * 0.12 * Math.sqrt(q / Math.min(24, el.z * 2));
        return <circle key={q} cx={cx + rr * Math.cos(a)} cy={cy + rr * Math.sin(a)} r={R * 0.045} fill={q % 2 ? C.hot : alpha(C.text, 0.85)}/>;
      })}
      {sh.map((cnt, k) => {
        const r = ring(k), first = seen, spin = (k % 2 ? -1 : 1) * (0.012 / (k + 1)) * t;
        seen += cnt;
        const hot = k === outer && T.k > 0;
        return (
          <g key={k}>
            <circle cx={cx} cy={cy} r={r} fill="none" stroke={hot ? C.accent : alpha(C.muted, 0.5)} strokeWidth={hot ? 3.5 : 2} strokeDasharray={hot ? undefined : "6 8"}/>
            {Array.from({length: cnt}, (_, q) => {
              const on = first + q < arrived, a = (2 * Math.PI * q) / cnt + spin + k;
              return on ? <circle key={q} cx={cx + r * Math.cos(a)} cy={cy + r * Math.sin(a)} r={Math.max(5, R * 0.035)} fill={hot ? C.accent : C.cool}
                                  style={{filter: glowF(hot ? C.accent : C.cool, 0.5)}}/> : null;
            })}
          </g>
        );
      })}
      <Txt x={cx} y={cy} size={R * 0.16} color={C.text}>{el.sym}</Txt>
      <g transform={`translate(${vertical ? B.cx : B.x0 + B.W * 0.78},${vertical ? cy + R + B.fs * 1.4 : cy - R * 0.4})`}>
        <Txt x={0} y={0} size={B.fs * 1.1} color={C.text}>{el.name}</Txt>
        <Txt x={0} y={B.fs * 1.3} size={B.fs * 0.75} color={C.muted}>{`${el.z} protons · ${el.z} electrons`}</Txt>
        <Txt x={0} y={B.fs * 2.6} size={B.fs * 0.95} color={C.accent}>{sh.join(" · ")}</Txt>
        <Txt x={0} y={B.fs * 3.6} size={B.fs * 0.55} color={C.muted}>electrons per shell</Txt>
      </g>
      <Para maxW={B.W * 0.96} x={B.cx} y={vertical ? cy + R + B.fs * 6.4 : B.y1 - B.fs * 0.3} size={B.fs * (el.config.length > 8 ? 0.55 : 0.75)} color={C.muted}>
        {el.config.map(([s, k]) => `${s}${sup(k)}`).join(" ")}
      </Para>
    </g>
  );
};

// =================================================================================================================
// orbital: where a hydrogen electron is found, sampled point by point from |psi|^2 (a slice through the nucleus);
// the two colours are the wavefunction's sign (its phase)
// =================================================================================================================
const RADIAL = {"1s": (r) => Math.exp(-r), "2s": (r) => (2 - r) * Math.exp(-r / 2), "2p": (r) => r * Math.exp(-r / 2),
  "3s": (r) => (27 - 18 * r + 2 * r * r) * Math.exp(-r / 3), "3p": (r) => r * (6 - r) * Math.exp(-r / 3), "3d": (r) => r * r * Math.exp(-r / 3)};
const ANGULAR = {s: () => 1, p: (c) => c, d: (c) => 3 * c * c - 1};
export const ORBITALS = Object.keys(RADIAL);
const cloud = (name, n, seed) => {
  const R = RADIAL[name], A = ANGULAR[name[1]], ext = {1: 5, 2: 13, 3: 24}[name[0]], rnd = mulberry(seed);
  const psi = (x, z) => { const r = Math.hypot(x, z); return R(r) * A(r ? z / r : 1); };
  let max = 0;
  for (let i = 0; i < 4000; i++) { const x = (rnd() * 2 - 1) * ext, z = (rnd() * 2 - 1) * ext; max = Math.max(max, psi(x, z) ** 2); }
  const pts = [];
  for (let i = 0; pts.length < n && i < n * 400; i++) {
    const x = (rnd() * 2 - 1) * ext, z = (rnd() * 2 - 1) * ext, v = psi(x, z);
    if (rnd() * max < v * v) pts.push([x / ext, z / ext, v > 0 ? 1 : 0]);
  }
  return pts;
};
export const Orbital = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), list = (e.orbitals || ["1s"]).slice(0, 3), k = list.length;
  const cell = vertical ? Math.min(B.W * 0.86, (B.H - B.fs * 2) / k - B.fs * 1.5) : Math.min((B.W / k) * 0.86, B.H - B.fs * 3);
  const N = 2400, shown = Math.floor(N * clamp((T.t - 8) / 90) ** 0.8);
  return (
    <g opacity={clamp(T.t / 8)}>
      {list.map((name, q) => {
        const pts = cached(`orb${name}`, () => cloud(name, N, 11 + q)), cx = vertical ? B.cx : B.x0 + (B.W / k) * (q + 0.5), cy = vertical ? B.y0 + (cell + B.fs * 1.5) * (q + 0.5) : B.y0 + cell / 2 + B.fs * 0.2;
        return (
          <g key={name}>
            <circle cx={cx} cy={cy} r={cell * 0.5} fill={alpha(C.panel, 0.35)}/>
            {pts.slice(0, shown).map(([x, z, sgn], i) => <circle key={i} cx={cx + x * cell * 0.48} cy={cy - z * cell * 0.48} r={Math.max(1.6, cell / 190)} fill={sgn ? pal(e, 0) : pal(e, 1)} opacity={0.75}/>)}
            <circle cx={cx} cy={cy} r={Math.max(4, cell / 70)} fill={C.hot}/>
            <Txt x={cx} y={cy + cell / 2 + B.fs * 0.8} size={B.fs * 0.95} color={C.text}>{name}</Txt>
          </g>
        );
      })}
      <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - B.fs * 0.2} size={B.fs * 0.7} color={C.muted}>each dot: one place the electron could be found; denser means more likely</Para>
    </g>
  );
};

// =================================================================================================================
// reaction: a balanced equation acted out; every atom of the reactants flies to its place in the products
// =================================================================================================================
const cluster = (atoms, r) => {             // a molecule as a little cluster: the first heavy atom in the middle
  const list = Object.entries(atoms).flatMap(([s, n]) => Array.from({length: n}, () => s));
  list.sort((a, b) => (a === "H") - (b === "H"));
  if (list.length === 1) return [[list[0], 0, 0]];
  if (list.length === 2) return [[list[0], -r * 0.8, 0], [list[1], r * 0.8, 0]];
  if (list.length === 3 && ["O", "S"].includes(list[0])) {          // two atoms on an oxygen or sulfur: bent, like water
    const a = (104.5 / 2) * Math.PI / 180;
    return [[list[0], 0, -r * 0.4], [list[1], -r * 1.6 * Math.sin(a), r * 1.6 * Math.cos(a) - r * 0.4], [list[2], r * 1.6 * Math.sin(a), r * 1.6 * Math.cos(a) - r * 0.4]];
  }
  const ring = r * Math.max(1.55, 0.36 * (list.length - 1) + 0.9);
  return list.map((s, k) => (k === 0 ? [s, 0, 0] : [s, ring * Math.cos((2 * Math.PI * (k - 1)) / (list.length - 1) - Math.PI / 2), ring * Math.sin((2 * Math.PI * (k - 1)) / (list.length - 1) - Math.PI / 2)]));
};
// a reaction too big to act out atom by atom: the balanced equation, then each element counted on both sides
const BigReaction = ({e, B, T}) => {
  const eq = e.eq, fs = B.fs, count = (side) => side.reduce((m, [c, , at]) => {
    Object.entries(at).forEach(([s, n]) => (m[s] = (m[s] || 0) + c * n));
    return m;
  }, {});
  const L = count(eq.left), R = count(eq.right), els = Object.keys(L), side = (s) => s.map(([c, f]) => `${c > 1 ? c + " " : ""}${subs(f)}`).join(" + ");
  const rows = els.length, rh = Math.min(fs * 1.5, (B.H * 0.55) / rows), top = B.y0 + B.H * 0.38;
  const max = Math.max(...els.map((s) => L[s])), bw = B.W * 0.3;
  return (
    <g opacity={clamp(T.t / 8)}>
      <Para x={B.cx} y={B.y0 + B.H * 0.14} size={fs} color={C.text} maxW={B.W * 0.96}>{`${side(eq.left)}  →  ${side(eq.right)}`}</Para>
      {els.map((s, k) => {
        const y = top + rh * (k + 0.5), u = ease(clamp((T.t - 20 - k * 8) / 25)), c = cpk(s);
        return (
          <g key={s}>
            <Txt x={B.cx} y={y} size={fs * 0.8} color={c}>{s}</Txt>
            <rect x={B.cx - fs * 1.2 - bw * (L[s] / max) * u} y={y - rh * 0.3} width={bw * (L[s] / max) * u} height={rh * 0.6} rx={rh * 0.15} fill={alpha(c === "#FFFFFF" ? "#dddddd" : c, 0.85)}/>
            <rect x={B.cx + fs * 1.2} y={y - rh * 0.3} width={bw * (R[s] / max) * u} height={rh * 0.6} rx={rh * 0.15} fill={alpha(c === "#FFFFFF" ? "#dddddd" : c, 0.85)}/>
            <Txt x={B.cx - fs * 1.2 - bw * (L[s] / max) * u - 10} y={y} size={fs * 0.7} color={C.muted} anchor="end" op={u}>{String(L[s])}</Txt>
            <Txt x={B.cx + fs * 1.2 + bw * (R[s] / max) * u + 10} y={y} size={fs * 0.7} color={C.muted} anchor="start" op={u}>{String(R[s])}</Txt>
          </g>
        );
      })}
      <Txt x={B.cx - fs * 1.2 - bw / 2} y={top - fs * 0.5} size={fs * 0.65} color={C.muted}>before</Txt>
      <Txt x={B.cx + fs * 1.2 + bw / 2} y={top - fs * 0.5} size={fs * 0.65} color={C.muted}>after</Txt>
    </g>
  );
};
export const Reaction = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), eq = e.eq;
  if (!eq) return null;
  if (e.big) return <BigReaction e={e} B={B} T={T}/>;
  const sides = [eq.left, eq.right], r = Math.min(B.fs * 0.8, B.W / 46);
  // molecules of each side placed in a block: copies stacked by coefficient
  const layout = (side, x0, x1) => {
    const mols = side.flatMap(([c, f, at], g) => Array.from({length: c}, (_, q) => ({f, at, g, q, c})));
    const groups = side.length, gw = (x1 - x0) / groups, out = [];
    side.forEach(([c, f, at], g) => {
      const n = Object.values(at).reduce((a, b) => a + b, 0), need = r * (n === 1 ? 2.6 : n === 2 ? 3.8 : 2 * (Math.max(1.55, 0.36 * (n - 1) + 0.9) + 1) + 0.8);
      // the grid that gives each copy the most room; atoms shrink rather than overlap when even that is tight
      const room = (k) => Math.min(gw / k, (B.H * 0.6) / Math.ceil(c / k));
      const cols = Array.from({length: c}, (_, k) => k + 1).reduce((a, k) => (room(k) > room(a) + 0.5 ? k : a), 1), rowsN = Math.ceil(c / cols);
      const sp = Math.min(need, room(cols)), shrink = sp / need;
      for (let q = 0; q < c; q++) {
        const col = q % cols, row = Math.floor(q / cols);
        const cx = x0 + gw * (g + 0.5) + (col - (cols - 1) / 2) * sp, cy = B.y0 + B.H * 0.42 + (row - (rowsN - 1) / 2) * sp;
        cluster(at, r * shrink).forEach(([s, dx, dy]) => out.push({s, x: cx + dx, y: cy + dy, g, q, k: shrink}));
      }
    });
    return {atoms: out, mols, gw};
  };
  const mid = B.cx, L = cached(`rxL${JSON.stringify(eq)}${rect}`, () => layout(sides[0], B.x0, mid - B.W * 0.06)), Rt = cached(`rxR${JSON.stringify(eq)}${rect}`, () => layout(sides[1], mid + B.W * 0.06, B.x1));
  // pair every reactant atom with a product atom of the same element, in order
  const pairs = cached(`rxP${JSON.stringify(eq)}${rect}`, () => {
    const pool = {};
    Rt.atoms.forEach((a, i) => (pool[a.s] = pool[a.s] || []).push(i));
    return L.atoms.map((a) => (pool[a.s] || []).shift());
  });
  const go = clamp((T.k + 10) / 50), done = go >= 1;
  const eqText = (side) => side.map(([c, f]) => `${c > 1 ? c + " " : ""}${subs(f)}`).join(" + ");
  const tally = Object.entries(L.atoms.reduce((m, a) => ({...m, [a.s]: (m[a.s] || 0) + 1}), {}));
  return (
    <g opacity={clamp(T.t / 8)}>
      <path d={`M${mid - B.W * 0.03},${B.y0 + B.H * 0.42} L${mid + B.W * 0.03},${B.y0 + B.H * 0.42}`} stroke={C.muted} strokeWidth={5}/>
      <path d={`M${mid + B.W * 0.03 - 14},${B.y0 + B.H * 0.42 - 12} L${mid + B.W * 0.03},${B.y0 + B.H * 0.42} L${mid + B.W * 0.03 - 14},${B.y0 + B.H * 0.42 + 12}`} fill="none" stroke={C.muted} strokeWidth={5}/>
      {L.atoms.map((a, i) => {
        const to = Rt.atoms[pairs[i]] || a, u = ease(clamp(go * 1.15 - (i / L.atoms.length) * 0.15)), arc = Math.sin(Math.PI * u) * B.H * 0.12 * ((i % 2) * 2 - 1);
        const x = lerp(a.x, to.x, u), y = lerp(a.y, to.y, u) - arc, c = cpk(a.s), rr = r * lerp(a.k, to.k, u) * (RADIUS[a.s] || 1);
        return (
          <g key={i} opacity={pop(T.t - 4 - i * 0.6)}>
            <circle cx={x} cy={y} r={rr} fill={c} stroke={alpha(C.bg, 0.8)} strokeWidth={2}/>
            {rr > 12 && <text x={x} y={y + 1} fontSize={rr * 0.9} fontWeight={800} fontFamily={FONT.body} textAnchor="middle" dominantBaseline="central" fill="#111">{a.s}</text>}
          </g>
        );
      })}
      <Txt x={B.cx} y={B.y0 + B.H * 0.78} size={B.fs * 0.95} color={C.text}>{`${eqText(eq.left)}  →  ${eqText(eq.right)}`}</Txt>
      <g opacity={done ? clamp((T.k - 40) / 15) : 0}>
        <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - B.fs * 0.3} size={B.fs * 0.68} color={C.muted}>{`every atom kept: ${tally.map(([s, n]) => `${n} ${s}`).join(", ")} on each side`}</Para>
      </g>
    </g>
  );
};

// =================================================================================================================
// titration: base dripped into an acid; the pH from the exact charge balance, the indicator's colour from that pH
// =================================================================================================================
const pHof = (strong, Ka, Vb) => {                // 25 mL of 0.1 M acid, 0.1 M NaOH added
  const Va = 25, Ca = 0.1, Cb = 0.1, V = Va + Vb, Ct = (Ca * Va) / V, Na = (Cb * Vb) / V, Kw = 1e-14;
  const f = (h) => h + Na - Kw / h - (strong ? Ct : (Ct * Ka) / (Ka + h));
  let lo = -14, hi = 0;
  for (let i = 0; i < 80; i++) { const m = (lo + hi) / 2; if (f(10 ** m) > 0) hi = m; else lo = m; }
  return -(lo + hi) / 2;
};
const INDICATOR = {
  phenolphthalein: (p) => `rgba(255, 60, 170, ${0.85 * clamp((p - 8.2) / 1.8)})`,
  "methyl orange": (p) => { const q = clamp((p - 3.1) / 1.3); return `rgb(${Math.round(lerp(230, 250, q))}, ${Math.round(lerp(50, 200, q))}, ${Math.round(lerp(40, 40, q))})`; },
  universal: (p) => `hsl(${Math.round(clamp((p - 1) / 13) * 280)}, 85%, 55%)`,
};
export const Titration = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), strong = e.acid === "strong", Ka = 10 ** -e.pka, ind = INDICATOR[e.indicator] || INDICATOR.universal;
  const curve = cached(`ti${strong}${e.pka}`, () => Array.from({length: 251}, (_, q) => [q * 0.2, pHof(strong, Ka, q * 0.2)]));
  const p = clamp((T.t - 12) / Math.max(80, end - (e.at ?? 0) - 40)), Vb = 50 * p, now = curve[Math.min(250, Math.round(Vb / 0.2))][1];
  const bx = vertical ? B.cx : B.x0 + B.W * 0.18, bw = Math.min(B.W * (vertical ? 0.3 : 0.2), B.H * 0.3), by = vertical ? B.y0 + B.H * 0.36 : B.y1 - B.fs * 2.2, bh = bw * 1.0;
  const gx = vertical ? B.x0 + B.W * 0.1 : B.x0 + B.W * 0.4, gw = vertical ? B.W * 0.82 : B.W * 0.56, gy = vertical ? B.y1 - B.fs * 2 : B.y1 - B.fs * 2.2, gh = vertical ? B.H * 0.36 : B.H * 0.78;
  const X = (v) => gx + (v / 50) * gw, Y = (ph) => gy - (ph / 14) * gh, drop = (T.t % 9) / 9;
  return (
    <g opacity={clamp(T.t / 8)}>
      {/* burette, drop, beaker */}
      <rect x={bx - 9} y={by - bh * 2.1} width={18} height={bh * 1.2} rx={4} fill={alpha(C.cool, 0.25)} stroke={C.text} strokeWidth={2}/>
      <rect x={bx - 9} y={by - bh * 2.1 + bh * 1.2 * p * 0.9} width={18} height={bh * 1.2 * (1 - p * 0.9)} fill={alpha(C.cool, 0.6)}/>
      {p > 0 && p < 1 && <circle cx={bx} cy={lerp(by - bh * 0.85, by - bh * 0.25, drop)} r={6} fill={C.cool}/>}
      <path d={`M${bx - bw / 2},${by - bh * 0.7} L${bx - bw / 2},${by} L${bx + bw / 2},${by} L${bx + bw / 2},${by - bh * 0.7}`} fill="none" stroke={C.text} strokeWidth={4}/>
      <rect x={bx - bw / 2 + 4} y={by - bh * (0.4 + 0.2 * p)} width={bw - 8} height={bh * (0.4 + 0.2 * p) - 3} fill={e.indicator === "phenolphthalein" ? alpha(C.text, 0.12) : "transparent"}/>
      <rect x={bx - bw / 2 + 4} y={by - bh * (0.4 + 0.2 * p)} width={bw - 8} height={bh * (0.4 + 0.2 * p) - 3} fill={ind(now)}/>
      <Txt x={bx} y={by + B.fs * 0.9} size={B.fs * 0.75} color={C.text}>{`pH ${now.toFixed(1)}`}</Txt>
      {/* the curve */}
      <line x1={gx} y1={gy} x2={gx + gw} y2={gy} stroke={C.muted} strokeWidth={3}/>
      <line x1={gx} y1={gy} x2={gx} y2={gy - gh} stroke={C.muted} strokeWidth={3}/>
      <line x1={gx} y1={Y(7)} x2={gx + gw} y2={Y(7)} stroke={alpha(C.muted, 0.5)} strokeWidth={2} strokeDasharray="8 8"/>
      <Txt x={gx - B.fs * 0.3} y={Y(7)} size={B.fs * 0.55} anchor="end" color={C.muted}>7</Txt>
      <line x1={X(25)} y1={gy} x2={X(25)} y2={gy - gh} stroke={alpha(C.accent, 0.4)} strokeWidth={2} strokeDasharray="6 8"/>
      <path d={curve.filter(([v]) => v <= Vb).map(([v, ph], q) => `${q ? "L" : "M"}${X(v).toFixed(1)},${Y(ph).toFixed(1)}`).join(" ")} fill="none" stroke={C.accent} strokeWidth={5}/>
      <circle cx={X(Vb)} cy={Y(now)} r={9} fill={ind(now)} stroke={C.text} strokeWidth={2}/>
      <Txt x={gx + gw} y={gy + B.fs * 0.9} size={B.fs * 0.6} anchor="end" color={C.muted}>base added →</Txt>
      <Txt x={X(25)} y={gy - gh - B.fs * 0.4} size={B.fs * 0.6} color={C.accent}>{strong ? "neutralised: pH 7" : "all acid used up (pH above 7)"}</Txt>
      {!strong && <Txt x={X(12.5)} y={Y(e.pka) - B.fs * 0.7} size={B.fs * 0.55} color={C.muted}>{"half-way: pH = pKa"}</Txt>}
    </g>
  );
};

// =================================================================================================================
// bond: ionic (electrons handed over, ions attract), covalent (outer electrons shared in pairs) or metallic (a sea of them)
// =================================================================================================================
export const Bond = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), A = e.a, Bt = e.b, kind = e.kind;
  const many = kind === "ionic" ? Math.max(8 - Bt.valence, A.valence) / gcd(A.valence, 8 - Bt.valence) : 1;
  const R = Math.min(B.W * 0.13, B.H * 0.24, (B.H - B.fs * 3.2) / (many * 2.35)), cy = B.y0 + (B.H - B.fs * 2.6) / 2, t = Math.max(0, T.t - 10);
  const dot = (x, y, c, k) => <circle key={k} cx={x} cy={y} r={Math.max(6, R * 0.07)} fill={c} style={{filter: glowF(c, 0.5)}}/>;
  if (kind === "metallic") {
    const rnd = mulberry(5), ions = [], cols = 7, rows = 4, sp = Math.min(B.W / (cols + 1), (B.H - B.fs * 2) / (rows + 1));
    for (let i = 0; i < cols; i++) for (let j = 0; j < rows; j++) ions.push([B.cx + (i - (cols - 1) / 2) * sp, B.y0 + sp * 0.8 + j * sp]);
    const elec = Array.from({length: cols * rows * Math.max(1, A.valence)}, () => [rnd(), rnd(), rnd() * 6.28, 0.6 + rnd()]);
    return (
      <g opacity={clamp(T.t / 8)}>
        {ions.map(([x, y], k) => <g key={k}><circle cx={x} cy={y} r={sp * 0.3} fill={alpha(cpk(A.sym), 0.8)}/><Txt x={x} y={y} size={sp * 0.22} color={C.bg} halo={false}>{`${A.sym}${sup(A.valence > 1 ? A.valence + "+" : "+")}`}</Txt></g>)}
        {elec.map(([u, v, ph, s], k) => {
          const x = B.cx + (((u * cols + t * 0.02 * s + Math.sin(ph + t * 0.05) * 0.3) % cols) - cols / 2) * sp, y = B.y0 + sp * 0.3 + (((v * rows + Math.cos(ph + t * 0.04 * s) * 0.4) + rows) % rows) * sp;
          return <circle key={k} cx={x} cy={y} r={Math.max(4, sp * 0.06)} fill={C.cool} opacity={0.9}/>;
        })}
        <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - B.fs * 0.3} size={B.fs * 0.75} color={C.muted}>{`${A.name}: metal ions in a sea of shared electrons, free to move (why metals conduct)`}</Para>
      </g>
    );
  }
  const ionic = kind === "ionic", give = A.valence, need = 8 - Bt.valence, g = gcd(give, need);
  const nA = ionic ? need / g : 1, nB = ionic ? give / g : 1;         // the smallest whole-number formula: charges balance
  const order = ionic ? 0 : Math.min(A.sym === "H" ? 1 : 8 - A.valence, Bt.sym === "H" ? 1 : 8 - Bt.valence, 3);
  const approach = ease(clamp((t - 20) / 40)), move = ease(clamp((t - 60) / 40));
  const gap = ionic ? R * (3.2 - 0.7 * move) : R * (2.6 - 0.9 * approach), col = (n, x) => Array.from({length: n}, (_, q) => [x, cy + (q - (n - 1) / 2) * R * 2.3]);
  const As = col(nA, B.cx - gap / 2), Bs = col(nB, B.cx + gap / 2);
  const ax = As[0][0];
  const ring = (x, y, sym, col, n, charge, shared, side) => (
    <g>
      <circle cx={x} cy={y} r={R} fill={alpha(col, 0.15)} stroke={col} strokeWidth={3}/>
      <Txt x={x} y={y} size={R * 0.42} color={C.text}>{sym}</Txt>
      {charge && <Txt x={x + R * 0.75} y={y - R * 0.8} size={R * 0.35} color={C.accent}>{charge}</Txt>}
      {Array.from({length: n}, (_, q) => {
        const sharedHere = q < shared, a = sharedHere ? (side > 0 ? Math.PI : 0) + ((q - (shared - 1) / 2) * 0.32) : (2 * Math.PI * q) / Math.max(n, 1) + 0.4;
        const rr = sharedHere ? R * (1 - 0.2 * approach) : R;
        return dot(x + rr * Math.cos(a), y + rr * Math.sin(a), C.cool, q);
      })}
    </g>
  );
  const ca = cpk(A.sym), cb = cpk(Bt.sym);
  const formula = ionic ? `${A.sym}${nA > 1 ? subs(nA) : ""}${Bt.sym}${nB > 1 ? subs(nB) : ""}` : `${A.sym}${["", "–", "=", "≡"][order]}${Bt.sym}`;
  return (
    <g opacity={clamp(T.t / 8)}>
      {As.map(([x, y], q) => <g key={`A${q}`}>{ring(x, y, A.sym, ca, ionic ? Math.round(give * (1 - move)) : A.valence, ionic && move > 0.95 ? `${give > 1 ? give : ""}+` : "", ionic ? 0 : order, 1)}</g>)}
      {Bs.map(([x, y], q) => <g key={`B${q}`}>{ring(x, y, Bt.sym, cb, ionic ? Bt.valence + Math.round(need * move) : Bt.valence, ionic && move > 0.95 ? `${need > 1 ? need : ""}−` : "", ionic ? 0 : order, -1)}</g>)}
      {ionic && move > 0 && move < 1 && Array.from({length: nA * give}, (_, i) => {       // electron i: from A atom i/give to B atom i/need
        const [x1, y1] = As[Math.floor(i / give)], [x2, y2] = Bs[Math.floor(i / need)];
        return dot(lerp(x1 + R, x2 - R, move), lerp(y1, y2, move) + ((i % 3) - 1) * 12, C.accent, `m${i}`);
      })}
      {!ionic && approach > 0.9 && <ellipse cx={B.cx} cy={cy} rx={R * 0.45} ry={R * 0.8} fill={alpha(C.accent, 0.12 * order)} stroke={alpha(C.accent, 0.5)} strokeWidth={2}/>}
      <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - B.fs * 1.4} size={B.fs * 1.1} color={C.text}>{subs(formula)}</Para>
      <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - B.fs * 0.3} size={B.fs * 0.68} color={C.muted}>
        {ionic ? `${A.name} hands over ${give} electron${give > 1 ? "s" : ""}; the opposite charges then hold the ions together` : `${["", "one shared pair: a single bond", "two shared pairs: a double bond", "three shared pairs: a triple bond"][order]}`}
      </Para>
    </g>
  );
};
const gcd = (a, b) => (b ? gcd(b, a % b) : Math.max(1, a));

// =================================================================================================================
// molecule3d: a molecule in its true 3D shape (RDKit's force field), turning slowly, atoms shaded as spheres
// =================================================================================================================
export const Molecule3D = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), m = e.mol3d;
  if (!m) return null;
  const ang = (T.t * 0.018) % (2 * Math.PI), tilt = 0.35, R = Math.min(B.W, B.H - B.fs * 2) * 0.44, cx = B.cx, cy = B.y0 + (B.H - B.fs * 1.6) / 2, dist = 3.2;
  const P = m.atoms.map(([s, x, y, z]) => {
    const x1 = x * Math.cos(ang) + z * Math.sin(ang), z1 = -x * Math.sin(ang) + z * Math.cos(ang);
    const y2 = y * Math.cos(tilt) - z1 * Math.sin(tilt), z2 = y * Math.sin(tilt) + z1 * Math.cos(tilt), k = dist / (dist - z2);
    return {s, x: cx + x1 * R * k, y: cy - y2 * R * k, z: z2, k};
  });
  const items = [
    ...m.bonds.map(([i, j, o], q) => ({z: (P[i].z + P[j].z) / 2 - 0.01, bond: [i, j, o], q})),
    ...P.map((p, i) => ({z: p.z, atom: i})),
  ].sort((a, b) => a.z - b.z);
  const grow = ease(clamp((T.t - 4) / 24));
  return (
    <g opacity={clamp(T.t / 8)}>
      <defs>{Object.keys({...CPK, X: 1}).concat([...new Set(P.map((p) => p.s))]).filter((v, i, a) => a.indexOf(v) === i).map((s) => (
        <radialGradient key={s} id={`m3${s}`} cx="35%" cy="30%" r="70%"><stop offset="0%" stopColor="#ffffff"/><stop offset="25%" stopColor={cpk(s)}/><stop offset="100%" stopColor={alpha(cpk(s).length === 7 ? cpk(s) : "#888888", 0.55)}/></radialGradient>
      ))}</defs>
      {items.map((it) => {
        if (it.bond) {
          const [i, j, o] = it.bond, a = P[i], b = P[j], w = R * 0.055 * ((a.k + b.k) / 2) * grow;
          const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2, nx = -(b.y - a.y), ny = b.x - a.x, nl = Math.hypot(nx, ny) || 1;
          const offs = o >= 2.5 ? [-1, 0, 1] : o >= 1.75 ? [-0.6, 0.6] : [0];
          return <g key={`b${it.q}`}>{offs.map((f) => { const ox = (nx / nl) * f * w * 1.6, oy = (ny / nl) * f * w * 1.6; return <g key={f}>
            <line x1={a.x + ox} y1={a.y + oy} x2={mx + ox} y2={my + oy} stroke={cpk(a.s)} strokeWidth={w} strokeLinecap="round"/>
            <line x1={mx + ox} y1={my + oy} x2={b.x + ox} y2={b.y + oy} stroke={cpk(b.s)} strokeWidth={w} strokeLinecap="round"/></g>; })}</g>;
        }
        const p = P[it.atom], r = R * (p.s === "H" ? 0.1 : 0.17) * p.k * grow;
        return <circle key={`a${it.atom}`} cx={p.x} cy={p.y} r={r} fill={`url(#m3${p.s})`} stroke={alpha(C.bg, 0.5)} strokeWidth={1.5}/>;
      })}
      <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - B.fs * 0.3} size={B.fs * 0.85} color={C.text}>{e.name}</Para>
    </g>
  );
};

// =================================================================================================================
// energy: a reaction's energy hill; the particles must climb the activation energy, and a catalyst lowers the hill
// =================================================================================================================
export const Energy = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), dh = e.dh, ea = Math.max(e.ea, dh + 10, 10);
  const lo = Math.min(0, dh), hi = ea + 20, gx = B.x0 + B.W * 0.1, gw = B.W * 0.84, gy = B.y1 - B.fs * 2, gh = B.H - B.fs * 3.6;
  const X = (u) => gx + u * gw, Y = (v) => gy - ((v - lo + 10) / (hi - lo + 20)) * gh;
  const sm = (u) => { const q = clamp((u - 0.25) / 0.5); return q * q * (3 - 2 * q); };
  const curve = (Ea) => (u) => dh * sm(u) + (Ea - dh / 2) * Math.exp(-(((u - 0.5) / 0.11) ** 2));
  const E1 = curve(ea), E2 = curve(Math.max(dh + 5, ea * 0.5, 5)), pts = (f) => Array.from({length: 101}, (_, q) => [X(q / 100), Y(f(q / 100))]);
  const draw = clamp((T.t - 8) / 40), ball = clamp((T.t - 50) / 70), bu = ease(ball), cat = e.catalyst && T.k > 0;
  const f = cat ? E2 : E1, bp = [X(0.05 + 0.9 * bu), Y(f(0.05 + 0.9 * bu))];
  return (
    <g opacity={clamp(T.t / 8)}>
      <line x1={gx} y1={gy + 4} x2={gx} y2={gy - gh} stroke={C.muted} strokeWidth={3}/>
      <Txt x={gx - B.fs * 0.4} y={gy - gh / 2} size={B.fs * 0.6} color={C.muted} rotate={-90}>energy</Txt>
      <Txt x={gx + gw} y={gy + B.fs * 0.9} size={B.fs * 0.6} anchor="end" color={C.muted}>progress of the reaction →</Txt>
      <path d={smoothPath(pts(E1))} fill="none" stroke={C.accent} strokeWidth={6} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw}/>
      {cat && <path d={smoothPath(pts(E2))} fill="none" stroke={C.cool} strokeWidth={5} strokeDasharray="14 10" opacity={clamp(T.k / 15)}/>}
      <line x1={X(0.04)} y1={Y(0)} x2={X(0.5)} y2={Y(0)} stroke={alpha(C.muted, 0.5)} strokeWidth={2} strokeDasharray="6 6"/>
      <line x1={X(0.5)} y1={Y(0)} x2={X(0.5)} y2={Y(ea)} stroke={C.hot} strokeWidth={4} opacity={draw}/>
      <Txt x={X(0.5) + B.fs * 0.3} y={Y(ea / 2)} size={B.fs * 0.62} anchor="start" color={C.hot}>activation energy</Txt>
      <line x1={X(0.93)} y1={Y(0)} x2={X(0.93)} y2={Y(dh)} stroke={C.violet} strokeWidth={4} opacity={draw}/>
      <Txt x={X(0.93) - B.fs * 0.3} y={Math.min(Y(dh / 2), Y(dh) - B.fs * 1.6)} size={B.fs * 0.6} anchor="end" color={C.violet}>{dh < 0 ? "energy released" : "energy taken in"}</Txt>
      <Txt x={X(0.08)} y={Y(0) - B.fs * 0.7} size={B.fs * 0.65} color={C.text}>{(e.labels || [])[0] || "reactants"}</Txt>
      <Txt x={X(0.88)} y={Y(dh) - B.fs * 0.7} size={B.fs * 0.65} color={C.text}>{(e.labels || [])[1] || "products"}</Txt>
      {ball > 0 && <circle cx={bp[0]} cy={bp[1] - 14} r={14} fill={C.accent} style={{filter: glowF(C.accent, 1)}}/>}
      {cat && <Txt x={X(0.45)} y={Y(ea) - B.fs * 0.2} size={B.fs * 0.6} anchor="end" color={C.cool}>with a catalyst: a lower hill</Txt>}
    </g>
  );
};

export const CHEM2 = {periodic: Periodic, atom: Atom, orbital: Orbital, reaction: Reaction, titration: Titration, bond: Bond, molecule3d: Molecule3D, energy: Energy};
