// Run a project through Hemo's normal browser exporter in a fresh profile.
// node tools/arrival/render.mjs TAKE.hemo.json OUT.mp4 [--hide C,A7] [--scale 0.5]
// node tools/arrival/render.mjs TAKE.hemo.json OUT_DIR --frames 61,86,119
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { launch, serve } from '../../bench/chrome.mjs';

const [input, output, ...args] = process.argv.slice(2);
if (!input || !output) throw new Error('Expected an editable project and a destination.');
function option(key, fallback) {
  const i = args.indexOf('--' + key);
  if (i < 0) return fallback;
  if (!args[i + 1]) throw new Error('Missing value for --' + key);
  return args[i + 1];
}
const root = resolve(option('site', fileURLToPath(new URL('../../site/', import.meta.url))));
const scale = Number(option('scale', '1'));
if (!(scale > 0 && scale <= 1)) throw new Error('Use a scale between 0 and 1.');
const frames = option('frames', '').split(',').filter(Boolean).map(Number);
const hidden = option('hide', '').split(',').filter(Boolean);
let source = readFileSync(input, 'utf8');
const p = JSON.parse(source).project;
const s = p.scenes[0];
if (p.scenes.length !== 1 || s.fps !== 24 || p.reel.shots.length !== 1 || s.audio || p.reel.song)
  throw new Error('Expected one silent Arrival shot at 24 fps.');
if (frames.some((f) => !Number.isInteger(f) || f < 1 || f > s.fps * s.duration))
  throw new Error('Out of range frame.');
if (hidden.length) {
  for (const code of hidden) {
    const layer = s.layers.find((l) => l.name.startsWith(code + ' · '));
    if (!layer) throw new Error('Missing layer ' + code);
    layer.hidden = true;
  }
  source = JSON.stringify({format:'hemo/1', project:p});
}
const job = { name:p.name, format:frames.length ? 'png':'mp4', width:s.width, height:s.height,
              scale, duration:s.duration, fps:s.fps, audio:false, reel:true };
const server = await serve(root, option('wasm', '') || undefined);
let chrome;
try {
  chrome = await launch();
  const page = await chrome.page(server.url);
  const stats = await page.run((text) => {
    const { core } = hemo;
    hemo.send('stop');
    hemo.send('load|' + text);
    const result = core.send('project.snapshot').find(([k]) => k === 'project.snapshot')?.[1];
    if (!result || core.dead) throw new Error('Loading the project failed.');
    const saved = JSON.parse(result).project;
    return { name:saved.name, layers:saved.scenes[0].layers.length,
      hidden:saved.scenes[0].layers.filter(l=>l.hidden).map(l=>l.name),
      cels:saved.scenes[0].layers.reduce((n,l) => n + l.cels.length, 0),
      identical:result === text };
  }, source);
  if (stats.name !== p.name || stats.layers !== s.layers.length || stats.cels !== s.layers.reduce((n,l) => n+l.cels.length,0))
    throw new Error('Roundtrip changed the project structure.');
  if (stats.hidden.join('|') !== s.layers.filter(l=>l.hidden).map(l=>l.name).join('|'))
    throw new Error('Layer visibility changed on loading.');
  if (args.includes('--exact') && !stats.identical) throw new Error('Roundtrip changed the supplied bytes.');
  mkdirSync(frames.length ? output : dirname(output), {recursive:true});
  const start = performance.now();
  for (const f of frames.length ? frames : [1]) {
    const result = await page.run(async (job) => {
      const { core, gpu, media, footage } = hemo;
      const { blob } = await media.export(job, { core, gpu, footage, progress:() => {} });
      return { type:blob.type, bytes:new Uint8Array(await blob.arrayBuffer()).toBase64() };
    }, { ...job, at:(f - 1) / s.fps });
    if (result.type !== (frames.length ? 'image/png' : 'video/mp4'))
      throw new Error('Unexpected browser export ' + result.type);
    writeFileSync(frames.length ? join(output, 'F' + f + '.png') : output, Buffer.from(result.bytes, 'base64'));
  }
  if (page.errors.length) throw new Error(page.errors.join('\n'));
  console.log(JSON.stringify({ ...stats, seconds:(performance.now()-start)/1000, output }));
} finally {
  if (chrome) await chrome.close();
  server.close();
}
