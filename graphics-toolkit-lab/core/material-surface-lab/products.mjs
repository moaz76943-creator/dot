import {T,mesh,material} from '../src/studio.mjs';
import {createSurfaceMaterial} from './surface.mjs';
export function productGeometry(){
 const lathe=p=>new T.LatheGeometry(p.map(([r,y])=>new T.Vector2(r,y)),96);
 const bearing=lathe([[.31,.045],[.34,.022],[.36,.02],[.70,.02],[.737,.03],[.76,.06],[.765,.085],[.765,.42],[.76,.45],[.736,.48],[.70,.49],[.36,.49],[.34,.48],[.31,.45],[.31,.045]]);
 const cup=lathe([[0,.015],[.34,.015],[.41,.028],[.46,.065],[.49,.12],[.51,.25],[.55,.75],[.57,1.27],[.568,1.38],[.56,1.41],[.545,1.424],[.523,1.421],[.51,1.395],[.51,1.31],[.49,.78],[.45,.26],[.425,.16],[.38,.132],[0,.132]]);
 return {bearing,cup};
}
export function mountProducts(scene,mode){
 const steel=createSurfaceMaterial('steel',{mode,seed:616}),ceramic=createSurfaceMaterial('ceramic',{mode,seed:747}),g=productGeometry();
 const bearing=mesh(scene,g.bearing,steel.material,[-.72,0,.40]);
 const cup=mesh(scene,g.cup,ceramic.material,[.56,0,-.20]);
 return {bearing,cup,metadata:[steel.metadata,ceramic.metadata],geometry:{bearing:g.bearing.index.count/3,cup:g.cup.index.count/3}};
}
export function cyclorama(scene){
 const points=[[0,5],[0,-1.7],[.02,-2.0],[.07,-2.3],[.18,-2.6],[.36,-2.85],[.62,-3.08],[.94,-3.23],[1.4,-3.32],[2.2,-3.35],[5,-3.35]];
 const p=[],ix=[];
 for(let i=0;i<points.length;i++){const [y,z]=points[i];p.push(-9,y,z,9,y,z);if(i){const a=2*i-2,b=a+1,c=a+2,d=a+3;ix.push(a,b,c,b,d,c)}}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setIndex(ix);g.computeVertexNormals();
 return mesh(scene,g,material('black',{color:0x233745,metalness:0,roughness:.8,side:T.DoubleSide}));
}
export function softContact(scene,x,z,sx,sz){
 const m=new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{strength:{value:.47}},
 vertexShader:'varying vec2 p;void main(){p=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:'varying vec2 p;uniform float strength;void main(){float a=(1.-smoothstep(.3,1.,length((p-.5)*2.)))*strength;gl_FragColor=vec4(0.01,0.02,0.025,a);}'});
 const s=mesh(scene,new T.PlaneGeometry(sx,sz),m,[x,.004,z]);s.rotation.x=-Math.PI/2;return s;
}
