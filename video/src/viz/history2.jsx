// History on real maps and real calendars: an empire growing and shrinking stage by stage on the world map (shown on
// today's borders, and the picture says so), a campaign or journey travelling between real places along the great
// circles between them, and eras of several places side by side on one time axis with a sweeping year.
// Every one is a pure function of the frame; the map is projected once per region and cached.
import {React, box, clamp, ease, lerp, pop, timing, Txt, C, FONT, alpha, glowF} from "./kit";
import {feature} from "topojson-client";
import {geoBounds, geoCentroid, geoGraticule10, geoInterpolate, geoNaturalEarth1, geoPath} from "d3-geo";
import atlas from "world-atlas/countries-50m.json";

const WORLD = feature(atlas, atlas.objects.countries).features;
const BY_NAME = new Map(WORLD.map((f) => [f.properties.name, f]));
const memo = new Map();
const cached = (key, make) => {
  if (!memo.has(key)) memo.set(key, make());
  return memo.get(key);
};
export const yearText = (y) => (y < 0 ? `${Math.round(-y)} BC` : y < 1000 ? `AD ${Math.round(y)}` : String(Math.round(y)));

// a projection fitted to the features, with room around them; far-flung parts (French Guiana for France) are ignored
// by fitting to the main bounds of each feature
const fitted = (key, feats, pts, rect, pad) => cached(key, () => {
  const [x0, y0, x1, y1] = rect, w = x1 - x0, h = y1 - y0;
  const geo = {type: "FeatureCollection", features: [
    ...feats.map((f) => ({type: "Feature", geometry: mainPart(f.geometry)})),
    ...pts.map((p) => ({type: "Feature", geometry: {type: "Point", coordinates: p}})),
  ]};
  const proj = geoNaturalEarth1().fitExtent([[x0 + w * pad, y0 + h * pad], [x1 - w * pad, y1 - h * pad]], geo);
  if (proj.scale() > 2600) {                    // a single small place: keep some of the world around it
    const c = proj.invert([(x0 + x1) / 2, (y0 + y1) / 2]);
    proj.scale(2600);
    const [cx, cy] = proj(c), [tx, ty] = proj.translate();
    proj.translate([tx + (x0 + x1) / 2 - cx, ty + (y0 + y1) / 2 - cy]);
  }
  return proj;
});
const mainPart = (g) => {                       // the largest polygon of a country, to fit the view on
  if (!g || g.type !== "MultiPolygon") return g;
  let best = g.coordinates[0], size = -1;
  for (const poly of g.coordinates) {
    const b = geoBounds({type: "Polygon", coordinates: poly}), s = Math.abs((b[1][0] - b[0][0]) * (b[1][1] - b[0][1]));
    if (s > size) { size = s; best = poly; }
  }
  return {type: "Polygon", coordinates: best};
};
const Base = ({path, id, rect}) => (
  <g>
    <defs><clipPath id={id}><rect x={rect[0]} y={rect[1]} width={rect[2] - rect[0]} height={rect[3] - rect[1]} rx={18}/></clipPath></defs>
    <rect x={rect[0]} y={rect[1]} width={rect[2] - rect[0]} height={rect[3] - rect[1]} rx={18} fill={alpha(C.panel, 0.55)}/>
    <g clipPath={`url(#${id})`}>
      <path d={path(geoGraticule10())} fill="none" stroke={alpha(C.text, 0.06)} strokeWidth={1}/>
      {WORLD.map((f, k) => <path key={k} d={path(f)} fill={alpha(C.text, 0.08)} stroke={alpha(C.text, 0.2)} strokeWidth={0.8}/>)}
    </g>
  </g>
);

// =================================================================================================================
// empire: territory stage by stage; countries gained glow in, countries lost fade to a ghost
// =================================================================================================================
export const Empire = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), stages = e.stages || [];
  if (!stages.length) return null;
  const R = [B.x0, B.y0, B.x1, B.y1 - B.fs * 1.4], id = `em${Math.round(B.x0)}${Math.round(B.y0)}`;
  const all = [...new Set(stages.flatMap((s) => s.countries))].map((n) => BY_NAME.get(n)).filter(Boolean);
  const proj = fitted(`em${JSON.stringify(stages)}${R}`, all, [], R, 0.08), path = geoPath(proj);
  const per = Math.max(24, (end - (e.at ?? 0) - 40) / stages.length), pos = clamp((T.t - 16) / per, 0, stages.length - 0.001);
  const s = Math.floor(pos), into = pos - s, grow = ease(clamp(into * 2.2));
  const now = new Set(stages[s].countries), before = new Set(s ? stages[s - 1].countries : []);
  const col = e.color || C.accent, fs = B.fs * 0.8;
  const y0 = stages[Math.max(0, s - 1)].year, y1 = stages[s].year;
  const year = y0 == null || y1 == null ? y1 : lerp(y0, y1, s ? grow : 1);
  return (
    <g opacity={clamp(T.t / 10)}>
      <Base path={path} id={id} rect={R}/>
      <g clipPath={`url(#${id})`}>
        {[...new Set([...now, ...before])].map((n) => {
          const f = BY_NAME.get(n);
          if (!f) return null;
          const kept = now.has(n) && before.has(n), gained = now.has(n) && !before.has(n);
          const op = kept ? 0.85 : gained ? 0.85 * grow : 0.85 * (1 - grow);
          return (
            <g key={n}>
              {!now.has(n) && <path d={path(f)} fill="none" stroke={alpha(col, 0.5)} strokeWidth={1.5} strokeDasharray="5 5"/>}
              <path d={path(f)} fill={col} fillOpacity={op} stroke={alpha(C.bg, 0.6)} strokeWidth={1}
                    style={gained && into < 0.6 ? {filter: glowF(col, 1 - into)} : undefined}/>
            </g>
          );
        })}
      </g>
      <g transform={`translate(${R[0] + B.W * 0.03},${R[1] + fs * 1.2})`}>
        {e.name && <Txt x={0} y={0} size={fs * 0.8} color={C.muted} anchor="start" weight={700}>{e.name}</Txt>}
        {e.show && year != null && <Txt x={0} y={fs * 1.3} size={fs * 1.5} color={col} anchor="start">{yearText(year)}</Txt>}
        <Txt x={0} y={fs * (e.show && year != null ? 2.7 : 1.3)} size={fs} color={C.text} anchor="start" op={pop(T.t - 16 - s * per)}>{stages[s].text}</Txt>
      </g>
      <Txt x={B.x1} y={B.y1 - B.fs * 0.5} size={fs * 0.62} color={C.muted} anchor="end" weight={600}>shown on today's borders</Txt>
    </g>
  );
};

// =================================================================================================================
// campaign: a route between real places, drawn along the great circles, a marker travelling it stop by stop
// =================================================================================================================
export const Campaign = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end);
  const stops = (e.stops || []).map((s) => (s.geo ? s : BY_NAME.get(s.country) ? {...s, geo: geoCentroid(mainPart(BY_NAME.get(s.country).geometry))} : s)).filter((s) => s.geo);
  if (stops.length < 2) return null;
  const R = [B.x0, B.y0, B.x1, B.y1], id = `cp${Math.round(B.x0)}${Math.round(B.y0)}`, pts = stops.map((s) => s.geo);
  const proj = fitted(`cp${JSON.stringify(pts)}${R}`, [], pts, R, 0.16), path = geoPath(proj);
  const legs = stops.length - 1, per = Math.max(20, (end - (e.at ?? 0) - 50) / legs), pos = clamp((T.t - 20) / per, 0, legs);
  const leg = Math.min(legs - 1, Math.floor(pos)), u = ease(pos - leg), col = e.color || C.hot, fs = B.fs * 0.7;
  const line = (a, b, t) => {
    const f = geoInterpolate(a, b);
    return path({type: "LineString", coordinates: Array.from({length: 33}, (_, k) => f((k / 32) * t))});
  };
  const here = geoInterpolate(pts[leg], pts[leg + 1])(pos >= legs ? 1 : u), [mx, my] = proj(here);
  const xy = pts.map((p) => proj(p));
  return (
    <g opacity={clamp(T.t / 10)}>
      <Base path={path} id={id} rect={R}/>
      <g clipPath={`url(#${id})`}>
        {pts.slice(1).map((p, k) => {
          const t = k < leg ? 1 : k === leg ? (pos >= legs ? 1 : u) : 0;
          return t > 0 ? <path key={k} d={line(pts[k], p, t)} fill="none" stroke={col} strokeWidth={5} strokeLinecap="round" strokeDasharray="16 10" style={{filter: glowF(col, 0.4)}}/> : null;
        })}
        {xy.map(([x, y], k) => {
          const reached = k === 0 ? T.t >= 14 : pos >= k - 0.02;
          return reached ? <circle key={k} cx={x} cy={y} r={10} fill={k === 0 ? C.text : col} stroke={C.bg} strokeWidth={3}/> : null;
        })}
        <circle cx={mx} cy={my} r={14} fill={C.accent} style={{filter: glowF(C.accent, 1)}}/>
      </g>
      {xy.map(([x, y], k) => {
        const reached = k === 0 ? T.t >= 14 : pos >= k - 0.02, s = stops[k], up = k % 2 === 0;
        if (!reached) return null;
        const right = x < B.x1 - B.W * 0.2, ax = right ? x + 18 : x - 18;
        return (
          <g key={k} opacity={pop(T.t - 14 - Math.max(0, k - 0.02) * per)}>
            <Txt x={ax} y={y + (up ? -fs * 0.9 : fs * 0.9)} size={fs} color={C.text} anchor={right ? "start" : "end"}>{s.text}</Txt>
            {e.show && s.year != null && <Txt x={ax} y={y + (up ? -fs * 2 : fs * 2)} size={fs * 0.75} color={C.muted} anchor={right ? "start" : "end"} weight={700}>{yearText(s.year)}</Txt>}
          </g>
        );
      })}
    </g>
  );
};

// =================================================================================================================
// eras: periods of up to four places or themes on one time axis; a year cursor sweeps and the bars fill as it passes
// =================================================================================================================
const niceStep = (span, n) => [1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000].find((s) => span / s <= n) || 5000;
export const Eras = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), eras = e.eras || [], events = e.events || [];
  if (!eras.length) return null;
  const lanes = [...new Set(eras.map((x) => x.lane || ""))], fs = B.fs * 0.66;
  const lo0 = Math.min(...eras.map((x) => x.start), ...events.map((x) => x.year)), hi0 = Math.max(...eras.map((x) => x.end), ...events.map((x) => x.year));
  const named = lanes.some((l) => l), gx0 = B.x0 + (named ? B.W * 0.16 : B.W * 0.03), gx1 = B.x1 - B.W * 0.03;
  // as many year ticks as fit their labels (about 4 type sizes each)
  const padY = (hi0 - lo0) * 0.04 || 1, lo = lo0 - padY, hi = hi0 + padY, step = niceStep(hi - lo, Math.max(2, Math.floor((gx1 - gx0) / (fs * 3.6))));
  const top = B.y0 + (events.length ? B.H * 0.26 : B.H * 0.06), axisY = B.y1 - fs * 1.6, lh = Math.min((axisY - top) / lanes.length, fs * 3.2);
  const X = (y) => lerp(gx0, gx1, (y - lo) / (hi - lo));
  const sweep = clamp((T.t - 14) / Math.max(40, (end - (e.at ?? 0)) * 0.7)), cursor = lerp(lo, hi, ease(sweep));
  const ticks = [];
  for (let y = Math.ceil(lo / step) * step; y <= hi; y += step) ticks.push(y);
  return (
    <g opacity={clamp(T.t / 10)}>
      <path d={`M${gx0},${axisY} L${gx1},${axisY}`} stroke={alpha(C.text, 0.45)} strokeWidth={2}/>
      {ticks.map((y) => (
        <g key={y}>
          <path d={`M${X(y)},${top - 6} L${X(y)},${axisY}`} stroke={alpha(C.text, 0.07)} strokeWidth={1}/>
          <Txt x={X(y)} y={axisY + fs * 0.9} size={fs * 0.8} color={C.muted} weight={600}>{y === 0 ? "AD 1" : yearText(y)}</Txt>
        </g>
      ))}
      {lanes.map((l, k) => l && <Txt key={l} x={gx0 - 16} y={top + lh * (k + 0.5)} size={fs * 0.85} color={C.text} anchor="end">{l}</Txt>)}
      {eras.map((x, k) => {
        const lane = lanes.indexOf(x.lane || ""), y = top + lh * (lane + 0.5), a = X(x.start), b = X(Math.min(x.end, cursor));
        if (cursor <= x.start) return null;
        const col = [C.accent, C.cool, C.violet, C.hot][k % 4], w = b - a, label = x.text, room = X(x.end) - a - 16;
        const span = `${yearText(x.start)} – ${yearText(x.end)}`, fits = label.length * Math.max(24, fs * 0.85) * 0.56 < room;
        const dates = e.show && fits && span.length * Math.max(24, fs * 0.62) * 0.56 < room;   // type never goes under 24px
        return (
          <g key={k}>
            <rect x={a} y={y - lh * 0.34} width={Math.max(2, w)} height={lh * 0.68} rx={lh * 0.16} fill={alpha(col, 0.85)}/>
            <Txt x={fits ? a + 10 : X(x.end) + 10} y={y - (dates ? fs * 0.35 : 0)} size={fs * 0.85} color={fits ? "#111" : C.text} anchor="start" halo={!fits}
                 op={clamp((cursor - x.start) / ((hi - lo) * 0.05))}>{label}</Txt>
            {dates && <Txt x={a + 10} y={y + fs * 0.55} size={fs * 0.62} color="#222" anchor="start" weight={700} halo={false}
                 op={clamp((cursor - x.end) / ((hi - lo) * 0.03))}>{span}</Txt>}
          </g>
        );
      })}
      {events.map((v, k) => {
        if (cursor < v.year) return null;
        const x = X(v.year), y = B.y0 + B.H * (k % 2 ? 0.15 : 0.06) + fs * 0.4;
        return (
          <g key={k} opacity={pop(((cursor - v.year) / (hi - lo)) * 200)}>
            <path d={`M${x},${y + fs * 0.6} L${x},${axisY}`} stroke={alpha(C.text, 0.4)} strokeWidth={2} strokeDasharray="4 6"/>
            <circle cx={x} cy={y + fs * 0.6} r={6} fill={C.text}/>
            <Txt x={x} y={y} size={fs * 0.8} color={C.text}>{e.show ? `${v.text} (${yearText(v.year)})` : v.text}</Txt>
          </g>
        );
      })}
      <path d={`M${X(cursor)},${top - 10} L${X(cursor)},${axisY + 4}`} stroke={C.accent} strokeWidth={3} opacity={sweep < 1 ? 1 : 0.3} style={{filter: glowF(C.accent, 0.6)}}/>
      {sweep < 1 && <Txt x={X(cursor)} y={axisY - fs * 0.7} size={fs * 0.8} color={C.accent}>{yearText(cursor)}</Txt>}
    </g>
  );
};


// =================================================================================================================
// lineage: a family tree or a dynasty, generation by generation; the line to one person can be lit
// =================================================================================================================
export const Lineage = ({e, rect, frame, end, vertical}) => {
  const B = box(rect, vertical), T = timing(e, frame, end), ppl = e.people || [];
  if (!ppl.length) return null;
  const kids = ppl.map((_, i) => ppl.map((p, j) => (p.parent === i ? j : -1)).filter((j) => j >= 0));
  const roots = ppl.map((p, i) => (p.parent < 0 ? i : -1)).filter((i) => i >= 0);
  const depth = [], xs = [];
  let leaf = 0;
  const place = (i, d) => {                       // leaves left to right, each parent centred over its children
    depth[i] = d;
    if (!kids[i].length) { xs[i] = leaf++; return; }
    kids[i].forEach((j) => place(j, d + 1));
    xs[i] = (xs[kids[i][0]] + xs[kids[i][kids[i].length - 1]]) / 2;
  };
  roots.forEach((r) => place(r, 0));
  const gens = Math.max(...depth) + 1, fs = B.fs * 0.66, cw = B.W / Math.max(1, leaf), rh = B.H / gens;
  const nw = Math.min(cw * 0.92, fs * 9), nh = Math.min(rh * 0.42, fs * 1.6);
  const X = (i) => B.x0 + cw * (xs[i] + 0.5), Y = (i) => B.y0 + rh * (depth[i] + 0.35);
  const lit = new Set();
  for (let i = e.focus ?? -1; i >= 0; i = ppl[i].parent) lit.add(i);
  const per = Math.max(14, (end - (e.at ?? 0) - 40) / gens), on = (i) => clamp((T.t - 10 - depth[i] * per) / 12);
  return (
    <g opacity={clamp(T.t / 10)}>
      {ppl.map((p, i) => (p.parent >= 0 && on(i) > 0 ? (
        <path key={`l${i}`} d={`M${X(p.parent)},${Y(p.parent) + nh / 2} L${X(p.parent)},${(Y(p.parent) + Y(i)) / 2} L${X(i)},${(Y(p.parent) + Y(i)) / 2} L${X(i)},${Y(i) - nh / 2}`}
              fill="none" stroke={lit.has(i) ? C.accent : alpha(C.text, 0.35)} strokeWidth={lit.has(i) ? 4 : 2.5} opacity={on(i)}/>
      ) : null))}
      {ppl.map((p, i) => {
        const o = on(i), hot = lit.has(i), size = Math.max(24, Math.min(fs, (nw / Math.max(4, p.text.length)) * 1.7));
        return o > 0 ? (
          <g key={i} opacity={o}>
            <rect x={X(i) - nw / 2} y={Y(i) - nh / 2} width={nw} height={nh} rx={nh / 2} fill={hot ? alpha(C.accent, 0.9) : alpha(C.panel, 0.95)}
                  stroke={hot ? C.accent : alpha(C.text, 0.35)} strokeWidth={2} style={hot ? {filter: glowF(C.accent, 0.6)} : undefined}/>
            <Txt x={X(i)} y={Y(i)} size={size * 0.85} color={hot ? "#111" : C.text} halo={false}>{p.text}</Txt>
            {p.note && <Txt x={X(i)} y={Y(i) + nh / 2 + fs * 0.6} size={fs * 0.6} color={C.muted} weight={600}>{p.note}</Txt>}
          </g>
        ) : null;
      })}
    </g>
  );
};

export const HISTORY2 = {empire: Empire, campaign: Campaign, eras: Eras, lineage: Lineage};
