// The generative visual language. blogwriter/design.py invents a recipe for every video (C.fx) and this file draws
// it: backdrop layers built from shapes, counts, sizes, motions and blurs; transitions built from a clip shape,
// an angle, blur and scale; the way words enter; film texture. The numbers are continuous, so no two videos share
// a look. Everything is seeded by the recipe, so each render of one video is identical.
import React from "react";
import {AbsoluteFill, Img, random, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {C, alpha} from "./theme";
import {Air} from "./air";

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const ease = (t) => 1 - Math.pow(1 - clamp(t), 3);
const colour = (name) => ({accent: C.accent, hot: C.hot, cool: C.cool, violet: C.violet, text: C.text}[name] || C.accent);

// ---- subject objects: fine line drawings that drift in a backdrop layer (blogwriter/design.py OBJECTS names them
// and says which subjects each suits); drawn in a 100 x 100 box, always as outlines so they stay quiet behind text
const wave = (f) => Array.from({length: 41}, (_, k) => `${k ? "L" : "M"}${8 + k * 2.1},${f(k / 40)}`).join("");
const spiral = Array.from({length: 90}, (_, k) => {
  const a = k * 0.12, r = 3 * Math.exp(0.1763 * a * 1.15);          // a golden spiral (grows by phi every quarter turn)
  return `${k ? "L" : "M"}${(50 + r * Math.cos(a)).toFixed(1)},${(50 - r * Math.sin(a)).toFixed(1)}`;
}).join("");
const glyph = (t) => <text x={50} y={t === "∫" ? 76 : 70} fontSize={t === "∫" ? 84 : 64} fontFamily="Georgia, 'Times New Roman', serif"
                           textAnchor="middle" fill="currentColor" stroke="none">{t}</text>;
const OBJECTS = {
  atom: <g><circle cx={50} cy={50} r={7} fill="currentColor"/>{[0, 60, 120].map((a) => <ellipse key={a} cx={50} cy={50} rx={44} ry={15} transform={`rotate(${a} 50 50)`}/>)}</g>,
  flask: <g><path d="M38,8 H62 M43,8 V38 L19,86 Q16,94 24,94 H76 Q84,94 81,86 L57,38 V8"/><path d="M28,70 H72"/></g>,
  testtube: <g transform="rotate(18 50 50)"><path d="M36,6 H64 M41,6 V80 A9,9 0 0 0 59,80 V6"/><path d="M41,56 H59"/></g>,
  dna: <g><path d={wave((u) => 50 + 26 * Math.sin(u * 2 * Math.PI * 1.5))}/><path d={wave((u) => 50 - 26 * Math.sin(u * 2 * Math.PI * 1.5))}/>
    {Array.from({length: 9}, (_, k) => { const u = (k + 0.5) / 9, x = 8 + u * 84, y = 26 * Math.sin(u * 2 * Math.PI * 1.5);
      return <path key={k} d={`M${x},${50 + y} L${x},${50 - y}`} strokeWidth={3}/>; })}</g>,
  molecule: <g><polygon points="50,18 78,34 78,66 50,82 22,66 22,34"/><circle cx={50} cy={50} r={17}/>
    {[[50, 18, 50, 4], [78, 66, 92, 74], [22, 66, 8, 74]].map(([a, b, c, d], k) => <g key={k}><path d={`M${a},${b} L${c},${d}`}/><circle cx={c} cy={d} r={4} fill="currentColor"/></g>)}</g>,
  magnet: <g><path d="M22,10 V54 A28,28 0 0 0 78,54 V10 H62 V54 A12,12 0 0 1 38,54 V10 Z"/><path d="M22,26 H38 M62,26 H78"/></g>,
  lens: <g><path d="M50,8 Q70,50 50,92 Q30,50 50,8 Z"/><path d="M4,32 H46 L94,62 M4,68 H46 L94,38" strokeWidth={2.5}/></g>,
  planet: <g><circle cx={50} cy={50} r={22}/><ellipse cx={50} cy={50} rx={46} ry={11} transform="rotate(-18 50 50)"/></g>,
  wave: <path d={wave((u) => 50 - 30 * Math.sin(u * 4 * Math.PI) * Math.exp(-u * 1.2))}/>,
  bulb: <g><path d="M36,64 Q20,50 22,36 A28,28 0 0 1 78,36 Q80,50 64,64 V74 H36 Z"/><path d="M39,81 H61 M41,88 H59"/>
    <path d="M43,64 L46,44 L50,52 L54,44 L57,64" strokeWidth={3}/></g>,
  pendulum: <g><path d="M28,8 H72 M50,8 L64,70"/><circle cx={66} cy={78} r={10}/><path d="M22,72 Q50,90 78,72" strokeDasharray="4 6" strokeWidth={2.5}/></g>,
  brain: <g><path d="M50,22 C40,10 22,14 21,30 C8,34 8,56 19,61 C17,75 31,85 43,79 C47,87 53,87 57,79 C69,85 83,75 81,61 C92,56 92,34 79,30 C78,14 60,10 50,22 Z M50,22 V80"/>
    <path d="M30,40 Q39,46 34,57 M70,40 Q61,47 66,58 M24,50 Q30,52 30,60 M76,50 Q70,52 70,60" strokeWidth={3}/></g>,
  neuron: <g><circle cx={32} cy={46} r={11}/><path d="M24,38 L10,22 M16,30 L8,32 M26,56 L12,74 M18,64 L8,62 M34,35 L32,14 M32,24 L40,16 M43,48 L72,64 L88,82 M72,64 L90,62 M80,73 L74,90"/></g>,
  eye: <g><path d="M6,50 Q50,8 94,50 Q50,92 6,50 Z"/><circle cx={50} cy={50} r={16}/><circle cx={50} cy={50} r={6} fill="currentColor"/></g>,
  column: <g><path d="M22,12 H78 M27,19 H73 M30,26 V80 M70,26 V80 M40,28 V78 M50,28 V78 M60,28 V78 M26,82 H74 M20,90 H80"/></g>,
  scroll: <g><path d="M24,20 H76 M24,80 H76 M28,20 V80 M72,20 V80"/><ellipse cx={24} cy={20} rx={6} ry={8}/><ellipse cx={24} cy={80} rx={6} ry={8}/>
    <path d="M38,36 H62 M38,48 H62 M38,60 H54" strokeWidth={2.5}/></g>,
  hourglass: <g><path d="M26,8 H74 M26,92 H74 M32,8 C32,40 47,44 47,50 C47,56 32,60 32,92 M68,8 C68,40 53,44 53,50 C53,56 68,60 68,92"/>
    <path d="M40,86 Q50,72 60,86 M50,52 V76" strokeWidth={2.5}/></g>,
  crown: <g><path d="M14,78 L20,30 L36,52 L50,22 L64,52 L80,30 L86,78 Z M14,88 H86"/>{[[20, 30], [50, 22], [80, 30]].map(([x, y]) => <circle key={x} cx={x} cy={y - 5} r={4} fill="currentColor"/>)}</g>,
  compassrose: <g><circle cx={50} cy={50} r={30}/><polygon points="50,4 57,43 96,50 57,57 50,96 43,57 4,50 43,43"/><path d="M50,4 V96 M4,50 H96" strokeWidth={1.5}/></g>,
  quill: <g><path d="M86,8 C52,14 28,42 22,84 C40,62 62,40 86,8 Z M22,84 L14,94 M30,62 Q52,40 76,18" strokeWidth={3}/></g>,
  compass: <g><circle cx={50} cy={12} r={6}/><path d="M50,18 L28,88 M50,18 L72,88 M36,62 H64"/><path d="M14,74 A44,44 0 0 0 86,74" strokeDasharray="4 6" strokeWidth={2.5}/></g>,
  cube: <g><path d="M20,34 H62 V76 H20 Z M38,18 H80 V60 H38 Z M20,34 L38,18 M62,34 L80,18 M62,76 L80,60 M20,76 L38,60"/></g>,
  spiral: <g><path d={spiral}/></g>,
  cell: <g><ellipse cx={50} cy={50} rx={44} ry={36}/><circle cx={46} cy={48} r={13}/><circle cx={44} cy={46} r={4} fill="currentColor"/>
    <ellipse cx={72} cy={36} rx={8} ry={4} transform="rotate(30 72 36)"/><ellipse cx={70} cy={66} rx={7} ry={3.5}/><ellipse cx={24} cy={62} rx={7} ry={3.5} transform="rotate(-25 24 62)"/></g>,
  pi: glyph("π"), sigma: glyph("Σ"), integral: glyph("∫"), infinity: glyph("∞"), sqrt: glyph("√"),
};

// ---- backdrop layers -----------------------------------------------------------------------------------------
export const Shape = ({shape, s, col, stroke, rot}) => {
  if (OBJECTS[shape]) return (
    <svg style={{position: "absolute", left: -s / 2, top: -s / 2, width: s, height: s, transform: `rotate(${rot}deg)`, overflow: "visible", color: col}}
         viewBox="0 0 100 100" fill="none" stroke={col} strokeWidth={stroke ? 4 : 5.5} strokeLinecap="round" strokeLinejoin="round">{OBJECTS[shape]}</svg>
  );
  const line = stroke ? {border: `${Math.max(1.5, s * 0.04)}px solid ${col}`} : {background: col};
  const box = {position: "absolute", left: -s / 2, top: -s / 2, width: s, height: s, transform: `rotate(${rot}deg)`};
  if (shape === "circle" || shape === "dot") return <div style={{...box, borderRadius: "50%", ...line}}/>;
  if (shape === "ring") return <div style={{...box, borderRadius: "50%", border: `${Math.max(1.5, s * 0.05)}px solid ${col}`}}/>;
  if (shape === "square") return <div style={{...box, borderRadius: s * 0.12, ...line}}/>;
  if (shape === "line") return <div style={{...box, height: Math.max(2, s * 0.03), top: 0, background: col, borderRadius: 4}}/>;
  if (shape === "plus") return (
    <div style={box}>
      <div style={{position: "absolute", left: "45%", width: "10%", height: "100%", background: col}}/>
      <div style={{position: "absolute", top: "45%", height: "10%", width: "100%", background: col}}/>
    </div>
  );
  if (shape === "triangle") return (
    <svg style={box} viewBox="0 0 100 100"><polygon points="50,6 96,92 4,92" fill={stroke ? "none" : col} stroke={col}
                                                     strokeWidth={stroke ? 5 : 0}/></svg>
  );
  const outline = {fill: stroke ? "none" : col, stroke: col, strokeWidth: stroke ? 5 : 0, strokeLinejoin: "round"};
  const path = {
    hex: <polygon points="50,4 93,27 93,73 50,96 7,73 7,27" {...outline}/>,
    diamond: <polygon points="50,4 96,50 50,96 4,50" {...outline}/>,
    star: <polygon points="50,4 61,38 96,38 68,59 79,93 50,72 21,93 32,59 4,38 39,38" {...outline}/>,
    chevron: <polyline points="22,6 72,50 22,94" fill="none" stroke={col} strokeWidth={14} strokeLinecap="round" strokeLinejoin="round"/>,
    arc: <path d="M8,80 A42,42 0 0 1 92,80" fill="none" stroke={col} strokeWidth={12} strokeLinecap="round"/>,
    squiggle: <path d="M4,50 Q16,18 28,50 T52,50 T76,50 T98,50" fill="none" stroke={col} strokeWidth={9} strokeLinecap="round"/>,
    cross: <path d="M18,18 L82,82 M82,18 L18,82" fill="none" stroke={col} strokeWidth={13} strokeLinecap="round"/>,
  }[shape];
  if (path) return <svg style={box} viewBox="0 0 100 100">{path}</svg>;
  if (shape === "pill") return <div style={{...box, height: s * 0.42, top: s * 0.29, borderRadius: s, ...line}}/>;
  // blob: a soft colour field
  return <div style={{...box, borderRadius: "50%", background: `radial-gradient(circle, ${col}, transparent 68%)`}}/>;
};

const Layer = ({L, seed}) => {
  const frame = useCurrentFrame() * (C.speed || 1);
  const {width, height} = useVideoConfig();
  const n = Math.round(clamp(L.count, 1, 80));
  const col = alpha(colour(L.color), clamp(L.opacity, 0.02, 0.5));
  const items = [];
  for (let k = 0; k < n; k++) {
    const r = (tag) => random(`${seed}${L.shape}${k}${tag}`);
    const s = Math.max(4, Math.min(width, height) * clamp(L.size, 0.004, 0.7) * (0.5 + r("s")));
    const v = (L.speed ?? 1) * (0.4 + r("v"));
    const shape = L.objects?.length ? L.objects[k % L.objects.length] : L.shape;
    // objects lean only a little (an upside-down flask reads as a mistake); shapes may turn freely
    let x = r("x") * width, y = r("y") * height, rot = L.objects?.length ? (r("r") - 0.5) * 40 : r("r") * 360;
    const t = frame * v;
    if (L.drift === "up") y = ((y - t) % (height + s) + height + s) % (height + s);
    else if (L.drift === "down") y = (y + t) % (height + s);
    else if (L.drift === "left") x = ((x - t) % (width + s) + width + s) % (width + s);
    else if (L.drift === "right") x = (x + t) % (width + s);
    else if (L.drift === "orbit") {
      const a = r("a") * 6.283 + t / 300, rad = (0.15 + 0.4 * r("d")) * Math.min(width, height);
      x = width / 2 + Math.cos(a) * rad * 1.6; y = height / 2 + Math.sin(a) * rad;
    } else {                     // float
      x += Math.sin(t / 90 + k) * 40; y += Math.cos(t / 110 + k * 1.3) * 30;
    }
    rot += L.objects?.length ? 8 * Math.sin(t / 140 + k) : t * 0.2 * (r("w") - 0.5);
    const pulse = L.drift === "pulse" ? 0.75 + 0.25 * Math.sin(t / 30 + k) : 1;
    items.push(
      <div key={k} style={{position: "absolute", left: x, top: y, transform: `scale(${pulse})`}}>
        <Shape shape={shape} s={s} col={col} stroke={L.stroke} rot={rot}/>
      </div>
    );
  }
  // a blob is already a soft gradient, and a full-screen blur is the slowest thing to render: keep blurs small
  const blur = L.shape === "blob" ? 0 : clamp(L.blur, 0, 8);
  return <AbsoluteFill style={{filter: blur ? `blur(${blur}px)` : undefined}}>{items}</AbsoluteFill>;
};

export const GenLayers = ({i = 0}) => {
  const fx = C.fx || {};
  const g = fx.gradient || {};
  return (
    <>
      <AbsoluteFill style={{background: `radial-gradient(ellipse at ${g.x ?? 50}% ${g.y ?? 40}%, ${alpha(colour(g.color || "accent"), g.strength ?? 0.12)}, transparent 70%)`}}/>
      <Air words={fx.air}/>
      {(fx.layers || []).map((L, k) => <Layer key={k} L={L} seed={`${fx.seed || ""}${k}${L.fixed ? "" : i}`}/>)}
    </>
  );
};

// ---- film texture: grain and vignette, drawn over everything -------------------------------------------------
export const Texture = () => {
  const frame = useCurrentFrame();
  const t = (C.fx || {}).texture || {};
  return (
    <>
      {t.grain > 0 && <AbsoluteFill style={{opacity: clamp(t.grain, 0, 0.25), mixBlendMode: C.light ? "multiply" : "overlay",
                                            pointerEvents: "none"}}>
        {/* still (no shimmer) and tiled at its own size, so the grain stays fine at 4K instead of a stretched blur */}
        <AbsoluteFill style={{backgroundImage: `url(${staticFile("grain.png")})`, backgroundSize: "512px 512px"}}/>
      </AbsoluteFill>}
      {t.vignette > 0 && <AbsoluteFill style={{pointerEvents: "none",
        background: `radial-gradient(ellipse at center, transparent 55%, ${alpha(C.light ? "#000000" : "#000000", clamp(t.vignette, 0, 0.7))})`}}/>}
    </>
  );
};

// ---- how words enter -------------------------------------------------------------------------------------------
// p: the word's spring (0..1); returns the style for that word
export const wordEnter = (p, size, k) => {
  const e = ((C.fx || {}).text || {}).enter || "rise";
  const q = clamp(p);
  switch (e) {
    case "blur": return {opacity: q, filter: `blur(${(1 - q) * 22}px)`, transform: `scale(${1.15 - 0.15 * p})`};
    case "scale": return {opacity: q, transform: `scale(${0.3 + 0.7 * p})`};
    case "slide": return {opacity: q, transform: `translateX(${(1 - p) * size * 1.2}px)`};
    case "drop": return {opacity: q, transform: `translateY(${(1 - p) * -size * 0.8}px)`};
    case "mask": return {clipPath: `inset(${(1 - q) * 100}% 0 0 0)`, transform: `translateY(${(1 - p) * size * 0.4}px)`};
    case "write": return {clipPath: `inset(-20% ${(1 - q) * 100}% -20% 0)`};      // written on left to right
    case "flip": return {opacity: q, transform: `rotateY(${(1 - p) * 90}deg)`, transformOrigin: "left center"};
    case "spread": return {opacity: q, letterSpacing: `${(1 - q) * size * 0.25}px`, filter: `blur(${(1 - q) * 8}px)`};
    case "tilt": return {opacity: q, transform: `rotate(${(1 - p) * (k % 2 ? 12 : -12)}deg) translateY(${(1 - p) * size * 0.3}px)`};
    case "zoom": return {opacity: q, transform: `scale(${2.2 - 1.2 * p})`, filter: `blur(${(1 - q) * 10}px)`};
    case "unfold": return {opacity: q, transform: `perspective(600px) rotateX(${(1 - p) * -90}deg)`, transformOrigin: "center top"};
    case "skew": return {opacity: q, transform: `skewX(${(1 - p) * -24}deg) translateX(${(1 - p) * size * 0.6}px)`};
    case "glow": return {opacity: q, textShadow: `0 0 ${(1 - q) * size * 0.8}px ${alpha(C.accent, 0.9)}`, filter: `brightness(${1 + (1 - q) * 0.8})`};
    case "wave": return {opacity: q, transform: `translateY(${(1 - p) * size * (k % 2 ? 0.6 : -0.6)}px)`};
    case "swing": return {opacity: q, transform: `rotate(${(1 - p) * -35}deg)`, transformOrigin: "left bottom"};
    case "stretch": return {opacity: q, transform: `scaleX(${0.2 + 0.8 * p})`, transformOrigin: "left center"};
    case "fade": return {opacity: ease(q)};
    // lands at exactly 1: the old curve settled at 1.1, so long words grew into their neighbours ("Defendinginfrastructure")
    case "pop": return {opacity: q, transform: `scale(${0.5 + 0.5 * p})`};
    case "split": return {clipPath: `inset(0 ${(1 - q) * 50}% 0 ${(1 - q) * 50}%)`};
    case "cascade": return {opacity: q, transform: `translateY(${(1 - p) * size * (0.4 + 0.25 * (k % 4))}px)`};
    default: return {opacity: clamp(p * 1.4), filter: `blur(${(1 - q) * 14}px)`,
                     transform: `translateY(${(1 - p) * size * 0.5}px) rotateX(${(1 - p) * 60}deg)`};
  }
};

// ---- a transition built from parameters: clip shape, angle, blur, scale ----------------------------------------
const clipFor = (shape, p, angle) => {
  const q = ease(p);
  if (shape === "circle") return `circle(${q * 75}% at 50% 50%)`;
  if (shape === "diamond") return `polygon(50% ${50 - q * 100}%, ${50 + q * 100}% 50%, 50% ${50 + q * 100}%, ${50 - q * 100}% 50%)`;
  if (shape === "split") return `inset(${(1 - q) * 50}% 0 ${(1 - q) * 50}% 0)`;
  if (shape === "bars") return `inset(0 ${(1 - q) * 50}% 0 ${(1 - q) * 50}%)`;
  if (shape === "corner") return `circle(${q * 150}% at ${angle % 2 ? 0 : 100}% ${angle % 3 ? 0 : 100}%)`;
  if (shape === "hexagon") { const r = q * 95; return `polygon(${[0, 60, 120, 180, 240, 300].map((d) => `${50 + r * Math.cos(d * Math.PI / 180)}% ${50 + r * 1.78 * Math.sin(d * Math.PI / 180)}%`).join(",")})`; }
  if (shape === "plus") { const a = q * 60, b = q * 120; return `polygon(${50 - a}% ${50 - b}%, ${50 + a}% ${50 - b}%, ${50 + a}% ${50 - a}%, ${50 + b}% ${50 - a}%, ${50 + b}% ${50 + a}%, ${50 + a}% ${50 + a}%, ${50 + a}% ${50 + b}%, ${50 - a}% ${50 + b}%, ${50 - a}% ${50 + a}%, ${50 - b}% ${50 + a}%, ${50 - b}% ${50 - a}%, ${50 - a}% ${50 - a}%)`; }
  if (shape === "slit") return `inset(0 ${(1 - q) * 50}% 0 ${(1 - q) * 50}% round ${(1 - q) * 40}px)`;
  if (shape === "triangle") return `polygon(50% ${50 - q * 160}%, ${50 + q * 160}% ${50 + q * 110}%, ${50 - q * 160}% ${50 + q * 110}%)`;
  if (shape === "zigzag") { const w = 150 * q - 25, pts = Array.from({length: 11}, (_, i) => `${w + (i % 2 ? 6 : -6)}% ${i * 10}%`); return `polygon(-5% 0, ${pts.join(",")}, -5% 100%)`; }
  if (shape === "ellipse") return `ellipse(${q * 90}% ${q * 30}% at 50% 50%)`;
  if (shape === "inset") return `inset(${(1 - q) * 45}% ${(1 - q) * 45}% round ${(1 - q) * 60}px)`;
  if (shape === "sweepup") return `inset(${(1 - q) * 100}% 0 0 0)`;
  // diagonal wipe at an angle
  const a = (angle * Math.PI) / 180, w = 160 * q - 30;
  const dx = Math.cos(a) * 30;
  return `polygon(${-30 + dx}% -10%, ${w + dx}% -10%, ${w - dx}% 110%, ${-30 - dx}% 110%)`;
};

// slats that widen until they meet (blinds: upright, shutter: across), from openfilm's and remocn's transition libraries
const slats = (p, deg) => {
  const w = ease(p) * 100;
  const m = `repeating-linear-gradient(${deg}deg, #000 0, #000 ${w}px, transparent ${w}px, transparent 100px)`;
  return {WebkitMaskImage: m, maskImage: m};
};
// the dip shapes: the old shot is washed out by a colour, the new one comes up out of it
const WASH = {flash: "#ffffff", dip: "#000000", leak: "#ff9a3c"};

export const genCut = (cut) => ({
  props: {},
  component: ({children, presentationDirection, presentationProgress: p}) => {
    const enter = presentationDirection === "entering";
    const blur = cut.blur || 0, scale = cut.scale || 0;
    const dir = (cut.angle || 0) < 0 ? -1 : 1;
    if (cut.shape === "whip") {          // both shots slide the same way, smeared by their speed
      const q = ease(p), x = enter ? (1 - q) * 100 * dir : -q * 100 * dir, smear = Math.sin(Math.PI * q) * (10 + blur);
      return <AbsoluteFill style={{transform: `translateX(${x}%)`, filter: `blur(${smear}px)`}}>{children}</AbsoluteFill>;
    }
    if (WASH[cut.shape]) {
      const tent = 1 - Math.abs(2 * p - 1);       // 0 -> 1 -> 0 over the cut
      if (!enter) return <AbsoluteFill>{children}</AbsoluteFill>;
      const sweep = cut.shape === "leak" ? `radial-gradient(circle at ${-20 + 140 * p}% 50%, ${alpha(WASH.leak, 0.95)}, transparent 62%)` : WASH[cut.shape];
      return (
        <AbsoluteFill>
          <AbsoluteFill style={{opacity: p < 0.5 && cut.shape !== "leak" ? 0 : ease(p)}}>{children}</AbsoluteFill>
          <AbsoluteFill style={{background: sweep, opacity: cut.shape === "leak" ? tent : Math.min(1, tent * 1.6), pointerEvents: "none"}}/>
        </AbsoluteFill>
      );
    }
    if (cut.shape === "blinds" || cut.shape === "shutter") {
      return enter ? <AbsoluteFill style={slats(p, cut.shape === "blinds" ? 90 : 0)}>{children}</AbsoluteFill>
                   : <AbsoluteFill>{children}</AbsoluteFill>;
    }
    if (enter) {
      return (
        <AbsoluteFill style={{clipPath: cut.shape === "fade" ? undefined : clipFor(cut.shape, p, cut.angle || 0),
                              opacity: cut.shape === "fade" ? ease(p) : 1,
                              filter: blur ? `blur(${(1 - ease(p)) * blur}px)` : undefined,
                              transform: `scale(${1 + scale * (1 - ease(p))}) rotate(${(cut.spin || 0) * (1 - ease(p))}deg)`}}>
          {children}
        </AbsoluteFill>
      );
    }
    return (
      <AbsoluteFill style={{filter: blur ? `blur(${ease(p) * blur * 0.6}px)` : undefined,
                            transform: `scale(${1 - scale * 0.5 * ease(p)})`, opacity: 1 - 0.5 * ease(p)}}>
        {children}
      </AbsoluteFill>
    );
  },
});
