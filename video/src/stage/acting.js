// How the people behave between the physics: breathing, blinking, looking about, chatting, and what their faces do
// when the bus jolts or the coin comes down. Everything is a function of time, so every render draws the same film.
const wave = (t, speed, phase = 0) => Math.sin(t * speed + phase);
const blink = (t, seed) => {
  const x = (t + seed * 1.37) % (2.6 + (seed % 3) * 0.7);
  return x < 0.16 ? Math.sin((x / 0.16) * Math.PI) : 0;
};

// shock 0..1 (how hard the jolt), joy 0..1, upset 0..1, talk true/false, lookUp 0..1
export const expression = (t, seed, {shock = 0, joy = 0, upset = 0, talk = false, lookUp = 0, side = 0} = {}) => {
  const mouth = talk ? Math.max(0, wave(t, 11, seed) * 0.6 + wave(t, 17, seed * 2) * 0.4) : 0;
  const smile = Math.max(joy, 0.12 + 0.06 * wave(t, 0.7, seed)) * (1 - shock);
  return {
    EyeBlink: blink(t, seed) * (1 - shock),
    EyeWide: shock * 0.9, BrowInnerUp: shock + upset * 0.6, BrowOuterUp: shock * 0.8,
    JawOpen: shock * 0.7 + mouth * 0.25, "v:O": shock * 0.55 + mouth * 0.3, "v:aa": mouth * 0.45,
    MouthSmile: smile, CheekSquint: joy * 0.7, MouthFrown: upset * 0.8, BrowDown: upset * 0.35,
    EyeLookUp: lookUp, EyeLookOutLeft: Math.max(0, -side), EyeLookInRight: Math.max(0, -side),
    EyeLookInLeft: Math.max(0, side), EyeLookOutRight: Math.max(0, side),
  };
};

// a head that is never frozen: small turns, and now and then a look at something
export const headTurn = (t, seed) => 0.22 * wave(t, 0.55, seed * 2.1) + 0.1 * wave(t, 1.3, seed);
export const breath = (t, seed) => 0.012 * wave(t, 1.9, seed);
