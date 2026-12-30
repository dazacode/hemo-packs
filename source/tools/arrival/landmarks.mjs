// Draw the supplied B2 artwork in actual output coordinates. The circles
// and crosses come from the trial. Only the measurement cells are enlarged.
import {writeFileSync} from 'node:fs';
import {layer,peg,marks,exposure,projectPoint,distance} from '../review/vector.mjs';

export function compare(original,truth,guesses,file) {
  const hand=layer(original,'B2');
  const svg=[
    '<svg xmlns="http://www.w3.org/2000/svg" width="1096" height="870" viewBox="0 0 1096 870">',
    '<rect width="1096" height="870" fill="#f4f0e6"/>',
    '<g fill="#28233e" font-family="Inter, Helvetica, sans-serif">',
    '<text x="46" y="42" fill="#984239" font-size="17" letter-spacing="2">ARRIVAL  /  FIRST TAKE    •    1920 × 1080</text>',
    '<text x="46" y="85" font-size="34" font-weight="650">Hand tracking before correction</text>',
    '<text x="275" y="135" font-weight="600" font-size="21">Straight interpolation</text>',
    '<text x="675" y="135" font-weight="600" font-size="21">Cuff guide</text>'
  ];
  const n=x=>Number(x.toFixed(1));
  for(const [index,f] of [64,78,83].entries()) {
    const y=156+index*209;
    const {points}=truth.find(t=>t.f===f);
    const pose=peg(hand,f);
    const ink=marks(exposure(hand,f));
    const bounds=ink.flatMap(t=>t.dots.map(q=>projectPoint(pose,q)));
    for (const name of Object.keys(points)) bounds.push(...Object.values(guesses.get(f+'_'+name)));
    const xs=bounds.map(a=>a[0]), ys=bounds.map(a=>a[1]);
    const mx=(Math.min(...xs)+Math.max(...xs))/2, my=(Math.min(...ys)+Math.max(...ys))/2;
    const scale=Math.min(239/(Math.max(...xs)-Math.min(...xs)),161/(Math.max(...ys)-Math.min(...ys)));
    svg.push('<text x="46" y="'+(y+83)+'" font-size="26" font-weight="650">F'+f+'</text>');
    svg.push('<text x="46" y="'+(y+114)+'" font-size="17">'+['Fist curls in','Pads cross','Hand opens'][index]+'</text>');
    for (const [col,method] of ['linear','guided'].entries()) {
      const x=239+col*405, left=x+237, top=y+96;
      const map=([a,b])=>[n(left+(a-mx)*scale),n(top+(b-my)*scale)];
      const dots=[],errors=[];
      for(const [label,target] of Object.entries(points)) {
        const seen=guesses.get(f+'_'+label)[method];
        const [a,b]=map(target),[c,d]=map(seen);
        errors.push(distance(target,seen));
        dots.push('<path d="M'+a+' '+b+' L'+c+' '+d+'" stroke="#9c2d35" stroke-width="1.6"/>');
        dots.push('<circle cx="'+a+'" cy="'+b+'" r="4.8" stroke="#f6f9f0" stroke-width="1.4" fill="#156a67"/>');
        dots.push('<path d="M'+(c-4)+' '+(d-4)+' l8 8 m-8 0 l8 -8" fill="none" stroke="#ae263d" stroke-width="2.5"/>');
      }
      svg.push('<rect x="'+x+'" y="'+y+'" width="380" height="192" rx="9" fill="#e6ded1"/>');
      for(const trace of ink) {
        const fill=trace.kind==='f';
        const color='#'+trace.color.toString(16).padStart(8,'0').slice(0,6);
        const path=trace.dots.map(q=>map(projectPoint(pose,q)).join(' ')).join(' L');
        const paint=fill?'fill="'+color+'"':'fill="none" stroke="'+color+'" stroke-width="'+n(trace.width*pose.sx*scale)+'"';
        svg.push('<path d="M'+path+(fill?' Z':'')+'" '+paint+'/>');
      }
      svg.push(...dots);
      svg.push('<text x="'+(x+18)+'" y="'+(y+28)+'" font-size="16" font-weight="600">'+errors.filter(z=>z>6).length+' / '+errors.length+' missed</text>');
    }
  }
  svg.push('<circle cx="52" cy="815" r="5" fill="#156a67"/><text x="68" y="821" font-size="18">Label</text>',
    '<path d="M162 811 l8 8 m-8 0 l8 -8" stroke="#ae263d" stroke-width="2.5"/><text x="182" y="821" font-size="18">Prediction before edits</text>',
    '<text x="427" y="821" font-size="18">A miss is over 6 output pixels. Both methods get the same visible keys.</text>',
    '</g></svg>');
  writeFileSync(file,svg.join('\n')+'\n');
}
