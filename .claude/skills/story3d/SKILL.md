---
name: story3d
description: Build, preview and extend the 3D stories ("play" parts) of the video pipeline - people and objects acting an idea out in a real place with computed physics. Use when adding a prop, place, character, action or camera move, or when a 3D story looks wrong.
---

# 3D stories

A story is data, never hand-made animation: `{"place", "rule", "arrows", "cast": [...], "beats": [...]}`. The pipeline's
AI writes it (fields: `_t("play", ...)` in `blogwriter/vizlib.py`), the physics decides what happens, the camera crews itself.

| To add | Where |
|---|---|
| a prop | `PROPS` in `blogwriter/objects3d.py`: its parts, true height (m), mass (kg), bounce, grip, air; `gauge` + `needle` (which part) make a measuring tool read: `load`, `spin`, `level` |
| a place | a builder in `video/src/stage/places.js` + its name in `PLAY_PLACES` (vizlib) |
| an action | its physics in `video/src/stage/acts.mjs`, its body language in `act1` in `Play.jsx`, its name in `PLAY_ACTS` |
| an expression | `video/src/stage/acting.js` |
| a person | `video/public/stage/people/<id>` (note its licence in CREDITS.md) + `PEOPLE` in vizlib |

## Preview

`python .claude/skills/story3d/preview.py OUT_DIR "Subject: the sentence to show" ...` lets the pipeline's AI write a story
for each sentence and draws three stills of it. Pass a `.json` file instead of a sentence to draw a story you wrote.

## Rules

- Physics lives in `acts.mjs` as pure functions; every new action gets an assert in `tests/test_play.py`.
- Never force a head, neck or spine to an absolute direction: `bend` it from its natural pose. Hands and feet go to real
  points with `reach` and `step`, so they touch what they touch.
- Look at the stills: faces visible, hands on the thing, nobody's back to the camera, labels off the faces.
- The renderer is software WebGL on the build machines: reuse materials, keep lights few, shadows on one light.
