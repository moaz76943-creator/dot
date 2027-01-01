import {T,mesh,roundedBox,ring,material} from '../src/studio.mjs';
import {FLOW,flowState,strokePath} from './flow-state.mjs';
import {seekPath} from '../path-lab/path.mjs';
// The 2D precomputed path is mounted in a physically visible XY panel, in 3D.
class TrackCurve extends T.Curve{
 getPoint(t,target=new T.Vector3()){const p=seekPath(FLOW,t).position;return target.set(p[0],p[1],.255)}
}
export function makeFlowModule(parent,svgPath,{width=1080,height=1920}={}){
 const group=new T.Group();parent.add(group);
 mesh(group,roundedBox(2.85,3.22,.22,.075),material('black'),[0,0,-.13]);
 mesh(group,roundedBox(2.63,3.0,.08,.025),material('steel',{color:0x566773,metalness:.62,roughness:.39}),[0,0,.025]);
 const steel=material('steel',{color:0xa9bec7,metalness:.8,roughness:.26}),black=material('black',{color:0x243440,roughness:.44});
 // Fixed low-poly tube: supporting 3D conduit. Only the 2D vector reveal changes.
 mesh(group,new T.TubeGeometry(new TrackCurve(),64,.105,10,false),black);
 mesh(group,new T.TubeGeometry(new TrackCurve(),64,.065,8,false),material('teal',{color:0x477788,metalness:.22,roughness:.3}));
 const start=seekPath(FLOW,0),end=seekPath(FLOW,1),source=start.position,target=end.position;
 function device(p){
  const g=new T.Group();group.add(g);g.position.set(...p,.2);
  const base=mesh(g,new T.CylinderGeometry(.34,.35,.14,48),black);base.rotation.x=Math.PI/2;
  const bezel=mesh(g,ring(.33,.245,.08,48),steel,[0,0,.11]);bezel.rotation.x=Math.PI/2;
  const lens=new T.MeshStandardMaterial({color:0x1d5261,metalness:.2,roughness:.2,emissive:0x25d9ec,emissiveIntensity:.08});
  const led=mesh(g,new T.CylinderGeometry(.24,.24,.035,48),lens,[0,0,.12]);led.rotation.x=Math.PI/2;
  return {g,lens};
 }
 // Attach the path to each housing's side/port, not over a lens or rotor face.
 const a=device(source.map((v,i)=>v-start.tangent[i]*.30)),b=device(target.map((v,i)=>v+end.tangent[i]*.30));
 // Target indicator is a small impeller; rotation only starts when signal arrives.
 const rotor=new T.Group();b.g.add(rotor);rotor.position.z=.15;
 const rotorMat=material('steel',{color:0xa6b8bd,metalness:.55,roughness:.34});
 for(let i=0;i<5;i++){
  const angle=i*Math.PI*2/5,paddle=mesh(rotor,roundedBox(.075,.19,.035,.012),rotorMat,[Math.sin(angle)*.13,Math.cos(angle)*.13,.01]);paddle.rotation.z=-angle+.24;
 }
 const carrierMat=new T.MeshStandardMaterial({color:0xc8faff,emissive:0x62dfff,emissiveIntensity:2.2,metalness:.15,roughness:.22});
 const carrier=mesh(group,new T.SphereGeometry(.095,24,14),carrierMat,[source[0],source[1],.30]);
 const v=new T.Vector3();
 function seek(t,camera){
  const s=flowState(t);carrier.position.set(s.position[0],s.position[1],.30);
  carrier.visible=s.fraction>0&&s.fraction<1;
  a.lens.emissiveIntensity=1.25*(1-s.fraction)+.12;
  b.lens.emissiveIntensity=.08+2.1*s.activation;
  rotor.rotation.z=s.driveAngle;
  // Project exactly the same path LUT and endpoint used by the 3D carrier.
  group.updateMatrixWorld(true);camera.updateMatrixWorld(true);
  svgPath.setAttribute('d',strokePath(s,p=>{
   v.set(p[0],p[1],.325);group.localToWorld(v);v.project(camera);
   return [(v.x*.5+.5)*width,(-v.y*.5+.5)*height];
  }));
  // The stroke starts fully absent; later it ends at the carrier and remains lit.
  svgPath.style.opacity=s.fraction>0?'1':'0';
  return s;
 }
 return {group,seek,geometryStats:{rows:FLOW.rows.length,tubeSegments:64},dispose(){group.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});parent.remove(group)}};
}
