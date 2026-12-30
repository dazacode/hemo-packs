// Deterministic landmark trial against the untouched first take. Drawings
// are hand-labelled in B2 wrist space. The endpoints of each visible run
// are supplied to BOTH algorithms. Predictions cannot read an intermediate
// B2 transform or intermediate B2 ink. The guided method sees B1 only.
import {readFileSync, writeFileSync, mkdirSync} from 'node:fs';
import {resolve, join} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {project,layer,exposure,marks,peg,contains,projectPoint,localPoint,distance,mix} from '../review/vector.mjs';
import {compare} from './landmarks.mjs';

const root = fileURLToPath(new URL('../../',import.meta.url));
const out = resolve(process.argv[2] || join(root,'out/arrival2/review'));
mkdirSync(out,{recursive:true});
const columns = (name) => readFileSync(new URL(name, import.meta.url),'utf8').trim().split('\n').map(r=>r.split(','));
const [header,...data] = columns('landmarks.csv');
const labels = header.slice(3);
const original = project(join(root,'packs/drawn/Arrival.hemo.json'));
const hand = layer(original,'B2'), cuff = layer(original,'B1'), lining = layer(original,'B3');
const keys = new Set([58,60,62,67,75,77,79,86]);
const limit = 6;
const names = ['linear','guided'];
const truth = [], anchors = [], inputs = [];
const seen = new Set([...keys].map(f=>exposure(hand,f).ink));
const id = (f,label) => f+'_'+label;

for (const [start,end,phase,...coords] of data) {
  assert.equal(coords.length,labels.length);
  for (let f=+start; f<=+end; ++f) {
    assert.equal(f,58+truth.length);
    const frame = exposure(hand,f);
    const ink = marks(frame), foreground = marks(exposure(lining,f));
    const indices = f<77 ? [f<75 ? 7:8,0,0] : [f<79 ? 13:15,-1,-1,6,4,2,0];
    const points = {};
    for (const [i,xy] of coords.entries()) {
      if (xy === '-') continue;
      const [x,y] = xy.split(' ').map(Number);
      const local = [(x-760)*1.5,(503-y)*1.5];
      const screen = projectPoint(peg(hand,f),local);
      // Catch stale annotations, switched fingers and points occluded by the
      // cuff or another finger. A label must land on its own contour.
      const index = indices[i];
      assert(Math.min(...ink[index].dots.map(p=>distance(local,p))) <= 1.5);
      assert(!ink.slice(index+1).some(m=>m.kind==='f' && contains(m,local)));
      const underLip = localPoint(peg(lining,f),screen);
      assert(!foreground.some(m=>m.kind==='f' && contains(m,underLip)));
      points[labels[i]] = screen;
    }
    if (f===61) assert(frame.role==='Smear' && !Object.keys(points).length);
    // This pad really is hidden behind the thumb at the crossing.
    if (f===77 || f===78) assert(contains(ink[13],[30,97.5]) && !points.little_pad);
    truth.push({f,points,source:frame.at,novel:!seen.has(frame.ink)});
    inputs.push({f,phase,visible:Object.keys(points),guide:peg(cuff,f)});
    if (keys.has(f)) anchors.push({f,phase,points,guide:peg(cuff,f)});
  }
}
assert.equal(truth.length,29);

function predict(inputs,anchors) {
  const guesses = new Map();
  for (const {f,phase,visible,guide} of inputs) {
    if (keys.has(f)) continue;
    for (const label of visible) {
      // Stop at a visibility split. If a feature is leaving at the next
      // drawing, hold it in the last valid coordinate system for one beat.
      const refs = anchors.filter(a=>a.phase===phase && a.points[label]);
      const left = refs.filter(a=>a.f<f).at(-1);
      assert(left,'Missing entering key '+label);
      const right = refs.find(a=>a.f>f) ?? left;
      const s = left===right ? 0 : (f-left.f)/(right.f-left.f);
      const p = left.points[label], q = right.points[label];
      const a = localPoint(left.guide,p), b = localPoint(right.guide,q);
      guesses.set(id(f,label), {
        linear:mix(p,q,s),
        guided:projectPoint(guide,mix(a,b,s))
      });
    }
  }
  return guesses;
}

const guesses = predict(inputs,anchors);
const corrections = [];
const trial = process.argv.includes('--measure');
if (!trial) {
  for (const [method,frame,group,dx,dy] of columns('corrections.csv').slice(1)) {
    assert(names.includes(method));
    assert(Number.isFinite(+dx) && Number.isFinite(+dy));
    corrections.push({method,f:+frame,group,dx:+dx,dy:+dy,used:0});
  }
}

const rows = [];
const number = n=>Number(n.toFixed(2));
const csv = ['frame,source_cel,phase,usage,landmark,truth_x,truth_y,linear_x,linear_y,linear_px,linear_fixed_px,guided_x,guided_y,guided_px,guided_fixed_px'];
for (const {f,points,source,novel} of truth) {
  const phase = inputs[f-58].phase;
  if (phase==='smear') csv.push([f,source,phase,'unsuitable',...Array(11).fill('')].join(','));
  for (const [label,target] of Object.entries(points)) {
    const key = id(f,label), estimate = guesses.get(key);
    const usage = keys.has(f) ? 'key' : novel ? 'unseen_ink' : 'repeat_ink';
    const line = [f,source,phase,usage,label,...target.map(number)];
    if (!estimate) {
      assert.equal(usage,'key');
      line.push(...Array(8).fill(''));
    } else {
      for (const method of names) {
        const point = estimate[method], error = distance(point,target);
        const position = [...point];
        const fixes = corrections.filter(c=>c.method===method && c.f===f &&
          (c.group==='all' || c.group==='pads' && label.endsWith('_pad') || c.group===label));
        for (const c of fixes) {
          position[0]+=c.dx; position[1]+=c.dy; c.used+=1;
        }
        const fixed = distance(position,target);
        line.push(...point.map(number),number(error),number(fixed));
        rows.push({method,f,label,error,fixed,novel,source,corrected:!!fixes.length,
          offset:position.map((v,i)=>Math.round(target[i]-v))});
      }
    }
    csv.push(line.join(','));
  }
}
assert(corrections.every(c=>c.used>0));
const summary = {frames:truth.length,keys:[...keys],control:61,threshold_px:limit,
  labelled:truth.reduce((a,r)=>a+Object.keys(r.points).length,0),
  held_out:guesses.size};
for (const method of names) {
  const tested = rows.filter(r=>r.method===method);
  const errors = tested.map(r=>r.error).sort((a,b)=>a-b);
  const failed = tested.filter(r=>r.error>limit);
  const novel = tested.filter(r=>r.novel);
  if (trial || tested.some(r=>r.fixed>limit)) {
    for (const f of new Set(tested.filter(r=>r.fixed>limit).map(r=>r.f))) {
      console.error(method,f,tested.filter(r=>r.f===f).map(r=>
        (r.fixed>limit?'*':' ')+r.label[0]+'('+r.offset.join(',')+')').join(' '));
    }
  }
  const manual=corrections.filter(c=>c.method===method);
  summary[method] = {
    mean_px:number(errors.reduce((a,b)=>a+b,0)/errors.length),
    median_px:number((errors[Math.floor(errors.length/2)]+errors[Math.floor((errors.length-1)/2)])/2),
    worst_px:number(errors.at(-1)),
    over_threshold:failed.length,
    failed_frames:new Set(failed.map(r=>r.f)).size,
    unseen_ink:{count:novel.length,over_threshold:novel.filter(r=>r.error>limit).length},
    manual_group_edits:manual.filter(c=>c.used>1).length,
    manual_point_edits:manual.filter(c=>c.used===1).length,
    manual_total:manual.length,
    left_after_edits:tested.filter(r=>r.fixed>limit).length
  };
}
if (!trial) {
  assert(rows.every(r=>r.fixed<=limit),'A corrected point is outside the tolerance.');
  compare(original,truth,guesses,join(out,'hand-trial.svg'));
  writeFileSync(join(out,'hand-trial.csv'),csv.join('\n')+'\n');
  writeFileSync(join(out,'hand-trial.json'),JSON.stringify(summary,null,2)+'\n');
}
console.log(JSON.stringify(summary,null,2));
