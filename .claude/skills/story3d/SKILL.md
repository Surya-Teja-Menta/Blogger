---
name: story3d
description: Build, preview and extend the 3D stories ("play" parts) of the video pipeline - people and objects acting an idea out in a real place with computed physics. Use when adding a prop, place, character, action or camera move, or when a 3D story looks wrong.
---

# 3D stories

A story is data, never hand-made animation: `{"place", "rule", "arrows", "cast": [...], "beats": [...]}`. The pipeline's
AI writes it (fields: `_t("play", ...)` in `blogwriter/vizlib.py`), the physics decides what happens, the camera crews itself.

| To add | Where |
|---|---|
| a prop | `PROPS` in `blogwriter/objects3d.py`: its parts, true height (m), mass (kg), bounce, grip, air; `gauge` + `needle` (which part) make a measuring tool read: `load`, `spin`, `level`, `dial`, `heat` (particles); `light` lights the room, `wired` gets a cable, `floats` may hang in the air (anything else small stands on a little table), `holds` takes things in, `axle` turns like a wheel |
| a place | a builder in `video/src/stage/places.js` + its name in `PLAY_PLACES` (vizlib) |
| an action | its physics in `video/src/stage/acts.mjs`, its body language in `act1` in `Play.jsx`, its name in `PLAY_ACTS` |
| an expression | `video/src/stage/acting.js` |
| a person | `video/public/stage/people/<id>` (note its licence in CREDITS.md) + `PEOPLE` in vizlib |
| a costume (old stories) | `WEAR` in `video/src/stage/people.js` + `WEAR` and `PEOPLE` in vizlib |

## The rehearsal

Every story is acted out in numbers before it is spoken and again with the real voice (`blogwriter/rehearse.py` ->
`video/rehearse.mjs` -> `stage/rehearse.mjs`): late, out of the picture, through each other, too heavy = a fault. Distances
are put right by themselves, the rest goes back to the writer. A new action needs its fact (and its fault) there too.

## Preview

`python .claude/skills/story3d/preview.py OUT_DIR "Subject: the sentence to show" ...` lets the pipeline's AI write a story
for each sentence and draws three stills of it. Pass a `.json` file instead of a sentence to draw a story you wrote.

## How much of a lesson is 3D

No share to reach (owner, 2026-12-27): `blogwriter/director.py` asks for a story only where SEEING the idea happen helps,
and asks again only for scenes its checks refused. Its log line `[3d] N 3D scene(s) directed, P% of the spoken words` reports it.

## Motion

- Everything that is set moving (carried, put down, gliding, lifted, orbiting) follows a critically damped spring (`follow`
  in acts.mjs): it starts and stops gently. People turn with limited acceleration. Thrown things carry a computed `spin`
  and settle on their base when they land.
- A thing told to join, drop or lift by itself is done BY a person in the scene (`_by_hand` in vizlib), unless it floats,
  hangs out of reach, is too heavy, is in space, or a machine was named as doing it. A card joining a thing is carried there
  and hangs just over it; a card joining a card still glides.
- `write` (a card: it appears as they write, beside it) and `count` (what is in a basket, or a group of the same things:
  pointed at and lit one by one, left to right) are person actions.
- A person who starts a new gesture, or needs their hands for another thing, first sets down what they hold (`setDown`).
- Facing something behind them, a person opens up to its side instead of turning their back on the viewer (`facing`).
- The camera path is worked out for the whole story (`shot` in Play.jsx) and smoothed (`smooth`): it glides between angles.
  It never frames what has vanished, never a thing without a person, and goes close only on a person who talks, thinks,
  cheers, worries or holds, never while something travels or is shown.

## What the viewer reads must be what they see

- Names: "RosterCard" is shown as "Roster Card"; no tag over a thing called what it is (a gear called "gear").
- `_play` refuses a thing that is not what it is called (a box called "chocolates", a table called "Shelf"); a box called
  "basket" becomes the basket. `color` (a name in `COLORS`, or #hex) tints a thing's painted parts; metal, glass and light
  keep their look; a lamp gives light of its colour.
- Robes and crowns (`WEAR`) only when everyone is in costume and the place is not one of today (`NEW_PLACES`).
- Chart bars take the theme's most vivid colour (`vivid`), never near-black. Small things standing close share one table.
- No reaction sticker over a 3D story (`punchlines` in video.py). The director refuses a scene whose words say someone
  writes, counts, sorts or stacks when no beat does it (`DONE_BY`).

## Rules

- Physics lives in `acts.mjs` as pure functions; every new action gets an assert in `tests/test_play.py`.
- Never force a head, neck or spine to an absolute direction: `bend` it from its natural pose. Hands and feet go to real
  points with `reach` and `step`, so they touch what they touch.
- Look at the stills: faces visible, hands on the thing, nobody's back to the camera, labels off the faces.
- The renderer is software WebGL on the build machines: reuse materials, keep lights few, shadows on one light.
