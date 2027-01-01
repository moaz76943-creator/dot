import {T,studio,mesh} from '../src/studio.mjs';
export const SPECS=Object.freeze({width:2.65,thickness:.006,rollerRadius:.58,rollerZ:-.62,rollerY:.592,length:3.05,steps:72,across:24});
const clamp=x=>Math.min(1,Math.max(0,x));
export function foilPoint(side,u,v,t){
 if(![-1,1].includes(side)||![u,v,t].every(Number.isFinite)||Math.abs(u)>1||v<0||v>1)throw new RangeError('invalid foil point');
 t=clamp(t/2)*2;
 const s=SPECS,spread=side>0?.89:.75,len=side>0?s.length*.83:s.length;
 // Coherent two strips start at the nip, tangent to rollers, and diverge only downstream.
 const z=s.rollerZ+len*v;
 const y=side*(.008+spread*v*v);
 const w=.014*v*v*Math.sin(u*6.1+v*7.4-t*4.8)+.009*v*v*Math.sin(u*17.5+v*13-t*5.1);
 return [u*s.width/2,y+w,z];
}
export function foilRoughness(mode,inner){
 if(!['A','B'].includes(mode))throw new RangeError('unknown audition');
 return mode==='A'?.34:inner?.53:.145;
}
export function foilMaterials(mode){
 const metal=inner=>new T.MeshStandardMaterial({color:0xc7ccd1,metalness:1,roughness:foilRoughness(mode,inner),side:T.FrontSide,envMapIntensity:1});
 return [metal(false),metal(true),metal(false)];
}
export function ribbonGeometry(side){
 const s=SPECS,pts=(s.across+1)*(s.steps+1),g=new T.BufferGeometry();
 // Two explicit surface meshes plus thin perimeter. Both faces have distinct winding.
 const indices=[];const off=Array.from({length:pts},(_,i)=>i+pts);
 for(let i=0;i<s.steps;i++)for(let j=0;j<s.across;j++){
  const a=i*(s.across+1)+j,b=a+1,c=a+s.across+1,d=c+1;indices.push(a,c,b,b,c,d);
 }
 const front=indices.length;
 for(let k=0;k<front;k+=3)indices.push(off[indices[k]],off[indices[k+2]],off[indices[k+1]]);
 const inside=front;
 function wall(a,b){indices.push(a,b,off[a],b,off[b],off[a])}
 for(let i=0;i<s.steps;i++){const a=i*(s.across+1),b=a+s.across+1;wall(b,a);wall(a+s.across,b+s.across)}
 for(let j=0;j<s.across;j++){wall(j,j+1);const a=s.steps*(s.across+1)+j;wall(a+1,a)}
 g.setAttribute('position',new T.BufferAttribute(new Float32Array(pts*2*3),3));
 g.setIndex(indices);g.addGroup(0,front,side>0?0:1);g.addGroup(front,inside,side>0?1:0);g.addGroup(front+inside,indices.length-front-inside,2);
 updateRibbon(g,side,0);return g;
}
export function updateRibbon(g,side,t){
 const s=SPECS,attr=g.attributes.position,p=(s.across+1)*(s.steps+1);
 for(let i=0;i<=s.steps;i++)for(let j=0;j<=s.across;j++){
  const k=i*(s.across+1)+j,[x,y,z]=foilPoint(side,2*j/s.across-1,i/s.steps,t);
  attr.setXYZ(k,x,y+s.thickness/2,z);attr.setXYZ(k+p,x,y-s.thickness/2,z);
 }
 attr.needsUpdate=true;g.computeVertexNormals();g.computeBoundingSphere();
}
function foilRig(st){
 const env=new T.Scene();env.background=new T.Color(0x444b55);
 for(const q of [
  {p:[-3,4,4],wh:[1.05,6.1],c:0xffffff,energy:4.2},
  {p:[3.5,2,2],wh:[2.9,4.5],c:0xf2f7ff,energy:1.8},
  {p:[0,4,-3],wh:[5.5,1.2],c:0xffffff,energy:3.4},
  {p:[-2,0.5,5],wh:[.45,5],c:0x15191e,energy:.8},
  {p:[1.3,-2,4],wh:[3.0,2.1],c:0xffffff,energy:1.3}
 ]){const o=mesh(env,new T.PlaneGeometry(...q.wh),new T.MeshBasicMaterial({color:q.c,side:T.DoubleSide,toneMapped:false}),q.p);o.material.color.multiplyScalar(q.energy);o.lookAt(0,0,0)}
 const pm=new T.PMREMGenerator(st.renderer),prev=st.environment;st.environment=pm.fromScene(env,.025,.1,30,{size:128});st.scene.environment=st.environment.texture;prev.dispose();pm.dispose();env.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});
}
export function mountFoil(canvas,mode){
 const st=studio(canvas,{exposure:1.02});foilRig(st);const {scene,camera}=st;
 scene.background=new T.Color(0xe8edf0);const s=SPECS;
 // Smooth ordinary rollers, deliberately no sharp tools/edges or illustrative arrows.
 const rollerMat=new T.MeshStandardMaterial({color:0x8b969e,metalness:1,roughness:.3,envMapIntensity:.75});
 const capMat=new T.MeshStandardMaterial({color:0x72828d,metalness:.8,roughness:.42});
 const rollers=[];
 for(const side of [-1,1]){
  const o=mesh(scene,new T.CylinderGeometry(s.rollerRadius,s.rollerRadius,3.02,80,1),rollerMat,[0,side*s.rollerY,s.rollerZ]);o.rotation.z=Math.PI/2;rollers.push(o);
  for(const x of [-1.525,1.525]){const cap=mesh(scene,new T.CylinderGeometry(.45,.45,.04,64,1),capMat,[x,side*s.rollerY,s.rollerZ]);cap.rotation.z=Math.PI/2}
 }
 const mats=foilMaterials(mode),sheets=[-1,1].map(side=>({side,obj:mesh(scene,ribbonGeometry(side),mats)}));
 const render=t=>{
  const k=clamp(t/2);
  for(const q of sheets)updateRibbon(q.obj.geometry,q.side,t);
  for(let i=0;i<rollers.length;i++){rollers[i].rotation.set((i?1:-1)*t*.83,0,Math.PI/2,'ZYX')}
  camera.position.set(3.2-.55*k,2.8+.26*k,8.8-.4*k);camera.fov=40;camera.updateProjectionMatrix();camera.lookAt(0,.39,.56);st.render();
 };
 return {st,render,sheets,rollers,stats:{mode,geometry:SPECS,roughness:mats.map(m=>m.roughness),metalness:mats.map(m=>m.metalness),sameCamera:true,notManufacturingSimulation:true}};
}
