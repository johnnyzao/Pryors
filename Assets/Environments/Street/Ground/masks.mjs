// Writes tex/mask.raw: what the open land is like, one byte each for dry grass, bare soil and litter under the groves.
// node masks.mjs <layout.js of the field study>. Then python masks.py makes the pictures.
import { writeFileSync } from 'node:fs'; import { pathToFileURL } from 'node:url';
const F = await import(pathToFileURL(process.argv[2]).href), [x0, y0, x1, y1] = F.FRAME, w = 1024, h = 1024, d = new Uint8Array(w * h * 3);
for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const p = F.place('arborizado', x0 + (x1 - x0) * (i + .5) / w, y0 + (y1 - y0) * (j + .5) / h), o = (j * w + i) * 3; d[o] = p.dry * 255; d[o + 1] = p.soil * 255; d[o + 2] = p.grove * 255; }
writeFileSync(new URL('mask.raw', import.meta.url), d); writeFileSync(new URL('frame.json', import.meta.url), JSON.stringify([x0, y0, x1, y1])); console.log(F.FRAME);
