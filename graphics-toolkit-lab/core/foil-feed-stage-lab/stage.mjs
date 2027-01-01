import {T,mesh,roundedBox,ring} from '../src/studio.mjs';
import {softContact} from '../material-surface-lab/products.mjs';
import {FEED,mountFeed,updateFeed,rollerPose,locate} from '../foil-feed-lab/feed.mjs';
export const FRAME=Object.freeze({end:1.525,center:1.80,shaftRadius:.13,baseBottom:-1.56,baseTop:-1.36,baseWidth:4.02,baseDepth:2.65});
export function stageCamera(c,t){const k=t/FEED.duration;c.position.set(5.20-.28*k,4.20+.10*k,8.35-.25*k);c.fov=50;c.updateProjectionMatrix();c.lookAt(0,-.85,.04);c.updateMatrixWorld();}
export function buildFrame(){
 const f=FRAME,g=new T.Group(),support=new T.MeshStandardMaterial({color:0x344b58,metalness:.3,roughness:.48}),steel=new T.MeshStandardMaterial({color:0x89949d,metalness:1,roughness:.32}),bronze=new T.MeshStandardMaterial({color:0xa4a9ac,metalness:.9,roughness:.46});
 const box=(w,h,d,r,p,mat=support)=>mesh(g,roundedBox(w,h,d,r),mat,p);
 // Functional bed, machine end rails and bearing stanchions; no cosmetic pieces.
 const base=box(f.baseWidth,.20,f.baseDepth,.055,[0,-1.46,-.36]);base.name='grounded-base';
 for(const side of [-1,1]){
  const x=side*f.center;
  const column=box(.24,2.13,.32,.048,[x,-.295,-.53]);column.name='end-bearing-column';
  for(const s of [-1,1]){
   const y=s*(FEED.radius+FEED.gap/2);
   // Shaft spans the original end-cap edge to fixed bearing center, rather than disconnected disks.
   const shaft=mesh(g,new T.CylinderGeometry(f.shaftRadius,f.shaftRadius,.35,40,1),steel,[side*1.68,y,0]);shaft.rotation.z=Math.PI/2;shaft.name='roller-shaft';
   const arm=box(.24,.28,.60,.045,[x,y,-.29]);arm.name='bearing-arm';
   const housing=mesh(g,ring(.26,.14,.26,48),support,[x,y,0]);housing.rotation.z=Math.PI/2;housing.name='bearing-housing';
   const bushing=mesh(g,ring(.14,.132,.264,48),bronze,[x,y,0]);bushing.rotation.z=Math.PI/2;bushing.name='bearing-bushing';
  }
 }
 g.updateMatrixWorld(true);return g;
}
function reflectedStudio(st){
 const env=new T.Scene();env.background=new T.Color(0x6b737a);
 const add=(p,w,h,energy,color=0xffffff)=>{const o=mesh(env,new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color,side:T.DoubleSide,toneMapped:false}),p);o.material.color.multiplyScalar(energy);o.lookAt(0,0,0)};
 const sample=locate(1,2.95),[z,y]=sample.position,[tz,ty]=sample.tangent,n=new T.Vector3(0,tz,-ty),point=new T.Vector3(0,y,z);
 const view=new T.Vector3(5.0,4.27,8.17).sub(point).normalize(),reflection=n.clone().multiplyScalar(2*n.dot(view)).sub(view).normalize();
 add(point.clone().addScaledVector(reflection,5).toArray(),4.5,1.5,3.7);add([-3.5,3.8,2.8],2.4,5,2.1);add([2.8,3,-3.5],4,2,1.8);add([0,5,0],5,2.5,1.45);add([0,-2,3],3,2,1.55);
 const previous=st.environment,pm=new T.PMREMGenerator(st.renderer);st.environment=pm.fromScene(env,.045,.1,30,{size:128});st.scene.environment=st.environment.texture;previous.dispose();pm.dispose();env.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});return reflection.toArray();
}
export function mountStage(canvas){
 const d=mountFeed(canvas),{st,rollers,sheets}=d,frame=buildFrame();st.scene.add(frame);
 const reflectionDirection=reflectedStudio(st);
 // A neutral studio floor plus broad, physically attached soft contact shadow. Deliberately
 // avoid texture logos, fake luminous bands, floating decorations and GPU dynamic shadow passes.
 const floor=mesh(st.scene,new T.PlaneGeometry(32,32),new T.MeshStandardMaterial({color:0xc0c8cd,metalness:0,roughness:.83}),[0,FRAME.baseBottom-.004,0]);floor.rotation.x=-Math.PI/2;
 st.scene.background=new T.Color(0xdce5ea);st.scene.fog=new T.Fog(0xdce5ea,14,31);
 const contact=softContact(st.scene,0,-.36,5.1,3.5);contact.position.y=FRAME.baseBottom-.001;
 function render(t){for(let i=0;i<2;i++){rollers[i].quaternion.copy(rollerPose(i,t));updateFeed(sheets[i].obj.geometry,sheets[i].side,t)}stageCamera(st.camera,t);st.render()}
 return {...d,render,frame,stats:{...d.stats,mode:'feed-E',reflectionDirection,unchangedFeed:true,frame:{...FRAME,meshCount:frame.children.length},intent:'bearing supports with shafts grounded on an industrial bed and reflected studio'}};
}
