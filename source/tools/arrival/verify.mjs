// Run against the delivery project, the raw variants and a matching build.
import {Core} from '../../bench/core.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {project,layer,exposure,marks,peg,projectPoint,localPoint,distance,contains} from '../review/vector.mjs';
import {arc} from './wrist.mjs';
import {clearance} from './clearance.mjs';

const [out,work,wasm] = process.argv.slice(2);
const guide = join(out,'review');
const source = join(out,'Arrival-II.hemo.json');
const text = readFileSync(source,'utf8');
const p = project(source), s=p.scenes[0];
assert.equal(p.name,'Arrival II');
assert.equal(p.boards.length,12);
assert.equal(s.duration,9);
assert.equal(s.audio,0);
assert.equal(p.reel.song,0);
const selected = (l,f)=>exposure(layer(p,l),f);
const shot = new Core(wasm), opened = new Core(wasm);
shot.send('project.demo|arrival2');
opened.send('load|'+text);
const snapshot = (c)=>c.send('project.snapshot').find(r=>r[0]==='project.snapshot')[1];
assert(snapshot(opened)===text,'Loading and saving must preserve the project.');
const baked=snapshot(shot);
assert(baked===text,'The editable example and distributed project must match byte-for-byte.');
for(let f=1; f<=216; ++f) {
  const t=(f-1)/24;
  const a=Buffer.from(shot.frame(t,2));
  const b=Buffer.from(opened.frame(t,2));
  assert(a.length>1000 && a.equals(b),'Example and file differ at F'+f);
}
const summary={source_bytes:Buffer.byteLength(text),boards:p.boards.length,layers:s.layers.length,
 cels:s.layers.reduce((n,l)=>n+l.cels.length,0),identical_save:true,demo_save_identical:baked===text,compared_frames:216};
function table(name) {
  const [header,...rows] = readFileSync(join(work,name+'.csv'),'utf8').trim().split('\n');
  const names=header.split(',');
  return rows.map(line=>Object.fromEntries(line.split(',').map((x,i)=>[names[i],Number(x)])));
}
const moving=table('moving'), fixed=table('locked'), locked=project(join(work,'locked.hemo.json'));
assert.equal(moving.length,216);
const near = (a,b,epsilon=0.001)=>assert(Math.abs(a-b)<=epsilon,a+' differs from '+b);
const at = (layerId,f) => peg(layer(p,layerId),f);
const foot = (l,f) => projectPoint(peg(layer(locked,l),f),[-8*1.5,-41*1.5]);
const centroid = m=>m.dots.reduce(([a,b],[x,y])=>[a+x/m.dots.length,b+y/m.dots.length],[0,0]);
const crossings=[], pendant=[];
let maxDrift=0, maxShadowDistance=0, previous, visibleDrop;
const codes=['E5','E1','E4','E'];
// Near and far remain in that order through both occlusions. Compare the
// actual heel and thigh fill as well as the names on the layer pegs.
const indices=codes.map(c=>s.layers.indexOf(layer(p,c)));
assert(indices.every((n,i)=>!i || n>indices[i-1]));
const colors=[0x1a1a33ff,0x33304eff,0x13142dff,0x1c1a32ff];
const walk=['frame,near_ankle_x,far_ankle_x,near_heel_gap,near_toe_gap,far_heel_gap,far_toe_gap'];
const round=n=>Number(n.toFixed(3));
for (const r of moving) {
  const f=r.frame;
  near(r.humerus,r.sleeve);
  assert(r.spine>=395 && r.spine<=410 && r.hand_ratio>0.94 && r.hand_ratio<1.025);
  assert(r.humerus>190 && r.humerus<216 && r.forearm>=220 && r.forearm<=268);
  near(Math.min(r.heel_gap,r.toe_gap,r.other_heel_gap,r.other_toe_gap),0);
  if (f>=3 && f<=37) assert(Math.abs(r.head_x-r.pelvis_x)/r.scale<50);
  const actor=at('A',f);
  near(actor.sx,r.scale);
  near(at('A1',f).sx,r.scale);
  near(at('B2',f).sx/r.scale,r.hand_ratio);
  near(distance(at('B2',f).origin,[r.wrist_x*1.5,r.wrist_y*1.5]),0);
  for (const [a,b] of [['A','A8'],['A1','A6'],['B1','B3'],['E1','E5'],['E','E4']])
    near(distance(at(a,f).origin,at(b,f).origin),0);
  near(distance(at('B1',f).origin,at('B2',f).origin),0);
  // A hoop is always present. The loose lock disappears behind the face.
  const visible = !(f<=24 || f>=165 && f<=178);
  const detail = marks(selected('A6',f));
  assert.equal(detail.length>4,visible);
  assert.equal(detail.at(-1).color,0xfffae6ff);
  assert(marks(selected('B3',f)).filter(m=>m.color===0xffe7a2ff).length>=2);
  const drop = marks(selected('A8',f));
  assert.equal(drop.length,9);
  assert.equal(drop.at(-1).color,0xffe7a2ff);
  const point=projectPoint(at('A8',f),centroid(drop[7]));
  const under=['B','B1','B2','B3'].some(id=>{
    const local=localPoint(at(id,f),point);
    return marks(selected(id,f)).some(m=>m.kind==='f' && contains(m,local));
  });
  const state=point[1]>1080?'below_crop':under?'covered':'visible';
  if (visibleDrop!==state) pendant.push([f,state]);
  visibleDrop=state;
  if(f<=37) {
    codes.forEach((c,i)=>assert.equal(marks(selected(c,f))[0].color,colors[i]));
    const [a,b]=['E5','E4'].map(c=>peg(layer(locked,c),f).origin[0]);
    if (previous!==undefined && previous*(a-b)<0) crossings.push(f);
    previous=a-b;
    walk.push([f,a,b,r.heel_gap,r.toe_gap,r.other_heel_gap,r.other_toe_gap].map(round).join(','));
    const shadows=marks(selected('S',f)).filter(m=>(m.color>>>8)===0x0f0e26)
      .map(m=>projectPoint(at('S',f),centroid(m)));
    for(const [boot,gap] of [['E5',Math.min(r.heel_gap,r.toe_gap)],['E4',Math.min(r.other_heel_gap,r.other_toe_gap)]]) {
      if (gap>0.001) continue;
      // The two dark ellipses are centred four units into the heel
      // and ten units in from the toe. The pivot itself is on the rim.
      const support=[-4,29].map(x=>projectPoint(at(boot,f),[x*1.5,-41*1.5]));
      const d=Math.min(...support.flatMap(t=>shadows.map(q=>distance(t,q))));
      maxShadowDistance=Math.max(maxShadowDistance,d);
      assert(d<5.5,'Detached contact on '+boot+' F'+f);
    }
  }
  for (const [boot,start] of [['E5',17],['E4',35]]) if (f>=start) {
    const drift=distance(foot(boot,f),foot(boot,start));
    maxDrift=Math.max(maxDrift,drift);
    near(drift,0);
  }
  if (f>=119 && f<=152)
    near(distance(projectPoint(at('B2',f),[30*1.5,42*1.5]),[r.fly_x*1.5,r.fly_y*1.5]),0);
}
assert.deepEqual(crossings,[10,32]);
assert.deepEqual(pendant.map(pair=>pair[0]),[1,12,29,41,61,62,84,94,161]);
writeFileSync(join(guide,'walk.csv'),walk.join('\n')+'\n');
summary.walk={near_leg_and_boot:['E1','E5'],far_leg_and_boot:['E','E4'],
  crossed_x_at:crossings,nearest_shadow_max_px:round(maxShadowDistance)};
summary.pendant=pendant;
// Inspect occlusion against the new B2 ink. The crossing is drawn in
// front of the little pad on F77. It is visible one frame later.
const little=[];
for(let f=77; f<=86; ++f) {
  const m=marks(selected('B2',f));
  const tip=m[0].dots.reduce((a,b)=>a[1]>b[1]?a:b);
  const covers=m.slice(1).filter(x=>x.kind==='f' && contains(x,tip));
  if (f===77) {
    assert.equal(covers.length,1);
    assert.equal(covers[0].color,0xffd3afff);
  } else assert.equal(covers.length,0);
  const lip=localPoint(at('B3',f),projectPoint(at('B2',f),tip));
  assert(!marks(selected('B3',f)).some(x=>x.kind==='f' && contains(x,lip)));
  if(!covers.length) little.push(f);
}
summary.little_pad={under_thumb:77,reappears:little[0],visible_through:little.at(-1)};
const delta = (t,l)=>1.5*(t[36][l+'_x']-t[2][l+'_x']);
near(delta(fixed,'tile'),0);
near(delta(fixed,'window'),0);
summary.parallax_F3_F37={tile_dx_px:round(delta(moving,'tile')),aerial_dx_px:round(delta(moving,'window'))};
summary.max_locked_heel_drift_px=round(maxDrift);
summary.clearance=clearance(p,locked,guide);
const poses=[3,9,10,13,17,27,37,61,86,91,119,137,152,161,163,165,168,172,205];
const csv=['frame,projected_scale,layout_scale,hand_to_body,neck_to_head,spine,upper_arm,forearm,near_thigh,near_shin,far_thigh,far_shin,torso_deg,heel_px,toe_px,far_heel_px,far_toe_px'];
for(const f of poses) {
  const r=moving[f-1];
  csv.push([f,r.scale,r.rig_scale/345.4,r.hand_ratio,r.head_to_neck,r.spine,r.humerus,r.forearm,
    r.femur,r.tibia,r.far_femur,r.far_tibia,r.lean+1,r.heel_gap,r.toe_gap,r.other_heel_gap,r.other_toe_gap].map(round).join(','));
}
writeFileSync(join(guide,'poses.csv'),csv.join('\n')+'\n');
arc(p,join(guide,'wrist.svg'));
function movie(file,frames,width,height) {
  const data=JSON.parse(execFileSync('ffprobe',['-v','error','-show_streams','-of','json',file])).streams;
  assert.equal(data.length,1);
  const v=data[0];
  assert.equal(v.codec_type,'video');
  assert.equal(v.avg_frame_rate,'24/1');
  assert.equal(Number(v.nb_frames),frames);
  near(Number(v.duration),frames/24);
  assert.equal(v.width,width);
  assert.equal(v.height,height);
  const decoded=execFileSync('ffmpeg',['-loglevel','error','-i',file,'-f','framemd5','-'],{encoding:'utf8'})
    .trim().split('\n').filter(s=>!s.startsWith('#')).map(row=>row.split(',').at(-1).trim());
  assert.equal(decoded.length,frames);
  const stills=decoded.filter((h,i)=>i>0 && h===decoded[i-1]);
  assert.equal(stills.length,0,'Repeated adjacent picture in '+file);
  return {frames,seconds:Number(v.duration),width,height,fps:24,adjacent_repeats:stills.length};
}
summary.film=movie(join(out,'Arrival-II.mp4'),216,1920,1080);
summary.registration=movie(join(guide,'registration.mp4'),216,1600,900);
summary.timing=movie(join(guide,'timing.mp4'),132,1620,810);
// Compare the real inspectors without recording exceptions. The review sheet
// shows the changes in context so a reader can make their own decision.
const inspector=fileURLToPath(new URL('../../bench/continuity.mjs',import.meta.url));
const inspection=join(work,'continuity');
execFileSync(process.execPath,[inspector,'--project',source,'--wasm',wasm,'--out',inspection],{stdio:'inherit'});
const [scene,reel]=JSON.parse(readFileSync(join(inspection,'report.json'),'utf8'));
assert.equal(scene.id,s.id);
assert.equal(reel.id,0);
assert.deepEqual(scene.items,reel.items);
assert(s.layers.every(l=>l.props.every(q=>q.key!=='continuity.intent')));
const findings=scene.items.map(({frame,title,detail,level,canAccept})=>{
  assert.equal(level,'Review');
  assert(canAccept);
  const match=detail.match(/^Continuity · (\w+) · mark (\d+)\./);
  assert(match,'Unexpected finding at F'+frame+' on '+title+' — '+detail);
  const [,kind,number]=match;
  const code=title.split(' · ')[1];
  return {frame,code,kind,mark:Number(number),detail};
});
const signatures=findings.map(({frame,code,kind,mark})=>[frame,code,kind,mark].join(' '));
assert.deepEqual(signatures.sort(),[
  '60 A7 Shape 5','65 C Size 4','65 C Shape 4','65 C Size 6','65 C Shape 6',
  '119 C Size 4','119 C Size 6','119 A1 Paint 39','183 A2 Shape 2'
].sort(),'Review any change to the animation or its teaching examples.');
summary.continuity={scene_and_reel_agree:true,recorded_decisions:0,open_findings:findings.length};
writeFileSync(join(guide,'continuity.json'),JSON.stringify({scene:scene.summary,reel:reel.summary,findings},null,2)+'\n');
writeFileSync(join(guide,'checks.json'),JSON.stringify(summary,null,2)+'\n');
console.log(summary);
