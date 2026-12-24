// Rehearse 3D stories without drawing them:  node rehearse.mjs < jobs.json   jobs: [{cast, beats, at: [seconds | null], total, place}]
// prints one JSON line: [{facts, faults}] (blogwriter/rehearse.py). The size of every object is measured on its real model.
import fs from "fs";
import path from "path";
import {pathToFileURL} from "url";

const cache = path.resolve("node_modules", ".cache"), out = path.join(cache, "rehearse.mjs");
const newest = (dir) => Math.max(...fs.readdirSync(dir, {withFileTypes: true}).map((f) => (f.isDirectory() ? newest(path.join(dir, f.name)) : fs.statSync(path.join(dir, f.name)).mtimeMs)));
if (!fs.existsSync(out) || fs.statSync(out).mtimeMs < newest("src")) {      // bundled once, and again only when the code changed
  const {build} = await import("esbuild"), fresh = path.join(cache, `rehearse-${process.pid}.mjs`);
  fs.mkdirSync(cache, {recursive: true});
  await build({stdin: {contents: `export {rehearse} from "./src/stage/rehearse.mjs"; export {schedule} from "./src/stage/physics.mjs"; export {fit} from "./src/stage/fit.js";`, resolveDir: process.cwd()},
               bundle: true, platform: "node", format: "esm", outfile: fresh, logLevel: "error", loader: {".js": "jsx"}, external: ["react", "react-dom", "remotion", "@remotion/*", "three"]});
  fs.renameSync(fresh, out);
}
const {rehearse, schedule, fit} = await import(pathToFileURL(out).href);
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0, "utf8")).map((j) => {
  try {
    const cast = j.cast.map((c) => ({...c, wide: c.person ? 0.25 : fit(c).wide}));
    return rehearse(cast, j.beats, schedule(j.at, j.total), j.total, j.place);
  } catch (e) { return {error: String(e.message || e).slice(0, 200)}; }
})));
