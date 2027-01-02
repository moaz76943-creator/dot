// SPDX-License-Identifier: MIT
// Pure cut-state evidence consistency audit. No media input, renderer, I/O or publication.
import {types} from 'node:util';
const ID=/^[a-z][a-z0-9_]{0,47}$/;
const MAX=16,EPS=1e-9;
export const POLICY=Object.freeze({lengthRelativeLimit:.15,aspectRelativeLimit:.12,maxExpectedRelativeChange:.90});
const fail=()=>{throw new TypeError('invalid bounded data contract')};
const valid=(v,a,b)=>typeof v==='number'&&Number.isFinite(v)&&v>=a&&v<=b;
const id=v=>typeof v==='string'&&ID.test(v);
const enumOf=(v,opts)=>opts.includes(v);
function record(v,required=[],optional=[]){
 if(!v||typeof v!=='object'||types.isProxy(v)||Array.isArray(v))fail();
 const proto=Object.getPrototypeOf(v);if(proto!==Object.prototype&&proto!==null)fail();
 const keys=Reflect.ownKeys(v);if(keys.length>MAX||keys.some(k=>typeof k!=='string'||!required.includes(k)&&!optional.includes(k))||required.some(k=>!keys.includes(k)))fail();
 const q=Object.create(null);
 for(const k of keys){const d=Object.getOwnPropertyDescriptor(v,k);if(!d||!Object.hasOwn(d,'value'))fail();q[k]=d.value;}
 return q;
}
function entries(v){
 if(!v||typeof v!=='object'||types.isProxy(v)||Array.isArray(v))fail();
 const proto=Object.getPrototypeOf(v);if(proto!==Object.prototype&&proto!==null)fail();
 const keys=Reflect.ownKeys(v);if(keys.length>MAX||keys.some(k=>!id(k)))fail();
 const q=Object.create(null);
 for(const k of keys){const d=Object.getOwnPropertyDescriptor(v,k);if(!d||!Object.hasOwn(d,'value')||!id(d.value))fail();q[k]=d.value;}
 return q;
}
function list(v){
 if(types.isProxy(v)||!Array.isArray(v)||Object.getPrototypeOf(v)!==Array.prototype)fail();
 const d=Object.getOwnPropertyDescriptor(v,'length');if(!d||!valid(d.value,0,MAX)||!Number.isInteger(d.value))fail();
 const n=d.value,keys=Reflect.ownKeys(v);if(keys.length!==n+1||keys.some(k=>typeof k!=='string'||k!=='length'&&!/^(0|[1-9][0-9]*)$/.test(k)))fail();
 const out=[];for(let i=0;i<n;i++){const p=Object.getOwnPropertyDescriptor(v,String(i));if(!p||!Object.hasOwn(p,'value'))fail();out.push(p.value);}return out;
}
function basis(v){
 const q=record(v,['id','kind','referencePx','uncertaintyPx','uniform']);
 if(!id(q.id)||!enumOf(q.kind,['calibrated_projection','visible_reference'])||!valid(q.referencePx,1,1e6)||!valid(q.uncertaintyPx,0,q.referencePx*.1)||typeof q.uniform!=='boolean')fail();
 return q;
}
function anchor(v,b){
 const q=record(v,['id','kind','complete','evidence'],['axis','px','widthPx','heightPx','uncertaintyPx']);
 if(!id(q.id)||!enumOf(q.kind,['length','aspect'])||typeof q.complete!=='boolean'||!enumOf(q.evidence,['observed','unknown']))fail();
 if(q.kind==='length'){
  if(!enumOf(q.axis,['x','y'])||!valid(q.px,EPS,1e6)||!valid(q.uncertaintyPx,0,q.px*.25)||Object.hasOwn(q,'widthPx')||Object.hasOwn(q,'heightPx'))fail();
  if(!b||!b.uniform||!q.complete||q.evidence!=='observed')return {...q,interval:null};
  const a=q.px,bp=b.referencePx,e=q.uncertaintyPx,be=b.uncertaintyPx;
  const lo=(a-e)/(bp+be),hi=(a+e)/(bp-be);if(!valid(lo,EPS,100)||!valid(hi,lo,100))fail();
  return {...q,interval:{value:a/bp,lo,hi}};
 }
 if(Object.hasOwn(q,'axis')||Object.hasOwn(q,'px')||!valid(q.widthPx,EPS,1e6)||!valid(q.heightPx,EPS,1e6)||!valid(q.uncertaintyPx,0,Math.min(q.widthPx,q.heightPx)*.25))fail();
 if(!b||!b.uniform||!q.complete||q.evidence!=='observed')return {...q,interval:null};
 const e=q.uncertaintyPx,w=q.widthPx,h=q.heightPx,lo=(h-e)/(w+e),hi=(h+e)/(w-e);
 if(!valid(lo,EPS,100)||!valid(hi,lo,100))fail();
 return {...q,interval:{value:h/w,lo,hi}};
}
function snapshot(v){
 const q=record(v,['subject','evidence'],['states','basis','anchors']);
 if(!id(q.subject)||!enumOf(q.evidence,['observed','unknown']))fail();
 const b=Object.hasOwn(q,'basis')?basis(q.basis):null;
 const states=Object.hasOwn(q,'states')?entries(q.states):null;
 const anchors=Object.hasOwn(q,'anchors')?list(q.anchors).map(x=>anchor(x,b)):null;
 if(anchors&&new Set(anchors.map(a=>a.id)).size!==anchors.length)fail();
 return {subject:q.subject,evidence:q.evidence,basis:b,states,anchors};
}
function intent(v){
 const q=record(v,['kind'],['cue','changes','anchorChanges']);
 if(!enumOf(q.kind,['same_state','motivated_time_jump','explicit_changed_state']))fail();
 let cue=null;if(Object.hasOwn(q,'cue')){
  cue=record(q.cue,['kind','evidence','observation']);
  if(!enumOf(cue.kind,['time_marker','before_after_pair','causal_action'])||!enumOf(cue.evidence,['observed','unknown'])||!id(cue.observation))fail();
 }
 const changes=Object.hasOwn(q,'changes')?list(q.changes).map(x=>{const r=record(x,['key','from','to']);if(!id(r.key)||!id(r.from)||!id(r.to)||r.from===r.to)fail();return r}):[];
 const anchorChanges=Object.hasOwn(q,'anchorChanges')?list(q.anchorChanges).map(x=>{const r=record(x,['id','direction','minRelative','maxRelative']);if(!id(r.id)||!enumOf(r.direction,['increase','decrease'])||!valid(r.minRelative,.02,POLICY.maxExpectedRelativeChange)||!valid(r.maxRelative,r.minRelative,POLICY.maxExpectedRelativeChange))fail();return r}):[];
 if(new Set(changes.map(c=>c.key)).size!==changes.length||new Set(anchorChanges.map(c=>c.id)).size!==anchorChanges.length)fail();
 if(q.kind==='same_state'&&(changes.length||anchorChanges.length||cue))fail();
 return {kind:q.kind,cue,changes,anchorChanges};
}
const signed=(a,b)=>(b-a)/Math.max(a,b);
function compare(a,b,change){
 const x=a.interval,y=b.interval,min=signed(x.hi,y.lo),max=signed(x.lo,y.hi),actual=signed(x.value,y.value);
 const absMin=min<=0&&max>=0?0:Math.min(Math.abs(min),Math.abs(max)),absMax=Math.max(Math.abs(min),Math.abs(max));
 const limit=a.kind==='length'?POLICY.lengthRelativeLimit:POLICY.aspectRelativeLimit;
 if(change){
  const lo=change.direction==='increase'?min:-max,hi=change.direction==='increase'?max:-min;
  const result=hi<change.minRelative||lo>change.maxRelative?'FAIL':lo>=change.minRelative&&hi<=change.maxRelative?'PASS':'HOLD';
  return {id:a.id,kind:a.kind,actual,range:[min,max],expected:[change.minRelative,change.maxRelative],direction:change.direction,result};
 }
 const result=absMin>limit?'FAIL':absMax<=limit?'PASS':'HOLD';
 return {id:a.id,kind:a.kind,actual,range:[min,max],limit,result};
}
function run(v){
 const q=record(v,['before','after','intent']);const a=snapshot(q.before),b=snapshot(q.after),i=intent(q.intent);
 const reasons=[],metrics=[];const note=(level,code,key)=>reasons.push(key===undefined?{level,code}:{level,code,key});
 if(a.evidence!=='observed'||b.evidence!=='observed')return {verdict:'HOLD',reasons:[{level:'HOLD',code:'SNAPSHOT_EVIDENCE_MISSING'}],metrics,scope:'Unobserved snapshot; no semantic decision.'};
 if(a.subject!==b.subject)note('FAIL','SUBJECT_ID_MISMATCH');
 if(!a.states||!b.states||!Object.keys(a.states).length||!Object.keys(b.states).length)note('HOLD','STATE_EVIDENCE_MISSING');
 if(i.kind!=='same_state'){
  if(!i.cue||i.cue.evidence!=='observed')note('HOLD','INTENT_CUE_NOT_OBSERVED');
  else if(i.kind==='motivated_time_jump'&&!enumOf(i.cue.kind,['time_marker','before_after_pair'])||i.kind==='explicit_changed_state'&&!enumOf(i.cue.kind,['causal_action','before_after_pair']))note('HOLD','INTENT_CUE_KIND_MISMATCH');
  if(i.kind==='explicit_changed_state'&&!i.changes.length)note('HOLD','EXPLICIT_TRANSITION_MISSING');
  if(i.anchorChanges.length&&!i.changes.length)note('FAIL','ANCHOR_CHANGE_WITHOUT_STATE_TRANSITION');
 }
 if(a.states&&b.states){
  const keys=[...new Set([...Object.keys(a.states),...Object.keys(b.states)])].sort();
  const declared=new Map(i.changes.map(c=>[c.key,c]));
  for(const key of keys){
   const x=a.states[key],y=b.states[key],c=declared.get(key);
   if(x===undefined||y===undefined){note('HOLD','STATE_KEY_MISSING',key);continue}
   if(x!==y){if(!c||c.from!==x||c.to!==y)note('FAIL','UNDECLARED_STATE_CHANGE',key)}
   else if(c)note('FAIL','DECLARED_STATE_CHANGE_NOT_OBSERVED',key);
  }
  for(const c of i.changes)if(!keys.includes(c.key))note('HOLD','DECLARED_STATE_EVIDENCE_MISSING',c.key);
 }
 if(!a.basis||!b.basis||!a.basis.uniform||!b.basis.uniform||a.basis.id!==b.basis.id||a.basis.kind!==b.basis.kind)note('HOLD','NORMALIZATION_NOT_COMPARABLE');
 else if(!a.anchors||!b.anchors||!a.anchors.length||!b.anchors.length)note('HOLD','ANCHOR_EVIDENCE_MISSING');
 else{
  const am=new Map(a.anchors.map(x=>[x.id,x])),bm=new Map(b.anchors.map(x=>[x.id,x])),cm=new Map(i.anchorChanges.map(x=>[x.id,x]));
  const keys=[...new Set([...am.keys(),...bm.keys(),...cm.keys()])].sort();
  for(const key of keys){
   const x=am.get(key),y=bm.get(key),c=cm.get(key);
   if(!x||!y||!x.interval||!y.interval||x.kind!==y.kind||x.axis!==y.axis){note('HOLD','ANCHOR_NOT_COMPARABLE',key);continue}
   const m=compare(x,y,c);metrics.push(m);
   if(m.result==='FAIL')note('FAIL',c?'EXPECTED_GEOMETRY_CONTRADICTED':'UNDECLARED_GEOMETRY_JUMP',key);
   else if(m.result==='HOLD')note('HOLD','MEASUREMENT_UNCERTAIN',key);
  }
 }
 const verdict=reasons.some(r=>r.level==='FAIL')?'FAIL':reasons.length?'HOLD':'PASS';
 return {verdict,reasons,metrics,scope:'Evidence consistency only; not visual semantics, measured physics, or release approval.'};
}
export function auditCut(input){
 try{return run(input)}catch{return {verdict:'HOLD',reasons:[{level:'HOLD',code:'INVALID_BOUNDED_DATA'}],metrics:[],scope:'Malformed/untrusted input rejected; no approval.'}}
}
