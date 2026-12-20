import express from "express";
import path from "path";
import fs from "fs";
import {bundle} from "@remotion/bundler";
import {renderMedia, selectComposition} from "@remotion/renderer";
const app = express();
app.use(express.json({limit: "80mb"}));
fs.mkdirSync("/app/out", {recursive: true});
let serveUrl = null;
async function ensure() {
  if (!serveUrl) serveUrl = await bundle({entryPoint: path.resolve("src/index.ts"), publicDir: "/app/public"});
  return serveUrl;
}
const be = process.env.CHROME || undefined;
app.post("/render", async (req, res) => {
  try {
    const spec = req.body, id = spec.id || String(Date.now());
    const url = await ensure();
    const comp = await selectComposition({serveUrl: url, id: "Cartoon", inputProps: spec, browserExecutable: be});
    const out = `/app/out/${id}.mp4`;
    await renderMedia({serveUrl: url, composition: {...comp}, outputLocation: out, codec: "h264", inputProps: spec, browserExecutable: be});
    res.json({ok: true, id, file: `/file/${id}`});
  } catch (e) { res.status(500).json({ok: false, error: String(e)}); }
});
app.get("/file/:id", (q, r) => r.sendFile(`/app/out/${q.params.id}.mp4`));
app.get("/health", (q, r) => r.json({ok: true}));
ensure().then(() => console.log("bundled")).catch(e => console.log("bundle lazy:", e));
app.listen(3001, () => console.log("renderer :3001"));
