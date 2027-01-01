// Pure absolute-time primitives. No frame-order dependency, network, or wall-clock.
export function clamp(v, lo=0, hi=1){return Math.max(lo,Math.min(hi,v))}
export function linear(x){return clamp(x)}
export function smooth(x){x=clamp(x);return x*x*(3-2*x)}
export function smoother(x){x=clamp(x);return x*x*x*(x*(x*6-15)+10)}
export function easeOutCubic(x){return 1-(1-clamp(x))**3}
export function spring(x,damping=7,frequency=13){
  x=clamp(x);
  if(x===0||x===1)return x;
  return (1-Math.exp(-damping*x)*Math.cos(frequency*x))/(1-Math.exp(-damping)*Math.cos(frequency))
}
export function progress(time,start,end,easing=smooth){
  if(![time,start,end].every(Number.isFinite)||end<=start) throw new RangeError('invalid timing');
  return easing(clamp((time-start)/(end-start)));
}
export function mix(a,b,p){return a+(b-a)*p}
export function mixVec(a,b,p){
  if(a.length!==b.length)throw new RangeError('vector length mismatch');
  return a.map((v,i)=>mix(v,b[i],p));
}
export function evaluateTrack(t,keys){
  if(!keys.length||!Number.isFinite(t))throw new TypeError('invalid track');
  for(let i=1;i<keys.length;i++)if(keys[i].at<=keys[i-1].at) throw new RangeError('keyframes must be sorted and unique');
  if(t<=keys[0].at)return keys[0].value;
  if(t>=keys.at(-1).at)return keys.at(-1).value;
  const i=keys.findIndex(k=>k.at>=t),a=keys[i-1],b=keys[i];
  const p=progress(t,a.at,b.at,b.ease??smooth);
  return Array.isArray(a.value)?mixVec(a.value,b.value,p):mix(a.value,b.value,p);
}
export function seededRandom(seed){
  let x=seed>>>0;
  return ()=>{x=(Math.imul(1664525,x)+1013904223)>>>0;return x/4294967296};
}
export function frameTime(index,fps){
 if(!Number.isInteger(index)||index<0||!Number.isFinite(fps)||fps<=0)throw new RangeError('invalid frame index/fps');
 return index/fps;
}
