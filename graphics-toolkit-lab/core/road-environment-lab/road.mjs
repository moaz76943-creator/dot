import {T,mesh,instanced} from '../src/studio.mjs';
import {seededRandom} from '../src/timing.mjs';
const PRESETS=Object.freeze({
 day:Object.freeze({sky:0x8297a7,fogNear:12,fogFar:54,hemiSky:0xc9e4f8,hemiGround:0x8c806c,hemiIntensity:1.18,keyColor:0xffe4c3,keyIntensity:2.4,keyPosition:[-5,8,4],fillColor:0x9fc9f5,fillIntensity:.65}),
 night:Object.freeze({sky:0x18283c,fogNear:8,fogFar:35,hemiSky:0x829dc6,hemiGround:0x263039,hemiIntensity:.48,keyColor:0xffd295,keyIntensity:1.65,keyPosition:[-5,7,2],fillColor:0x6a9fe5,fillIntensity:.67})
});
const SIZES=[64,128,256];
function periodicNoise(rand,w,h){
 const grid=Float32Array.from({length:w*h},()=>rand());
 const get=(x,y)=>grid[((y%h+h)%h)*w+(x%w+w)%w],ease=t=>t*t*(3-2*t);
 return (u,v)=>{const x=u*w,y=v*h,i=Math.floor(x),j=Math.floor(y),fx=ease(x-i),fy=ease(y-j);
 const a=get(i,j)+(get(i+1,j)-get(i,j))*fx,b=get(i,j+1)+(get(i+1,j+1)-get(i,j+1))*fx;return a+(b-a)*fy};
}
export function generateRoadMaps({size=128,seed=792,kind='asphalt'}={}){
 if(!SIZES.includes(size)||!Number.isInteger(seed)||!['asphalt','paint'].includes(kind))throw new RangeError('bounded road map preset required');
 const rnd=seededRandom(seed),rndRough=seededRandom((seed+0x9e3779b9)>>>0);
 const low=periodicNoise(rnd,6,6),mid=periodicNoise(rnd,22,22),micro=periodicNoise(rnd,48,48),rough=periodicNoise(rndRough,29,29);
 const n=size*size,heights=new Float32Array(n),albedo=new Uint8Array(n*4),normal=new Uint8Array(n*4),roughness=new Uint8Array(n*4);
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){
 const u=x/size,v=y/size,i=y*size+x,j=i*4;
 const broad=low(u,v),m=mid(u,v),fine=micro(u,v);
 // Asphalt aggregate is low contrast and coherent, not single-pixel white noise.
 const h=.50*fine+.34*m+.16*broad;heights[i]=h;
 const a=Math.round(kind==='asphalt'?54+8*(broad-.5)+8*(m-.5)+13*(fine-.5):218+4*(broad-.5)+8*(fine-.5));
 const r=Math.round(kind==='asphalt'?237+12*(rough(u,v)-.5):231+8*(rough(u,v)-.5));
 albedo[j]=a;albedo[j+1]=kind==='asphalt'?a+1:a;albedo[j+2]=kind==='asphalt'?a+2:Math.max(0,a-4);albedo[j+3]=255;
 roughness[j]=roughness[j+1]=roughness[j+2]=r;roughness[j+3]=255;
 }
 const h=(x,y)=>heights[((y+size)%size)*size+(x+size)%size];
 for(let y=0;y<size;y++)for(let x=0;x<size;x++){
 const strength=kind==='asphalt'?.55:.19,nx=-strength*(h(x+1,y)-h(x-1,y)),ny=-strength*(h(x,y+1)-h(x,y-1)),len=Math.hypot(nx,ny,1),j=4*(y*size+x);
 normal[j]=Math.round((nx/len*.5+.5)*255);normal[j+1]=Math.round((ny/len*.5+.5)*255);normal[j+2]=Math.round((1/len*.5+.5)*255);normal[j+3]=255;
 }
 return {size,seed,kind,albedo,normal,roughness};
}
function texture(data,size,repeat,srgb=false){
 const t=new T.DataTexture(data,size,size,T.RGBAFormat);t.wrapS=t.wrapT=T.RepeatWrapping;t.repeat.set(...repeat);t.magFilter=T.LinearFilter;t.minFilter=T.LinearMipmapLinearFilter;t.generateMipmaps=true;if(srgb)t.colorSpace=T.SRGBColorSpace;t.needsUpdate=true;return t;
}
export function roadMaterial({kind='asphalt',mode='refined',seed=792,size=128,repeat=[4,8]}={}){
 if(!['baseline','refined'].includes(mode)||!['asphalt','paint'].includes(kind)||!Array.isArray(repeat)||repeat.length!==2||!repeat.every(x=>Number.isFinite(x)&&x>=.1&&x<=40))throw new RangeError('material/UV repeat budget');
 if(mode==='baseline')return {material:new T.MeshStandardMaterial({color:kind==='asphalt'?0x353638:0xdadad6,roughness:kind==='asphalt'?.94:.72,metalness:0}),meta:{kind,mode,size:0}};
 const a=generateRoadMaps({size,seed,kind}),map=texture(a.albedo,size,repeat,true),normalMap=texture(a.normal,size,repeat),roughnessMap=texture(a.roughness,size,repeat);
 const material=new T.MeshStandardMaterial({color:0xffffff,map,normalMap,roughnessMap,normalScale:new T.Vector2(kind==='asphalt'?.24:.10,kind==='asphalt'?.24:.10),roughness:kind==='asphalt'?.96:.78,metalness:0});
 return {material,meta:{kind,mode,size,seed,repeat,textureBytes:a.albedo.byteLength+a.normal.byteLength+a.roughness.byteLength},disposeMaps(){map.dispose();normalMap.dispose();roughnessMap.dispose()}};
}
// Bounded swept W-rib plate and instanced posts along local XZ path. Visual model only.
export function guardrail(parent,points,{segments=48,posts=12,height=.74}={}){
 if(!Array.isArray(points)||points.length<2||points.length>12||!points.every(p=>Array.isArray(p)&&p.length===2&&p.every(v=>Number.isFinite(v)&&Math.abs(v)<=200))||!Number.isInteger(segments)||segments<8||segments>96||!Number.isInteger(posts)||posts<2||posts>24||!Number.isFinite(height)||height<.3||height>1.5)throw new RangeError('guardrail budget');
 if(points.some((p,i)=>i&&Math.hypot(p[0]-points[i-1][0],p[1]-points[i-1][1])<.05))throw new RangeError('degenerate guardrail path');
 const curve=new T.CatmullRomCurve3(points.map(p=>new T.Vector3(p[0],height,p[1]))),profile=[[-.15,0],[-.10,.045],[-.04,0],[.04,.045],[.10,0],[.15,.025]],p=[],ix=[];
 for(let i=0;i<=segments;i++){
 const f=i/segments,c=curve.getPointAt(f),t=curve.getTangentAt(f),side=new T.Vector3(t.z,0,-t.x).normalize();
 for(const [y,z]of profile)p.push(c.x+side.x*z,c.y+y,c.z+side.z*z);
 if(i){const j=(i-1)*profile.length;for(let a=0;a<profile.length-1;a++){const q=j+a,r=q+profile.length;ix.push(q,q+1,r,q+1,r+1,r)}}
 }
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setIndex(ix);g.computeVertexNormals();
 const rail=mesh(parent,g,new T.MeshStandardMaterial({color:0xb0b8bb,metalness:.88,roughness:.42,side:T.DoubleSide}));
 const postMat=new T.MeshStandardMaterial({color:0x6f7c84,metalness:.65,roughness:.54});
 const transforms=Array.from({length:posts},(_,i)=>{const c=curve.getPointAt(i/(posts-1)),t=curve.getTangentAt(i/(posts-1));return {position:[c.x,height/2,c.z],rotation:[0,Math.atan2(t.x,t.z),0]}});
 const supports=instanced(parent,new T.BoxGeometry(.07,height,.11),postMat,transforms);
 return {rail,supports,stats:{vertices:g.attributes.position.count,triangles:g.index.count/3,posts}};
}
export function roadLighting(scene,{preset='day',replaceLights=false}={}){
 if(!Object.hasOwn(PRESETS,preset)||typeof replaceLights!=='boolean')throw new RangeError('unknown road lighting preset');
 const p=PRESETS[preset];
 if(replaceLights){const lights=[];scene.traverse(o=>{if(o.isLight)lights.push(o)});for(const l of lights)l.removeFromParent()}
 scene.background=new T.Color(p.sky);scene.fog=new T.Fog(p.sky,p.fogNear,p.fogFar);
 const h=new T.HemisphereLight(p.hemiSky,p.hemiGround,p.hemiIntensity);scene.add(h);
 for(const [c,i,x]of [[p.keyColor,p.keyIntensity,p.keyPosition],[p.fillColor,p.fillIntensity,[5,5,-5]]]){const l=new T.DirectionalLight(c,i);l.position.set(...x);scene.add(l)}
 return {preset,lights:3,fogNear:p.fogNear,fogFar:p.fogFar};
}
