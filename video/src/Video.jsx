// The whole video: shots joined by the theme's transitions, act stings, the channel badge, progress, captions and
// the film finish on top. Rendered silently; blogwriter/video.py lays the mixed narration, music and effects on after.
import React from "react";
import {AbsoluteFill, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {TransitionSeries, springTiming} from "@remotion/transitions";
import {wipe} from "@remotion/transitions/wipe";
import {flip} from "@remotion/transitions/flip";
import {iris} from "@remotion/transitions/iris";
import {clockWipe} from "@remotion/transitions/clock-wipe";
import {pushCut} from "@remotion/transitions/push-cut";
import {CUTS, ChapterSting, Finish, clamp} from "./fx";
import {SCENES} from "./scenes";
import {GRAPHICS} from "./graphics";
import {VIZ_GRAPHICS} from "./viz/graphic";
import {Texture, genCut} from "./gen";
import {DiagramScene} from "./diagram";
import {SUBSCRIBE_FRAMES, Subscribe} from "./subscribe";
import {C, FONT, TRANSITION, alpha, useTheme} from "./theme";
import {LookDefs, LookOverlay, LookStyle} from "./looks";
import {LayoutAudit} from "./audit";
import {captionStyle} from "./captions";
import {Hud, kickerPolicy, layoutOf} from "./skeleton";
import {CamContext} from "./camera";
import {Reactions} from "./react";

const STING = 26;     // frames the act sting covers before the shot's own animation starts

const cut = (name, width, height) => {
  if (name && typeof name === "object") return genCut(name);      // a transition invented for this video
  if (CUTS[name]) return CUTS[name]();
  if (name === "pushCut") return pushCut({flashColor: C.accent, flashOpacity: 0.25});
  if (name === "iris") return iris({width, height});
  if (name === "clock") return clockWipe({width, height});
  if (name === "flip") return flip({direction: "from-right"});
  return wipe({direction: "from-left"});
};

const Badge = ({channel, vertical}) => (
  <div style={{position: "absolute", ...(layoutOf().logo === "tr" ? {right: vertical ? 50 : 70} : {left: vertical ? 50 : 70}),
               top: vertical ? 120 : 56, display: "flex", alignItems: "center", gap: 14}}>
    <Img src={staticFile("logo.png")} style={{width: vertical ? 72 : 60, height: vertical ? 72 : 60,
                                             filter: `drop-shadow(0 4px 14px ${alpha("#000000", 0.35)})`}}/>
  </div>
);

// karaoke captions for Shorts: the line pops in and the word being spoken lights up
const Caption = ({captions, vertical, aside = 0}) => {
  const frame = useCurrentFrame();
  const c = captions.find((x) => frame >= x.from && frame < x.to);
  if (!c) return null;
  const words = c.text.split(/\s+/);
  const total = words.reduce((n, w) => n + w.length + 1, 0);
  const spoken = clamp((frame - c.from) / Math.max(1, c.to - c.from)) * total;
  const pop = clamp((frame - c.from) / 5);
  let acc = 0;
  const look = captionStyle(C.caption, vertical);       // one of six styles, chosen for this video (captions.jsx)
  return (
    // a Short's captions keep clear of the app's buttons on the right (the like/share column is about 96 px wide)
    <div style={{position: "absolute", left: vertical ? 60 : (layoutOf().capAlign === "left" ? 120 : 50), right: (vertical ? 100 : 50) + aside,
                 top: vertical ? "74%" : undefined, bottom: vertical ? undefined : 34,
                 textAlign: !vertical && layoutOf().capAlign === "left" ? "left" : "center", transform: `scale(${0.9 + 0.1 * pop})`,
                 transformOrigin: !vertical && layoutOf().capAlign === "left" ? "left center" : "center"}}>
      {/* gaps only between words: a space after the last word too left the pill wider on its right than its left */}
      <span data-caption="1" style={{display: "inline-flex", flexWrap: "wrap", columnGap: "0.45em", alignItems: "baseline",
                                     justifyContent: !vertical && layoutOf().capAlign === "left" ? "flex-start" : "center",
                                     fontSize: vertical ? 62 : 40, lineHeight: 1.35, ...look.box}}>
        {words.map((w, k) => {
          const start = acc;
          acc += w.length + 1;
          const on = spoken >= start && spoken < acc;
          return <span key={k} style={{display: "inline-block",     // the gap grows with the font,
                                       ...look.word(on)}}>{w}</span>;  // so a lit word's pop never closes it
        })}
      </span>
    </div>
  );
};

// film bars for the big moments (the cold open, each new act): they slide in, hold, and slide away
const Letterbox = ({spans, vertical}) => {
  const frame = useCurrentFrame();
  const {height} = useVideoConfig();
  if (vertical || C.clean) return null;
  const k = spans.reduce((m, [a, b]) => Math.max(m, Math.min(clamp((frame - a) / 12), clamp((b - frame) / 16))), 0);
  if (k <= 0) return null;
  // 6% of the frame: at 10% the bars covered the kicker pill at the top and the labels at the bottom of the opening shot;
  // every shot keeps its content out of this band (the layout audit reports text under a bar as "text-under-film-bar")
  const h = height * 0.06 * (1 - Math.pow(1 - k, 3));
  return (
    <>
      <div data-filmbar="1" style={{position: "absolute", left: 0, right: 0, top: 0, height: h, background: "#000"}}/>
      <div data-filmbar="1" style={{position: "absolute", left: 0, right: 0, bottom: 0, height: h, background: "#000"}}/>
    </>
  );
};

export const Video = ({scenes, captions = [], channel = "", theme = null, clean = false, subscribe = null, audit = false, reactions = []}) => {
  useTheme(theme);
  C.clean = clean;              // a frame for the thumbnail: the visual alone
  const frame = useCurrentFrame();
  const {width, height, durationInFrames} = useVideoConfig();
  const vertical = height > width;
  const starts = scenes.reduce((acc, s, k) => [...acc, k ? acc[k - 1] + scenes[k - 1].frames - TRANSITION : 0], []);
  const bars = scenes.map((s, k) => (k === 0 ? [0, Math.min(s.frames, 150)] : s.chapter ? [starts[k], starts[k] + STING + 45] : null))
    .filter(Boolean);
  return (
    <AbsoluteFill className="look-root" style={{background: clean ? "transparent" : C.bg, fontVariantNumeric: "lining-nums",
                                                 filter: C.look && C.look.mono ? "grayscale(1) contrast(1.06)" : undefined}}>
      <LookDefs/>
      <LookStyle/>
      <TransitionSeries>
        {scenes.map((s0, i) => {
          const s = kickerPolicy(s0);                  // the label above a headline, where this video shows it
          // a shot the art director gave a motion graphic plays that instead of its template
          // a diagram drawn for this sentence beats both
          const Scene = (s.diagram && DiagramScene) || (s.graphic && (GRAPHICS[s.graphic.type] || VIZ_GRAPHICS[s.graphic.type])) || SCENES[s.kind] || SCENES.photo;
          const scene = (x) => <Scene s={x} i={i} vertical={vertical}/>;
          // a shot that opens an act starts its own animation once the sting has passed; its cues move with it
          const late = (f) => (f == null ? f : Math.max(0, f - STING));
          const shot = s.chapter ? {...s, cue: late(s.cue), hcue: late(s.hcue), think: late(s.think), reveal: late(s.reveal), graphic: s.graphic && {
            ...s.graphic, at: late(s.graphic.at), words: (s.graphic.words || []).map(late),
            center: s.graphic.center && {...s.graphic.center, at: late(s.graphic.center.at)},
            nodes: (s.graphic.nodes || []).map((nd) => ({...nd, at: late(nd.at)}))},
            parts: s.parts && s.parts.map((p) => ({...p, at: late(p.at)})),
            steps: s.steps && s.steps.map((p) => ({...p, at: late(p.at)})),
            diagram: s.diagram && {elements: s.diagram.elements.map((e) => {
              const m = (x) => x && {...x, at: late(x.at)};
              return {...e, at: late(e.at), move: m(e.move), glow: m(e.glow), hide: m(e.hide), mark: m(e.mark), fit: m(e.fit)};
            })}} : s;
          return (
            <React.Fragment key={i}>
              {i > 0 && <TransitionSeries.Transition presentation={cut(C.cuts[i % C.cuts.length], width, height)}
                                                     timing={springTiming({config: {damping: 200}, durationInFrames: TRANSITION})}/>}
              <TransitionSeries.Sequence durationInFrames={s.frames}>
                {/* the shot's camera move (camera.jsx); a punch-in moves with the cues of an act's first shot */}
                <CamContext.Provider value={s.cam && s.chapter ? {...s.cam, punch: late(s.cam.punch)} : s.cam || null}>
                  {s.chapter ? (
                    <>
                      <Sequence from={STING - 6}>{scene(shot)}</Sequence>
                      <ChapterSting kicker={s.chapter.kicker} title={s.chapter.title} vertical={vertical}/>
                    </>
                  ) : scene(s)}
                </CamContext.Provider>
              </TransitionSeries.Sequence>
            </React.Fragment>
          );
        })}
      </TransitionSeries>
      <Finish/>
      {!clean && <Texture/>}
      <LookOverlay/>
      <Letterbox spans={bars} vertical={vertical}/>
      {!clean && <Hud scenes={scenes} starts={starts} vertical={vertical}/>}
      {!clean && <Badge channel={channel} vertical={vertical}/>}
      {/* while the subscribe card is up, the captions step aside so the two never overlap */}
      <Caption captions={captions} vertical={vertical} aside={subscribe && !clean && !vertical
        ? 560 * clamp(Math.min((frame - subscribe.at) / 12, (subscribe.at + SUBSCRIBE_FRAMES - frame) / 12)) : 0}/>
      {!audit && <Reactions items={reactions} vertical={vertical}/>}
      {subscribe && <Subscribe at={subscribe.at} name={subscribe.name || channel} vertical={vertical}/>}
      {audit && <LayoutAudit key={frame}/>}
      <div style={{position: "absolute", left: 0, ...(layoutOf().progress === "bottom" ? {bottom: 0} : {top: 0}), height: clean ? 0 : 5,
                   background: `linear-gradient(90deg, ${C.cool}, ${C.accent})`,
                   width: `${(100 * frame) / Math.max(1, durationInFrames - 1)}%`, boxShadow: `0 0 12px ${C.accent}`}}/>
    </AbsoluteFill>
  );
};
