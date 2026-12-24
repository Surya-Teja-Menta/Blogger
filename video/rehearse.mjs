// Rehearse 3D stories without drawing them:  node rehearse.mjs < jobs.json   jobs: [{cast, beats, at: [seconds | null], total, place}]
// prints one JSON line: [{facts, faults}] (blogwriter/rehearse.py). The size of every object is measured on its real model.
import {build} from "esbuild";
import fs from "fs";
import path from "path";
import {pathToFileURL} from "url";

const out = path.resolve("node_modules", ".cache", `rehearse-${process.pid}.mjs`);
fs.mkdirSync(path.dirname(out), {recursive: true});
try {
  await build({stdin: {contents: `export {rehearse} from "./src/stage/rehearse.mjs"; export {schedule} from "./src/stage/physics.mjs"; export {fit} from "./src/stage/fit.js";`, resolveDir: process.cwd()},
               bundle: true, platform: "node", format: "esm", outfile: out, logLevel: "error", loader: {".js": "jsx"}, external: ["react", "react-dom", "remotion", "@remotion/*", "three"]});
  const {rehearse, schedule, fit} = await import(pathToFileURL(out).href);
  const said = JSON.parse(fs.readFileSync(0, "utf8")).map((j) => {
    try {
      const cast = j.cast.map((c) => ({...c, wide: c.person ? 0.25 : fit(c).wide}));
      return rehearse(cast, j.beats, schedule(j.at, j.total), j.total, j.place);
    } catch (e) { return {error: String(e.message || e).slice(0, 200)}; }
  });
  console.log(JSON.stringify(said));
} finally { fs.rmSync(out, {force: true}); }
