// Measure the projected drawing outlines. All distances are at 1920 × 1080.
// Ignore strokes and the diffuse halo when testing a second contact.
import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {contains,distance,exposure,layer,marks,peg,project,projectPoint} from '../review/vector.mjs';

function pointToSegment(p,[x,y],[u,v]) {
  const dx=u-x, dy=v-y, den=dx*dx+dy*dy;
  const t=den ? ((p[0]-x)*dx+(p[1]-y)*dy)/den : 0;
  return distance(p,t<=0 ? [x,y] : t>=1 ? [u,v] : [x+dx*t,y+dy*t]);
}

function side(a,b,c) {
  return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
}

function separation(a,b) {
  if (contains({dots:a},b[0]) || contains({dots:b},a[0])) return 0;
  let gap=Infinity;
  for (let i=0;i<a.length;i++) for (let j=0;j<b.length;j++) {
    const p=a[i], q=a[(i+1)%a.length], u=b[j], v=b[(j+1)%b.length];
    if (side(p,q,u)*side(p,q,v)<0 && side(u,v,p)*side(u,v,q)<0) return 0;
    gap=Math.min(gap,pointToSegment(p,u,v),pointToSegment(u,p,q));
  }
  return gap;
}

function fills(p,id,f) {
  const l=layer(p,id), g=peg(l,f);
  return marks(exposure(l,f)).filter(m=>m.kind==='f'||m.kind==='r')
    .map(m=>({color:m.color,dots:m.dots.map(t=>projectPoint(g,t))}));
}

function flight(p,f) {
  const light=p.scenes[0].layers.find(l=>l.name.startsWith('C · '));
  // C starts at F17 and is registered directly to the camera paper.
  const ink=marks(exposure(light,f-Math.round(light.start*24)));
  const pixel=([x,y])=>[960+x,540-y];
  assert.equal(ink[0].kind,'s');
  const center=pixel(ink[0].dots[0]);
  const wings=ink.filter(m=>m.kind==='r'||m.kind==='f').map(m=>m.dots.map(pixel));
  const hand=fills(p,'B2',f);
  const tip=Math.min(...hand.flatMap(m=>m.dots.map(q=>q[1])));
  const gap=Math.min(...wings.flatMap(w=>hand.map(h=>separation(w,h.dots))));
  assert(Number.isFinite(gap) && Number.isFinite(tip));
  return {center,gap,tip};
}

function rightEdge(dots,y) {
  let x=-Infinity;
  for (let i=0;i<dots.length;i++) {
    const [a,b]=dots[i], [c,d]=dots[(i+1)%dots.length];
    if ((b>y)!==(d>y)) x=Math.max(x,a+(c-a)*(y-b)/(d-b));
  }
  return x;
}

function skirt(p,f) {
  const leg=fills(p,'E1',f).filter(m=>m.color===0x33304eff);
  const cloth=fills(p,'E3',f).find(m=>m.color===0x373553ff).dots;
  assert.equal(leg.length,2,'Expected the two near leg panels');
  const [thigh,shin]=leg.map(m=>m.dots);
  const [endX,endY]=cloth.reduce((a,b)=>a[0]>b[0]?a:b);
  // Measure horizontal clearance from the hip down to the front corner.
  // Below that corner the shin is deliberately visible.
  let gap=Infinity, row;
  for (let y=Math.ceil(Math.min(...thigh.map(q=>q[1])));y<endY;y++) {
    const x=Math.max(rightEdge(thigh,y),rightEdge(shin,y));
    const d=rightEdge(cloth,y)-x;
    if (d<gap) {gap=d;row=y;}
  }
  assert(Number.isFinite(gap) && gap>4,'Knee escapes the hem at F'+f);
  return {gap,row,endX,endY};
}

const round=n=>Number(n.toFixed(2));
export function clearance(p,locked,out) {
  const original=project(new URL('../../packs/drawn/Arrival.hemo.json',import.meta.url));
  const walk=['frame,near_seam_gap_px,sample_y,front_x,front_y,locked_gap_px'];
  let tightest=Infinity;
  for (let f=4;f<=20;f++) {
    const a=skirt(p,f), b=skirt(locked,f);
    walk.push([f,a.gap,a.row,a.endX,a.endY,b.gap].map(round).join(','));
    tightest=Math.min(tightest,a.gap);
  }
  writeFileSync(join(out,'skirt.csv'),walk.join('\n')+'\n');
  const release=['frame,fly_x,fly_y,step_px,tip_top_y,gap_px,locked_gap_px,first_step_px,first_tip_top_y,first_gap_px'];
  let a=flight(p,151), b=flight(original,151), peak=0, high=Infinity, highFrame, gap163;
  let previousStep, acceleration=0;
  for (let f=152;f<=175;f++) {
    const m=flight(p,f), l=flight(locked,f), old=flight(original,f);
    const step=distance(m.center,a.center);
    release.push([f,...m.center,step,m.tip,m.gap,l.gap,distance(old.center,b.center),old.tip,old.gap].map(round).join(','));
    if (f===152) assert(m.gap===0 && l.gap===0);
    if (f>=154) assert(m.gap>10 && l.gap>5,'Second contact at F'+f);
    if (f===163) {gap163=m.gap;assert(gap163>100);}
    if (f>=161 && f<=169) {
      peak=Math.max(peak,step);
      acceleration=Math.max(acceleration,Math.abs(step-previousStep));
    }
    previousStep=step;
    if (m.tip<high) {high=m.tip;highFrame=f;}
    a=m; b=old;
  }
  assert(highFrame>=167 && highFrame<=169 && high<430);
  assert(peak<80 && acceleration<25,'Single-frame surge on departure');
  writeFileSync(join(out,'release.csv'),release.join('\n')+'\n');
  return {skirt_min_px:round(tightest),insect_gap_F163_px:round(gap163),
    departure_step_max_F161_F169_px:round(peak),max_change_of_step_px:round(acceleration),
    highest_fingertips:highFrame,tip_y_px:round(high)};
}
