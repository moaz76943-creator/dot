import {T,mesh,roundedBox} from '../src/studio.mjs';
import {seededRandom} from '../src/timing.mjs';
import {W,dropletLayout,dropletPose,mountWindow,cameraPose} from '../window-lab/window.mjs';
export const PAD=Object.freeze({width:.086,height:.126,y:.921,z:W.nearOuter,startX:-.065,endX:-.437,duration:2,thickness:.007});
const p=PAD;
export function padAt(t){if(!Number.isFinite(t)||t<0||t>p.duration)throw new RangeError('time');const k=t/p.duration,smooth=k*k*(3-2*k),x=p.startX+(p.endX-p.startX)*smooth;return {x,y:p.y,z:p.z,left:x-p.width/2,right:x+p.width/2,bottom:p.y-p.height/2,top:p.y+p.height/2};}
export function sweptContact(t){const a=padAt(t),b=padAt(0);return {left:a.left,right:b.right,bottom:a.bottom,top:a.top};}
// Conservative mask: remove only when the whole projected droplet footprint was covered
// by the cumulative actual rectangular contact surface. Never erase inaccessible cavity.
export function wiped(q,mode,t){if(!['surface','cavity'].includes(mode))throw new RangeError('mode');const r=sweptContact(t);if(mode==='cavity')return false;return q.x-q.r>=r.left&&q.x+q.r<=r.right&&q.y-q.r*q.stretch>=r.bottom&&q.y+q.r*q.stretch<=r.top;}
export function visibleIndices(layout,mode,t){const out=[];for(let i=0;i<layout.length;i++)if(!wiped(layout[i],mode,t))out.push(i);return out;}
export function buildPad(){
 const g=new T.Group(),rand=seededRandom(4052),size=64,data=new Uint8Array(size*size*4);
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){const i=(y*size+x)*4,n=rand(),weave=((x%4===0)||(y%4===0))?.84:1,v=Math.round((205+22*n)*weave);data[i]=v;data[i+1]=v;data[i+2]=v;data[i+3]=255;}
 const tex=new T.DataTexture(data,size,size,T.RGBAFormat);tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.magFilter=T.LinearFilter;tex.minFilter=T.LinearMipmapLinearFilter;tex.generateMipmaps=true;tex.needsUpdate=true;
 const cloth=new T.MeshStandardMaterial({color:0x397f7b,roughness:.93,metalness:0,map:tex,bumpMap:tex,bumpScale:.00035}),edge=new T.MeshStandardMaterial({color:0x295e5b,roughness:.96,metalness:0});
 // Exact flat contact footprint: outer pad backside z==0, physical face touching pane.
 const contact=mesh(g,new T.BoxGeometry(p.width,p.height,.001),edge,[0,0,.0005]);contact.name='actual-contact-rectangle';
 const body=mesh(g,roundedBox(p.width,p.height,p.thickness-.001,.002),cloth,[0,0,.001+(p.thickness-.001)/2]);body.name='microfiber-cloth';
 return {g,contact,body};
}
function dropOpticalProxy(){
 // Alpha Fresnel-like rim and local specular spot. Explicitly not physical refraction,
 // no background texture distortion, no transmission pass. Dome normals account for per-instance nonuniform scale.
 return new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.FrontSide,
 vertexShader:'varying vec3 n; varying vec3 v; void main(){mat3 M=mat3(instanceMatrix);vec3 corrected=normal/vec3(dot(M[0],M[0]),dot(M[1],M[1]),dot(M[2],M[2]));vec4 p=modelViewMatrix*instanceMatrix*vec4(position,1.);n=normalize(normalMatrix*M*corrected);v=-p.xyz;gl_Position=projectionMatrix*p;}',
 fragmentShader:'varying vec3 n; varying vec3 v; void main(){vec3 N=normalize(n),V=normalize(v);float c=max(0.,dot(N,V)),rim=pow(1.-c,2.6);vec3 H=normalize(V+normalize(vec3(-.55,.72,.62)));float spec=pow(max(0.,dot(N,H)),55.);vec3 dark=vec3(.035,.07,.08);vec3 col=mix(dark,vec3(.92,.97,1.),smoothstep(.06,.75,spec));float alpha=clamp(.035+.37*rim+.76*spec,0.,.84);gl_FragColor=vec4(col,alpha);}' });
}
export function mountWipe(canvas,mode){
 const w=mountWindow(canvas,mode),{st,drops}=w,layout=dropletLayout(),dummy=new T.Object3D();
 // Actual distant exterior wall and mullions darkened, window frame/camera untouched.
 st.scene.traverse(o=>{const m=o.material;if(m?.color?.getHex){const hex=m.color.getHex();if(hex===0xb5bfc4)m.color.setHex(0x45565d);if(hex===0x87949a)m.color.setHex(0x2f4248);}});
 const old=drops.material;drops.material=dropOpticalProxy();old.dispose();const pad=buildPad();st.scene.add(pad.g);const state={mode,initial:layout.length,counts:[],contact:PAD,glassProxy:'unchanged alpha pane geometry; drops now Fresnel-like alpha/rim and localized specular proxy, not actual refraction'};
 function render(t){const indices=visibleIndices(layout,mode,t);drops.count=indices.length;for(let j=0;j<indices.length;j++){const q=dropletPose(layout[indices[j]],mode);dummy.position.set(...q.position);dummy.scale.set(...q.scale);dummy.updateMatrix();drops.setMatrixAt(j,dummy.matrix)}drops.instanceMatrix.needsUpdate=true;const a=padAt(t);pad.g.position.set(a.x,a.y,a.z);cameraPose(st.camera,t);st.render();state.remaining=indices.length;state.wiped=layout.length-indices.length;state.at=t;}
 return {...w,render,pad,stats:state};
}
