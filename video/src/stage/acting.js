// How the people behave between the physics: breathing, blinking, looking about, chatting, and what their faces do
// when the bus jolts or the coin comes down. Everything is a function of time, so every render draws the same film.
const wave = (t, speed, phase = 0) => Math.sin(t * speed + phase);
const blink = (t, seed) => {
  const x = (t + seed * 1.37) % (2.6 + (seed % 3) * 0.7);
  return x < 0.16 ? Math.sin((x / 0.16) * Math.PI) : 0;
};

// shock: the jolt itself. effort: holding on against it. joy/upset: how the coin turned out. All 0..1.
export const expression = (t, seed, {shock = 0, effort = 0, joy = 0, upset = 0, talk = false, lookUp = 0, side = 0} = {}) => {
  const mouth = talk ? Math.max(0, wave(t, 11, seed) * 0.6 + wave(t, 17, seed * 2) * 0.4) : 0;
  const smile = Math.max(joy, 0.2 + 0.08 * wave(t, 0.7, seed)) * (1 - shock) * (1 - effort) * (1 - upset);
  return {
    EyeBlink: blink(t, seed) * (1 - shock),
    EyeWide: shock, EyeSquint: effort * 0.7,
    BrowInnerUp: Math.min(1, shock + upset * 0.8 + joy * 0.3), BrowOuterUp: Math.min(1, shock + joy * 0.4), BrowDown: Math.min(1, effort + upset * 0.4),
    JawOpen: shock * 0.6 + mouth * 0.3 + joy * 0.2, "v:O": shock * 0.5 + mouth * 0.3, "v:aa": mouth * 0.5,
    MouthSmile: smile, CheekSquint: joy * 0.8, MouthStretch: effort * 0.6, MouthPress: effort * 0.7, MouthFrown: upset,
    EyeLookUp: lookUp, EyeLookOutLeft: Math.max(0, -side), EyeLookInRight: Math.max(0, -side),
    EyeLookInLeft: Math.max(0, side), EyeLookOutRight: Math.max(0, side),
  };
};

// a head that is never frozen: small turns, and now and then a look at something
export const headTurn = (t, seed) => 0.22 * wave(t, 0.55, seed * 2.1) + 0.1 * wave(t, 1.3, seed);
export const breath = (t, seed) => 0.012 * wave(t, 1.9, seed);
