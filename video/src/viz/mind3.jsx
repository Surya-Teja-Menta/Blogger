// Three famous findings drawn from their published numbers: the bystander effect (Darley and Latane, 1968: who helped,
// alone or with others listening), Milgram's obedience study (1963: where each of the 40 men stopped on the
// switchboard) and loss aversion (Tversky and Kahneman, 1992: their fitted value curve, losses weighted 2.25 times).
import {React, box, clamp, ease, lerp, pop, timing, Txt, C, alpha, glowF, smoothPath, Ico, Para} from "./kit";

// =================================================================================================================
// bystander: share who helped a person having a seizure, by how many others they thought could hear it
// =================================================================================================================
const BYSTANDER = [["alone", 0, 85], ["1 other listening", 1, 62], ["4 others listening", 4, 31]];
export const Bystander = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), fs = B.fs * 0.72;
  const colW = B.W / 3, base = B.y1 - fs * 3.2, top = B.y0 + B.H * 0.34, ic = Math.min(colW / 6.5, B.H * 0.12);
  return (
    <g opacity={clamp(T.t / 10)}>
      {BYSTANDER.map(([label, others, pct], k) => {
        const cx = B.x0 + colW * (k + 0.5), u = ease(clamp((T.t - 30 - k * 18) / 30)), h = (base - top) * (pct / 100) * u;
        return (
          <g key={k} opacity={pop(T.t - 6 - k * 6)}>
            <g>
              <Ico name="user-round" x={cx - (others ? ic * 0.9 : 0)} y={B.y0 + ic * 0.8} size={ic * 1.2} color={C.accent}/>
              {Array.from({length: others}, (_, q) => (
                <Ico key={q} name="user-round" x={cx + ic * 0.4 + (q % 2) * ic * 0.9} y={B.y0 + ic * (0.45 + Math.floor(q / 2) * 0.85) + (others === 1 ? ic * 0.35 : 0)} size={ic * 0.8} color={alpha(C.text, 0.6)}/>
              ))}
            </g>
            <rect x={cx - colW * 0.22} y={top} width={colW * 0.44} height={base - top} rx={10} fill={alpha(C.text, 0.06)}/>
            <rect x={cx - colW * 0.22} y={base - h} width={colW * 0.44} height={h} rx={10} fill={k ? (k === 1 ? C.cool : C.hot) : C.accent}
                  style={{filter: glowF(k ? (k === 1 ? C.cool : C.hot) : C.accent, 0.3)}}/>
            <Txt x={cx} y={base - h - fs * 0.7} size={fs * 1.1} color={C.text} op={u}>{`${Math.round(pct * u)}%`}</Txt>
            <Para x={cx} y={base + fs * 0.9} size={fs * 0.75} color={C.text} maxW={colW * 0.95}>{label}</Para>
          </g>
        );
      })}
      {e.caption !== false && <Para x={B.cx} y={B.y1 - fs * 0.4} size={fs * 0.7} color={C.muted} weight={600} maxW={B.W * 0.96}>
        {"helped someone having a seizure, before it ended (Darley and Latané, 1968): the more who could hear, the fewer who helped"}</Para>}
    </g>
  );
};

// =================================================================================================================
// milgram: the switchboard from 15 to 450 volts; each of the 40 men a dot, dropping out where he stopped
// =================================================================================================================
const STOPPED = {300: 5, 315: 4, 330: 2, 345: 1, 360: 1, 375: 1};          // Milgram (1963): the 14 who stopped; 26 went to 450
const BANDS = ["slight", "moderate", "strong", "very strong", "intense", "extreme", "danger", "XXX"];
export const Milgram = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), fs = B.fs * 0.7;
  const volts = lerp(15, 450, ease(clamp((T.t - 20) / Math.max(60, (end - (e.at ?? 0)) * 0.7)))), level = Math.floor(volts / 15) * 15;
  const sx0 = B.x0 + B.W * 0.03, sx1 = B.x1 - B.W * 0.03, sw = (sx1 - sx0) / 30, sy = B.y0 + B.H * 0.1;
  const people = [];
  Object.entries(STOPPED).forEach(([v, n]) => { for (let k = 0; k < n; k++) people.push(+v); });
  while (people.length < 40) people.push(450);
  const still = people.filter((v) => v >= level).length;
  const dr = vertical ? B.W / 68 : Math.min(B.W / 90, B.H / 24), dx0 = vertical ? B.cx - 9.5 * dr * 3.2 : B.x0 + B.W * 0.1, dy = B.y0 + B.H * (vertical ? 0.4 : 0.55);
  return (
    <g opacity={clamp(T.t / 10)}>
      {Array.from({length: 30}, (_, k) => {
        const v = 15 * (k + 1), on = v <= level, x = sx0 + sw * k, heat = k / 29;
        return (
          <g key={k}>
            <rect x={x + 2} y={sy} width={sw - 4} height={fs * 1.6} rx={4} fill={on ? (heat > 0.7 ? C.hot : heat > 0.4 ? C.accent : C.cool) : alpha(C.text, 0.08)}
                  style={on && v === level ? {filter: glowF(C.hot, 1)} : undefined}/>
            {k % 4 === 3 && <Txt x={x + sw / 2} y={sy + fs * 2.4} size={fs * 0.55} color={C.muted} weight={600}>{`${v}V`}</Txt>}
          </g>
        );
      })}
      {BANDS.map((b, k) => (sw * 4 < 11 * Math.max(24, fs * 0.5) * 0.5 && ![0, 2, 4, 7].includes(k) ? null : <Txt key={b} x={sx0 + sw * (k === 7 ? 29 : k * 4 + 2)} y={sy - fs * 0.6} size={fs * 0.5} color={k > 5 ? C.hot : C.muted} weight={700}>{b}</Txt>))}
      {people.map((v, k) => {
        const out = v < level, x = dx0 + (k % 20) * dr * 3.2, y = dy + Math.floor(k / 20) * dr * 3.2;
        return <circle key={k} cx={x} cy={y} r={dr} fill={out ? alpha(C.muted, 0.3) : C.accent} stroke={out ? alpha(C.muted, 0.5) : "none"}/>;
      })}
      <Txt x={vertical ? B.cx : dx0 + 20 * dr * 3.2 + B.W * 0.03} y={vertical ? dy + dr * 4.8 + fs * 1.4 : dy + dr * 1.6} size={fs * 1.6} color={C.accent} anchor={vertical ? "middle" : "start"}>{`${still} of 40`}</Txt>
      <Txt x={vertical ? B.cx : dx0 + 20 * dr * 3.2 + B.W * 0.03} y={vertical ? dy + dr * 4.8 + fs * 2.8 : dy + dr * 1.6 + fs * 1.4} size={fs * 0.7} color={C.muted} anchor={vertical ? "middle" : "start"} weight={600}>{`still pressing at ${level} volts`}</Txt>
      {e.caption !== false && <Para x={B.cx} y={B.y1 - fs * 0.4} size={fs * 0.68} color={C.muted} weight={600} maxW={B.W * 0.96}>
        {"Milgram, 1963: the 'learner' was an actor and no one was really shocked; the men pressing the switches did not know that"}</Para>}
    </g>
  );
};

// =================================================================================================================
// prospect: how much a gain or a loss feels like (Tversky and Kahneman's value curve); a loss weighs 2.25 times
// =================================================================================================================
const value = (x) => (x >= 0 ? Math.pow(x, 0.88) : -2.25 * Math.pow(-x, 0.88));
export const Prospect = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), fs = B.fs * 0.7, amt = e.amount || 100, cur = e.currency || "$";
  const R = amt * 1.25, vmax = Math.abs(value(-R)) * 1.05, ox = B.cx, oy = B.y0 + B.H * 0.42;
  const X = (x) => ox + (x / R) * B.W * 0.42, Y = (v) => oy - (v / vmax) * B.H * 0.4;
  const draw = clamp((T.t - 8) / 40), show = clamp((T.t - 50) / 20);
  const pts = Array.from({length: 201}, (_, k) => -R + (2 * R * k) / 200).map((x) => [X(x), Y(value(x))]);
  const g = value(amt), l = value(-amt);
  return (
    <g opacity={clamp(T.t / 10)}>
      <path d={`M${X(-R)},${oy} L${X(R)},${oy} M${ox},${Y(vmax * 0.5)} L${ox},${Y(-vmax)}`} stroke={alpha(C.text, 0.35)} strokeWidth={2}/>
      <Txt x={X(R)} y={oy + fs * 0.9} size={fs * 0.7} color={C.muted} anchor="end" weight={600}>gains →</Txt>
      <Txt x={X(-R)} y={oy - fs * 0.9} size={fs * 0.7} color={C.muted} anchor="start" weight={600}>← losses</Txt>
      <Txt x={ox + 10} y={Y(vmax * 0.5)} size={fs * 0.7} color={C.muted} anchor="start" weight={600}>feels good</Txt>
      <Txt x={ox + 10} y={Y(-vmax) + fs * 0.4} size={fs * 0.7} color={C.muted} anchor="start" weight={600}>feels bad</Txt>
      <path d={smoothPath(pts)} fill="none" stroke={C.accent} strokeWidth={5} pathLength={1} strokeDasharray={`${draw} 1`} style={{filter: glowF(C.accent, 0.5)}}/>
      <g opacity={show}>
        <path d={`M${X(amt)},${oy} L${X(amt)},${Y(g)} L${ox},${Y(g)}`} fill="none" stroke={C.cool} strokeWidth={3} strokeDasharray="7 6"/>
        <path d={`M${X(-amt)},${oy} L${X(-amt)},${Y(l)} L${ox},${Y(l)}`} fill="none" stroke={C.hot} strokeWidth={3} strokeDasharray="7 6"/>
        <circle cx={X(amt)} cy={Y(g)} r={10} fill={C.cool}/><circle cx={X(-amt)} cy={Y(l)} r={10} fill={C.hot}/>
        <Txt x={X(amt) + 14} y={Y(g) - fs * 0.6} size={fs * 0.8} color={C.cool} anchor="start">{`win ${cur}${amt}`}</Txt>
        <Txt x={X(-amt) - 14} y={Y(l) + fs * 0.6} size={fs * 0.8} color={C.hot} anchor="end">{`lose ${cur}${amt}`}</Txt>
      </g>
      <Para x={B.cx} y={B.y1 - fs * 0.4} size={fs * 0.8} color={C.text} maxW={B.W * 0.96} op={clamp((T.t - 70) / 15)}>
        {"a loss hurts about 2¼ times as much as the same gain pleases (Tversky and Kahneman)"}</Para>
    </g>
  );
};

export const MIND3 = {bystander: Bystander, milgram: Milgram, prospect: Prospect};
