// Original pure piecewise photo mesh map (MIT). No texture, renderer, or file I/O.
const TAU=2*Math.PI,MAX_DIM=1e6,MIN_SPAN=1e-5,MIN_SCALE=.05,MAX_RIPPLE=.12;
const fail=msg=>{throw new RangeError(msg)};
const profiles=new WeakSet();
const finite=(v,lo,hi)=>typeof v==='number'&&Number.isFinite(v)&&v>=lo&&v<=hi;
const object=(v,required,optional=[])=>{
 if(!v||Object.getPrototypeOf(v)!==Object.prototype||Object.keys(v).some(k=>![...required,...optional].includes(k))||required.some(k=>!Object.hasOwn(v,k)))fail('exact plain-object schema');
};
const interval=(v,height)=>{if(!finite(v.y0,0,height)||!finite(v.y1,0,height)||v.y1-v.y0<MIN_SPAN)fail('invalid interval');};
const sortedNonOverlap=list=>{list.sort((a,b)=>a.y0-b.y0);for(let i=1;i<list.length;i++)if(list[i].y0<list[i-1].y1)fail('overlapping intervals');return list;};
const array=(v,n,min=0)=>{
 if(!Array.isArray(v)||v.length<min||v.length>n)fail('array limit');
 for(let i=0;i<v.length;i++){const d=Object.getOwnPropertyDescriptor(v,i);if(!d||!Object.hasOwn(d,'value'))fail('dense own data elements required');}
 return v;
};
function locate(cuts,y){let a=0,b=cuts.length-1;while(a+1<b){const m=(a+b)>>1;if(y<cuts[m])b=m;else a=m;}return Math.min(a,cuts.length-2);}
function keyEnvelope(frames,time){
 if(!finite(time,frames[0].time,frames.at(-1).time))fail('time outside envelope');
 if(time===frames.at(-1).time)return frames.at(-1).progress;
 let i=0;while(i+2<frames.length&&time>=frames[i+1].time)i++;
 const a=frames[i],b=frames[i+1],u=(time-a.time)/(b.time-a.time),e=u*u*(3-2*u);
 return Math.max(0,Math.min(1,a.progress+(b.progress-a.progress)*e));
}

export function profile(input){
 object(input,['width','height','bands','keyframes'],['rigid']);
 const {width,height}=input;
 if(!finite(width,MIN_SPAN,MAX_DIM)||!finite(height,MIN_SPAN,MAX_DIM))fail('bounded dimensions');
 const bands=sortedNonOverlap(array(input.bands,128).map(b=>{
  object(b,['y0','y1','endScale'],['ripple','phase']);interval(b,height);
  const ripple=Object.hasOwn(b,'ripple')?b.ripple:0,phase=Object.hasOwn(b,'phase')?b.phase:0;
  if(!finite(b.endScale,MIN_SCALE,1)||!finite(ripple,-MAX_RIPPLE,MAX_RIPPLE)||!finite(phase,-TAU,TAU)||Math.abs(ripple)>(1-b.endScale)/TAU)fail('bounded compression/ripple');
  return {...b,ripple,phase};
 }));
 const rigid=sortedNonOverlap(array(Object.hasOwn(input,'rigid')?input.rigid:[],128).map(b=>{object(b,['y0','y1']);interval(b,height);return {...b};}));
 const keyframes=array(input.keyframes,128,2).map((k,i)=>{
  object(k,['time','progress']);if(!finite(k.time,0,120)||!finite(k.progress,0,1)||(i===0&&(k.time!==0||k.progress!==0)))fail('keyframe range and start');return Object.freeze({...k});
 });
 for(let i=1;i<keyframes.length;i++)if(keyframes[i].time-keyframes[i-1].time<1e-6)fail('keyframe time must increase');
 const cuts=[...new Set([0,height,...bands.flatMap(b=>[b.y0,b.y1]),...rigid.flatMap(b=>[b.y0,b.y1])])].sort((a,b)=>a-b);
 const parts=[];
 for(let i=0;i+1<cuts.length;i++){
  const y0=cuts[i],y1=cuts[i+1],mid=(y0+y1)/2;if(y1-y0<MIN_SPAN)fail('boundaries too close');
  const b=bands.find(z=>mid>=z.y0&&mid<z.y1),protected_=rigid.some(z=>mid>=z.y0&&mid<z.y1);
  const {endScale,ripple,phase}=b&&!protected_?b:{endScale:1,ripple:0,phase:0};
  parts.push(Object.freeze({y0,y1,endScale,ripple,phase}));
 }
 const p=Object.freeze({width,height,cuts:Object.freeze(cuts),parts:Object.freeze(parts),keyframes:Object.freeze(keyframes)});profiles.add(p);return p;
}

export function compile(p,time){
 // p is a profile produced by profile(), not a renderer or executable manifest.
 if(!profiles.has(p))fail('compiled profile required');const progress=keyEnvelope(p.keyframes,time),rows=[];let shift=0;
 for(let i=p.parts.length-1;i>=0;i--){
  const b=p.parts[i],span=b.y1-b.y0,scale=1-progress*(1-b.endScale),out1=b.y1+shift;
  shift+=span*(1-scale);const out0=b.y0+shift;
  rows.unshift(Object.freeze({...b,span,scale,amp:progress*b.ripple,shift,out0,out1,outSpan:out1-out0}));
 }
 // Explicit zero-progress identity avoids cumulative floating error at baseline.
 const mappedCuts=progress===0?p.cuts:rows.map(r=>r.out0).concat(p.height);
 if(!mappedCuts.every((v,i)=>i===0||v>mappedCuts[i-1]))fail('mapped interval collapse');
 const width=p.width,height=p.height,topShift=mappedCuts[0],minJac=Math.min(...rows.map(r=>(r.scale===1&&r.amp===0?1:r.outSpan/r.span)*(1-TAU*Math.abs(r.amp))));
 const checkX=x=>{if(!finite(x,0,width))fail('x outside texture');};
 const checkY=y=>{if(!finite(y,0,height))fail('y outside texture');};
 const angle=x=>TAU*x/width;
 function at(r,x,y){
  if(progress===0)return y;if(y===r.y0)return r.out0;if(y===r.y1)return r.out1;
  if(r.scale===1&&r.amp===0)return y+r.shift;const z=(y-r.y0)/r.span;
  return r.out0+r.outSpan*(z+r.amp*Math.sin(TAU*z)*Math.cos(angle(x)+r.phase));
 }
 function mapPoint(x,y){checkX(x);checkY(y);return [x,at(rows[locate(p.cuts,y)],x,y)];}
 function inverseY(x,y){
  checkX(x);if(!finite(y,topShift,height))fail('y outside mapped texture');if(progress===0)return y;
  const r=rows[locate(mappedCuts,y)];if(y===r.out0)return r.y0;if(y===r.out1)return r.y1;
  if(r.scale===1&&r.amp===0)return y-r.shift;
  const target=(y-r.out0)/r.outSpan,w=r.amp*Math.cos(angle(x)+r.phase);
  if(w===0)return r.y0+r.span*target;
  let lo=0,hi=1;for(let i=0;i<48;i++){const z=(lo+hi)/2;if(z+w*Math.sin(TAU*z)<target)lo=z;else hi=z;}
  return r.y0+r.span*(lo+hi)/2;
 }
 function jacobian(x,y){
  checkX(x);checkY(y);const r=rows[locate(p.cuts,y)],z=(y-r.y0)/r.span,a=angle(x)+r.phase;
  if(progress===0||r.scale===1&&r.amp===0)return {dx_dx:1,dx_dy:0,dy_dx:0,dy_dy:1,det:1};
  const dy_dy=(r.outSpan/r.span)*(1+r.amp*TAU*Math.cos(TAU*z)*Math.cos(a));
  return {dx_dx:1,dx_dy:0,dy_dx:-r.outSpan*r.amp*Math.sin(TAU*z)*Math.sin(a)*TAU/width,dy_dy,det:dy_dy};
 }
 /** Faster batched vertex coordinates; x unchanged, no per-vertex object allocation. */
 function mapGrid(xs,ys,output){
  axis(xs,width);axis(ys,height);if(xs.length*ys.length>250000)fail('grid bound');
  const n=xs.length*ys.length*2,out=output??new Float64Array(n);
  if(!(out instanceof Float64Array)||out.length!==n)fail('exact Float64 output buffer required');
  const weights=rows.map(r=>r.amp===0?null:Float64Array.from(xs,x=>r.amp*Math.cos(angle(x)+r.phase)));
  let k=0;
  for(const y of ys){const i=locate(p.cuts,y),r=rows[i];
   let base,osc=0;if(progress===0)base=y;else if(y===r.y0)base=r.out0;else if(y===r.y1)base=r.out1;else if(r.scale===1&&r.amp===0)base=y+r.shift;else {const z=(y-r.y0)/r.span;base=r.out0+r.outSpan*z;osc=r.outSpan*Math.sin(TAU*z);}
   for(let j=0;j<xs.length;j++){out[k++]=xs[j];out[k++]=weights[i]&&osc!==0?base+osc*weights[i][j]:base;}
  }
  return out;
 }
 return Object.freeze({progress,topShift,mappedHeight:height-topShift,minJacobianBound:minJac,rows:Object.freeze(rows),mapPoint,inverseY,jacobian,mapGrid});
}
function axis(xs,max){array(xs,2048,2);if(xs[0]!==0||xs.at(-1)!==max||xs.some((x,i)=>!finite(x,0,max)||(i&&x-xs[i-1]<MIN_SPAN)))fail('bounded sorted complete axis');}
export function gridAxes(p,stepX,stepY){
 if(!profiles.has(p))fail('compiled profile required');
 const make=(max,step,extra)=>{if(!finite(step,MIN_SPAN,max)||Math.ceil(max/step)>2047)fail('bounded step');const fixed=[...new Set([0,max,...extra])];const regular=Array.from({length:Math.floor(max/step)},(_,i)=>(i+1)*step).filter(x=>x<max&&fixed.every(y=>Math.abs(x-y)>=MIN_SPAN));return [...fixed,...regular].sort((a,b)=>a-b);};
 const xs=make(p.width,stepX,[]),ys=make(p.height,stepY,p.cuts);axis(xs,p.width);axis(ys,p.height);if(xs.length*ys.length>250000)fail('grid bound');return {xs,ys};
}
