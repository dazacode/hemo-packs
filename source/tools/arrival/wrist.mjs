// A tracing of the actual exported B2 peg, with the hand-axis ticks taken
// from its rotation keys. Equal x and y scales preserve the shape of the arc.
import {writeFileSync} from 'node:fs';
import {layer,peg} from '../review/vector.mjs';

export function arc(p,file) {
  const wrist=layer(p,'B2'), points={};
  const number=n=>+n.toFixed(1);
  for(let f=58; f<=86; f++) {
    const {origin:[x,y],cos,sin}=peg(wrist,f);
    points[f]={x:number(103+(x-705)*3.24),y:number(170+(y-385)*3.24),cos,sin};
  }
  const svg=[
    '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="802" viewBox="0 0 1100 802">',
    '<rect width="1100" height="802" fill="#f4f0e6"/>',
    '<g fill="#28233e" font-family="Inter, Helvetica, sans-serif">',
    '<text x="56" y="55" font-size="18" letter-spacing="2" fill="#8a3e37">ARRIVAL II   /   B2    •    F58–86</text>',
    '<text x="55" y="98" font-size="36" font-weight="650">The wrist turns before the fingers open</text>'
  ];
  for (let y=160; y<730; y+=81)
    svg.push('<path d="M55 '+y+' h990" stroke="#dfd7c8"/>');
  function color(f){return f<=64?'#ab4c3e':f<=74?'#484478':'#146663';}
  for(let f=58; f<=86; f++) {
    const {x,y,cos,sin}=points[f];
    if(f>58) {
      const a=points[f-1];
      svg.push('<path d="M'+a.x+' '+a.y+' L'+x+' '+y+'" stroke="'+color(f)+'" stroke-width="3"/>');
    }
    svg.push('<path d="M'+x+' '+y+' l'+number(18*cos)+' '+number(18*sin)+'" stroke="'+color(f)+'" stroke-width="2" opacity=".6"/>');
    svg.push('<circle cx="'+x+'" cy="'+y+'" r="4" fill="'+color(f)+'"/>');
  }
  for (const [f,x,y,label,side] of [
    [58,58,728,'Loose hand',1],[61,66,275,'Recoil',1],[63,369,159,'Wrist peaks',1],
    [67,451,239,'Fist holds for six frames',1],[72,88,518,'Glance',1],
    [75,294,630,'Thumb lifts',1],[76,349,440,'Palm turns',1],
    [78,537,348,'Index clears middle',1],[81,687,637,'Pads open',1],[86,1035,721,'Invitation',-1]
  ]) {
    const a=points[f];
    svg.push('<path d="M'+a.x+' '+a.y+' L'+x+' '+(y+4)+'" stroke="#8f897e" stroke-width="1.3" fill="none"/>');
    svg.push('<circle cx="'+a.x+'" cy="'+a.y+'" r="7.5" stroke="'+color(f)+'" stroke-width="3" fill="#f4f0e6"/>');
    svg.push('<text x="'+x+'" y="'+y+'" text-anchor="'+(side===1?'start':'end')+'" font-size="19" stroke="#f4f0e6" stroke-width="7" paint-order="stroke"><tspan font-weight="700" fill="'+color(f)+'">F'+f+'</tspan>  '+label+'</text>');
  }
  svg.push('<text x="56" y="777" font-size="17" fill="#514e63">One dot per frame at 24 fps. Short ticks show hand rotation. Screen coordinates include the camera move.</text></g></svg>');
  writeFileSync(file,svg.join('\n')+'\n');
}
