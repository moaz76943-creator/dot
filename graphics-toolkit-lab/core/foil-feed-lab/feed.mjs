import {preparePath,seekPath} from '../path-lab/path.mjs';
import {T,studio,mesh} from '../src/studio.mjs';
import {foilMaterials,ribbonGeometry,SPECS} from '../foil-hero-lab/foil.mjs';
const radius=.58,gap=.016,half=.005,input=2.2,speed=.78,start=2.92,duration=2,thickness=SPECS.thickness;
export const FEED=Object.freeze({radius,gap,half,input,speed,start,duration,thickness,width:SPECS.width});
export const paths=Object.freeze([-1,1].map(side=>preparePath([
 [[-input,side*half],[-1.5,side*half],[-.7,side*half],[0,side*half]],
 [[0,side*half],[.78,side*half],[1.72,side*.34],[2.8,side*.93]]
],{samplesPerSegment:512})));
const base=new T.Quaternion().setFromAxisAngle(new T.Vector3(0,0,1),Math.PI/2),axis=new T.Vector3(0,1,0);
export function feedAt(t){if(!Number.isFinite(t)||t<0||t>duration)throw new RangeError('time out of shot');const travel=speed*t;return Object.freeze({time:t,travel,leading:start+travel,angle:travel/radius});}
export function rollerPose(i,t){if(![0,1].includes(i))throw new RangeError('roller index');const a=feedAt(t).angle;return base.clone().multiply(new T.Quaternion().setFromAxisAngle(axis,(i?1:-1)*a));}
export function locate(side,s){if(![-1,1].includes(side)||!Number.isFinite(s)||s<0||s>paths[(side+1)/2].length)throw new RangeError('material path coordinate');return seekPath(paths[(side+1)/2],s/paths[(side+1)/2].length)}
export function materialCoordinate(s,t){return s-feedAt(t).travel;}
export function landmark(side,birthCoordinate,t){const s=birthCoordinate+feedAt(t).travel;if(s<0||s>feedAt(t).leading)return null;return locate(side,s)}
export function surfacePoint(side,u,s,t,face){
 if(![-1,1].includes(face)||!Number.isFinite(u)||Math.abs(u)>1)throw new RangeError('invalid surface');
 const p=locate(side,s),[z,y]=p.position,[tz,ty]=p.tangent;
 // Actual Lagrangian texture phase: same named material coordinate travels by arc length.
 const m=materialCoordinate(s,t),after=Math.max(0,Math.min(1,(z-.45)/.80));
 const envelope=after*after,wrinkle=envelope*(.008*Math.sin(15*m+3.3*u)+.005*Math.sin(31*m-8*u));
 const normalOffset=face*thickness/2+wrinkle;
 return [u*SPECS.width/2,y+tz*normalOffset,z-ty*normalOffset];
}
export function updateFeed(g,side,t){
 const n=(SPECS.across+1)*(SPECS.steps+1),attr=g.attributes.position,leading=feedAt(t).leading;
 for(let i=0;i<=SPECS.steps;i++)for(let j=0;j<=SPECS.across;j++){
 const k=i*(SPECS.across+1)+j,u=2*j/SPECS.across-1,s=i/SPECS.steps*leading;
 attr.setXYZ(k,...surfacePoint(side,u,s,t,1));attr.setXYZ(k+n,...surfacePoint(side,u,s,t,-1));
 }
 attr.needsUpdate=true;g.computeVertexNormals();g.computeBoundingSphere();
}
export function feedCamera(c,t){const k=t/duration;c.position.set(3.95-.30*k,5.25+.1*k,9.85-.3*k);c.fov=42;c.updateProjectionMatrix();c.lookAt(0,.12,.32);c.updateMatrixWorld();}
function environment(st){
 const env=new T.Scene();env.background=new T.Color(0x64686f);
 const add=(p,w,h,energy,color=0xffffff)=>{const o=mesh(env,new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({color,side:T.DoubleSide,toneMapped:false}),p);o.material.color.multiplyScalar(energy);o.lookAt(0,0,0)};
 // Specular panel placed in predicted reflection direction of upper sheet near the peel, not a painted stripe.
 const p=locate(1,2.95),[z,y]=p.position,[tz,ty]=p.tangent,n=new T.Vector3(0,tz,-ty),point=new T.Vector3(0,y,z);
 const view=new T.Vector3(3.8,5.3,9.7).sub(point).normalize(),reflection=n.clone().multiplyScalar(2*n.dot(view)).sub(view).normalize();
 add(point.clone().addScaledVector(reflection,5).toArray(),4.5,1.45,4.0);
 add([-3.5,3.8,2.8],2.4,5,2.1);add([2.8,3,-3.5],4,2,1.8);add([0,5,0],5,2.5,1.45);add([0,-2,3],3,2,1.55);
 const pm=new T.PMREMGenerator(st.renderer),previous=st.environment;st.environment=pm.fromScene(env,.045,.1,30,{size:128});st.scene.environment=st.environment.texture;previous.dispose();pm.dispose();env.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});
 return reflection.toArray();
}
export function mountFeed(canvas){
 const st=studio(canvas,{exposure:1.01}),{scene,camera}=st;scene.background=new T.Color(0xe4e9ee);const reflectionDirection=environment(st);
 const rollerMat=new T.MeshStandardMaterial({color:0xafb7be,metalness:1,roughness:.32,envMapIntensity:1}),capMat=new T.MeshStandardMaterial({color:0x7c8b95,metalness:1,roughness:.42});
 const rollers=[],mats=foilMaterials('B'),sheets=[];
 for(const side of [-1,1]){
 const y=side*(radius+gap/2),o=mesh(scene,new T.CylinderGeometry(radius,radius,3.02,80,1),rollerMat,[0,y,0]);rollers.push(o);
 for(const x of [-1.525,1.525]){const cap=mesh(scene,new T.CylinderGeometry(.45,.45,.04,64,1),capMat,[x,y,0]);cap.rotation.z=Math.PI/2}
 const g=ribbonGeometry(side);sheets.push({side,obj:mesh(scene,g,mats)});
 }
 function render(t){for(let i=0;i<2;i++){rollers[i].quaternion.copy(rollerPose(i,t));updateFeed(sheets[i].obj.geometry,sheets[i].side,t)}feedCamera(camera,t);st.render()}
 return {st,render,sheets,rollers,stats:{mode:'feed-D',speed,leadingStart:start,leadingEnd:start+2*speed,input,arcLengths:paths.map(p=>p.length),rotationRadians:2*speed/radius,reflectionDirection,geometry:'continuous feed with advancing leading edge, separate peel paths and material-coherent surface creases',notManufacturingSimulation:true}};
}
