import {T,mesh,material,ring,roundedBox} from '../src/studio.mjs';
import {SPEC,DOCKS,rigState} from './kinematics.mjs';
function pivot(parent,name,pos){const g=new T.Group();g.name=name;g.position.set(...pos);parent.add(g);return g}
export function makeMechanism(parent){
 const root=new T.Group();root.name='articulated-transfer-module';parent.add(root);
 const steel=new T.MeshPhysicalMaterial({color:0x9dabb4,metalness:1,roughness:.35});
 const dark=new T.MeshStandardMaterial({color:0x253440,metalness:.66,roughness:.44});
 const shell=new T.MeshPhysicalMaterial({color:0xd5d9ce,metalness:0,ior:1.5,roughness:.47});
 const accent=new T.MeshStandardMaterial({color:0x386c77,metalness:.23,roughness:.41});
 const rubber=material('rubber');
 const cyl=(g,r0,r1,h,m,p,n=48)=>mesh(g,new T.CylinderGeometry(r0,r1,h,n),m,p);
 cyl(root,.46,.48,.10,dark,[0,.05,0]);cyl(root,.41,.42,.13,steel,[0,.165,0]);
 const yaw=pivot(root,'baseYaw',[0,.23,0]);cyl(yaw,.34,.36,.10,dark,[0,.05,0]);
 mesh(yaw,roundedBox(.40,.20,.34,.035),accent,[0,.12,0]);
 const shoulder=pivot(yaw,'shoulder',[0,SPEC.shoulderY-.23,0]);
 function joint(g,radius,depth){
  const axis=cyl(g,radius,radius,depth,dark,[0,0,0],48);axis.rotation.x=Math.PI/2;
  for(const z of [-depth/2-.012,depth/2+.012]){
   const collar=mesh(g,ring(radius*.96,radius*.51,.045,48),steel,[0,0,z]);collar.rotation.x=Math.PI/2;
   const cap=cyl(g,radius*.43,radius*.43,.055,accent,[0,0,z],32);cap.rotation.x=Math.PI/2;
  }
 }
 function link(g,length,r){
  const beam=mesh(g,new T.CapsuleGeometry(r,length-2*r,8,24),shell,[length/2,0,0]);beam.rotation.z=-Math.PI/2;
  const rib=mesh(g,roundedBox(length*.62,.045,.040,.015),steel,[length/2,r*.68,r*.65]);
  return beam;
 }
 joint(shoulder,.205,.24);link(shoulder,SPEC.upper,.12);
 const elbow=pivot(shoulder,'elbow',[SPEC.upper,0,0]);joint(elbow,.165,.21);link(elbow,SPEC.fore,.103);
 const wrist=pivot(elbow,'wrist',[SPEC.fore,0,0]);joint(wrist,.105,.15);
 // Non-anthropomorphic vacuum lifter: axial motor stem and circular elastomer cup.
 cyl(wrist,.047,.049,.09,steel,[0,-.08,0]);cyl(wrist,.112,.135,.058,rubber,[0,-.151,0],48);
 const vacuumRing=mesh(wrist,ring(.125,.084,.014,48),accent,[0,-.177,0]);vacuumRing.rotation.x=0;
 const docks=[];
 for(const [kind,p]of Object.entries(DOCKS)){
  const h=p[1]-SPEC.payloadHeight/2;
  cyl(root,.29,.32,h,dark,[p[0],h/2,p[2]]);
  cyl(root,.28,.28,.036,steel,[p[0],h-.018,p[2]]);
  const border=mesh(root,ring(.263,.219,.018,48),accent,[p[0],h+.006,p[2]]);
  docks.push({kind,center:p});
 }
 const payload=cyl(root,.205,.205,SPEC.payloadHeight,steel,DOCKS.source);
 mesh(payload,ring(.17,.135,.02,48),accent,[0,SPEC.payloadHeight/2+.008,0]);
 function seek(t){
  const s=rigState(t);yaw.rotation.y=s.joints.baseYaw;shoulder.rotation.z=s.joints.shoulder;elbow.rotation.z=s.joints.elbow;wrist.rotation.z=s.joints.wrist;
  payload.position.set(...s.position);root.updateMatrixWorld(true);return s;
 }
 return {group:root,seek,joints:{baseYaw:yaw,shoulder,elbow,wrist},payload,docks};
}
