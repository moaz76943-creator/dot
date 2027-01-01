import {T,mesh} from '../src/studio.mjs';
import {vesselGeometry} from './glass.mjs';
// The exact inner wall envelope of vesselGeometry over the liquid's range.
const WALL=Object.freeze([[.17,.35],[.175,.56],[.20,.62],[.25,.64],[.40,.65],[1.86,.65]].map(Object.freeze));
export const LIQUID_PROFILE=Object.freeze([[0,.181],[.35,.181],[.55,.187],[.608,.214],[.629,.26],[.638,.4],[.638,.74],[.638,.754],[.636,.759],[.631,.758],[.625,.751],[.611,.745],[.58,.741],[.49,.74],[.3,.74],[0,.74]].map(Object.freeze));
export function innerRadius(y){
 if(y<WALL[0][0]||y>WALL.at(-1)[0])throw new RangeError('outside supported inner envelope');
 for(let i=1;i<WALL.length;i++)if(y<=WALL[i][0]){const [a,r]=WALL[i-1],[b,s]=WALL[i];return r+(s-r)*(y-a)/(b-a)}
 return WALL.at(-1)[1];
}
export function containedProfile(profile=LIQUID_PROFILE,clearance=.01){
 return profile.every(([r,y])=>r>=0&&r<=innerRadius(y)-clearance+1e-9);
}
export function liquidGeometry(){
 if(!containedProfile())throw new Error('liquid profile penetrates glass');
 return new T.LatheGeometry(LIQUID_PROFILE.map(p=>new T.Vector2(...p)),72);
}
export function mountRefinedGlass(st){
 st.renderer.transmissionResolutionScale=.5;
 // Clearer nonmetal glass; no decorative strips, no extra clearcoat flares.
 const material=new T.MeshPhysicalMaterial({color:0xfcffff,metalness:0,roughness:.018,transmission:.985,thickness:.085,ior:1.47,attenuationDistance:4.5,attenuationColor:0xd9eeee,side:T.FrontSide,envMapIntensity:1.3});
 const glass=mesh(st.scene,vesselGeometry(),material,[0,.13,0]);glass.renderOrder=5;
 // An opaque reflective liquid proxy avoids unsupported nested screen-space transmission compositing.
 // The true meniscus geometry is contained, but water is not physically refractive in this demo.
 const water=new T.MeshPhysicalMaterial({color:0x8fc4c7,metalness:0,roughness:.08,ior:1.333,clearcoat:.2,clearcoatRoughness:.035});
 const liquid=mesh(st.scene,liquidGeometry(),water,[0,.13,0]);
 return {glass,liquid,stats:{variant:'refined',geometryVertices:glass.geometry.attributes.position.count,triangles:glass.geometry.index.count/3,liquidVertices:liquid.geometry.attributes.position.count,transmission:material.transmission,transmissionScale:.5,roughness:material.roughness,contained:true,waterModel:'opaque PBR proxy'}};
}
