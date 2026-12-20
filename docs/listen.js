// Speech recognition for the demo: Whisper in a background thread, so the audio never leaves the browser.
import { pipeline, env } from "https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.3.2/dist/transformers.min.js";
env.allowLocalModels = false;

const sizes = new Map();
const model = pipeline("automatic-speech-recognition", "onnx-community/whisper-base.en", {
  dtype: "q8",
  device: "wasm",
  progress_callback: (p) => {
    if (p.status !== "progress" || !p.total) return;
    sizes.set(p.file, [p.loaded, p.total]);
    let loaded = 0, total = 0;
    for (const [l, t] of sizes.values()) { loaded += l; total += t; }
    postMessage({ type: "progress", loaded, total });
  },
});
model.then(() => postMessage({ type: "ready" }), (e) => postMessage({ type: "failed", message: String(e) }));

onmessage = async ({ data }) => {
  try {
    const { text } = await (await model)(data.audio);
    postMessage({ type: "text", id: data.id, text: text.trim() });
  } catch (e) {
    postMessage({ type: "error", id: data.id, message: String(e) });
  }
};
