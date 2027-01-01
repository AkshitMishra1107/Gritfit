import { transform } from "esbuild";
import { createHash } from "node:crypto";
import { mkdir, readFile, copyFile, writeFile } from "node:fs/promises";
import { resolve } from "node:path";

const root = new URL("../../web/", import.meta.url);
const target = resolve(process.argv[2]);
await mkdir(resolve(target, "assets"), {recursive:true});
const model = "efficientnet_lite0.tflite";
const cachedModel = new URL("../../.tools/" + model, import.meta.url);
const weights = await readFile(cachedModel).catch(async err => {
  if (err.code !== "ENOENT") throw err;
  const response = await fetch("https://storage.googleapis.com/mediapipe-models/image_classifier/efficientnet_lite0/int8/1/efficientnet_lite0.tflite");
  if (!response.ok) throw Error("Equipment model download failed: " + response.status);
  return Buffer.from(await response.arrayBuffer());
});
if (createHash("sha256").update(weights).digest("hex") !== "bc2ffe19c1118de0c0c2a9088992da5589722656e0fba81421385300a4a34b16")
  throw Error("Unexpected equipment model checksum");
await writeFile(resolve(target, model), weights);
for (const file of ["index.html","style.css","sport.css","mobile.css","v4.css","v8.css","coach-scene.css","legal.css","privacy.html","terms.html","icon.svg","assets/coach-bumi.png","assets/coach-pip.png","assets/coach-nori.png","assets/coach-bumi-walk-v1.png","assets/activity-photos.png","assets/editorial-activity-photos.png","assets/Inter-Latin.woff2","assets/Inter-OFL.txt"]) {
  await copyFile(new URL(file, root), resolve(target, file));
}
for (const file of ["android.js", "app.js", "app-v4.js", "app-v8.js"]) {
  const source = await readFile(new URL(file, root), "utf8");
  const digest = createHash("sha256").update(source).digest("hex");
  const {code} = await transform(source, {target:"chrome66", charset:"utf8"});
  await writeFile(resolve(target,file), "// Source SHA256 " + digest + "\n" + code);
}
