// Check the actual AAC against the project's mix. Assemble silent, matched
// copies of the movement tests, without re-rendering or changing the film.
// After review.mjs DIR --movie --dry --cheek run node tools/anime/proof.mjs DIR.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

assert(process.argv[2], 'Pass the directory made by review.mjs');
const cwd = resolve(process.argv[2]);
const movie = 'Mirror-Tide.mp4', dry = 'Mirror-Tide-dry.mp4';
const ffmpeg = (...args) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...args],
  { cwd, maxBuffer: 32 * 1024 * 1024 });
const floats = (b) => new Float32Array(b.buffer, b.byteOffset, b.byteLength / 4);

function check(file, width, height, frames) {
  const probe = execFileSync('ffprobe', ['-v', 'error', '-count_frames', '-show_streams', '-of', 'json', file], { cwd });
  const { streams } = JSON.parse(probe);
  const v = streams.find((s) => s.codec_type === 'video');
  assert.deepEqual([v.codec_name, v.width, v.height, v.avg_frame_rate, Number(v.nb_read_frames)],
    ['h264', width, height, '24/1', frames]);
  return streams.find((s) => s.codec_type === 'audio');
}

const track = check(movie, 1920, 1080, 994);
assert.deepEqual([track.codec_name, track.sample_rate, track.channels], ['aac', '48000', 2]);
check(dry, 960, 540, 994);

const ref = floats(readFileSync(resolve(cwd, 'mix.f32')));
assert.equal(ref.length, 994 * 2000);
const stereo = floats(ffmpeg('-i', movie, '-map', '0:a', '-f', 'f32le', 'pipe:1'));
const mono = new Float32Array(stereo.length / 2);
const peaks = [0, 0];
for (let i = 0; i < mono.length; i++) {
  const l = stereo[2 * i], r = stereo[2 * i + 1];
  peaks[0] = Math.max(peaks[0], Math.abs(l));
  peaks[1] = Math.max(peaks[1], Math.abs(r));
  mono[i] = (l + r) / 2;
}
assert(Math.max(...peaks) < 1, 'Decoded audio clips');

// Compare 100 ms before and 200 ms after each mark. Sweep every integer
// displacement up to 4096 samples in both directions on subsampled windows,
// then measure all samples around the best match.
function sync(frame) {
  const start = frame * 2000 - 4800, end = frame * 2000 + 9600;
  function search(low, high, stride) {
    let lag, correlation = -Infinity;
    for (let d = low; d <= high; d++) {
      let cross = 0, a = 0, b = 0;
      for (let i = start; i < end; i += stride) {
        const x = ref[i], y = mono[i + d];
        cross += x * y;
        a += x * x;
        b += y * y;
      }
      const c = cross / Math.sqrt(a * b);
      if (c > correlation) { correlation = c; lag = d; }
    }
    return { frame, lagSamples: lag, correlation: +correlation.toFixed(5) };
  }
  const { lagSamples: at } = search(-4096, 4096, 8);
  return search(at - 8, at + 8, 1);
}
const windows = [6, 232, 283, 291, 346, 619, 658, 738, 757, 765, 776, 899, 960].map(sync);
const results = { sampleRate: 48000, referenceSamples: ref.length, decodedSamples: mono.length,
  channelPeaks: peaks.map((n) => +n.toFixed(5)), windows };
console.table(windows);
writeFileSync(resolve(cwd, 'sync.json'), JSON.stringify(results, null, 2) + '\n');
for (const w of windows) assert(w.correlation > .95 && w.lagSamples === 0, JSON.stringify(w));

// Each solo should start out of silence. The glove is nearly gone after
// 90 ms, the body rings longer, and the stone and discharge carry beyond 350.
const hits = floats(ffmpeg('-i', 'Impacts.wav', '-map', '0:a', '-f', 'f32le', 'pipe:1'));
assert.equal(hits.length, 2 * 48000 * 5.5);
function level(at, from, to) {
  const i = Math.round(at * 48000) + from * 48, n = (to - from) * 48;
  let power = 0;
  for (let j = i; j < i + n; j++) power += hits[2 * j] ** 2;
  return 10 * Math.log10(power / n + 1e-12);
}
for (const at of [.15, .95, 1.75, 2.55, 4]) {
  assert(level(at, -40, -1) < -75 && level(at, 0, 30) > -25, 'Missing attack at ' + at);
}
assert(level(.95, 90, 180) - level(.15, 90, 180) > 20);
for (const at of [2.55, 4]) assert(level(at, 350, 630) > -70, 'Missing tail at ' + at);

const cut = "select='between(n,226,365)+between(n,613,807)',setpts=N/(24*TB)";
ffmpeg('-i', dry, '-i', movie, '-filter_complex',
  '[0:v]' + cut + '[a];[1:v]' + cut + ',scale=960:540:flags=lanczos[b];[a][b]hstack[out]',
  '-map', '[out]', '-an', '-threads', '4', '-c:v', 'libx264', '-crf', '19',
  '-pix_fmt', 'yuv420p', '-movflags', '+faststart', 'Movement.mp4');
assert.equal(check('Movement.mp4', 1920, 540, 335), undefined);

const picks = [232, 250, 270, 283, 287, 291, 346, 664, 724, 742, 783, 899];
const stills = picks.map((frame) => 'eq(n,' + frame + ')').join('+');
ffmpeg('-i', movie, '-vf', "select='" + stills + "',scale=448:252,tile=3x4:padding=3:margin=3",
  '-frames:v', '1', '-q:v', '2', 'Beats.jpg');
ffmpeg('-i', 'cheek-rest.png', '-i', 'cheek-pressed.png', '-filter_complex',
  '[0]crop=430:430:1160:220[a];[1]crop=430:430:1160:220[b];[a][b]hstack', 'Cheek.png');
const crop = ffmpeg('-i', 'Cheek.png', '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1');
let changed = 0;
for (let y = 0; y < 430; y++) for (let x = 0; x < 430; x++) {
  const i = (y * 860 + x) * 3;
  if ([0, 1, 2].some((c) => Math.abs(crop[i + c] - crop[i + c + 1290]) > 10)) changed++;
}
assert(changed > 100 && changed < 430 * 430 / 5, 'Expected local cheek displacement');
console.log('Changed pixels inside the cheek crop', changed);
