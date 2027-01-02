// Original absolute-frame placement adapter. No clock, renderer or GSAP dependency.
import {types} from 'node:util';
import {progress,mix,linear,smooth,smoother,easeOutCubic} from '../../core/src/timing.mjs';
const MAX_ENTRIES=160, MAX_FRAMES=1800, MAX_WRITES=2048;
const ID=/^[A-Za-z][A-Za-z0-9_-]{0,63}$/;
const EASE=Object.freeze({linear,smooth,smoother,easeOutCubic});
const made=new WeakSet();

function need(ok,msg){if(!ok)throw new RangeError(msg)}
function fields(v,keys){
 need(v!==null&&typeof v==='object'&&!types.isProxy(v)&&Object.getPrototypeOf(v)===Object.prototype,'plain data object required');
 const descriptors=Object.getOwnPropertyDescriptors(v),own=Reflect.ownKeys(descriptors);
 need(own.length===keys.length&&keys.every(k=>Object.hasOwn(descriptors,k))&&
      own.every(k=>typeof k==='string'&&Object.hasOwn(descriptors[k],'value')),'exact data fields required');
 return v;
}
function array(v,max){
 need(v!==null&&typeof v==='object'&&!types.isProxy(v)&&Array.isArray(v)&&Object.getPrototypeOf(v)===Array.prototype,'plain dense array required');
 need(v.length<=max,'array limit');
 const d=Object.getOwnPropertyDescriptors(v),keys=Reflect.ownKeys(d);
 need(keys.length===v.length+1&&keys.every(k=>typeof k==='string')&&
      Array.from({length:v.length},(_,i)=>i).every(i=>Object.hasOwn(d,String(i))&&
      Object.hasOwn(d[String(i)],'value')),'sparse or accessor array');
 return v;
}
const token=(s)=>{need(typeof s==='string'&&ID.test(s),'invalid identifier');return s};
const integer=(x,min,max)=>{need(Number.isInteger(x)&&x>=min&&x<=max,'integer frame bound');return x};
const value=(x)=>{need(typeof x==='number'&&Number.isFinite(x)&&Math.abs(x)<=1e6,'finite value required');return x};
function freezeTree(obj){if(obj&&typeof obj==='object'){for(const v of Object.values(obj))freezeTree(v);Object.freeze(obj)}return obj}

function position(p,defs,total){
 // Validate descriptors before reading discriminator.
 need(p!==null&&typeof p==='object'&&!types.isProxy(p)&&Object.getPrototypeOf(p)===Object.prototype,'invalid placement');
 const d=Object.getOwnPropertyDescriptor(p,'kind');
 need(d&&Object.hasOwn(d,'value'),'invalid placement kind');
 let base;
 if(d.value==='frame'){
   fields(p,['kind','frame']);return integer(p.frame,0,total);
 }
 fields(p,['kind','ref','offsetFrames']);
 need(['label','after','with'].includes(p.kind),'unsupported placement');
 const prior=defs.get(token(p.ref));
 need(prior!==undefined,'unknown or forward placement reference');
 if(p.kind==='label'){need(prior.kind==='label','label reference must be a label');base=prior.startFrame}
 else {need(prior.kind==='clip','relative clip reference required');base=p.kind==='after'?prior.endFrame:prior.startFrame}
 return integer(base+integer(p.offsetFrames,-MAX_FRAMES,MAX_FRAMES),0,total);
}

export function compileTimeline(recipe){
 fields(recipe,['totalFrames','entries']);
 const total=integer(recipe.totalFrames,1,MAX_FRAMES);const definitions=new Map(),tracks=new Map();
 const entries=array(recipe.entries,MAX_ENTRIES);need(entries.length>0,'empty timeline');
 let count=0;
 for(const e of entries){
   need(e!==null&&typeof e==='object'&&!types.isProxy(e)&&Object.getPrototypeOf(e)===Object.prototype,'entry must be plain data');
   const kind=Object.getOwnPropertyDescriptor(e,'kind');
   need(kind&&Object.hasOwn(kind,'value'),'missing entry kind');
   if(kind.value==='label'){
     fields(e,['kind','id','at']);const id=token(e.id);need(!definitions.has(id),'duplicate entry identifier');
     const frame=position(e.at,definitions,total);definitions.set(id,{kind:'label',id,startFrame:frame,endFrame:frame});continue;
   }
   fields(e,['kind','id','targets','property','at','durationFrames','staggerFrames','from','to','ease']);
   need(e.kind==='clip','unsupported entry kind');const id=token(e.id);
   need(!definitions.has(id),'duplicate entry identifier');
   const targets=array(e.targets,64).map(token);need(targets.length>0&&new Set(targets).size===targets.length,'duplicate/empty targets');
   const property=token(e.property),from=value(e.from),to=value(e.to);
   need(typeof e.ease==='string'&&Object.hasOwn(EASE,e.ease),'unsupported easing');
   const start=position(e.at,definitions,total),duration=integer(e.durationFrames,1,total),stagger=integer(e.staggerFrames,0,total);
   const end=start+(targets.length-1)*stagger+duration;need(end<=total,'clip extends beyond timeline');
   for(let i=0;i<targets.length;i++){
     need(++count<=MAX_WRITES,'write count bound');
     const target=targets[i],key=target+':'+property;
     if(!tracks.has(key))tracks.set(key,{target,property,segments:[]});
     const startFrame=start+i*stagger;
     tracks.get(key).segments.push({id,startFrame,endFrame:startFrame+duration,from,to,ease:e.ease});
   }
   definitions.set(id,{kind:'clip',id,startFrame:start,endFrame:end});
 }
 need(count>0,'no property writes');
 for(const t of tracks.values()){
   t.segments.sort((a,b)=>a.startFrame-b.startFrame||a.endFrame-b.endFrame);
   for(let i=1;i<t.segments.length;i++){
     const a=t.segments[i-1],b=t.segments[i];
     need(a.endFrame<=b.startFrame,'shared-property write collision: '+t.target+':'+t.property);
     need(a.to===b.from,'undeclared value discontinuity: '+t.target+':'+t.property);
   }
 }
 const compiled=freezeTree({totalFrames:total,entries:[...definitions.values()],
   tracks:[...tracks.values()].sort((a,b)=>a.target===b.target?(a.property<b.property?-1:1):(a.target<b.target?-1:1))});
 made.add(compiled);return compiled;
}

export function seekFrame(compiled,frame){
 need(made.has(compiled),'compile trusted data before seeking');
 integer(frame,0,compiled.totalFrames-1);
 return freezeTree(compiled.tracks.map(t=>{
   // Explicit initial value even before first active range; completed ranges hold their endpoint.
   let result=t.segments[0].from,active=null;
   for(const segment of t.segments){
     if(frame<segment.startFrame)break;
     if(frame>=segment.endFrame){result=segment.to;continue}
     result=mix(segment.from,segment.to,progress(frame,segment.startFrame,segment.endFrame,EASE[segment.ease]));
     active=segment.id;break;
   }
   return {target:t.target,property:t.property,value:result,activeClip:active};
 }));
}
