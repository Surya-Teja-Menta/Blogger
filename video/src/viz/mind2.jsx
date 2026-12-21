// Psychology and the brain, each picture run from the real model or the real experiment: a brain map with the lobes and
// the inner parts in their true places, a neuron firing by the Hodgkin-Huxley equations (sodium in, potassium out, all or
// nothing), the Stroop clash, Ebbinghaus' forgetting curve with spaced reviews, Pavlov's conditioning learned by the
// Rescorla-Wagner rule, Asch's line test and a prisoner's dilemma tournament played move by move (Axelrod's payoffs).
// Every one is a pure function of the frame (simulations are seeded and cached).
import {React, box, clamp, ease, lerp, pop, timing, Txt, C, FONT, alpha, glowF, smoothPath, rng, Ico, Para} from "./kit";

const memo = new Map();
const cached = (key, make) => {
  if (!memo.has(key)) memo.set(key, make());
  return memo.get(key);
};
const closed = (pts) => {                     // a smooth closed outline through the points (Catmull-Rom)
  const n = pts.length;
  let d = `M${pts[0][0]},${pts[0][1]}`;
  for (let k = 0; k < n; k++) {
    const p0 = pts[(k - 1 + n) % n], p1 = pts[k], p2 = pts[(k + 1) % n], p3 = pts[(k + 2) % n];
    d += ` C${p1[0] + (p2[0] - p0[0]) / 6},${p1[1] + (p2[1] - p0[1]) / 6} ${p2[0] - (p3[0] - p1[0]) / 6},${p2[1] - (p3[1] - p1[1]) / 6} ${p2[0]},${p2[1]}`;
  }
  return d + "Z";
};

// =================================================================================================================
// brain: the left side of a brain, front to the left; the named parts light up one by one with what they do
// =================================================================================================================
const OUTLINE = [[0.08, 0.52], [0.04, 0.38], [0.07, 0.24], [0.16, 0.12], [0.3, 0.05], [0.46, 0.03], [0.62, 0.05], [0.76, 0.11],
  [0.88, 0.21], [0.95, 0.33], [0.96, 0.45], [0.93, 0.55], [0.86, 0.6], [0.74, 0.62], [0.6, 0.68], [0.46, 0.7], [0.34, 0.66],
  [0.27, 0.58], [0.22, 0.54], [0.14, 0.56]];
// borders: central sulcus (0.50,0)-(0.40,0.455), lateral fissure (0.24,0.50)-(0.62,0.40), parieto-occipital (0.78,0.05)-(0.84,0.60)
const BRAIN = {
  frontal: {name: "frontal lobe", does: "planning, choices, self-control", poly: [[-0.1, -0.1], [0.52, -0.1], [0.5, 0], [0.4, 0.455], [0.24, 0.5], [0.2, 0.6], [-0.1, 0.6]]},
  parietal: {name: "parietal lobe", does: "touch and the sense of space", poly: [[0.52, -0.1], [0.78, -0.1], [0.78, 0.05], [0.83, 0.42], [0.62, 0.4], [0.4, 0.455], [0.5, 0]]},
  temporal: {name: "temporal lobe", does: "hearing, words and memory", poly: [[0.24, 0.5], [0.4, 0.455], [0.62, 0.4], [0.83, 0.42], [0.84, 0.6], [0.84, 0.9], [0.1, 0.9], [0.2, 0.6]]},
  occipital: {name: "occipital lobe", does: "seeing", poly: [[0.78, -0.1], [1.1, -0.1], [1.1, 0.9], [0.84, 0.9], [0.84, 0.6], [0.83, 0.42], [0.78, 0.05]]},
  motor: {name: "motor cortex", does: "moving the body", poly: [[0.44, -0.1], [0.51, -0.1], [0.5, 0], [0.4, 0.455], [0.34, 0.48]]},
  sensory: {name: "sensory cortex", does: "feeling touch", poly: [[0.51, -0.1], [0.58, -0.1], [0.47, 0.44], [0.4, 0.455], [0.5, 0]]},
  prefrontal: {name: "prefrontal cortex", does: "decisions and self-control", spot: [0.14, 0.27, 0.075]},
  broca: {name: "Broca's area", does: "producing speech", spot: [0.27, 0.41, 0.045]},
  wernicke: {name: "Wernicke's area", does: "understanding speech", spot: [0.67, 0.45, 0.045]},
  auditory: {name: "auditory cortex", does: "hearing", spot: [0.48, 0.5, 0.04]},
  visual: {name: "visual cortex", does: "seeing", spot: [0.91, 0.38, 0.05]},
  cerebellum: {name: "cerebellum", does: "balance and smooth movement", spot: [0.8, 0.7, 0.13, 0.075]},
  brainstem: {name: "brainstem", does: "breathing and heartbeat", stem: true},
  thalamus: {name: "thalamus", does: "relays the senses", spot: [0.52, 0.37, 0.045], deep: true},
  hypothalamus: {name: "hypothalamus", does: "hunger, heat and hormones", spot: [0.45, 0.46, 0.028], deep: true},
  amygdala: {name: "amygdala", does: "fear and threat", spot: [0.41, 0.55, 0.028], deep: true},
  hippocampus: {name: "hippocampus", does: "making new memories", spot: [0.54, 0.53, 0.06, 0.025], deep: true},
};
export const BRAIN_PARTS = Object.keys(BRAIN);
const LOBE_TINT = {frontal: "#e07a5f", parietal: "#81b29a", temporal: "#f2cc8f", occipital: "#7d8fd6"};
const STEM = [[0.55, 0.6], [0.63, 0.6], [0.66, 0.9], [0.58, 0.92]];

export const Brain = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), parts = (e.regions || []).filter((r) => BRAIN[r]);
  const S = Math.min(B.W * (vertical ? 0.86 : 0.5), B.H * 1.02), ox = B.cx - S * 0.5, oy = B.y0 + B.H * 0.04;
  const P = ([x, y]) => [ox + x * S, oy + y * S];
  const id = `br${Math.round(rect[0])}${Math.round(rect[1])}`;
  const out = closed(OUTLINE.map(P));
  const draw = ease(clamp(T.t / 24)), lobes = clamp((T.t - 12) / 18);
  const span = Math.max(20, (end - (e.at ?? 0) - 50) / Math.max(1, parts.length));
  const litAt = (j) => 26 + j * span;
  // folds of the cortex: short meanders from a seeded generator, clipped to the outline
  const folds = cached(`folds${S}`, () => {
    const r = rng(17), list = [];
    for (let k = 0; k < 46; k++) {
      let x = 0.08 + r() * 0.86, y = 0.06 + r() * 0.58, a = r() * Math.PI * 2;
      const pts = [[x, y]];
      for (let s = 0; s < 4; s++) { a += (r() - 0.5) * 1.8; x += Math.cos(a) * 0.035; y += Math.sin(a) * 0.035; pts.push([x, y]); }
      list.push(pts);
    }
    return list;
  });
  const shape = (p, fill, op, key) => {
    const R = BRAIN[p];
    if (R.poly) return <path key={key} d={`M${R.poly.map(P).map((q) => q.join(",")).join("L")}Z`} fill={fill} opacity={op} clipPath={`url(#${id})`}/>;
    if (R.stem) return <path key={key} d={closed(STEM.map(P))} fill={fill} opacity={op}/>;
    const [x, y, rx, ry] = R.spot, [cx, cy] = P([x, y]);
    return <ellipse key={key} cx={cx} cy={cy} rx={rx * S} ry={(ry ?? rx) * S} fill={fill} opacity={op}/>;
  };
  const anchor = (p) => {                      // where a part's leader line starts
    const R = BRAIN[p];
    if (R.spot) return P(R.spot);
    if (R.stem) return P([0.6, 0.78]);
    const xs = R.poly.map((q) => clamp(q[0], 0.06, 0.94)), ys = R.poly.map((q) => clamp(q[1], 0.08, 0.6));
    return P([xs.reduce((a, b) => a + b, 0) / xs.length, ys.reduce((a, b) => a + b, 0) / ys.length]);
  };
  const fs = B.fs * 0.78;
  return (
    <g>
      <defs><clipPath id={id}><path d={out}/></clipPath></defs>
      {/* cerebellum and brainstem sit behind the cerebrum */}
      <g opacity={lobes}>
        <path d={closed(STEM.map(P))} fill={alpha(C.text, 0.1)} stroke={alpha(C.text, 0.35)} strokeWidth={2}/>
        {(() => {
          const [cx, cy] = P([0.8, 0.7]);
          return (
            <g>
              <ellipse cx={cx} cy={cy} rx={0.13 * S} ry={0.075 * S} fill={alpha(C.text, 0.1)} stroke={alpha(C.text, 0.35)} strokeWidth={2}/>
              {[-0.5, -0.15, 0.2, 0.5].map((q, k) => <path key={k} d={`M${cx - 0.12 * S * Math.sqrt(1 - q * q)},${cy + q * 0.075 * S} Q${cx},${cy + q * 0.075 * S + 6} ${cx + 0.12 * S * Math.sqrt(1 - q * q)},${cy + q * 0.075 * S}`} fill="none" stroke={alpha(C.text, 0.22)} strokeWidth={1.5}/>)}
            </g>
          );
        })()}
      </g>
      <path d={out} fill={alpha(C.panel, 0.9)}/>
      <g opacity={lobes}>
        {Object.entries(LOBE_TINT).map(([p, c]) => shape(p, c, 0.2, p))}
        <g clipPath={`url(#${id})`}>
          {folds.map((f, k) => <path key={k} d={smoothPath(f.map(P))} fill="none" stroke={alpha(C.text, 0.13)} strokeWidth={2} strokeLinecap="round"/>)}
          {[[[0.5, 0], [0.46, 0.2], [0.4, 0.455]], [[0.24, 0.5], [0.42, 0.44], [0.62, 0.4]], [[0.78, 0.05], [0.81, 0.3], [0.84, 0.6]]].map((l, k) => (
            <path key={k} d={smoothPath(l.map(P))} fill="none" stroke={alpha(C.text, 0.42)} strokeWidth={3}/>
          ))}
        </g>
      </g>
      <path d={out} fill="none" stroke={alpha(C.text, 0.7)} strokeWidth={3} pathLength={1} strokeDasharray={`${draw} 1`}/>
      {parts.map((p, j) => {
        const on = clamp((T.t - litAt(j)) / 10), now = T.t >= litAt(j) && (j === parts.length - 1 || T.t < litAt(j + 1));
        if (on <= 0) return null;
        const col = [C.accent, C.cool, C.hot, C.violet][j % 4], R = BRAIN[p];
        const pulse = now ? 0.55 + 0.2 * Math.sin((T.t - litAt(j)) / 5) : 0.42;
        const [ax, ay] = anchor(p), left = vertical ? false : j % 2 === 0;
        const lx = vertical ? B.x0 + B.W * 0.06 : left ? ox - S * 0.04 : ox + S * 1.04;
        const ly = vertical ? oy + S * 0.98 + j * fs * 2.6 : B.y0 + B.H * (0.14 + 0.38 * Math.floor(j / 2)) + (left ? 0 : B.H * 0.08);
        return (
          <g key={p} opacity={on}>
            <g style={{filter: glowF(col, now ? 1 : 0.4)}}>{shape(p, col, pulse, "s")}</g>
            {R.deep && R.spot && <ellipse cx={ax} cy={ay} rx={R.spot[2] * S + 6} ry={(R.spot[3] ?? R.spot[2]) * S + 6} fill="none" stroke={col} strokeWidth={2} strokeDasharray="5 5"/>}
            <circle cx={ax} cy={ay} r={6} fill={col}/>
            {!vertical && <path d={`M${ax},${ay} L${lx + (left ? 14 : -14)},${ly}`} stroke={col} strokeWidth={2.5} fill="none" opacity={0.85}/>}
            <Txt x={lx} y={ly - fs * 0.55} size={fs} color={col} anchor={vertical || !left ? "start" : "end"}>{R.name + (R.deep ? " (deep inside)" : "")}</Txt>
            <Txt x={lx} y={ly + fs * 0.6} size={fs * 0.8} color={C.muted} weight={600} anchor={vertical || !left ? "start" : "end"}>{R.does}</Txt>
          </g>
        );
      })}
    </g>
  );
};

// =================================================================================================================
// spike: a neuron's membrane voltage by the Hodgkin-Huxley equations (squid axon values), with the ions that carry it
// =================================================================================================================
const SPIKE_MODES = {
  single: {T: 25, I: (t) => (t >= 5 && t < 6 ? 20 : 0), pulses: [[5, 1]]},
  threshold: {T: 40, I: (t) => (t >= 5 && t < 6 ? 4 : t >= 20 && t < 21 ? 15 : 0), pulses: [[5, 0.4], [20, 1]]},
  train: {T: 60, I: (t) => (t >= 5 ? 10 : 0), pulses: [[5, 1, true]]},
};
const hh = (mode) => cached(`hh${mode}`, () => {
  const M = SPIKE_MODES[mode], dt = 0.01, out = [];
  let V = -65, m = 0.0529, h = 0.5961, n = 0.3177;
  for (let k = 0; k * dt <= M.T; k++) {
    const t = k * dt;
    const am = Math.abs(V + 40) < 1e-6 ? 1 : (0.1 * (V + 40)) / (1 - Math.exp(-(V + 40) / 10)), bm = 4 * Math.exp(-(V + 65) / 18);
    const ah = 0.07 * Math.exp(-(V + 65) / 20), bh = 1 / (1 + Math.exp(-(V + 35) / 10));
    const an = Math.abs(V + 55) < 1e-6 ? 0.1 : (0.01 * (V + 55)) / (1 - Math.exp(-(V + 55) / 10)), bn = 0.125 * Math.exp(-(V + 65) / 80);
    const iNa = 120 * m ** 3 * h * (V - 50), iK = 36 * n ** 4 * (V + 77);
    if (k % 10 === 0) out.push({t, V, iNa: -iNa, iK});
    V += dt * (M.I(t) - iNa - iK - 0.3 * (V + 54.387));
    m += dt * (am * (1 - m) - bm * m); h += dt * (ah * (1 - h) - bh * h); n += dt * (an * (1 - n) - bn * n);
  }
  return out;
});

export const Spike = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), mode = SPIKE_MODES[e.mode] ? e.mode : "single", M = SPIKE_MODES[mode];
  const data = hh(mode), run = clamp((T.t - 14) / Math.max(40, end - (e.at ?? 0) - 40));
  const upto = Math.max(1, Math.floor(run * (data.length - 1))), now = data[upto];
  // membrane strip on top, voltage plot below
  const mx0 = B.x0 + B.W * 0.06, mx1 = B.x1 - B.W * 0.06, my = B.y0 + B.H * 0.15, mh = B.H * 0.1;
  const px0 = B.x0 + B.W * 0.1, px1 = B.x1 - B.W * 0.04, py0 = B.y0 + B.H * 0.38, py1 = B.y1 - B.H * 0.1;
  const X = (t) => lerp(px0, px1, t / M.T), Y = (v) => lerp(py1, py0, (v + 85) / 140);
  const line = smoothPath(data.slice(0, upto + 1).filter((_, k) => k % 3 === 0 || k === upto).map((d) => [X(d.t), Y(d.V)]));
  const fs = B.fs * 0.7, nCh = 9;
  const na = clamp(now.iNa / 600), kk = clamp(now.iK / 300);
  const rising = upto > 2 && now.V - data[upto - 2].V > 0.05;
  const phase = now.V > -50 && rising ? "sodium gates open: Na+ rushes in" : now.V > -50 ? "potassium gates open: K+ flows out"
    : now.V < -70 ? "a brief undershoot below rest" : now.V > -62 ? "a nudge... is it past the threshold?" : "at rest, holding a charge";
  return (
    <g opacity={clamp(T.t / 10)}>
      {/* the membrane: outside above, inside below, channels across it */}
      <rect x={mx0} y={my} width={mx1 - mx0} height={mh} rx={mh / 2} fill={alpha(C.text, 0.08)} stroke={alpha(C.text, 0.3)} strokeWidth={2}/>
      <Txt x={mx0} y={my - fs * 0.9} size={fs * 0.8} color={C.muted} anchor="start" weight={600}>outside the cell</Txt>
      <Txt x={mx0} y={my + mh + fs * 0.9} size={fs * 0.8} color={C.muted} anchor="start" weight={600}>inside</Txt>
      {Array.from({length: nCh}, (_, c) => {
        const x = lerp(mx0 + B.W * 0.2, mx1 - B.W * 0.04, c / (nCh - 1)), isNa = c % 2 === 0, open = isNa ? na : kk;
        const col = isNa ? C.accent : C.cool;
        return (
          <g key={c}>
            <rect x={x - 9} y={my - 4} width={18} height={mh + 8} rx={6} fill={alpha(col, 0.2 + 0.6 * open)} stroke={col} strokeWidth={2}/>
            {Array.from({length: 3}, (_, q) => {
              if (open < 0.08) return null;
              const u = ((frame * (0.03 + 0.05 * open) + q / 3 + c * 0.13) % 1), y = isNa ? lerp(my - mh * 1.2, my + mh * 2.2, u) : lerp(my + mh * 2.2, my - mh * 1.2, u);
              return <circle key={q} cx={x + (q - 1) * 4} cy={y} r={6} fill={col} opacity={open * Math.sin(Math.PI * u)}/>;
            })}
          </g>
        );
      })}
      <g>
        <circle cx={mx0 + B.W * 0.05} cy={my + mh / 2} r={8} fill={C.accent}/>
        <Txt x={mx0 + B.W * 0.05 + 16} y={my + mh / 2} size={fs * 0.75} color={C.accent} anchor="start">Na+</Txt>
        <circle cx={mx0 + B.W * 0.11} cy={my + mh / 2} r={8} fill={C.cool}/>
        <Txt x={mx0 + B.W * 0.11 + 16} y={my + mh / 2} size={fs * 0.75} color={C.cool} anchor="start">K+</Txt>
      </g>
      {/* the voltage over time */}
      <path d={`M${px0},${py0} L${px0},${py1} L${px1},${py1}`} fill="none" stroke={alpha(C.text, 0.4)} strokeWidth={2}/>
      {[40, 0, -55, -65].map((v) => (
        <g key={v}>
          <path d={`M${px0},${Y(v)} L${px1},${Y(v)}`} stroke={alpha(C.text, v === -55 ? 0.35 : 0.1)} strokeWidth={v === -55 ? 2 : 1} strokeDasharray={v === -55 ? "8 8" : ""}/>
          {v !== -55 && <Txt x={px0 - 10} y={Y(v)} size={fs * 0.7} color={C.muted} anchor="end" weight={600}>{`${v} mV`}</Txt>}
        </g>
      ))}
      <Txt x={px1} y={Y(-55) - fs * 0.6} size={fs * 0.7} color={C.muted} anchor="end" weight={600}>threshold</Txt>
      <Txt x={px1} y={py1 + fs * 0.8} size={fs * 0.7} color={C.muted} anchor="end" weight={600}>{`${M.T} milliseconds`}</Txt>
      {M.pulses.map(([t0, s, hold], k) => (
        <g key={k} opacity={clamp((now.t - t0 + 0.5) * 2)}>
          <path d={hold ? `M${X(t0)},${py1 + 14} L${X(t0)},${py1 + 4} L${px1},${py1 + 4}` : `M${X(t0)},${py1 + 4 + 30 * s} L${X(t0)},${py1 + 4}`} stroke={C.violet} strokeWidth={4} fill="none"/>
          <Txt x={X(t0)} y={py1 + fs * 1.3} size={fs * 0.7} color={C.violet} weight={700}>{hold ? "steady push" : s < 1 ? "small push" : "push"}</Txt>
        </g>
      ))}
      <path d={line} fill="none" stroke={C.accent} strokeWidth={5} style={{filter: glowF(C.accent, 0.6)}}/>
      <circle cx={X(now.t)} cy={Y(now.V)} r={9} fill={C.text}/>
      <Txt x={B.cx} y={B.y0 + B.H * 0.31} size={fs} color={C.text}>{phase}</Txt>
      {mode === "threshold" && now.t > 26 && <Txt x={X(5)} y={Y(-48)} size={fs * 0.75} color={C.muted} weight={700}>too small: no spike</Txt>}
      {mode === "threshold" && now.t > 26 && <Txt x={X(20)} y={Y(52)} size={fs * 0.75} color={C.accent} weight={700}>past threshold: full spike</Txt>}
    </g>
  );
};

// =================================================================================================================
// stroop: colour words in matching and clashing inks; naming the ink is slower when the word disagrees
// =================================================================================================================
const INKS = [["RED", "#ff4d4d"], ["BLUE", "#4c8df0"], ["GREEN", "#3ccf6e"], ["YELLOW", "#ffd23f"], ["PURPLE", "#b07cf0"], ["ORANGE", "#ff8c3a"]];
export const Stroop = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), rows = clamp(Math.round(e.rows || 3), 2, 4), cols = 4;
  const grid = cached(`stroop${rows}`, () => {
    const r = rng(rows * 31 + 5), pick = () => Math.floor(r() * INKS.length);
    return Array.from({length: rows * cols}, () => {
      const w = pick();
      let ink = pick();
      while (ink === w) ink = pick();
      return {w, ink, same: pick()};
    });
  });
  const panels = vertical ? [[B.x0, B.y0, B.x1, B.cy - 10], [B.x0, B.cy + 10, B.x1, B.y1]] : [[B.x0, B.y0, B.cx - 20, B.y1], [B.cx + 20, B.y0, B.x1, B.y1]];
  const fs = Math.min(B.fs * 0.95, ((panels[0][2] - panels[0][0]) / cols) * 0.18);
  // frames per word: the clashing panel ends near the shot's end, the matching one reads in about 60% of that time
  const start = 30, slow = Math.max(6, ((end - (e.at ?? 0)) * 0.85 - start) / (rows * cols)), speeds = [slow * 0.6, slow];
  return (
    <g opacity={clamp(T.t / 10)}>
      <Txt x={B.cx} y={B.y0 + fs * 0.4} size={fs * 0.8} color={C.text}>say the colour of the ink, not the word</Txt>
      {panels.map(([x0, y0, x1, y1], side) => {
        const done = Math.floor((T.t - start) / speeds[side]), w = (x1 - x0) / cols, h = (y1 - y0 - fs * 3) / rows;
        const fin = done >= rows * cols;
        return (
          <g key={side}>
            <Txt x={(x0 + x1) / 2} y={y0 + fs * 1.6} size={fs * 0.7} color={side ? C.hot : C.cool} weight={700}>{side ? "word and ink clash" : "word and ink match"}</Txt>
            {grid.map((g, k) => {
              const word = side ? g.w : g.same, ink = side ? g.ink : g.same, c = k % cols, rr = Math.floor(k / cols);
              const x = x0 + w * (c + 0.5), y = y0 + fs * 3 + h * (rr + 0.5), said = k < done, cur = k === done;
              return (
                <g key={k} opacity={pop(T.t - 6 - k * 0.8)}>
                  {cur && <rect x={x - w * 0.46} y={y - fs * 0.7} width={w * 0.92} height={fs * 1.4} rx={10} fill="none" stroke={C.text} strokeWidth={3}/>}
                  <text x={x} y={y} fontSize={fs} fontFamily={FONT.body} fontWeight={900} textAnchor="middle" dominantBaseline="central"
                        fill={INKS[ink][1]} opacity={said ? 0.35 : 1}>{INKS[word][0]}</text>
                </g>
              );
            })}
            {fin && <Txt x={(x0 + x1) / 2} y={y1 - fs * 0.2} size={fs * 0.7} color={side ? C.hot : C.cool} op={clamp((T.t - start - rows * cols * speeds[side]) / 10)}>done</Txt>}
          </g>
        );
      })}
    </g>
  );
};

// =================================================================================================================
// forgetting: Ebbinghaus' curve, memory fading exponentially; each review resets it and makes it fade slower
// =================================================================================================================
const retention = (t, reviews, S0, gain) => {
  let last = 0, S = S0;
  for (const r of reviews) { if (r <= t) { last = r; S *= gain; } }
  return Math.exp(-(t - last) / S);
};
export const Forgetting = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), days = e.days || 30, S0 = e.stability || 1, gain = e.gain || 2.5;
  const reviews = (e.reviews || []).filter((d) => d > 0 && d < days);
  const x0 = B.x0 + B.W * 0.1, x1 = B.x1 - B.W * 0.16, y0 = B.y0 + B.H * 0.08, y1 = B.y1 - B.H * 0.14;
  const X = (d) => lerp(x0, x1, d / days), Y = (r) => lerp(y1, y0, r);
  const grow = clamp((T.t - 12) / Math.max(40, (end - (e.at ?? 0)) * 0.6)), upto = days * grow, fs = B.fs * 0.72;
  const curve = (rv) => {
    const pts = [];
    for (let k = 0; k <= 400; k++) {
      const d = (k / 400) * upto, r = retention(d, rv, S0, gain);
      for (const v of rv) if (v > (k - 1) / 400 * upto && v <= d && k) pts.push([X(v), Y(retention(v - 1e-6, rv, S0, gain))], [X(v), Y(1)]);
      pts.push([X(d), Y(r)]);
    }
    return `M${pts.map((p) => p.join(",")).join("L")}`;
  };
  const endNo = retention(upto, [], S0, gain), endRv = retention(upto, reviews, S0, gain);
  const step = [1, 2, 5, 7, 10, 14, 15, 20, 30].find((q) => q >= days / 5) || 30;
  const ticks = Array.from({length: Math.floor(days / step) + 1}, (_, k) => k * step);
  return (
    <g opacity={clamp(T.t / 10)}>
      <path d={`M${x0},${y0} L${x0},${y1} L${x1},${y1}`} fill="none" stroke={alpha(C.text, 0.4)} strokeWidth={2}/>
      {[1, 0.5, 0].map((r) => <Txt key={r} x={x0 - 12} y={Y(r)} size={fs * 0.75} color={C.muted} anchor="end" weight={600}>{`${r * 100}%`}</Txt>)}
      {ticks.map((d) => <Txt key={d} x={X(d)} y={y1 + fs * 0.9} size={fs * 0.75} color={C.muted} weight={600}>{`day ${d}`}</Txt>)}
      <Txt x={x0 - 12} y={y0 - fs * 1.3} size={fs * 0.75} color={C.muted} anchor="end" weight={700}>remembered</Txt>
      {reviews.map((d, k) => (
        <g key={k} opacity={clamp((upto - d) * 4)}>
          <path d={`M${X(d)},${y1} L${X(d)},${Y(1)}`} stroke={alpha(C.cool, 0.35)} strokeWidth={2} strokeDasharray="6 6"/>
          <circle cx={X(d)} cy={Y(1)} r={8} fill={C.cool}/>
          {k === reviews.length - 1 && <Txt x={X(d) + 14} y={Y(1) - fs * 0.7} size={fs * 0.75} color={C.cool} anchor="start">review</Txt>}
        </g>
      ))}
      <path d={curve([])} fill="none" stroke={C.hot} strokeWidth={4} opacity={0.9}/>
      {reviews.length > 0 && <path d={curve(reviews)} fill="none" stroke={C.cool} strokeWidth={5} style={{filter: glowF(C.cool, 0.5)}}/>}
      <Txt x={X(upto) + 14} y={Y(endNo)} size={fs * 0.8} color={C.hot} anchor="start">{`${Math.round(endNo * 100)}% never reviewed`}</Txt>
      {reviews.length > 0 && <Txt x={X(upto) + 14} y={Math.min(Y(endRv), Y(endNo) - fs * 1.2)} size={fs * 0.8} color={C.cool} anchor="start">{`${Math.round(endRv * 100)}% with reviews`}</Txt>}
      <Para maxW={B.W * 0.96} x={B.cx} y={B.y1 - fs * 0.2} size={fs * 0.7} color={C.muted} weight={600} op={clamp((grow - 0.9) * 10)}>a simple model: each review makes the memory fade slower</Para>
    </g>
  );
};

// =================================================================================================================
// conditioning: Pavlov's pairing learned by the Rescorla-Wagner rule (dV = rate x (1 - V) when the reward comes,
// dV = rate x (0 - V) when the cue comes alone); the response grows with V
// =================================================================================================================
export const Conditioning = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), nA = e.trials || 10, nE = e.extinction ?? 8, rate = e.rate || 0.3, n = nA + nE;
  const V = [0];
  for (let k = 0; k < n; k++) V.push(V[k] + rate * ((k < nA ? 1 : 0) - V[k]));
  const per = Math.max(8, (end - (e.at ?? 0) - 40) / n), trial = Math.min(n - 1, Math.max(0, Math.floor((T.t - 20) / per)));
  const inT = T.t - 20 >= n * per ? 1 : clamp(((T.t - 20) % per) / per), started = T.t >= 20, paired = trial < nA;
  const fs = B.fs * 0.72, cue = e.cue || "bell", reward = e.reward || "food";
  // the trial on top
  const ty = B.y0 + B.H * 0.17, ic = Math.min(B.H * 0.2, B.W * 0.08);
  const resp = V[trial + 1] * clamp((inT - 0.35) * 3);
  // the learning curve below
  const x0 = B.x0 + B.W * 0.1, x1 = B.x1 - B.W * 0.06, y0 = B.y0 + B.H * 0.44, y1 = B.y1 - B.H * 0.12;
  const X = (k) => lerp(x0, x1, k / n), Y = (v) => lerp(y1, y0, v);
  const shown = started ? trial + (inT > 0.5 ? 1 : 0) : 0;
  return (
    <g opacity={clamp(T.t / 10)}>
      <g opacity={started ? 1 : 0}>
        <Ico name={e.cue_icon || "bell"} x={B.x0 + B.W * 0.22} y={ty} size={ic} color={C.accent} op={clamp(inT * 6)}/>
        <Txt x={B.x0 + B.W * 0.22} y={ty + ic * 0.75} size={fs * 0.75} color={C.accent}>{cue}</Txt>
        <Txt x={B.x0 + B.W * 0.33} y={ty} size={fs} color={C.muted}>{paired ? "+" : ""}</Txt>
        <g opacity={paired ? clamp((inT - 0.2) * 6) : 0.18}>
          <Ico name={e.reward_icon || "bone"} x={B.x0 + B.W * 0.44} y={ty} size={ic} color={C.cool}/>
          <Txt x={B.x0 + B.W * 0.44} y={ty + ic * 0.75} size={fs * 0.75} color={C.cool}>{paired ? reward : `no ${reward}`}</Txt>
        </g>
        <Ico name={e.subject_icon || "dog"} x={B.x0 + B.W * 0.62} y={ty} size={ic * 1.2} color={C.text}/>
        <rect x={B.x0 + B.W * 0.7} y={ty - ic * 0.15} width={B.W * 0.2} height={ic * 0.3} rx={ic * 0.15} fill={alpha(C.text, 0.1)}/>
        <rect x={B.x0 + B.W * 0.7} y={ty - ic * 0.15} width={B.W * 0.2 * resp} height={ic * 0.3} rx={ic * 0.15} fill={C.hot} style={{filter: glowF(C.hot, resp)}}/>
        <Txt x={B.x0 + B.W * 0.8} y={ty + ic * 0.6} size={fs * 0.7} color={C.muted} weight={600}>response to the {cue} alone</Txt>
        <Txt x={B.x0 + B.W * 0.06} y={ty} size={fs * 0.8} color={C.muted} anchor="start">{`trial ${trial + 1}`}</Txt>
      </g>
      <rect x={X(0)} y={y0} width={X(nA) - X(0)} height={y1 - y0} fill={alpha(C.cool, 0.06)}/>
      {nE > 0 && <rect x={X(nA)} y={y0} width={X(n) - X(nA)} height={y1 - y0} fill={alpha(C.hot, 0.06)}/>}
      <Txt x={(X(0) + X(nA)) / 2} y={y1 + fs * 0.9} size={fs * 0.7} color={C.cool} weight={700}>{`${cue} + ${reward}`}</Txt>
      {nE > 0 && <Txt x={(X(nA) + X(n)) / 2} y={y1 + fs * 0.9} size={fs * 0.7} color={C.hot} weight={700}>{`${cue} alone`}</Txt>}
      <path d={`M${x0},${y0} L${x0},${y1} L${x1},${y1}`} fill="none" stroke={alpha(C.text, 0.4)} strokeWidth={2}/>
      <Txt x={x0 - 12} y={Y(1)} size={fs * 0.7} color={C.muted} anchor="end" weight={600}>learned</Txt>
      <Txt x={x0 - 12} y={Y(0)} size={fs * 0.7} color={C.muted} anchor="end" weight={600}>none</Txt>
      <path d={`M${V.slice(0, shown + 1).map((v, k) => `${X(k)},${Y(v)}`).join("L")}`} fill="none" stroke={C.accent} strokeWidth={5} style={{filter: glowF(C.accent, 0.5)}}/>
      {V.slice(1, shown + 1).map((v, k) => <circle key={k} cx={X(k + 1)} cy={Y(v)} r={6} fill={k < nA ? C.cool : C.hot}/>)}
    </g>
  );
};

// =================================================================================================================
// conformity: Asch's line test; the group gives the same wrong answer, then the real subject must answer
// =================================================================================================================
export const Conformity = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), N = clamp(Math.round(e.people || 7), 4, 9), ally = !!e.ally;
  const fs = B.fs * 0.75;
  // the card: one line on the left, three to choose from on the right (B is the true match)
  const cx0 = B.x0 + B.W * 0.04, cw = B.W * (vertical ? 0.92 : 0.38), cy0 = B.y0 + B.H * 0.04, ch = B.H * (vertical ? 0.32 : 0.66);
  const L = ch * 0.55, base = cy0 + ch * 0.82, lens = [0.75, 1, 1.3];
  const per = Math.max(10, (end - (e.at ?? 0) - 90) / (N + 2)), turn = Math.floor((T.t - 30) / per);
  const said = (k) => (k === N - 1 ? (ally ? "B" : "A") : ally && k === 1 ? "B" : "A");
  const px0 = vertical ? B.x0 + B.W * 0.06 : B.x0 + B.W * 0.48, px1 = B.x1 - B.W * 0.03, py = vertical ? B.y0 + B.H * 0.66 : B.y0 + B.H * 0.42;  // a tall box: below the card
  const sz = Math.min((px1 - px0) / N * 0.7, B.H * 0.16);
  const done = turn >= N + 1;
  return (
    <g opacity={clamp(T.t / 10)}>
      <rect x={cx0} y={cy0} width={cw} height={ch} rx={16} fill={alpha(C.text, 0.94)}/>
      <path d={`M${cx0 + cw * 0.16},${base} L${cx0 + cw * 0.16},${base - L}`} stroke="#111" strokeWidth={8}/>
      <text x={cx0 + cw * 0.16} y={base + 30} fontSize={fs} fontFamily={FONT.body} fontWeight={800} textAnchor="middle" fill="#111">X</text>
      <path d={`M${cx0 + cw * 0.34},${cy0 + 14} L${cx0 + cw * 0.34},${cy0 + ch - 14}`} stroke="#999" strokeWidth={2}/>
      {lens.map((l, k) => {
        const x = cx0 + cw * (0.5 + 0.17 * k);
        return (
          <g key={k}>
            <path d={`M${x},${base} L${x},${base - L * l * 0.8}`} stroke="#111" strokeWidth={8}/>
            <text x={x} y={base + 30} fontSize={fs} fontFamily={FONT.body} fontWeight={800} textAnchor="middle" fill="#111">{"ABC"[k]}</text>
          </g>
        );
      })}
      <Txt x={cx0 + cw / 2} y={cy0 + ch + fs * 0.9} size={fs * 0.75} color={C.muted} weight={600}>which line matches X?</Txt>
      {Array.from({length: N}, (_, k) => {
        const x = lerp(px0 + sz * 0.6, px1 - sz * 0.6, k / (N - 1)), me = k === N - 1, talks = turn >= k;
        const thinking = me && turn === k && ((T.t - 30) % per) < per * 0.6;
        const ans = said(k), right = ans === "B";
        return (
          <g key={k} opacity={pop(T.t - 8 - k * 2)}>
            <Ico name="user-round" x={x} y={py} size={sz} color={me ? C.accent : alpha(C.text, 0.75)}/>
            {me && <Txt x={x} y={py + sz * 0.8} size={fs * 0.7} color={C.accent}>the real subject</Txt>}
            {talks && (
              <g opacity={clamp(((T.t - 30) - k * per) / 6)}>
                <rect x={x - sz * 0.32} y={py - sz * 1.25} width={sz * 0.64} height={sz * 0.55} rx={10} fill={right ? C.cool : C.hot}/>
                <text x={x} y={py - sz * 0.97} fontSize={sz * 0.36} fontFamily={FONT.body} fontWeight={900} textAnchor="middle" dominantBaseline="central" fill="#111">{thinking ? "…" : ans}</text>
              </g>
            )}
          </g>
        );
      })}
      <g opacity={done ? clamp((T.t - 30 - (N + 1) * per) / 12) : 0}>
        <Para x={vertical ? B.cx : (px0 + px1) / 2} y={vertical ? B.y1 - fs * 3.2 : B.y0 + B.H * 0.75} size={fs * 0.85} color={C.text} maxW={vertical ? B.W * 0.96 : px1 - px0}>
          {ally ? "with just one ally, going along fell by about four fifths" : "about a third of answers went with the wrong group"}</Para>
        {!ally && <Para x={vertical ? B.cx : (px0 + px1) / 2} y={vertical ? B.y1 - fs * 1.6 : B.y0 + B.H * 0.75 + fs * 1.3} size={fs * 0.75} color={C.muted} weight={600} maxW={vertical ? B.W * 0.96 : px1 - px0}>three in four people went along at least once (Asch, 1950s)</Para>}
      </g>
    </g>
  );
};

// =================================================================================================================
// dilemma: a round-robin prisoner's dilemma tournament (Axelrod's payoffs 3/3, 5/0, 1/1), each match played out
// =================================================================================================================
const PAY = {CC: [3, 3], CD: [0, 5], DC: [5, 0], DD: [1, 1]};
export const STRATEGIES = {
  "tit for tat": (me, op) => (op.length ? op[op.length - 1] : "C"),
  "always cooperate": () => "C",
  "always defect": () => "D",
  "grudger": (me, op) => (op.includes("D") ? "D" : "C"),
  "pavlov": (me, op) => (!me.length ? "C" : op[op.length - 1] === "C" ? me[me.length - 1] : me[me.length - 1] === "C" ? "D" : "C"),
  "tit for two tats": (me, op) => (op.length >= 2 && op[op.length - 1] === "D" && op[op.length - 2] === "D" ? "D" : "C"),
  "suspicious tit for tat": (me, op) => (op.length ? op[op.length - 1] : "D"),
  "random": (me, op, r) => (r() < 0.5 ? "C" : "D"),
};
const tournament = (names, rounds) => cached(`ipd${names.join("|")}${rounds}`, () => {
  const matches = [];
  names.forEach((a, i) => names.forEach((b, j) => {
    if (j < i) return;
    const r = rng(i * 7 + j + 1), ma = [], mb = [], sa = [0], sb = [0];
    for (let k = 0; k < rounds; k++) {
      const x = STRATEGIES[a](ma, mb, r), y = STRATEGIES[b](mb, ma, r), p = PAY[x + y];
      ma.push(x); mb.push(y); sa.push(sa[k] + p[0]); sb.push(sb[k] + p[1]);
    }
    matches.push({i, j, ma, mb, sa, sb});
  }));
  return matches;
});
export const Dilemma = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end);
  const names = (e.strategies || []).filter((s) => STRATEGIES[s]), rounds = e.rounds || 100;
  if (names.length < 2) return null;
  const matches = tournament(names, rounds), M = matches.length;
  const run = clamp((T.t - 24) / Math.max(60, (end - (e.at ?? 0)) * 0.7)), pos = run * M;
  const cur = Math.min(M - 1, Math.floor(pos)), part = run >= 1 ? 1 : pos - cur;
  const score = names.map(() => 0);
  matches.forEach((m, q) => {
    const upto = q < cur ? rounds : q === cur ? Math.floor(part * rounds) : 0;
    score[m.i] += m.sa[upto];
    if (m.j !== m.i) score[m.j] += m.sb[upto];
  });
  const fs = B.fs * 0.7, max = Math.max(1, ...score), order = names.map((_, k) => k).sort((a, b) => score[b] - score[a] || a - b);
  const rank = names.map((_, k) => order.indexOf(k));
  // payoff card, the current match's moves, the standings
  const gx = B.x0 + B.W * (vertical ? 0.2 : 0.02), gy = B.y0 + B.H * 0.02, cell = vertical ? B.W * 0.14 : Math.min(B.W * 0.07, B.H * 0.15);
  const m = matches[cur], seen = Math.floor(part * rounds), show = Math.min(seen, 40), from = seen - show;
  const sq = Math.min((B.W * (vertical ? 0.9 : 0.5)) / 40, fs * 0.7);
  const bx0 = vertical ? B.x0 + B.W * 0.3 : B.x0 + B.W * 0.42, bx1 = B.x1 - B.W * 0.1, by0 = B.y0 + B.H * (vertical ? 0.46 : 0.3), rh = (B.y1 - by0) / names.length;
  return (
    <g opacity={clamp(T.t / 10)}>
      {[["C", "C"], ["C", "D"], ["D", "C"], ["D", "D"]].map(([a, b], k) => {
        const x = gx + cell * (1 + (k % 2)), y = gy + cell * (0.6 + Math.floor(k / 2) * 0.55), p = PAY[a + b];
        return (
          <g key={k}>
            <rect x={x} y={y} width={cell} height={cell * 0.55} fill={alpha(a === "C" && b === "C" ? C.cool : a === "D" && b === "D" ? C.hot : C.violet, 0.22)} stroke={alpha(C.text, 0.25)}/>
            <Txt x={x + cell / 2} y={y + cell * 0.275} size={fs * 0.7} color={C.text}>{`${p[0]} / ${p[1]}`}</Txt>
          </g>
        );
      })}
      <Txt x={gx + cell * 1.5} y={gy + cell * 0.35} size={fs * 0.6} color={C.cool} weight={700}>share</Txt>
      <Txt x={gx + cell * 2.5} y={gy + cell * 0.35} size={fs * 0.6} color={C.hot} weight={700}>cheat</Txt>
      <Txt x={gx + cell * 0.9} y={gy + cell * 0.875} size={fs * 0.6} color={C.cool} anchor="end" weight={700}>share</Txt>
      <Txt x={gx + cell * 0.9} y={gy + cell * 1.425} size={fs * 0.6} color={C.hot} anchor="end" weight={700}>cheat</Txt>
      <g transform={vertical ? `translate(${B.x0 + B.W * 0.04},${gy + cell * 1.9})` : `translate(${gx + cell * 3.6},${gy + cell * 0.3})`}>
        <Txt x={0} y={0} size={fs * 0.8} color={C.text} anchor="start">{`${names[m.i]}  vs  ${names[m.j]}`}</Txt>
        {[m.ma, m.mb].map((mv, r) => mv.slice(from, seen).map((x, k) => (
          <rect key={`${r}${k}`} x={k * sq * 1.15} y={fs * 0.8 + r * sq * 1.3} width={sq} height={sq} rx={3} fill={x === "C" ? C.cool : C.hot}/>
        )))}
      </g>
      {names.map((s, k) => {
        const y = by0 + rh * (rank[k] + 0.5), w = (bx1 - bx0) * (score[k] / max), top = run >= 1 && rank[k] === 0;
        return (
          <g key={s}>
            <Txt x={bx0 - 14} y={y} size={fs * 0.8} color={top ? C.accent : C.text} anchor="end">{s}</Txt>
            <rect x={bx0} y={y - rh * 0.3} width={Math.max(2, w)} height={rh * 0.6} rx={rh * 0.2} fill={top ? C.accent : alpha(C.text, 0.35)} style={top ? {filter: glowF(C.accent, 0.8)} : undefined}/>
            <Txt x={bx0 + w + 12} y={y} size={fs * 0.7} color={C.muted} anchor="start" weight={700}>{String(score[k])}</Txt>
          </g>
        );
      })}
    </g>
  );
};

export const MIND2 = {brain: Brain, spike: Spike, stroop: Stroop, forgetting: Forgetting, conditioning: Conditioning,
  conformity: Conformity, dilemma: Dilemma};
