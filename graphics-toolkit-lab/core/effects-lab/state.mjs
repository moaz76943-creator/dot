import {clamp,easeOutCubic,smooth,progress,seededRandom} from '../src/timing.mjs';
export const PRESETS=Object.freeze({
 preview:Object.freeze({radialSegments:32,rings:6,bubbles:28}),
 balanced:Object.freeze({radialSegments:48,rings:8,bubbles:48}),
 detail:Object.freeze({radialSegments:64,rings:10,bubbles:72})
});
export function settings({effect='liquid-rise',quality='balanced',seed=72}={}){
 if(!['liquid-rise','surface-pulse'].includes(effect)||!Object.hasOwn(PRESETS,quality)||!Number.isInteger(seed))throw new RangeError('invalid effect, quality, or seed');
 return Object.freeze({effect,quality,seed,...PRESETS[quality]});
}
export function state(t,options={}){
 const cfg=settings(options),time=clamp(t,0,2);
 const f=cfg.effect==='liquid-rise'?progress(time,.08,1.55,easeOutCubic):1;
 return {time,height:.23+1.52*f,wave:cfg.effect==='surface-pulse'?.065*Math.sin(Math.PI*time):.046*Math.sin(Math.PI*progress(time,.1,1.85,smooth)),
 angle:-.32+.55*smooth(time/2),pulse:Math.sin(Math.PI*time)};
}
export function bubbleSeeds(options={}){
 const cfg=settings(options),rand=seededRandom(cfg.seed);
 return Array.from({length:cfg.bubbles},()=>({phase:rand(),angle:rand()*2*Math.PI,radius:.56*Math.sqrt(rand()),rate:.35+rand()*.35,size:.021+rand()*.025}));
}
export function bubbleAt(s,seed){
 const phase=(seed.phase+s.time*seed.rate)%1;
 const scale=seed.size*Math.min(1,phase*8,(1-phase)*8);
 return {position:[seed.radius*Math.cos(seed.angle+s.time*.13),scale+phase*Math.max(0,s.height-2*scale),seed.radius*Math.sin(seed.angle+s.time*.13)],scale};
}
