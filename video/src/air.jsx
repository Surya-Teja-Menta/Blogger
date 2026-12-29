// THE AIR of the 2D frames: light and weather behind every shot of a video, chosen by the art director from blogwriter/richwords.py AIR
// (light shafts, dust, bokeh, haze, embers, caustics, aurora, stars, snow, a lens streak, a pool of light). It lies under the content and stays
// faint, so words keep their contrast; every value comes from the frame number, so a re-render is identical.
import React, {useLayoutEffect, useRef} from "react";
import {AbsoluteFill, random, useCurrentFrame, useVideoConfig} from "remotion";
import {C, alpha} from "./theme";

const many = (n, f) => Array.from({length: n}, (_, k) => f(k, (tag) => random(`air${tag}${k}`)));
const wrap = (v, n) => ((v % n) + n) % n;
const blend = () => (C.light ? "multiply" : "screen");
const warm = () => (C.light ? C.accent : "#ffd9a0");

// specks that drift: fine ones are dust or gold, falling ones snow, rising ones embers; each breathes in its own time
const Specks = ({t, w, h, n, size, rise, sway, color, op, blink = 0.4, glow = 0}) => (
  <svg width={w} height={h} style={{position: "absolute"}}>
    {many(n, (k, r) => {
      const z = 0.4 + r("z") * 1.2, x = wrap(r("x") * w + Math.sin(t * 0.5 * z + r("s") * 6.3) * sway * w, w), y = wrap(r("y") * h - t * rise * z * h, h);
      const a = op * (1 - blink + blink * Math.sin(t * (0.8 + r("b") * 1.6) + r("p") * 6.3)) * Math.min(1, y / (0.08 * h), (h - y) / (0.08 * h));
      return <g key={k} opacity={Math.max(0, a)}>{glow ? <circle cx={x} cy={y} r={size * z * glow} fill={color} opacity={0.16}/> : null}<circle cx={x} cy={y} r={size * z} fill={color}/></g>;
    })}
  </svg>
);

const Shafts = ({t, w, h}) => (
  <AbsoluteFill style={{mixBlendMode: blend(), overflow: "hidden"}}>
    {many(6, (k, r) => (
      <div key={k} style={{position: "absolute", left: `${-6 + k * 17 + r("x") * 8}%`, top: "-25%", width: `${5 + r("w") * 9}%`, height: "150%", transformOrigin: "top center",
                           transform: `rotate(${24 + r("a") * 3 + 0.8 * Math.sin(t * 0.18 + k)}deg)`, filter: `blur(${w * 0.008}px)`,
                           background: `linear-gradient(to bottom, ${alpha(warm(), (C.light ? 0.10 : 0.24) * (0.7 + 0.3 * Math.sin(t * 0.4 + k * 2)))}, transparent 78%)`}}/>
    ))}
  </AbsoluteFill>
);
const Bokeh = ({t, w, h}) => (
  <AbsoluteFill style={{mixBlendMode: blend()}}>
    <svg width={w} height={h} style={{position: "absolute", filter: `blur(${w * 0.0016}px)`}}>
      {many(26, (k, r) => {
        const c = [C.accent, C.hot, C.cool, warm()][k % 4], R = w * (0.012 + 0.04 * r("r") ** 2), x = wrap(r("x") * w + t * w * 0.004 * (r("v") - 0.5), w), y = h * (0.12 + 0.86 * r("y")) + 12 * Math.sin(t * 0.3 + k);
        const a = (C.light ? 0.10 : 0.17) * (0.65 + 0.35 * Math.sin(t * 0.6 + k * 1.7));
        return <g key={k}><circle cx={x} cy={y} r={R} fill={c} opacity={a}/><circle cx={x} cy={y} r={R} fill="none" stroke={c} strokeWidth={R * 0.07} opacity={a * 1.3}/></g>;
      })}
    </svg>
  </AbsoluteFill>
);
const Haze = ({t, w, h}) => (
  <AbsoluteFill style={{overflow: "hidden"}}>
    {many(7, (k, r) => (
      <div key={k} style={{position: "absolute", width: w * (0.5 + r("w") * 0.4), height: h * (0.22 + r("h") * 0.2), left: wrap(r("x") * w * 1.6 + t * w * 0.006 * (0.6 + r("v")), w * 1.6) - w * 0.4, bottom: h * (-0.1 + r("y") * 0.24),
                           background: `radial-gradient(ellipse closest-side, ${alpha(C.light ? C.muted : "#cfd9ea", 0.10 + 0.03 * Math.sin(t * 0.3 + k))}, transparent)`}}/>
    ))}
  </AbsoluteFill>
);
const Aurora = ({t, w, h}) => (
  <AbsoluteFill style={{mixBlendMode: blend(), filter: `blur(${w * 0.007}px)`}}>
    <svg width={w} height={h} style={{position: "absolute"}}>
      <defs>{[C.accent, C.cool, C.violet].map((c, k) => <linearGradient key={k} id={`veil${k}`} x1="0" y1="1" x2="0" y2="0"><stop offset="0" stopColor={c} stopOpacity="0"/><stop offset="0.12" stopColor={c} stopOpacity="0.7"/><stop offset="1" stopColor={c} stopOpacity="0"/></linearGradient>)}</defs>
      {[0, 1, 2].map((k) => many(64, (j) => {
        const u = j / 63, x = u * w * 1.02, y = h * (0.42 + 0.08 * k + 0.09 * Math.sin(u * 5 + t * 0.16 + k * 2) + 0.03 * Math.sin(u * 14 - t * 0.2 + k)), tall = h * (0.3 + 0.12 * Math.sin(u * 9 + t * 0.22 + k * 3));
        return <rect key={`${k}-${j}`} x={x - w / 60} y={y - tall} width={w / 40} height={tall} fill={`url(#veil${k})`} opacity={(C.light ? 0.16 : 0.30) * (0.55 + 0.45 * Math.sin(u * 31 + t * 0.5 + k))}/>;
      }))}
    </svg>
  </AbsoluteFill>
);
const Streak = ({t, w, h}) => {
  const y = 24 + 3 * Math.sin(t * 0.2), a = 0.75 + 0.25 * Math.sin(t * 0.7), c = C.light ? C.accent : C.cool;
  return (
    <AbsoluteFill style={{mixBlendMode: blend()}}>
      <div style={{position: "absolute", left: "-10%", right: "-10%", top: `${y}%`, height: h * 0.004, background: `radial-gradient(ellipse closest-side, ${alpha(c, 0.75 * a)}, transparent)`}}/>
      <div style={{position: "absolute", left: "10%", right: "-20%", top: `${y - 5}%`, height: "10%", background: `radial-gradient(ellipse closest-side, ${alpha(c, 0.18 * a)}, transparent)`}}/>
    </AbsoluteFill>
  );
};
const Pool = ({t}) => (
  <AbsoluteFill>
    <AbsoluteFill style={{background: `radial-gradient(ellipse 46% 17% at 50% 88%, ${alpha(warm(), (C.light ? 0.14 : 0.22) + 0.02 * Math.sin(t * 0.5))}, transparent)`}}/>
    <AbsoluteFill style={{mixBlendMode: blend(), clipPath: "polygon(44% 0, 56% 0, 88% 90%, 12% 90%)", background: `linear-gradient(${alpha(warm(), C.light ? 0.06 : 0.13)}, transparent 88%)`, filter: "blur(18px)"}}/>
  </AbsoluteFill>
);
// nets of light: the borders between slowly moving cells, drawn small and scaled up
const Caustics = ({t, w, h}) => {
  const ref = useRef(null), W = w > h ? 288 : 162, H = w > h ? 162 : 288;
  useLayoutEffect(() => {
    const g = ref.current && ref.current.getContext("2d");
    if (!g) return;
    const im = g.createImageData(W, H), p = many(64, (k, r) => [r("x") * W * 1.1 + 13 * Math.sin(t * (0.3 + r("a") * 0.4) + r("b") * 6.3), r("y") * H * 1.1 + 13 * Math.cos(t * (0.3 + r("c") * 0.4) + r("d") * 6.3)]);
    const c = [1, 3, 5].map((i) => parseInt((C.light ? C.cool : "#c8f4ff").slice(i, i + 2), 16));
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      let a = 1e9, b = 1e9;
      for (const [px, py] of p) { const d = Math.hypot(x - px, y - py); if (d < a) { b = a; a = d; } else if (d < b) b = d; }
      const v = Math.pow(Math.max(0, 1 - (b - a) / 6), 2);
      im.data.set([...c, 255 * v], (y * W + x) * 4);
    }
    g.putImageData(im, 0, 0);
  });
  return <canvas ref={ref} width={W} height={H} style={{position: "absolute", width: w, height: h, opacity: C.light ? 0.10 : 0.2, filter: `blur(${w * 0.002}px)`}}/>;
};

export const AIR = {
  light_shafts: Shafts, soft_bokeh: Bokeh, haze: Haze, aurora_veil: Aurora, lens_streak: Streak, spot_pool: Pool, caustics: Caustics,
  dust_motes: (p) => <Specks {...p} n={90} size={p.w * 0.0009} rise={0.006} sway={0.012} color={warm()} op={0.55}/>,
  gold_dust: (p) => <Specks {...p} n={80} size={p.w * 0.0012} rise={0.012} sway={0.014} color="#ffc64d" op={0.7} blink={0.8} glow={4}/>,
  embers: (p) => <Specks {...p} n={60} size={p.w * 0.0014} rise={0.075} sway={0.02} color="#ff7a2a" op={0.75} blink={0.5} glow={4.5}/>,
  snowfall: (p) => <Specks {...p} n={110} size={p.w * 0.0014} rise={-0.05} sway={0.014} color={C.light ? C.cool : "#ffffff"} op={0.45} blink={0.1}/>,
  starfield: (p) => <><Specks {...p} n={150} size={p.w * 0.0006} rise={0.001} sway={0.001} color={C.light ? C.text : "#ffffff"} op={0.6} blink={0.3}/><Specks {...p} n={26} size={p.w * 0.0011} rise={0.004} sway={0.002} color={C.light ? C.accent : "#dbe6ff"} op={0.8} blink={0.4} glow={4}/></>,
};
export const Air = ({words}) => {
  const frame = useCurrentFrame(), {width, height, fps} = useVideoConfig(), t = (frame / fps) * (C.speed || 1);
  return (words || []).map((k) => { const One = AIR[k]; return One ? <One key={k} t={t} w={width} h={height}/> : null; });
};
