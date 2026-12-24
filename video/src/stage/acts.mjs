// The motion of a 3D story (stage/Play.jsx), computed: people walk, push, throw and hand things over; things fall,
// roll, bounce, collide and orbit under the place's own gravity and air. Nothing is keyframed: a beat only starts an
// action, the physics decides what happens. Pure functions (no React, no three.js), tested with plain node.
//   cast:  [{person, x, z, y, wide, tall, mass, bounce, grip, air, round, flat}]     metres and kilograms
//   beats: [{do, who, what, to, power}]   who/what/to: indexes into the cast, or -1
export const DT = 1 / 120;
export const WORLD = {moon: {g: 1.62, air: 0}, space: {g: 0, air: 0}};      // every other place: the Earth, with its air
const EARTH = {g: 9.8, air: 1}, ROOMS = ["classroom", "lab", "server room", "kitchen", "living room", "workshop", "shop", "hospital"], WALL = 8.9;
const HAND = 1.12, ARM = 0.45, FIXED = 1000;                    // hand height, reach; from FIXED kg on a thing cannot be moved
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));

// neighbours that would stand inside each other are moved apart, half the way each; what lies on a table stays on it
export const spread = (cast) => {
  const all = cast.map((c) => ({...c})), inside = (a, b) => a.flat && !b.person && !b.stand && Math.hypot(a.x - b.x, a.z - b.z) < a.wide;
  const pairs = all.filter((c) => !(c.in >= 0));                   // what is inside something moves with it
  for (let n = 0; n < 30; n++) for (let i = 0; i < pairs.length; i++) for (let j = i + 1; j < pairs.length; j++) {
    const a = pairs[i], b = pairs[j], need = a.wide + b.wide + (a.person || b.person ? 0.35 : 0.2), dx = b.x - a.x || 0.01, dz = b.z - a.z;
    const over = Math.min(a.y + a.tall, b.y + b.tall) - Math.max(a.stand ? 0 : a.y, b.stand ? 0 : b.y);
    if (over <= 0 || Math.hypot(dx, dz) >= need || inside(a, b) || inside(b, a)) continue;
    const push = ((Math.sqrt(Math.max(0, need * need - dz * dz)) - Math.abs(dx)) / 2) * Math.sign(dx);
    a.x -= push;
    b.x += push;
  }
  return all;
};

export const act = (cast, beats, starts, total, place) => {
  const {g, air} = WORLD[place] || EARTH;
  const all = cast.map((c, i) => ({...c, i, y: c.y || 0, vx: 0, vy: 0, vz: 0, face: 0, scale: 1, size: 1, glow: 0, turn: 0, rate: 0, went: 0,
                                   jolt: 0, by: -1, hung: !c.person && (c.y || 0) > 0, orbit: null, rise: null, glide: null, put: null, reads: 0, want: 0, task: null, force: 0}));
  // where the next thing goes in a basket, a cart or a pot: beside what is there
  const room = (to) => {
    const [x, z] = (to.holds === true ? [[0, 0], [0.5, 0.3], [-0.5, -0.3]] : [[-1, 0], [1, 0], [0, 0.5], [-0.5, -0.8], [0.5, -0.8]]).at(all.filter((o) => o.on === to).length % (to.holds === true ? 3 : 5));
    return {to, x: x * 0.5 * to.wide, z: z * 0.4 * to.wide, y: (to.holds === true ? 0.3 : to.holds) * to.tall};
  };
  const top = (b) => b.y + b.tall * b.scale;
  const apart = (a, b) => Math.hypot(b.x - a.x, b.z - a.z);
  const first = (i) => beats.find((b) => b.who === i || b.what === i);
  all.forEach((b) => { if (all[b.in] && all[b.in].holds) { b.inside = room(all[b.in]); b.on = all[b.in]; b.hung = true; } });
  all.forEach((b, i) => {
    if (first(i) && first(i).do === "appear") b.scale = b.size = 0;
    // people start out facing whoever they first deal with, else whoever acts; a thing placed over a table stands on it
    const met = beats.filter((k) => [k.who, k.what, k.to].includes(i)).flatMap((k) => [k.to, k.who, k.what]).find((k) => k >= 0 && k !== i);
    const other = all[met] || all[beats.map((k) => k.who).find((k) => k >= 0 && k !== i)] || all.filter((o) => o.i !== i).sort((p, q) => apart(b, p) - apart(b, q))[0];
    if (b.person && other) b.face = Math.atan2(-(other.z - b.z), other.x - b.x);
    if (!b.person && !b.hung) all.forEach((o) => { if (o.flat && o.i !== i && !b.flat && apart(o, b) < o.wide) b.y = Math.max(b.y, o.y + o.tall); });
  });
  const floor = (b) => all.reduce((h, o) => (o.flat && o !== b && o.by < 0 && apart(o, b) < o.wide && b.y >= o.y + o.tall - 0.06 ? Math.max(h, o.y + o.tall) : h), 0);
  const free = (b) => !b.person && !b.hung && b.by < 0 && !b.orbit && !b.rise && !b.glide && !b.put;
  const toward = (a, b) => {
    const d = Math.max(1e-6, apart(a, b));
    return [(b.x - a.x) / d, (b.z - a.z) / d, d];
  };
  const loose = (b) => { b.hung = false; b.orbit = b.rise = b.glide = b.put = null; b.on = b.inside = null; b.by = -1; };

  // walk to a point; true once there. Speeds up and slows down like a person, never a sudden stop
  const walk = (p, x, z, speed) => {
    const dx = x - p.x, dz = z - p.z, d = Math.hypot(dx, dz);
    if (d < 0.03) { p.vx = p.vz = 0; return true; }
    const v = Math.min(speed, Math.hypot(p.vx, p.vz) + 4 * DT, Math.max(0.15, d * 3));
    p.vx = (dx / d) * v;
    p.vz = (dz / d) * v;
    look(p, dx, dz);
    return false;
  };
  const look = (p, dx, dz) => {                                  // turns the short way round, at most about 400 degrees a second
    const want = Math.atan2(-dz, dx), off = Math.atan2(Math.sin(want - p.face), Math.cos(want - p.face));
    p.face += clamp(off, -7 * DT, 7 * DT);
  };
  const near = (p, o, gap) => {                                  // the spot beside `o` on the side the person comes from
    const [dx, dz] = toward(p, o);
    return [o.x - dx * gap, o.z - dz * gap];
  };
  const take = (p, o) => { loose(o); o.by = p.i; o.vx = o.vy = o.vz = 0; };

  const start = (b, t) => {
    const who = all[b.who], what = all[b.what], to = all[b.to], power = b.power || 0;
    if (!who) return;
    all.forEach((p) => { if (p.person) p.task = p === who ? null : p.task && p.task.do === "hold" ? p.task : null; });
    const thing = who.person ? what : who;                       // things can be told to move by themselves
    if (who.person) who.task = {do: b.do, what, to, power, t};
    if (b.do === "appear") who.size = 1;
    if (b.do === "vanish") who.size = 0;
    if (b.do === "grow" || b.do === "shrink") {
      if (["level", "dial", "heat"].includes(who.gauge)) who.want = b.do === "grow" ? 1 : -1;      // a thermometer's reading moves, not the thermometer
      else who.size = b.do === "grow" ? 1.6 : 0.55;
    }
    if (b.do === "spin") who.rate = power || 3;
    if (b.do === "glow") who.lit = t;
    if (b.do === "send" && to && to.light) to.lit = to.lit ?? t + 1.1;      // the first packet arrives: it lights, and stays lit
    if (who.person || !thing) return;
    if (b.do === "drop") loose(thing);
    if (b.do === "lift") { loose(thing); thing.rise = Math.max(thing.y + 0.3, power || 1.5); }
    if (b.do === "roll" || b.do === "push" || b.do === "throw") {
      const [dx, dz] = to ? toward(thing, to) : [1, 0], v = power || 3;
      loose(thing);
      thing.vx = dx * v;
      thing.vz = dz * v;
    }
    if (b.do === "join" && to && to.holds) {                      // into a basket
      loose(thing);
      const r = room(to);
      thing.on = to;
      thing.put = {x: to.x + r.x, z: to.z + r.z, y: to.y + r.y, t, stay: true, in: r};
    } else if (b.do === "join" && to) {                                 // glides over and stays right beside it, on the side it came from
      loose(thing);
      const taken = all.filter((o) => o.glide && o.glide.to === to).map((o) => o.glide.side), side = thing.x < to.x ? -1 : 1;
      thing.glide = {to, side: taken.includes(side) ? -side : side, t};
    }
    if (b.do === "orbit" && to) {
      const [dx, dz, d] = toward(to, thing);
      loose(thing);
      thing.orbit = {to, r: Math.max(d, to.wide + thing.wide + 0.15), a: Math.atan2(dz, dx), w: (power || 3) * 0.35};
    }
  };

  const people = (p, t) => {
    const k = p.task;
    p.force = 0;
    if (!k) { p.vx = p.vz = 0; return; }
    const {what, to} = k, since = t - (k.got ?? t);
    if (k.do === "walk" || k.do === "run") {
      if (!k.goal) k.goal = to ? near(p, to, to.wide + 0.55) : [p.x + 3 * Math.cos(p.face), p.z - 3 * Math.sin(p.face)];
      if (walk(p, ...k.goal, k.do === "run" ? 3.6 : 1.4)) k.do = "idle";
      return;
    }
    if (["push", "throw", "toss", "drop", "lift", "give"].includes(k.do) && what && !what.person) {
      const [dx, dz] = to ? toward(what.by === p.i ? p : what, to) : [Math.cos(p.face), -Math.sin(p.face)];
      if (k.do === "push") {                                     // the same force on a heavier thing gives less speed: a = F / m
        k.dir = k.dir || (to ? [dx, dz] : [what.x < p.x ? -1 : 1, 0]);
        const [ax, az] = k.dir, gap = what.wide + 0.42;
        if (!k.got) { if (walk(p, what.x - ax * gap, what.z - az * gap, 2.4)) { k.got = t; loose(what); } return; }
        const v = what.vx * ax + what.vz * az;
        look(p, ax, az);
        if (since > 0.25 && v < 3.2 && what.mass < FIXED && !(to && apart(what, to) < what.wide + to.wide + 0.05) && since < 2.6) {
          p.force = (k.power || 4) * 30;
          what.vx += (ax * p.force * DT) / what.mass;
          what.vz += (az * p.force * DT) / what.mass;
        }
        if (since < 2.6) {                                       // the hands stay on it until the push is over
          p.vx = (what.x - ax * gap - p.x) * 12;
          p.vz = (what.z - az * gap - p.z) * 12;
        } else p.vx = p.vz = 0;
        return;
      }
      if (what.by !== p.i && !k.done) {                          // first fetch it
        const [gx, gz] = near(p, what, what.wide + 0.4);
        if (apart(p, what) < what.wide + 0.75 || walk(p, gx, gz, 2.2)) take(p, what);
        return;
      }
      if (k.do !== "give" || k.done || !to) p.vx = p.vz = 0;      // a giver is still walking over
      if (!k.done) look(p, to ? to.x - p.x : Math.cos(p.face), to ? to.z - p.z : -Math.sin(p.face));
      k.got = k.got ?? t;
      if (k.do === "give" && to) {
        if (!k.done && walk(p, ...near(p, to, to.wide + 0.6), 1.4)) {
          k.done = t;
          if (to.person) { take(to, what); to.task = {do: "hold", what, t}; } else {     // put down on it, beside what is there already
            const side = [0, 1, -1][all.filter((o) => o.on === to).length % 3];
            loose(what);
            const r = to.holds && room(to);
            what.on = to;
            const by = Math.sign(p.x - to.x) || 1;                 // on top of what is flat, into a cup or a pot, else down beside it
            what.put = to.flat ? {x: to.x + side * to.wide * 0.55, z: to.z, y: top(to), t} : r ? {x: to.x + r.x, z: to.z + r.z, y: to.y + r.y, t, stay: true, in: r}
              : {x: to.x + by * (to.wide + what.wide + 0.05), z: to.z, y: to.y, t, stay: true};
          }
        }
      } else if (!k.done && since > (k.do === "lift" ? 1e9 : 0.7)) {
        k.done = t;
        loose(what);
        if (k.do === "toss") what.vy = Math.min(g ? 5.2 : 1, 2 + (k.power || 4) * 0.5);
        if (k.do === "throw") {                                  // aimed: the arc that meets the target
          const goal = to ? {x: to.x, z: to.z, y: to.person ? HAND : to.y + to.tall * 0.4} : {x: p.x + 4 * Math.cos(p.face), z: p.z - 4 * Math.sin(p.face), y: 0};
          const T = clamp(Math.hypot(goal.x - what.x, goal.z - what.z) / (2 + (k.power || 4)), 0.45, 1.6);
          what.vx = (goal.x - what.x) / T;
          what.vz = (goal.z - what.z) / T;
          what.vy = (goal.y - what.y) / T + (g * T) / 2;
          if (to && to.person) to.task = {do: "catch", what, t};
        }
      } else if (k.do === "toss" && k.done && t - k.done > 0.25 && what.y <= HAND && what.vy < 0 && what.by < 0 && apart(p, what) < 0.9) {
        take(p, what);
        k.do = "hold";
      }
      return;
    }
    if (k.do === "catch" && what.by < 0 && apart(p, what) < ARM + 0.25 && Math.abs(what.y - HAND) < 0.45) {
      take(p, what);
      k.do = "hold";
    }
    if (k.do === "point" && to && to.wired && !k.there) {        // a switch or a meter is touched, so they go to it
      if (walk(p, ...near(p, to, to.wide + 0.5), 1.8)) k.there = true;
      return;
    }
    p.vx = p.vz = 0;
    const at = k.do === "catch" ? what : to || (what !== p && what);
    if (at && k.do !== "hold") look(p, at.x - p.x, at.z - p.z);
    else if (!at) look(p, 0.7 * (Math.cos(p.face) < 0 ? -1 : 1), 1);   // nobody to face: they turn to the viewer
  };

  const collide = (a, b, t) => {
    if (a.scale < 0.05 || b.scale < 0.05 || a.by >= 0 || b.by >= 0 || a.inside || b.inside || (!free(a) && !free(b)) || a.person || b.person) return;
    if (a.y >= top(b) - 0.06 || b.y >= top(a) - 0.06) return;
    const [nx, nz, d] = toward(a, b), deep = a.wide * a.scale + b.wide * b.scale - d;
    if (deep <= 0) return;
    const ma = free(a) && a.mass < FIXED ? 1 / a.mass : 0, mb = free(b) && b.mass < FIXED ? 1 / b.mass : 0;
    if (!(ma + mb)) return;
    const v = (b.vx - a.vx) * nx + (b.vz - a.vz) * nz;           // momentum is kept: equal and opposite impulses
    [[a, -ma], [b, mb]].forEach(([o, m]) => { o.x += (nx * deep * m) / (ma + mb); o.z += (nz * deep * m) / (ma + mb); });
    if (v >= 0) return;
    const j = (-(1 + Math.min(a.bounce, b.bounce)) * v) / (ma + mb);
    a.vx -= nx * j * ma; a.vz -= nz * j * ma;
    b.vx += nx * j * mb; b.vz += nz * j * mb;
    if (v < -0.4) { a.hit = b.hit = t; all.forEach((p) => { if (p.person) p.jolt = 1; }); }
  };

  const out = [], n = Math.ceil(total / DT) + 1;
  let i = -1;
  for (let k = 0; k < n; k++) {
    const t = k * DT;
    while (i < beats.length - 1 && t >= starts[i + 1]) start(beats[++i], t);
    all.forEach((p) => p.person && people(p, t));
    all.forEach((b) => {
      if (b.gauge === "load") {                                  // what rests on the scales, in kilograms; heavier swings further
        const kg = all.reduce((n, o) => n + (o !== b && !o.person && o.by < 0 && !o.hung && !o.put && apart(o, b) < b.wide && Math.abs(o.y - top(b)) < 0.06 ? o.mass : 0), 0);
        b.want = kg / (kg + 12);
      }
      b.reads += (b.want - b.reads) * Math.min(1, 3 * DT);
      b.scale += (b.size - b.scale) * Math.min(1, 6 * DT);
      b.turn += (b.gauge === "heat" ? Math.max(0.12, 1 + 2 * b.reads) : b.rate) * DT;      // hotter particles fly faster
      b.jolt = Math.max(0, b.jolt - DT / 1.2);
      b.glow = b.lit != null ? clamp((t - b.lit) / 0.3) * (b.light ? 1 : 0.7 + 0.3 * Math.sin((t - b.lit) * 5)) : b.hit != null ? Math.max(0, 1 - (t - b.hit) / 0.4) : 0;
      if (b.by >= 0) {                                           // carried: in the hands, in front of the chest
        const p = all[b.by], q = Math.min(1, 9 * DT), reach = ARM + b.wide * 0.6;
        const up = p.task && p.task.do === "lift" ? 0.28 : 0;
        b.x += (p.x + reach * Math.cos(p.face) - b.x) * q;
        b.z += (p.z - reach * Math.sin(p.face) - b.z) * q;
        b.y += (HAND + up - b.tall * 0.4 - b.y) * q;
        return;
      }
      if (b.orbit) {
        const o = b.orbit, mid = o.to.y + o.to.tall / 2 - b.tall / 2;
        o.a += o.w * DT;
        b.x += (o.to.x + o.r * Math.cos(o.a) - b.x) * Math.min(1, 8 * DT);
        b.z += (o.to.z + o.r * Math.sin(o.a) - b.z) * Math.min(1, 8 * DT);
        b.y += (Math.max(0, mid) - b.y) * Math.min(1, 3 * DT);
        return;
      }
      if (b.glide) {
        const q = b.glide, u = 1 - Math.exp(-Math.max(0, t - q.t) * 1.6), pull = Math.min(1, (0.6 + 5 * u) * DT);
        b.x += (q.to.x + q.side * (q.to.wide + b.wide + 0.04) - b.x) * pull;
        b.y += (q.to.y + (q.to.tall - b.tall) / 2 - b.y) * pull;
        b.z += (q.to.z - b.z) * pull;
        return;
      }
      if (b.put) {                                               // hands lower it into place
        const q = Math.min(1, 9 * DT), over = t - b.put.t < 0.25 ? 0.1 : 0;
        b.x += (b.put.x - b.x) * q; b.z += (b.put.z - b.z) * q; b.y += (b.put.y + over - b.y) * q;
        if (t - b.put.t > 0.8) { b.y = b.put.y; b.vx = b.vy = b.vz = 0; b.hung = !!b.put.stay; b.inside = b.put.in || null; b.put = null; }
        return;
      }
      if (b.rise) { b.y += (b.rise - b.y) * Math.min(1, 2 * DT); return; }
      if (b.inside) { const q = b.inside; b.x = q.to.x + q.x; b.y = q.to.y + q.y; b.z = q.to.z + q.z; return; }
      if (b.hung) return;
      const x0 = b.x, z0 = b.z;
      if (!b.person) {
        const low = floor(b), v = Math.hypot(b.vx, b.vy, b.vz);
        const drag = air * (b.air || 0) * v;                      // air pushes back with the square of the speed
        b.vx -= b.vx * drag * DT; b.vy -= (g + b.vy * drag) * DT; b.vz -= b.vz * drag * DT;
        b.y += b.vy * DT;
        if (b.y <= low && place !== "space") {
          b.y = low;
          b.vy = b.vy < -0.7 ? -b.vy * b.bounce : 0;
          const flat = Math.hypot(b.vx, b.vz), slow = Math.max(0, flat - b.grip * g * DT);
          if (flat > 0) { b.vx *= slow / flat; b.vz *= slow / flat; }
        }
      }
      b.x += b.vx * DT;
      b.z += b.vz * DT;
      if (ROOMS.includes(place) && Math.abs(b.x) > WALL - b.wide) {    // a wall sends it back
        b.x = Math.sign(b.x) * (WALL - b.wide);
        b.vx *= -(b.bounce || 0);
      }
      b.went += Math.hypot(b.x - x0, b.z - z0);
    });
    for (let a = 0; a < all.length; a++) for (let b = a + 1; b < all.length; b++) collide(all[a], all[b], t);
    out.push(all.map((b) => ({x: b.x, y: b.y, z: b.z, vx: b.vx, vy: b.vy, vz: b.vz, face: b.face, scale: b.scale, glow: b.glow, turn: b.turn, reads: b.reads,
                              went: b.went, jolt: b.jolt, by: b.by, force: b.force, air: free(b) && b.y > floor(b) + 0.02,
                              task: b.task && b.task.do, on: b.task && b.task.what ? b.task.what.i : -1, to: b.task && b.task.to ? b.task.to.i : -1,
                              pushing: !!(b.task && b.task.do === "push" && b.task.got != null)})));
  }
  return out;
};

export const moment = (film, t) => film[clamp(Math.round(t / DT), 0, film.length - 1)];
