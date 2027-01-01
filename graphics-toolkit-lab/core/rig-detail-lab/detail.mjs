import {T} from '../src/studio.mjs';
import {planCamera,poseAt} from '../camera-lab/camera.mjs';
import {applyPlannedPose} from '../camera-visual-lab/adapter.mjs';
import {planRigCamera,rigCameraAt} from '../rig-motion-lab/camera.mjs';
import {DOCKS} from '../rig-motion-lab/kinematics.mjs';
export const SHOTS=Object.freeze([
 Object.freeze({name:'source-acquisition',first:0,last:20,yaw:-14,pitch:18,fov:46}),
 Object.freeze({name:'lift-and-transfer-detail',first:21,last:40,yaw:62,pitch:12,fov:42}),
 Object.freeze({name:'destination-release',first:41,last:60,yaw:17,pitch:18,fov:46})
]);
const SAFE=[.07,.09,.93,.89],ANCHOR=[.5,.48],VIEW={width:1080,height:1920};
function meshSet(objects){
 const set=new Set();for(const o of objects)o.traverse(x=>{if(x.isMesh)set.add(x)});return [...set];
}
function sameXZ(o,p){return Math.abs(o.position.x-p[0])<1e-8&&Math.abs(o.position.z-p[2])<1e-8}
export function essentialMeshes(rig,shot){
 // Selection follows semantics: source dock + complete arm, mid-shot elbow/wrist/load, destination dock + complete arm.
 if(shot.name==='lift-and-transfer-detail')return meshSet([rig.joints.elbow,rig.payload]);
 const d=shot.name==='source-acquisition'?DOCKS.source:DOCKS.destination;
 const base=rig.group.children.filter(o=>o.isMesh&&sameXZ(o,[0,0,0]));
 const dock=rig.group.children.filter(o=>o.isMesh&&sameXZ(o,d));
 return meshSet([...base,rig.joints.baseYaw,...dock,rig.payload]);
}
function boundsFor(meshes){
 const b=new T.Box3();for(const o of meshes){o.geometry.computeBoundingBox();b.union(o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld))}return b;
}
function shotFor(f){return SHOTS.find(s=>f>=s.first&&f<=s.last)??SHOTS.at(-1)}
function planFrame(rig,frame,shot){
 rig.seek(frame/30);const selected=essentialMeshes(rig,shot),b=boundsFor(selected),target=b.getCenter(new T.Vector3()).toArray();
 const plan=planCamera({bounds:{min:b.min.toArray(),max:b.max.toArray()},target,viewport:VIEW,safeZone:SAFE,anchor:ANCHOR,
 fovY:shot.fov,near:.05,far:80,maxDistance:25,motion:{yaw:[shot.yaw,shot.yaw],pitch:[shot.pitch,shot.pitch],dolly:[1,1]},samples:2,allowFallback:false});
 if(plan.status!=='PLANNED')throw new Error('unsafe detail frame '+frame);
 return poseAt(plan,0);
}
export function planDetail(rig){
 const frames=[],shots=[];
 for(const shot of SHOTS){
  const poses=[];for(let frame=shot.first;frame<=shot.last;frame++)poses.push({frame,pose:planFrame(rig,frame,shot)});
  const distance=Math.max(...poses.map(x=>x.pose.distance));
  // Use the shared planner's direction and a fixed maximum distance per shot.
  // Greater distance retains the declared safe anchor; exact projected mesh verification follows.
  for(const {frame,pose} of poses){const position=pose.target.map((x,i)=>x-pose.forward[i]*distance);frames[frame]=Object.freeze({...pose,position:Object.freeze(position),distance,shot:shot.name,frame})}
  shots.push(Object.freeze({name:shot.name,first:shot.first,last:shot.last,distance}));
 }
 return Object.freeze({frames:Object.freeze(frames),shots:Object.freeze(shots)});
}
export function detailCameraAt(camera,t,plan){
 if(!Number.isFinite(t))throw new RangeError('finite frame time required');
 const f=Math.max(0,Math.min(60,Math.round(t*30)));applyPlannedPose(camera,plan.frames[f]);return plan.frames[f];
}
function projection(meshes,camera){
 const v=new T.Vector3(),bounds={minX:Infinity,maxX:-Infinity,minY:Infinity,maxY:-Infinity};let n=0,clipped=0,unsafe=0;
 for(const o of meshes){const p=o.geometry.attributes.position;
  for(let j=0;j<p.count;j++){v.fromBufferAttribute(p,j).applyMatrix4(o.matrixWorld).project(camera);
   n++;if(v.x< -1||v.x>1||v.y< -1||v.y>1||v.z< -1||v.z>1)clipped++;
   if(v.x<-.86||v.x>.86||v.y<-.78||v.y>.82||v.z< -1||v.z>1)unsafe++;
   bounds.minX=Math.min(bounds.minX,v.x);bounds.maxX=Math.max(bounds.maxX,v.x);bounds.minY=Math.min(bounds.minY,v.y);bounds.maxY=Math.max(bounds.maxY,v.y);
  }}
 return {...bounds,n,clipped,unsafe,width:(bounds.maxX-bounds.minX)/2,height:(bounds.maxY-bounds.minY)/2};
}
export function verifyDetail(rig,plan){
 const original=planRigCamera(rig),cam=new T.PerspectiveCamera(),records=[];
 for(let f=0;f<=60;f++){
  const shot=shotFor(f);rig.seek(f/30);const selected=essentialMeshes(rig,shot),all=meshSet([rig.group]);
  rigCameraAt(cam,f/30,original);const baseline=projection(selected,cam);
  detailCameraAt(cam,f/30,plan);const detailed=projection(selected,cam),full=projection(all,cam);
  records.push({frame:f,shot:shot.name,baseline:{width:baseline.width,height:baseline.height},detail:{width:detailed.width,height:detailed.height,clipped:detailed.clipped,unsafe:detailed.unsafe,vertices:detailed.n},all:{clipped:full.clipped,vertices:full.n}});
 }
 const mean=(xs,key)=>xs.reduce((s,x)=>s+x[key],0)/xs.length;
 const summary=SHOTS.map(shot=>{
  const r=records.filter(x=>x.shot===shot.name),base=r.map(x=>x.baseline),detail=r.map(x=>x.detail);
  const a=mean(base,'width'),b=mean(detail,'width'),c=mean(base,'height'),d=mean(detail,'height');
  return {shot:shot.name,frames:r.length,baselineMeanWidth:a,detailMeanWidth:b,baselineMeanHeight:c,detailMeanHeight:d,essentialClipped:r.reduce((s,x)=>s+x.detail.clipped,0),essentialUnsafe:r.reduce((s,x)=>s+x.detail.unsafe,0),allClipped:r.reduce((s,x)=>s+x.all.clipped,0),allVertices:r.reduce((s,x)=>s+x.all.vertices,0)};
 });
 return {pass:summary.every(s=>s.essentialClipped===0&&s.essentialUnsafe===0),summary,records};
}
