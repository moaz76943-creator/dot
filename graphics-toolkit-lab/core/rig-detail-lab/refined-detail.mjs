import {T} from '../src/studio.mjs';
import {planCamera,poseAt} from '../camera-lab/camera.mjs';
import {applyPlannedPose} from '../camera-visual-lab/adapter.mjs';
import {DOCKS} from '../rig-motion-lab/kinematics.mjs';
import {SHOTS,essentialMeshes,planDetail} from './detail.mjs';
import {cyclorama} from '../material-surface-lab/products.mjs';
function meshes(objects){const out=new Set();for(const o of objects)o.traverse(x=>{if(x.isMesh)out.add(x)});return [...out]}
function dockMeshes(rig,p){return rig.group.children.filter(o=>o.isMesh&&Math.abs(o.position.x-p[0])<1e-8&&Math.abs(o.position.z-p[2])<1e-8&&o!==rig.payload)}
export function repairDockCaps(rig){
 // Only this new lab instance: lower the dark body to meet underside of the machined top,
 // preserving the exact original contact plane and payload trajectory.
 for(const p of Object.values(DOCKS)){
  const h=p[1]-.08;
  const body=dockMeshes(rig,p).find(o=>o.geometry.type==='CylinderGeometry'&&Math.abs(o.geometry.parameters.height-h)<1e-8);
  if(!body)throw new Error('dock body missing');
  body.scale.y=(h-.036)/h;body.position.y=(h-.036)/2;
 }
 rig.group.updateMatrixWorld(true);
}
export function expandedSweep(scene){const g=cyclorama(scene);g.scale.set(4,4,2);return g}
function boundsFor(objects){
 const b=new T.Box3();for(const o of objects){o.geometry.computeBoundingBox();b.union(o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld))}return b;
}
const VIEW={width:1080,height:1920};
export function refinedEssential(rig,frame){
 const shot=SHOTS.find(s=>frame>=s.first&&frame<=s.last)??SHOTS.at(-1);
 return shot.name==='lift-and-transfer-detail'?meshes([rig.joints.wrist,rig.payload]):essentialMeshes(rig,shot);
}
export function planRefinedDetail(rig,{midYaw=30,midPitch=-5,midAnchorY=.48}={}){
 const base=planDetail(rig),frames=[];
 // Endpoint shots: optical anchor shift isolates irrelevant far dock beyond canvas,
 // while essential selected geometry remains inside safe zone (verified below).
 for(let f=0;f<=60;f++)if(f<21||f>40){
 const p=base.frames[f],x=f<21?.20:-.20;frames[f]=Object.freeze({...p,opticalShiftNDC:Object.freeze([p.opticalShiftNDC[0]+x,p.opticalShiftNDC[1]])});
 }
 // True close-detail shot: wrist joint + held payload. Same physical geometry, no props hidden.
 const poses=[];
 for(let f=21;f<=40;f++){
  rig.seek(f/30);const b=boundsFor(refinedEssential(rig,f)),target=b.getCenter(new T.Vector3()).toArray();
  const p=planCamera({bounds:{min:b.min.toArray(),max:b.max.toArray()},target,viewport:VIEW,safeZone:[.08,.1,.92,.88],anchor:[.5,midAnchorY],fovY:38,near:.05,far:80,maxDistance:20,motion:{yaw:[midYaw,midYaw],pitch:[midPitch,midPitch],dolly:[1,1]},samples:2,allowFallback:false});
  if(p.status!=='PLANNED')throw new Error('refined detail camera rejected');poses.push({f,pose:poseAt(p,0)});
 }
 const distance=Math.max(...poses.map(x=>x.pose.distance));
 for(const {f,pose} of poses)frames[f]=Object.freeze({...pose,position:Object.freeze(pose.target.map((x,i)=>x-pose.forward[i]*distance)),distance,shot:'wrist-and-payload-detail',frame:f});
 return Object.freeze({frames:Object.freeze(frames),middleDistance:distance});
}
export function refinedCameraAt(camera,t,plan){if(!Number.isFinite(t))throw new RangeError('finite time required');const f=Math.max(0,Math.min(60,Math.round(t*30)));applyPlannedPose(camera,plan.frames[f]);return plan.frames[f]}
function projection(objects,cam){
 const v=new T.Vector3(),b={minX:Infinity,maxX:-Infinity,minY:Infinity,maxY:-Infinity};let clipped=0,unsafe=0,n=0;
 for(const o of objects){const a=o.geometry.attributes.position;for(let i=0;i<a.count;i++){
 v.fromBufferAttribute(a,i).applyMatrix4(o.matrixWorld).project(cam);n++;
 if(v.x< -1||v.x>1||v.y< -1||v.y>1||v.z< -1||v.z>1)clipped++;
 if(v.x<-.86||v.x>.86||v.y<-.78||v.y>.82||v.z< -1||v.z>1)unsafe++;
 b.minX=Math.min(b.minX,v.x);b.maxX=Math.max(b.maxX,v.x);b.minY=Math.min(b.minY,v.y);b.maxY=Math.max(b.maxY,v.y)
 }}
 return {...b,width:(b.maxX-b.minX)/2,height:(b.maxY-b.minY)/2,clipped,unsafe,n};
}
const fullyOffscreen=b=>b.maxX<=-1||b.minX>=1||b.maxY<=-1||b.minY>=1;
export function verifyRefinedDetail(rig,plan){
 const camera=new T.PerspectiveCamera(),records=[];let partialDockFrames=0,offscreenDockFrames=0;
 for(let f=0;f<=60;f++){
 rig.seek(f/30);refinedCameraAt(camera,f/30,plan);
 const hero=projection(refinedEssential(rig,f),camera),all=projection(meshes([rig.group]),camera);
 const checks={};const names=f<21?['destination']:f>40?['source']:['source','destination'];
 for(const name of names){const b=projection(dockMeshes(rig,DOCKS[name]),camera),off=fullyOffscreen(b),partial=!off&&b.clipped>0;checks[name]={offscreen:off,partial,...b};if(partial)partialDockFrames++;if(off)offscreenDockFrames++}
 records.push({frame:f,shot:plan.frames[f].shot,hero,all,docks:checks});
 }
 const summary=SHOTS.map(s=>{const r=records.filter(x=>x.frame>=s.first&&x.frame<=s.last);return {shot:s.name,frames:r.length,heroMeanWidth:r.reduce((n,x)=>n+x.hero.width,0)/r.length,heroMeanHeight:r.reduce((n,x)=>n+x.hero.height,0)/r.length,essentialClipped:r.reduce((n,x)=>n+x.hero.clipped,0),essentialUnsafe:r.reduce((n,x)=>n+x.hero.unsafe,0),allClipped:r.reduce((n,x)=>n+x.all.clipped,0),allVertices:r.reduce((n,x)=>n+x.all.n,0)}});
 return {pass:summary.every(s=>s.essentialClipped===0&&s.essentialUnsafe===0),partialDockFrames,offscreenDockFrames,summary,records};
}
