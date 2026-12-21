// Six subject backdrops (blogwriter/palettes.py BACKDROPS names them and says what each suits): a magnet's field lines,
// molecules turning in space, a web of neurons firing, an old map's globe, ruler-and-compass constructions being drawn,
// and spacetime bent by a moving mass. Like the others: the theme's colours, slow and faint so the words stay readable,
// seeded so a re-render is identical, and computed from the real shapes (the dipole's lines r = L sin²θ, real bond
// geometry, the Earth's land). `frame` already includes the design's pace.
import React from "react";
import {random, useVideoConfig} from "remotion";
import {geoGraticule10, geoOrthographic, geoPath} from "d3-geo";
import {feature} from "topojson-client";
import land110 from "world-atlas/land-110m.json";
import {C, alpha} from "./theme";

const R = (tag, k = 0) => random(`bd3${tag}${k}`);
const Svg = ({children}) => {
  const {width, height} = useVideoConfig();
  return <svg width={width} height={height} style={{position: "absolute"}}>{children}</svg>;
};
const op = (dark, light) => (C.light ? light : dark);

// fieldlines: a bar magnet's field (a dipole: each line is r = L sin²θ), turning slowly, sparks travelling the lines
const FieldLines = ({frame}) => {
  const {width, height} = useVideoConfig();
  const cx = width * 0.7, cy = height * 0.48, S = Math.min(width, height) * 0.95, a = frame / 1400;
  const lines = [];
  [0.12, 0.2, 0.3, 0.42, 0.56, 0.72, 0.9].forEach((L, i) => [1, -1].forEach((side) => {
    const pts = Array.from({length: 61}, (_, k) => {
      const th = 0.04 + (Math.PI - 0.08) * (k / 60), r = L * S * Math.sin(th) ** 2, x = side * r * Math.sin(th), y = -r * Math.cos(th);
      return [cx + x * Math.cos(a) - y * Math.sin(a), cy + x * Math.sin(a) + y * Math.cos(a)];
    });
    lines.push({pts, i, side});
  }));
  return <Svg>
    {lines.map(({pts, i, side}) => {
      const u = ((frame / (260 + 40 * i)) + R("fl", i * 2 + side)) % 1, p = pts[Math.floor(u * 60)];
      return <g key={`${i}${side}`}>
        <path d={`M${pts.map((q) => q.join(",")).join("L")}`} fill="none" stroke={alpha(i % 2 ? C.cool : C.accent, op(0.1, 0.12))} strokeWidth={1.6}/>
        <circle cx={p[0]} cy={p[1]} r={3} fill={alpha(C.accent, op(0.35, 0.3))}/>
      </g>;
    })}
    <rect x={cx - 14} y={cy - S * 0.07} width={28} height={S * 0.14} rx={6} fill={alpha(C.text, 0.05)} stroke={alpha(C.text, 0.1)}
          transform={`rotate(${(a * 180) / Math.PI} ${cx} ${cy})`}/>
  </Svg>;
};

// molecules: ball-and-stick water, carbon dioxide, methane and benzene turning slowly as they rise
const MOLS = [
  {at: [[0, 0, 0, 8], [0.76, 0.59, 0, 1], [-0.76, 0.59, 0, 1]], b: [[0, 1], [0, 2]]},                          // water
  {at: [[0, 0, 0, 6], [1.16, 0, 0, 8], [-1.16, 0, 0, 8]], b: [[0, 1], [0, 2]]},                               // carbon dioxide
  {at: [[0, 0, 0, 6], [0.63, 0.63, 0.63, 1], [-0.63, -0.63, 0.63, 1], [-0.63, 0.63, -0.63, 1], [0.63, -0.63, -0.63, 1]], b: [[0, 1], [0, 2], [0, 3], [0, 4]]},
  {at: Array.from({length: 6}, (_, k) => [1.4 * Math.cos((k * Math.PI) / 3), 1.4 * Math.sin((k * Math.PI) / 3), 0, 6])
    .concat(Array.from({length: 6}, (_, k) => [2.48 * Math.cos((k * Math.PI) / 3), 2.48 * Math.sin((k * Math.PI) / 3), 0, 1])),
   b: Array.from({length: 6}, (_, k) => [k, (k + 1) % 6]).concat(Array.from({length: 6}, (_, k) => [k, k + 6]))},  // benzene
];
const Molecules = ({frame}) => {
  const {width, height} = useVideoConfig();
  return <Svg>{Array.from({length: 9}, (_, k) => {
    const m = MOLS[k % MOLS.length], s = Math.min(width, height) * (0.045 + 0.03 * R("ms", k));
    const x0 = R("mx", k) * width, y0 = height + s * 4 - ((frame * (0.12 + 0.1 * R("mv", k)) + R("my", k) * height * 1.3) % (height * 1.3 + s * 8));
    const ay = frame / (300 + 200 * R("ma", k)) + k, ax = 0.5 + 0.4 * Math.sin(frame / 500 + k);
    const P = ([x, y, z]) => {
      const x1 = x * Math.cos(ay) + z * Math.sin(ay), z1 = -x * Math.sin(ay) + z * Math.cos(ay);
      return [x0 + x1 * s, y0 + (y * Math.cos(ax) - z1 * Math.sin(ax)) * s, y * Math.sin(ax) + z1 * Math.cos(ax)];
    };
    const pts = m.at.map(P), order = pts.map((p, i) => i).sort((i, j) => pts[i][2] - pts[j][2]);
    return <g key={k}>
      {m.b.map(([i, j]) => <line key={`${i}-${j}`} x1={pts[i][0]} y1={pts[i][1]} x2={pts[j][0]} y2={pts[j][1]} stroke={alpha(C.text, op(0.1, 0.14))} strokeWidth={s * 0.12}/>)}
      {order.map((i) => <circle key={i} cx={pts[i][0]} cy={pts[i][1]} r={s * (m.at[i][3] === 1 ? 0.22 : 0.36)}
                                fill={alpha(m.at[i][3] === 8 ? C.hot : m.at[i][3] === 6 ? C.cool : C.text, op(0.12, 0.14))}/>)}
    </g>;
  })}</Svg>;
};

// neurons: cells with branching dendrites, joined axon to body; now and then a signal runs along an axon
const Neurons = ({frame}) => {
  const {width, height} = useVideoConfig();
  const n = 9, cells = Array.from({length: n}, (_, k) => [width * (0.08 + 0.84 * R("nx", k)), height * (0.1 + 0.8 * R("ny", k))]);
  const branch = (k) => Array.from({length: 5}, (_, j) => {
    const a = (j / 5) * Math.PI * 2 + R("na", k * 9 + j), l = Math.min(width, height) * (0.05 + 0.05 * R("nl", k * 9 + j));
    const mx = Math.cos(a) * l, my = Math.sin(a) * l;
    return `M0,0 Q${mx * 0.5 + my * 0.2},${my * 0.5 - mx * 0.2} ${mx},${my} M${mx * 0.7},${my * 0.7} l${Math.cos(a + 0.7) * l * 0.4},${Math.sin(a + 0.7) * l * 0.4}`;
  }).join("");
  return <Svg>
    {cells.map(([x, y], k) => {
      const [tx, ty] = cells[(k * 4 + 3) % n], mx = (x + tx) / 2 + (ty - y) * 0.15, my = (y + ty) / 2 - (tx - x) * 0.15;
      const per = 240 + 60 * (k % 4), u = ((frame + R("np", k) * per) % per) / (per * 0.45), live = u <= 1;
      const px = (1 - u) ** 2 * x + 2 * (1 - u) * u * mx + u * u * tx, py = (1 - u) ** 2 * y + 2 * (1 - u) * u * my + u * u * ty;
      return <g key={k}>
        <path d={`M${x},${y} Q${mx},${my} ${tx},${ty}`} fill="none" stroke={alpha(C.cool, op(0.1, 0.13))} strokeWidth={1.6}/>
        <path d={branch(k)} transform={`translate(${x},${y})`} fill="none" stroke={alpha(C.text, op(0.08, 0.12))} strokeWidth={1.4} strokeLinecap="round"/>
        <circle cx={x} cy={y} r={7 + 4 * R("nr", k)} fill={alpha(C.accent, op(0.14 + (live && u < 0.15 ? 0.2 : 0), 0.16))}/>
        {live && <circle cx={px} cy={py} r={4} fill={alpha(C.accent, op(0.55, 0.4))}/>}
      </g>;
    })}
  </Svg>;
};

// atlas: an old map's globe (the real land, meridians and parallels) turning slowly, and a compass rose with rhumb lines
const LAND = feature(land110, land110.objects.land);
const GRID = geoGraticule10();
const Atlas = ({frame}) => {
  const {width, height} = useVideoConfig();
  const r = Math.min(width, height) * 0.62, proj = geoOrthographic().scale(r).translate([width * 0.78, height * 0.62]).rotate([frame / 12, -20]).clipAngle(90);
  const path = geoPath(proj), rx = width * 0.12, ry = height * 0.78, rr = Math.min(width, height) * 0.09, spin = frame / 40;
  return <Svg>
    <circle cx={width * 0.78} cy={height * 0.62} r={r} fill="none" stroke={alpha(C.accent, op(0.12, 0.16))} strokeWidth={2}/>
    <path d={path(GRID)} fill="none" stroke={alpha(C.text, op(0.05, 0.08))} strokeWidth={1}/>
    <path d={path(LAND)} fill={alpha(C.accent, op(0.05, 0.07))} stroke={alpha(C.accent, op(0.14, 0.2))} strokeWidth={1.2}/>
    {Array.from({length: 16}, (_, k) => {
      const a = (k / 16) * Math.PI * 2 + spin * 0.004;
      return <line key={k} x1={rx} y1={ry} x2={rx + Math.cos(a) * width} y2={ry + Math.sin(a) * width} stroke={alpha(C.text, op(0.035, 0.06))} strokeWidth={1}/>;
    })}
    <g transform={`translate(${rx},${ry}) rotate(${spin * 0.2})`}>
      <circle r={rr} fill="none" stroke={alpha(C.accent, op(0.14, 0.2))} strokeWidth={1.5}/>
      <polygon points={`0,${-rr * 1.3} ${rr * 0.14},-${rr * 0.14} ${rr * 1.3},0 ${rr * 0.14},${rr * 0.14} 0,${rr * 1.3} -${rr * 0.14},${rr * 0.14} ${-rr * 1.3},0 -${rr * 0.14},-${rr * 0.14}`}
               fill={alpha(C.accent, op(0.08, 0.12))} stroke={alpha(C.accent, op(0.18, 0.24))} strokeWidth={1.2}/>
    </g>
  </Svg>;
};

// geometry: Euclid's constructions drawn with compass and straightedge, one after another: circles, the hexagon they
// make, the triangle inside, the flower of six petals; each drawn, held, then faded for the next
const Geometry = ({frame}) => {
  const {width, height} = useVideoConfig();
  const cx = width * 0.72, cy = height * 0.48, r = Math.min(width, height) * 0.2, cycle = 900, t = frame % cycle;
  const hex = Array.from({length: 6}, (_, k) => [cx + r * Math.cos((k * Math.PI) / 3), cy + r * Math.sin((k * Math.PI) / 3)]);
  const steps = [
    {d: `M${cx + r},${cy} A${r},${r} 0 1 1 ${cx - r},${cy} A${r},${r} 0 1 1 ${cx + r},${cy}`, len: 2 * Math.PI * r},
    ...hex.map(([x, y]) => ({d: `M${x + r},${y} A${r},${r} 0 1 1 ${x - r},${y} A${r},${r} 0 1 1 ${x + r},${y}`, len: 2 * Math.PI * r, faint: true})),
    {d: `M${hex.map((p) => p.join(",")).join("L")}Z`, len: 6 * r, accent: true},
    {d: `M${hex[0]}L${hex[2]}L${hex[4]}Z`, len: 3 * r * Math.sqrt(3), accent: true},
    {d: `M${hex[1]}L${hex[3]}L${hex[5]}Z`, len: 3 * r * Math.sqrt(3), accent: true},
    {d: `M${cx - r * 2.4},${cy} L${cx + r * 2.4},${cy}`, len: r * 4.8},
  ];
  const fade = t > cycle - 90 ? (cycle - t) / 90 : 1;
  return <Svg><g opacity={fade}>{steps.map((s, k) => {
    const u = Math.min(1, Math.max(0, (t - 20 - k * 55) / 70));
    return u > 0 ? <path key={k} d={s.d} fill="none" stroke={alpha(s.accent ? C.accent : C.text, op(s.faint ? 0.06 : 0.11, s.faint ? 0.09 : 0.15))}
                         strokeWidth={s.accent ? 2 : 1.4} strokeDasharray={`${s.len * u} ${s.len * 2}`}/> : null;
  })}
    {hex.map(([x, y], k) => (t > 20 + k * 55 + 70 ? <circle key={k} cx={x} cy={y} r={3.5} fill={alpha(C.accent, op(0.3, 0.3))}/> : null))}
  </g></Svg>;
};

// spacetime: a grid sheet seen in perspective, dented by a mass that wanders slowly across it (a gravity well)
const Spacetime = ({frame}) => {
  const {width, height} = useVideoConfig();
  const N = 22, mx = 0.25 * Math.sin(frame / 600), mz = 0.55 + 0.2 * Math.cos(frame / 700);
  const P = (u, v) => {                                   // u across (-1..1), v depth (0..1.4); dented near the mass
    const d = Math.hypot(u - mx, (v - mz) * 1.2), dip = 0.32 / (1 + 30 * d * d);
    const z = 0.6 + v * 1.8, y = 0.55 + dip;
    return [width / 2 + (u * width * 0.9) / z, height * 0.3 + (y * height * 0.8) / z];
  };
  const lines = [];
  for (let i = 0; i <= N; i++) {
    const u = -1.6 + (3.2 * i) / N, v = (1.4 * i) / N;
    lines.push(Array.from({length: 41}, (_, k) => P(u, (1.4 * k) / 40)));
    lines.push(Array.from({length: 41}, (_, k) => P(-1.6 + (3.2 * k) / 40, v)));
  }
  const [bx, by] = P(mx, mz);
  return <Svg>
    {lines.map((pts, k) => <path key={k} d={`M${pts.map((p) => p.map((q) => q.toFixed(1)).join(",")).join("L")}`} fill="none"
                                 stroke={alpha(k % 2 ? C.cool : C.text, op(0.09, 0.12))} strokeWidth={1.3}/>)}
    <circle cx={bx} cy={by - height * 0.035} r={height * 0.03} fill={alpha(C.accent, op(0.22, 0.2))}/>
  </Svg>;
};

export const BACKS3 = {fieldlines: FieldLines, molecules: Molecules, neurons: Neurons, atlas: Atlas, geometry: Geometry, spacetime: Spacetime};
