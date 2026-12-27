// The rehearsal of a 3D story: its motion is computed (acts.mjs) without drawing anything, and measured the way a strict viewer would.
// facts: what each action really does, in numbers; faults: what cannot be, does not get done, or happens where nobody sees it.
import {DT, HANDS, WORLD, act, spread, tooHeavy} from "./acts.mjs";

const REACH = 0.4, SEEN = {x: 7.5, z: 3.5};                            // SEEN: what the camera follows (Play.jsx)
const n1 = (v) => String(Math.abs(v) < 0.1 ? Math.round(v * 1000) / 1000 : Math.round(v * 10) / 10);

export const rehearse = (given, beats, starts, total, place) => {
  const cast = spread(given), film = act(cast, beats, starts, total, place), facts = [], faults = [];
  const at = (t) => film[Math.max(0, Math.min(film.length - 1, Math.round(t / DT)))];
  const apart = (s, a, b) => Math.hypot(s[a].x - s[b].x, s[a].z - s[b].z), gap = (s, a, b) => apart(s, a, b) - cast[a].wide - cast[b].wide;
  const name = (i) => `"${cast[i].name}"`, {g} = WORLD[place] || {g: 9.8}, heavy = (i) => (cast[i].mass * Math.max(g, 0.5)) / 9.8;
  const fault = (kind, what, more = {}) => { if (!faults.some((f) => f.what === what)) faults.push({kind, what, ...more}); };

  // when a thing let go of comes down, and how far: the truth about "which lands first"
  const falls = (i, from) => {
    const a = film.findIndex((s, j) => j * DT >= from && s[i].air), z = a < 0 ? -1 : film.findIndex((s, j) => j > a && !s[i].air);
    if (z < 0) return a < 0 ? "" : `${name(i)} is still in the air at the end`;
    const high = Math.max(...film.slice(a, z).map((s) => s[i].y)) - film[z][i].y;
    return `${name(i)} (${n1(cast[i].mass)} kg) is let go at ${(a * DT).toFixed(2)} s and lands at ${(z * DT).toFixed(2)} s after ${((z - a) * DT).toFixed(2)} s, falling ${n1(high)} m`;
  };
  beats.forEach((b, k) => {
    const from = starts[k], end = starts[k + 1] ?? total, a = at(from), z = at(end - DT), {who, what, to} = b, thing = what >= 0 ? what : who, span = film.slice(Math.round(from / DT), Math.round(end / DT));
    const moved = Math.hypot(z[thing].x - a[thing].x, z[thing].z - a[thing].z), top = Math.max(0, ...span.map((s) => Math.hypot(s[thing].vx, s[thing].vz))), done = `${name(who)} `, near = {beat: k, who, to: what >= 0 ? what : to};
    const late = (i, left) => fault("late", `beat ${k + 1} ("${b.do}"): ${name(who)} is still ${n1(left)} m away from ${name(i)} when the next action starts; put them closer together, or say more words in between`, {...near, to: i, left});
    const vain = b.do === "lift" && cast[who].person && what >= 0 && tooHeavy(cast[who], cast[what], b.power, g);
    if (!vain && cast[who].person && what >= 0 && HANDS[b.do] && heavy(what) > HANDS[b.do]) {
      if (cast[who].wear && b.power >= 9) facts.push(`${name(what)} is ${n1(cast[what].mass)} kg, more than any real person can ${b.do}: true only as a wonder the old story tells, and the words must say so`);
      else fault("strength", `beat ${k + 1}: no person can ${b.do} ${name(what)} by hand (${Math.round(cast[what].mass)} kg); push it, or take something lighter`);
    }
    if (b.do === "walk" || b.do === "run") {
      if (to >= 0 && gap(z, who, to) > 0.75) late(to, gap(z, who, to) - 0.3);
      facts.push(`${done}${b.do}s${to >= 0 ? ` to ${name(to)}` : ""}`);
    } else if (cast[who].person && what >= 0 && !cast[what].person) {
      if (b.do === "push") {
        if (!span.some((s) => s[who].pushing)) late(what, Math.max(0.3, gap(z, who, what)));
        else facts.push(`${done}pushes ${name(what)} (${n1(cast[what].mass)} kg): it moves ${n1(moved)} m, ${n1(top)} m/s at most`);
      } else if (b.do === "write") {
        if (!span.some((s) => s[what].scale > 0.5 && gap(s, who, what) < 0.75)) late(what, Math.max(0.3, gap(z, who, what) - 0.4));
        else facts.push(`${done}writes ${name(what)}`);
      } else if (b.do === "count") {
        const seen = [...new Set(span.filter((s) => s[who].task === "count" && s[who].to >= 0).map((s) => s[who].to))];
        facts.push(`${done}counts ${seen.length}: ${seen.map(name).join(", ")}`);
      } else {
        const got = a[what].by === who || span.some((s) => s[what].by === who), after = film.slice(Math.round(from / DT), Math.round(Math.min(total, end + 1.2) / DT));
        if (vain) {
          if (span.some((s) => s[who].strain)) facts.push(`${done}tries to lift ${name(what)} (${n1(cast[what].mass)} kg) with all their strength: it does not move`);
          else late(what, Math.max(0.3, gap(z, who, what)));
        } else if (!got) late(what, Math.max(0.3, gap(z, who, what)));
        else if (b.do === "give" && to >= 0) {
          const ok = cast[to].person ? after.some((s) => s[what].by === to) : z[what].by < 0;
          if (!ok) late(to, Math.max(0.3, gap(z, who, to) - 0.35));
          else facts.push(`${done}puts ${name(what)} ${cast[to].person ? "in the hands of" : "on, in or beside"} ${name(to)}`);
        } else if (b.do === "throw" || b.do === "drop" || b.do === "toss" || b.do === "break") {
          const off = span.findIndex((s, j) => j > 0 && s[what].by < 0 && span[j - 1][what].by === who);
          if (off < 0) fault("late", `beat ${k + 1}: ${name(who)} has no time to ${b.do} ${name(what)}; put them closer together, or say more words in between`, {...near, left: 1});
          else if (b.do === "throw" && to >= 0) {
            const best = Math.min(...after.slice(off).map((s) => Math.hypot(Math.max(0, gap(s, what, to)), Math.max(0, s[what].y - s[to].y - cast[to].tall))));
            if (best > REACH) fault("undone", `beat ${k + 1}: ${name(what)} misses ${name(to)} by ${n1(best)} m`);
            else facts.push(`${done}throws ${name(what)}: it reaches ${name(to)}`);
          } else facts.push(`${done}${b.do === "break" ? "breaks in two" : b.do === "drop" ? "lets go of" : "throws up"} ${name(what)}`, ...(b.do === "drop" ? [what, ...(b.with >= 0 ? [b.with] : [])].map((i) => falls(i, from + off * DT)) : []).filter(Boolean));
        } else if (b.do === "lift") facts.push(`${done}holds up ${name(what)}${cast[what].is === "card" ? "" : ` (${n1(cast[what].mass)} kg)`}`);
      }
    } else if (!cast[who].person) {
      const s0 = a[who], s1 = z[who];
      if (b.do === "drop") {
        facts.push(...[who, ...(b.with >= 0 ? [b.with] : [])].map((i) => falls(i, from)).filter(Boolean));
        if (s0.y < 0.1) fault("undone", `beat ${k + 1}: ${name(who)} already lies on the ground and cannot drop; give it "up"`);
      }
      if (b.do === "roll") {
        facts.push(`${done}rolls ${n1(Math.hypot(s1.x - s0.x, s1.z - s0.z))} m, ${n1(top)} m/s at most`);
        if (to >= 0 && Math.min(...span.map((s) => gap(s, who, to))) > 0.35) fault("undone", `beat ${k + 1}: ${name(who)} never reaches ${name(to)}; more "power", or closer together`, {...near, to, left: 0.5 + Math.min(...span.map((s) => gap(s, who, to)))});
      }
      if (b.do === "join" && to >= 0 && gap(z, who, to) > 0.5) late(to, gap(z, who, to));
      if (["glow", "spin", "grow", "shrink", "appear", "vanish", "orbit", "lift", "join", "break"].includes(b.do)) facts.push(cast[who].items && b.do === "grow" ? `the bars of ${name(who)} rise to: ${cast[who].items.map((x) => `${x.text} = ${x.value}`).join(", ")}` : `${done}${b.do}s${to >= 0 ? ` (${name(to)})` : ""}`);
    }
    if (b.do === "send") {
      if (end - from < 1.4) fault("short", `beat ${k + 1}: nothing sent by ${name(who)} arrives before the next action; say more words in between`);
      facts.push(`${done}sends something to ${name(to)}`);
    }
    [who, what, to, b.with ?? -1].filter((i) => i >= 0).forEach((i) => {
      const lost = span.filter((s) => Math.abs(s[i].x) > SEEN.x + 0.6 || Math.abs(s[i].z) > SEEN.z + 0.6).length;
      if (lost > 0.6 * span.length) fault("away", `beat ${k + 1}: ${name(i)} is out of the picture most of the time`);
    });
  });

  if (g !== 9.8 && facts.some((f) => f.includes("lands at"))) facts.unshift(`here things fall at ${n1(g)} m/s2, not 9.8`);
  // two solid bodies in one place, and anything that jumps
  const inside = (s, i, j) => s[i].by === j || s[j].by === i || s[i].by >= 0 && s[i].by === s[j].by;
  for (let i = 0; i < cast.length; i++) for (let j = i + 1; j < cast.length; j++) {
    const [p, q] = [cast[i], cast[j]], shared = beats.some((b) => (b.do === "give" || b.do === "join" || b.do === "orbit") && [b.who, b.what].some((x) => x === i || x === j) && (b.to === i || b.to === j));
    if (p.in === j || q.in === i || p.flat || q.flat || shared || (p.is === "card" && q.is === "card")) continue;
    let bad = 0, when = 0, worst = 0;
    film.forEach((s, k) => {
      const over = Math.min(s[i].y + p.tall * s[i].scale, s[j].y + q.tall * s[j].scale) - Math.max(s[i].y, s[j].y), flat = p.is === "card" ? q : q.is === "card" ? p : null,
        deep = Math.min(p.wide * (p.person ? 1 : s[i].scale) + q.wide * (q.person ? 1 : s[j].scale) - apart(s, i, j), flat ? flat.wide + 0.06 - Math.abs(s[i].z - s[j].z) : 9);      // a card is wide but thin
      if (over > 0.15 && deep > 0.12 && s[i].scale > 0.3 && s[j].scale > 0.3 && !inside(s, i, j)) { bad += DT; when = when || k * DT; worst = Math.max(worst, deep); }
    });
    if (bad > 0.25) fault("through", `${name(i)} and ${name(j)} go through each other (${n1(worst)} m deep) at ${n1(when)} s; keep them further apart`, {who: i, to: j, left: worst});
  }
  cast.forEach((c, i) => {
    for (let k = 1; k < film.length; k++) if (Math.hypot(film[k][i].x - film[k - 1][i].x, film[k][i].y - film[k - 1][i].y, film[k][i].z - film[k - 1][i].z) > 0.35) { fault("jump", `${name(i)} jumps at ${n1(k * DT)} s`); break; }
    if (c.mass > 0 && Math.max(...film.map((s) => Math.hypot(s[i].vx, s[i].vz))) > 30) fault("jump", `${name(i)} flies off faster than anything thrown`);
  });
  return {facts, faults};
};
