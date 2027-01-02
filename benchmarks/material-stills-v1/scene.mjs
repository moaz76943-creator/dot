import * as T from './vendor/three.module.js';
export const W=1080,H=1920;
export const variants=Object.freeze({
 A:Object.freeze({rubber:{color:0x25303a,metalness:.12,roughness:.39},steel:{color:0x99aabb,metalness:.82,roughness:.29},cap:{color:0x23877a,metalness:.12,roughness:.32},exposure:1.1,hemi:1.45}),
 B:Object.freeze({rubber:{color:0x222426,metalness:0,roughness:.79,ior:1.46,envMapIntensity:.86},steel:{color:0xb0b4b6,metalness:1,roughness:.41,anisotropy:.58,anisotropyRotation:0,envMapIntensity:.95},cap:{color:0x346f69,metalness:0,roughness:.62,ior:1.5,clearcoat:0,envMapIntensity:.88},exposure:1.1,hemi:.68})
});
function lathe(points){return new T.LatheGeometry(points.map(([r,y])=>new T.Vector2(r,y)),96);}
export function objects(){
 const ring=lathe([[.32,.025],[.36,.005],[.52,.005],[.59,.028],[.62,.060],[.63,.105],[.61,.155],[.56,.189],[.38,.189],[.335,.167],[.31,.125],[.31,.060],[.32,.025]]);
 const steel=lathe([[0,.002],[.38,.002],[.42,.014],[.435,.039],[.435,.63],[.424,.66],[.402,.675],[0,.675]]);
 const cap=lathe([[0,.002],[.45,.002],[.49,.025],[.51,.071],[.51,.295],[.49,.343],[.46,.361],[.36,.367],[0,.367]]);
 return [{id:'rubber',g:ring,p:[-.19,0,1.10]},{id:'steel',g:steel,p:[.28,0,-.02]},{id:'cap',g:cap,p:[-.23,0,-1.35]}];
}
export function cameraPose(frame){if(!Number.isInteger(frame)||frame<0||frame>=60)throw Error('frame');const t=frame/59,angle=.08+(.18*t);return {p:[Math.sin(angle)*6.2,8.4,Math.cos(angle)*6.2],target:[0,.25,0],span:4.30};}
function mesh(s,g,m,p=[0,0,0]){const o=new T.Mesh(g,m);o.position.set(...p);s.add(o);return o;}
function environment(renderer,variant){
 const e=new T.Scene();e.background=new T.Color(variant==='A'?0x182538:0x46515a);
 const panels=variant==='A'?[
 [-3,3,3,4,2,0xfff0d7,1],[4,2,-3,2,5,0x8dc9ff,1],[0,5,0,5,2,0xffffff,1]
 ]:[[-3.5,2.8,3.1,1.7,4.5,0xfff3e8,2.6],[3.7,2.4,2.4,3.5,4,0xeaf4fc,1.25],[0,5,-1.2,4.7,1.6,0xffffff,2.2],[-3.0,1.7,-3.2,1.4,2.8,0xd6e8f3,1.25],[-.6,2,4.4,.8,3,0x131a21,1]];
 for(const [x,y,z,w,h,c,n] of panels){const m=new T.MeshBasicMaterial({color:c,toneMapped:false,side:T.DoubleSide});m.color.multiplyScalar(n);const o=mesh(e,new T.PlaneGeometry(w,h),m,[x,y,z]);o.lookAt(0,0,0);}
 const gen=new T.PMREMGenerator(renderer);const env=gen.fromScene(e,.08,.1,30,{size:128});gen.dispose();e.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});return env;
}
function brushedNormal(){const n=128,data=new Uint8Array(n*n*4);for(let x=0;x<n;x++){const a=(Math.sin(x*19.127+3.17)*43758.5453)%1;const slope=.13*(a<0?a+1:a)-.065;for(let y=0;y<n;y++){const k=(y*n+x)*4;data[k]=Math.round((.5+.5*slope)*255);data[k+1]=128;data[k+2]=Math.round((.5+.5*Math.sqrt(1-slope*slope))*255);data[k+3]=255;}}const tex=new T.DataTexture(data,n,n,T.RGBAFormat);tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.repeat.set(3,1);tex.magFilter=T.LinearFilter;tex.minFilter=T.LinearMipmapLinearFilter;tex.generateMipmaps=true;tex.needsUpdate=true;return tex;}
function material(kind,variant){const p=variants[variant][kind];const tex=kind==='steel'?{normalMap:brushedNormal(),normalScale:new T.Vector2(variant==='A'?.10:.23,variant==='A'?.10:.23)}:{};return variant==='B'?new T.MeshPhysicalMaterial({...p,...tex}):new T.MeshStandardMaterial({...p,...tex});}
function contactMaterial(alpha){return new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{amount:{value:alpha}},vertexShader:'varying vec2 uv0; void main(){uv0=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',fragmentShader:'varying vec2 uv0;uniform float amount;void main(){float r=length((uv0-.5)*2.0);float a=amount*exp(-4.0*r*r)*(1.0-smoothstep(.65,1.,r));gl_FragColor=vec4(.018,.022,.025,a);}'})}
export function mount(canvas,variant){
 if(!variants[variant])throw Error('variant');const v=variants[variant];const renderer=new T.WebGLRenderer({canvas,antialias:false,alpha:false,powerPreference:'low-power'});renderer.setPixelRatio(1);renderer.setSize(W,H,false);renderer.outputColorSpace=T.SRGBColorSpace;renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=v.exposure;renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
 const scene=new T.Scene();scene.background=new T.Color(0x4a5358);const env=environment(renderer,variant);scene.environment=env.texture;
 const hemi=new T.HemisphereLight(0xe8f4ff,0x42413e,v.hemi);scene.add(hemi);
 const lights=variant==='A'?[[0xffe7c3,2.5,-4,5,5],[0x7fb9ff,1.8,4,3,-4],[0xe4f5ff,1,-3,1,-4]]:[[0xffefe0,2.5,-4,5,5],[0xddeeff,.8,4,3,-4],[0xe9eff5,.85,-3,3,-4]];
 lights.forEach(([c,n,x,y,z],i)=>{const l=new T.DirectionalLight(c,n);l.position.set(x,y,z);scene.add(l);if(i===0){l.castShadow=true;l.shadow.mapSize.set(1024,1024);Object.assign(l.shadow.camera,{left:-2.7,right:2.7,top:2.7,bottom:-2.7});l.shadow.bias=-.00008;l.shadow.normalBias=.006;l.shadow.radius=3;}});
 const floor=mesh(scene,new T.PlaneGeometry(80,80),new T.MeshStandardMaterial({color:0x62676a,roughness:variant==='A'?.55:.86,metalness:0}));floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;
 const models=objects().map(({id,g,p})=>{const m=mesh(scene,g,material(id,variant),p);m.castShadow=true;m.receiveShadow=true;const d=mesh(scene,new T.PlaneGeometry(1.8,1.8),contactMaterial(variant==='A'?.11:.27),[p[0],.001,p[2]]);d.rotation.x=-Math.PI/2;return{id,m};});
 const cam=new T.OrthographicCamera(-1,1,1,-1,.05,60);
 function draw(frame){const {p,target,span}=cameraPose(frame);const half=span/2;Object.assign(cam,{left:-half*W/H,right:half*W/H,top:half,bottom:-half});cam.position.set(...p);cam.lookAt(...target);cam.updateProjectionMatrix();cam.updateMatrixWorld();const t0=performance.now();renderer.render(scene,cam);const drawMs=performance.now()-t0;const shapes=models.map(({id,m})=>{m.geometry.computeBoundingBox();const b=m.geometry.boundingBox;return{id,position:m.position.toArray(),min:b.min.toArray(),max:b.max.toArray(),verts:m.geometry.attributes.position.count}});return {frame,variant,drawMs,camera:{p,target,span},shapes,renderCalls:renderer.info.render.calls,triangles:renderer.info.render.triangles};}
 return{draw};
}
