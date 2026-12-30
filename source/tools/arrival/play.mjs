// Real-time smoke test in a fresh browser. A decoder check and a human
// read of the acting are separate observations. No timing emulation.
import {launch} from '../../bench/chrome.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
import {resolve,join,basename} from 'node:path';
import assert from 'node:assert/strict';

const out=resolve(process.argv[2] || 'out/arrival2');
const chrome=await launch({width:1440,height:900});
try {
  const page=await chrome.page();
  await page.front();
  const stats=[];
  for(const file of [join(out,'Arrival-II.mp4'),join(out,'review/registration.mp4'),join(out,'review/timing.mp4')]) {
    const seen=await page.run(async b64=>{
      const v=document.createElement('video');
      v.style.width='100%';
      v.muted=true;
      document.body.replaceChildren(v);
      const url=URL.createObjectURL(new Blob([Uint8Array.fromBase64(b64)],{type:'video/mp4'}));
      const frames=new Set();
      const listen=(now,info)=>{
        frames.add(1+Math.round(info.mediaTime*24));
        if(!v.ended) v.requestVideoFrameCallback(listen);
      };
      v.requestVideoFrameCallback(listen);
      v.src=url;
      const end=new Promise((ok,no)=>{
        v.onended=()=>ok();
        v.onerror=()=>no(new Error('Could not play the export.'));
        setTimeout(()=>no(new Error('Playback stalled.')),18000);
      });
      await v.play();
      const start=performance.now();
      await end;
      const elapsed=(performance.now()-start)/1000;
      const q=v.getVideoPlaybackQuality();
      URL.revokeObjectURL(url);
      return {rate:v.playbackRate,total:q.totalVideoFrames,dropped:q.droppedVideoFrames,
        callback_frames:frames.size,elapsed_seconds:+elapsed.toFixed(3)};
    },readFileSync(file).toString('base64'));
    assert.equal(seen.rate,1);
    assert.equal(seen.total,basename(file)==='timing.mp4'?132:216);
    stats.push({file:basename(file),...seen});
    console.log(stats.at(-1));
  }
  writeFileSync(join(out,'review/playback.json'),JSON.stringify(stats,null,2)+'\n');
} finally {await chrome.close();}

