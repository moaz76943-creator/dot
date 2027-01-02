import * as T from '../../vendor/sources/three/build/three.module.js';
import {evaluateTrack} from './timing.mjs';
export {T};
const PALETTE={steel:{color:0x98aaba,metalness:.82,roughness:.29},brass:{color:0xe1b153,metalness:.65,roughness:.30},black:{color:0x172738,metalness:.18,roughness:.37},ceramic:{color:0xf2e6d5,metalness:.02,roughness:.36},teal:{color:0x23877a,metalness:.12,roughness:.32},rubber:{color:0x161d22,metalness:0,roughness:.76},glass:{color:0x90c3e0,metalness:.12,roughness:.13,transparent:true,opacity:.23,depthWrite:false}};
export function material(name,override={}){
 if(!(name in PALETTE))throw new Error('unknown material: '+name);
 return new T.MeshStandardMaterial({...PALETTE[name],...override});
}
export function studio(canvas,{width=1080,height=1920,exposure=1.1,environmentSize=128}={}){
 const renderer=new T.WebGLRenderer({canvas,antialias:false,alpha:false,powerPreference:'low-power'});
 renderer.setPixelRatio(Math.min(1,Math.max(.25,globalThis.devicePixelRatio||1)));renderer.setSize(width,height,false);
 renderer.outputColorSpace=T.SRGBColorSpace; renderer.toneMapping=T.ACESFilmicToneMapping; renderer.toneMappingExposure=exposure;
 const scene=new T.Scene();scene.background=new T.Color(0x152335);
 const camera=new T.PerspectiveCamera(37,width/height,.05,80);
 const ambient=new T.HemisphereLight(0xc3e1ff,0x302017,1.65);scene.add(ambient);
 for(const {color,intensity,position} of [
  {color:0xffe7c3,intensity:3.1,position:[-4,5,5]},
  {color:0x7fb9ff,intensity:2.2,position:[4,3,-4]},
  {color:0xe4f5ff,intensity:1.4,position:[-3,1,-4]}
 ]){const light=new T.DirectionalLight(color,intensity);light.position.set(...position);scene.add(light)}
 // Procedural environment: wide white, blue and warm studio strips. No texture download.
 const rg=new T.PMREMGenerator(renderer);
 const env=new T.Scene();env.background=new T.Color(0x182538);
 for(const [color,x,y,z,w,h] of [[0xfff0d7,-3,3,3,4,2],[0x8dc9ff,4,2,-3,2,5],[0xffffff,0,5,0,5,2]]){
  const box=new T.Mesh(new T.BoxGeometry(w,h,.1),new T.MeshBasicMaterial({color,toneMapped:false}));
  box.position.set(x,y,z);box.lookAt(0,0,0);env.add(box);
 }
 const environment=rg.fromScene(env,.1,.1,30,{size:environmentSize});scene.environment=environment.texture;rg.dispose();
 env.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});
 return {renderer,scene,camera,environment,render(){renderer.render(scene,camera)},dispose(){environment.dispose();renderer.dispose()}};
}
export function mesh(parent,geometry,mat,position=[0,0,0]){
 const m=new T.Mesh(geometry,mat);m.position.set(...position);parent.add(m);return m;
}
export function roundedBox(w,h,d,r=.05){
 if(![w,h,d,r].every(Number.isFinite)||Math.min(w,h,d)<=0||r<0||r>=Math.min(w,h,d)/2)throw new RangeError('invalid rounded box');
 if(r===0)return new T.BoxGeometry(w,h,d);
 // Bevelled rectangular profile; fixed complexity, centered bounding box.
 const x=w/2-r,y=h/2-r,s=new T.Shape();s.moveTo(-x,-y);s.lineTo(x,-y);s.lineTo(x,y);s.lineTo(-x,y);s.closePath();
 const g=new T.ExtrudeGeometry(s,{depth:d-2*r,bevelEnabled:true,bevelSize:r,bevelThickness:r,bevelSegments:3,steps:1,curveSegments:1});g.center();return g;
}
export function ring(radius,inner,height,segments=64){
 if(![radius,inner,height].every(Number.isFinite)||inner<=0||radius<=inner||height<=0)throw new RangeError('invalid ring');
 const pts=[[inner,-height/2],[radius,-height/2],[radius,height/2],[inner,height/2],[inner,-height/2]].map(p=>new T.Vector2(...p));
 return new T.LatheGeometry(pts,segments);
}
export function gear({radius=1,root=.8,bore=.3,thickness=.22,teeth=24}={}){
 if(![radius,root,bore,thickness].every(Number.isFinite)||bore<=0||root<=bore||radius<=root||thickness<=0||!Number.isInteger(teeth)||teeth<6||teeth>72)throw new RangeError('invalid gear');
 const s=new T.Shape();
 for(let i=0;i<teeth*4;i++){
  let a=i*Math.PI*2/(teeth*4),r=(i%4===1||i%4===2)?radius:root;
  if(i===0)s.moveTo(r*Math.cos(a),r*Math.sin(a));else s.lineTo(r*Math.cos(a),r*Math.sin(a));
 }
 s.closePath();const hole=new T.Path();hole.absarc(0,0,bore,0,2*Math.PI,true);s.holes.push(hole);
 const geo=new T.ExtrudeGeometry(s,{depth:thickness,bevelEnabled:true,bevelThickness:.018,bevelSize:.012,bevelSegments:2,curveSegments:24,steps:1});
 geo.center();return geo;
}
export function applyCamera(camera,t,track){
 const p=evaluateTrack(t,track.position),target=evaluateTrack(t,track.target);
 camera.position.set(...p);camera.lookAt(...target);
 if(track.fov){camera.fov=evaluateTrack(t,track.fov);camera.updateProjectionMatrix()}
}
export function instanced(parent,geometry,mat,transforms){
 const o=new T.InstancedMesh(geometry,mat,transforms.length);const dummy=new T.Object3D();
 for(let i=0;i<transforms.length;i++){
  const q=transforms[i];dummy.position.set(...q.position);dummy.rotation.set(...(q.rotation??[0,0,0]));dummy.scale.set(...(q.scale??[1,1,1]));dummy.updateMatrix();o.setMatrixAt(i,dummy.matrix);
 }
 o.instanceMatrix.needsUpdate=true;parent.add(o);return o;
}
