import {T,studio,mesh,roundedBox} from '../src/studio.mjs';
import {seededRandom} from '../src/timing.mjs';
export const W=Object.freeze({outerWidth:1.12,outerHeight:1.18,bottom:.72,frame:.072,glassThickness:.004,cavity:.016,farOuter:.006,farInner:.010,nearInner:.026,nearOuter:.030});
const innerX=W.outerWidth/2-W.frame,innerMinY=W.bottom+W.frame,innerMaxY=W.bottom+W.outerHeight-W.frame;
export function dropletLayout(seed=5094,n=620){
 if(!Number.isInteger(seed)||!Number.isInteger(n)||n<10||n>900)throw new RangeError('bounded droplet layout');const rand=seededRandom(seed),out=[];
 for(let i=0;i<n;i++){const x=-.475+.36*rand(),y=.803+.255*rand(),r=.0011+.0023*rand()**3,stretch=.9+.45*rand(),h=r*(.32+.18*rand());out.push(Object.freeze({x,y,r,stretch,h}))}
 return Object.freeze(out);
}
export function moistureSurface(mode){if(mode==='surface')return W.nearOuter;if(mode==='cavity')return W.farInner;throw new RangeError('invalid location')}
export function dropletPose(q,mode){const z=moistureSurface(mode);return {position:[q.x,q.y,z],scale:[q.r,q.stretch*q.r,q.h],extent:[q.x-q.r,q.x+q.r,q.y-q.r*q.stretch,q.y+q.r*q.stretch,z,z+q.h]}}
export function cameraPose(c,t){if(!Number.isFinite(t)||t<0||t>2)throw new RangeError('time');const k=t/2;c.position.set(-.18+.10*k,1.075+.015*k,.475-.025*k);c.fov=40;c.updateProjectionMatrix();c.lookAt(-.405,.925,.024);c.updateMatrixWorld();}
function frameGeometry(scene){
 const ivory=new T.MeshStandardMaterial({color:0xe4e0d7,roughness:.62,metalness:0}),wall=new T.MeshStandardMaterial({color:0xcfc9be,roughness:.93,metalness:0}),seal=new T.MeshStandardMaterial({color:0x3d4648,roughness:.78,metalness:0}),alum=new T.MeshStandardMaterial({color:0x88949a,roughness:.48,metalness:1});
 const box=(w,h,d,r,p,m)=>mesh(scene,roundedBox(w,h,d,r),m,p);
 const ym=W.bottom+W.outerHeight/2;
 // Full rectangular sash and structural wall opening, sill, dark gasket and true spacer plane.
 const framing=[];
 for(const side of [-1,1]){framing.push(box(W.frame,W.outerHeight+.014,.105,.009,[side*(W.outerWidth-W.frame)/2,ym,.019],ivory));framing.push(box(W.outerWidth-2*W.frame,W.frame,.105,.009,[0,ym+side*(W.outerHeight-W.frame)/2,.019],ivory));}
 for(const side of [-1,1]){
  framing.push(box(.012,W.outerHeight-2*W.frame+.006,.027,.002,[side*innerX,ym,.018],seal));framing.push(box(2*innerX,.012,.027,.002,[0,ym+side*(W.outerHeight/2-W.frame),.018],seal));
  // Interior spacer band flush inside sealed cavity, behind gasket, no visible sharp cut edges.
  framing.push(box(.013,W.outerHeight-2*W.frame,.014,.002,[side*(innerX-.008),ym,.018],alum));framing.push(box(2*innerX-.02,.013,.014,.002,[0,ym+side*(W.outerHeight/2-W.frame-.008),.018],alum));
 }
 const sill=box(1.35,.052,.235,.012,[0,W.bottom-.019,.095],ivory);sill.name='interior-window-sill';framing.push(sill);
 for(const side of [-1,1])box(1.4,2.65,.20,.012,[side*(W.outerWidth/2+.7),1.325,-.02],wall);
 box(W.outerWidth,.70,.20,.01,[0,.35,-.02],wall);box(W.outerWidth,.7,.20,.01,[0,W.bottom+W.outerHeight+.35,-.02],wall);
 // Exterior structure beyond glass: large neutral wall with recessed grooves, not a flat hand-drawn diagram.
 const outside=new T.MeshStandardMaterial({color:0xb5bfc4,roughness:.85,metalness:0}),trim=new T.MeshStandardMaterial({color:0x87949a,roughness:.82,metalness:0});
 box(2.6,2.5,.12,.012,[0,1.2,-.63],outside);
 for(const x of [-.80,-.18,.44,1.06])box(.022,2.5,.028,.006,[x,1.2,-.552],trim);
 box(2.6,.12,.10,.012,[0,.66,-.51],trim);
 return framing;
}
function glassEnv(st){
 const env=new T.Scene();env.background=new T.Color(0xadb4b6);
 for(const [p,w,h,e,c] of [[[.7,1.8,2],.45,2.8,4.0,0xffffff],[[-1.6,1.3,1.0],1.2,2.0,1.8,0xf8f2e6],[[0,3.5,-1],3.2,1.6,2.2,0xe8f5ff],[[1,1,-3],1.8,2.4,1.3,0xc3d4dd]]){
  const o=mesh(env,new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color:c,side:T.DoubleSide,toneMapped:false}),p);o.material.color.multiplyScalar(e);o.lookAt(0,1.2,0);
 }
 const pm=new T.PMREMGenerator(st.renderer),previous=st.environment;st.environment=pm.fromScene(env,.055,.1,30,{size:128});st.scene.environment=st.environment.texture;previous.dispose();pm.dispose();env.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});
}
export function panes(scene){
 // Cheap visually transparent pane material; alpha reflection approximation, not optical refraction.
 const mat=new T.MeshPhysicalMaterial({color:0xd8e6e6,metalness:0,ior:1.5,roughness:.11,transparent:true,opacity:.12,depthWrite:false,side:T.FrontSide,envMapIntensity:1.45,transmission:0});
 const objects=[];
 for(const [name,z,order] of [['far',W.farInner,4],['near',W.nearOuter,6]]){const o=mesh(scene,new T.PlaneGeometry(2*innerX,W.outerHeight-2*W.frame),mat,[0,(innerMinY+innerMaxY)/2,z]);o.renderOrder=order;o.name=name+'-pane-alpha';objects.push(o)}return objects;
}
export function mountWindow(canvas,mode){
 const st=studio(canvas,{exposure:.86}),{scene,camera}=st;glassEnv(st);scene.background=new T.Color(0xc1c7c7);frameGeometry(scene);const glass=panes(scene);
 // Half-sphere water droplet domes oriented into +z; independent seeded, actual surface location.
 const g=new T.SphereGeometry(1,12,8,0,Math.PI*2,0,Math.PI/2);g.rotateX(Math.PI/2);
 const material=new T.MeshPhysicalMaterial({color:0xb8d5de,metalness:0,ior:1.333,roughness:.09,transparent:true,opacity:.64,depthWrite:false,envMapIntensity:1.55,transmission:0});
 const layout=dropletLayout(),drops=new T.InstancedMesh(g,material,layout.length),dummy=new T.Object3D();drops.name=mode+'-droplet-domes';drops.renderOrder=mode==='surface'?7:5;
 for(let i=0;i<layout.length;i++){const p=dropletPose(layout[i],mode);dummy.position.set(...p.position);dummy.scale.set(...p.scale);dummy.updateMatrix();drops.setMatrixAt(i,dummy.matrix)}drops.instanceMatrix.needsUpdate=true;drops.computeBoundingSphere();scene.add(drops);
 function render(t){cameraPose(camera,t);st.render()}
 return {st,render,glass,drops,stats:{mode,window:W,seed:5094,count:layout.length,contactPlane:moistureSurface(mode),glassProxy:'alpha specular single surface per pane; no refractive or thermal simulation',dropletGeometry:'instanced hemisphere, alpha specular, no transmission',renderOrder:[4,mode==='surface'?7:5,6]}};
}
export function projectedCenter(c,q,mode){return new T.Vector3(...dropletPose(q,mode).position).project(c);}
export function disparityPixels(c,q){const a=projectedCenter(c,q,'surface'),b=projectedCenter(c,q,'cavity');return Math.hypot((a.x-b.x)*540,(a.y-b.y)*960)}
