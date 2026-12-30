// Reopen the editable cut in a clean browser with the local models. Render
// through the same wasm, WebGL and WebCodecs path as Export in the editor.
// node tools/anime/review.mjs DIR [--movie] [--dry] [--cheek] [--frames 232,250,283]
// Requires a built site, packs/anime and the browser used by bench/chrome.mjs.
import { mkdirSync, writeFileSync, appendFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Core } from '../../bench/core.mjs';
import { serve, launch } from '../../bench/chrome.mjs';

const [dir, ...args] = process.argv.slice(2);
if (!dir || dir.startsWith('-')) throw new Error('Pass a directory for the review files');
const out = resolve(dir);
const movie = args.includes('--movie'), dry = args.includes('--dry');
const selected = args.includes('--frames') ? args[args.indexOf('--frames') + 1] : null;
if (selected !== null && !/^\d+(,\d+)*$/.test(selected)) throw new Error('Pass comma-separated frame numbers');
const frames = selected ? selected.split(',').map(Number) : [];
if (frames.some((frame) => frame > 993)) throw new Error('Expected film frames 0–993');
mkdirSync(out, { recursive: true });
const site = await serve(fileURLToPath(new URL('../../site', import.meta.url)), process.env.HEMO_WASM);
let chrome;

try {
  const build = new Core(process.env.HEMO_WASM);
  build.send('project.demo|anime');
  const project = build.send('project.snapshot').find((r) => r[0] === 'project.snapshot')?.[1];
  if (!project) throw new Error('Could not open Mirror tide');
  chrome = await launch({ flags: ['--mute-audio'] });
  const p = await chrome.page(site.url);
  // Blob chunks keep the final movie out of large JSON messages.
  const save = async (name) => {
    const size = await p.run(() => globalThis.outputFile.size);
    if (!size) throw new Error('Empty ' + name);
    const path = join(out, name);
    writeFileSync(path, '');
    for (let i = 0; i < size; i += 1024 * 1024) {
      const data = await p.run((start) => new Promise((done) => {
        const reader = new FileReader();
        reader.onload = () => done(reader.result.split(',')[1]);
        reader.readAsDataURL(globalThis.outputFile.slice(start, start + 1024 * 1024));
      }), i);
      appendFileSync(path, Buffer.from(data, 'base64'));
    }
    console.log(name, size);
  };

  const text = await p.run(async (project) => {
    // Let initial storage and the first-run demo settle before opening a file.
    await new Promise((r) => setTimeout(r, 1300));
    hemo.send('stop');
    hemo.send('dialog|none');
    globalThis.snapshot = () => hemo.core.send('project.snapshot').find((r) => r[0] === 'project.snapshot')?.[1];
    globalThis.source = project;
    globalThis.openForReview = async (file) => {
      hemo.send('load|' + file);
      hemo.send('reel|on');
      hemo.send('reel.seek|0');
      const models = JSON.parse(file).project.assets.filter((a) => a.kind === 'model');
      const fig = hemo.gpu.figures;
      for (let i = 0; i < 900; i++) {
        await new Promise((r) => setTimeout(r, 100));
        if (models.every(({ id }) => fig.models.has(id) || fig.models.has(String(id)) || fig.models.has(BigInt(id))) &&
            [...fig.shared.values()].every((s) => s.texture)) return;
      }
      throw new Error('Missing models or textures. Check packs/anime.');
    };
    // Loaded packs complete metadata such as VRM expression names.
    await openForReview(source);
    globalThis.source = snapshot();
    await openForReview(source);
    const doc = JSON.parse(snapshot()).project;
    if (JSON.stringify(doc) !== JSON.stringify(JSON.parse(source).project)) throw new Error('Project changed on import');
    const panels = doc.boards[2].marks.filter((m) => m.kind === 'frame');
    if (panels.length !== 45 || doc.reel.shots.length !== panels.length ||
        panels.some((m, i) => !m.notice || !m.change || m.shot !== doc.reel.shots[i].id ||
          (i > 0 && (!m.enter || m.enter !== panels[i - 1].leave)))) {
      throw new Error('Missing or mismatched storyboard direction');
    }
    return source;
  }, project);
  writeFileSync(join(out, 'Mirror-Tide.hemo.json'), text);
  const reports = await p.run(() => {
    const scenes = JSON.parse(source).project.scenes;
    const notes = [];
    for (const [cut, who, point, frame, other, follow] of [
      ['09', 'Ren', '@rightPalm', 14, 'Yoru', 'leftLowerArm'],
      ['10', 'Ren', '@leftPalm', 40, 'Yoru', 'chest'],
      ['10', 'Ren', '@rightPalm', 48, 'Yoru', 'head'],
      ['12', 'Ren', 'head', 3],
      ['22', 'Ren', '@rightPalm', 1, 'Yoru', 'head'],
    ]) {
      const scene = scenes.find((s) => s.name.startsWith(cut + ' '));
      const id = (name) => scene.layers.find((l) => l.name === name).id;
      hemo.send('scene.go|' + scene.id);
      const command = 'sheet.impact|read|' + id(who) + '|' + point + '|' + frame + '|12' + (other ? '|' + id(other) + '|' + follow : '');
      const message = hemo.core.send(command).find(([k, dest]) => k === 'html' && dest === 'overlay')?.[2];
      const line = new DOMParser().parseFromString(message, 'text/html').body.textContent;
      if (!line.includes('Contact F') || /Pair unavailable|· Unavailable/i.test(line)) throw new Error(command + ' ' + line);
      if (cut === '22' && (line.match(/Pause 5f/g) ?? []).length !== 2) throw new Error('The six-picture contact changed. ' + line);
      notes.push([scene.name, command, line].join('\n'));
    }
    // The held heel insert is a separate scene. In every source drawing
    // surrounding the insert compare the actual loaded skeleton with the ray,
    // through the same camera. Includes the intervening unexposed source rows.
    const clash = scenes.find((s) => s.name.startsWith('18 '));
    hemo.send('scene.go|' + clash.id);
    const rays = clash.layers.filter((l) => l.name === 'Beam');
    if (rays.length !== 2) throw new Error('Expected two beams');
    for (const beam of rays) {
      const caster = clash.layers.find((l) => l.id === beam.parent);
      for (let frame = 1; frame <= 64; frame++) {
        const command = 'sheet.impact|read|' + caster.id + '|@palms|' + frame + '|1|' + beam.id + '|pivot';
        const reply = hemo.core.send(command).find(([k, dest]) => k === 'html' && dest === 'overlay')?.[2];
        const line = new DOMParser().parseFromString(reply, 'text/html').body.textContent;
        if (!line.includes('Point separation 0 px · 0 world units')) throw new Error(command + ' ' + line);
        if ([36, 46, 63].includes(frame)) notes.push([clash.name, command, line].join('\n'));
      }
    }
    notes.push('Both palm-to-beam checks pass for all 64 source drawings at delivery resolution.');
    return notes.join('\n\n') + '\n';
  });
  writeFileSync(join(out, 'contacts.txt'), reports);

  for (const bare of dry ? [false, true] : [false]) {
    const suffix = bare ? '-dry' : '';
    await p.run(async (bare) => {
      let file = source;
      if (bare) {
        const copy = JSON.parse(file);
        for (const s of copy.project.scenes) for (const l of s.layers) {
          const kind = l.props.find((p) => p.key === 'kind')?.value.Text?.[0];
          if (l.part === 'limb-smear' || (l.part === 'anime-effect' && !['Water glints', 'Cloud bank', 'Cloud strokes', 'Storm sky'].includes(kind))) l.hidden = true;
        }
        for (const sh of copy.project.reel.shots) {
          sh.hits = [];
          if (sh.cut === 'flash') sh.cut = 'hard';
        }
        file = JSON.stringify(copy);
      }
      await openForReview(file);
    }, bare);
    if (!bare) {
      await p.run(async () => {
        const [left, right] = await hemo.sound.write();
        const mono = left.map((v, i) => (v + right[i]) * 0.5);
        globalThis.outputFile = new Blob([mono]);
      });
      await save('mix.f32');
      await p.run(async () => {
        // Lay out the five original cues with room between tails. The editor's
        // WAV path restores the current page. Keep the mix and film untouched.
        const page = JSON.parse(hemo.sound.open_);
        const marks = [['snap', .15], ['gut', .95], ['jaw', 1.75], ['crack', 2.55], ['arc', 4]];
        page.sound.cues = marks.map(([name, t]) => {
          const c = page.sound.cues.find((cue) => cue.code.startsWith(name + ' ='));
          if (!c) throw new Error('Missing impact sound ' + name);
          return { ...c, t };
        });
        page.reel.shots = [{ ...page.reel.shots[0], len: 5.5 }];
        page.sound.target = 0;
        [globalThis.outputFile] = await hemo.sound.waves([{ page, gain: 1 }], () => {});
      });
      await save('Impacts.wav');
    }
    for (const frame of frames) {
      const data = await p.run((n) => {
        const w = 960, h = 540;
        hemo.gpu.draw(hemo.core.frame(n / 24, 2, w, h), { width: w, height: h });
        return hemo.gpu.canvas.toDataURL('image/jpeg', .96).split(',')[1];
      }, frame);
      writeFileSync(join(out, 'F' + frame + suffix + '.jpg'), Buffer.from(data, 'base64'));
    }
    if (movie) {
      await p.run(async (bare) => {
        HTMLAnchorElement.prototype.click = () => {};
        globalThis.__hemoExport = null;
        hemo.send('export.set|format|mp4');
        hemo.send('export.set|scale|' + (bare ? 0.5 : 1));
        hemo.send('export.start');
        const start = performance.now();
        while (!globalThis.__hemoExport) {
          await new Promise((r) => setTimeout(r, 250));
          if (performance.now() - start > 600000) throw new Error('Timed out exporting');
        }
        globalThis.outputFile = globalThis.__hemoExport;
        if (outputFile.type !== 'video/mp4') throw new Error('No MP4 encoder');
      }, bare);
      await save('Mirror-Tide' + suffix + '.mp4');
    }
  }
  if (args.includes('--cheek')) {
    for (const neutral of [false, true]) {
      const data = await p.run(async (neutral) => {
        // Remove the occluding glove only for this diagnostic. Keep the lens,
        // expression, timing and the other actor's pose exactly the same.
        const copy = JSON.parse(source);
        const cut = copy.project.scenes.find((s) => s.name.startsWith('22 '));
        cut.layers.find((l) => l.name === 'Ren').hidden = true;
        const cheek = cut.layers.find((l) => l.name === 'Yoru').tracks.find((t) => t.prop === 'cheek');
        if (neutral) for (const key of cheek.keys) key.value.Num[0] = 0;
        await openForReview(JSON.stringify(copy));
        const w = 1920, h = 1080;
        hemo.gpu.draw(hemo.core.frame(742 / 24, 2, w, h), { width: w, height: h });
        return hemo.gpu.canvas.toDataURL('image/png').split(',')[1];
      }, neutral);
      writeFileSync(join(out, neutral ? 'cheek-rest.png' : 'cheek-pressed.png'), Buffer.from(data, 'base64'));
    }
  }
  if (p.errors.length) throw new Error([...new Set(p.errors)].slice(0, 3).join('\n'));
} finally {
  site.close();
  await chrome?.close();
}
