// Bounded synthetic grid benchmark, no renderer, image, user data, or filesystem reads.
import {performance} from 'node:perf_hooks';import assert from 'node:assert/strict';import {profile,compile,gridAxes} from './deform.mjs';
const p=profile({width:1600,height:1000,bands:[{y0:100,y1:420,endScale:.45,ripple:.04,phase:.4},{y0:420,y1:740,endScale:.38,ripple:-.05,phase:1},{y0:780,y1:940,endScale:.55,ripple:.03,phase:2}],rigid:[{y0:270,y1:315}],keyframes:[{time:0,progress:0},{time:1.2,progress:1},{time:2,progress:1}]});
const {xs,ys}=gridAxes(p,28,8),N=xs.length*ys.length*2,A=new Float64Array(N),B=new Float64Array(N);
function baseline(s,out){let k=0;for(const y of ys)for(const x of xs){const q=s.mapPoint(x,y);out[k++]=q[0];out[k++]=q[1];}}
let maxDiff=0,minArea=Infinity,minDet=Infinity,maxInverse=0;
for(let f=0;f<=60;f++){const s=compile(p,f/30);baseline(s,A);s.mapGrid(xs,ys,B);minDet=Math.min(minDet,s.minJacobianBound);for(let k=0;k<N;k++)maxDiff=Math.max(maxDiff,Math.abs(A[k]-B[k]));for(let j=0;j+1<ys.length;j++)for(let i=0;i+1<xs.length;i++){const idx=2*(j*xs.length+i),next=idx+2*xs.length;const dx=B[idx+2]-B[idx],dy0=B[next+1]-B[idx+1],dy1=B[next+3]-B[idx+3];minArea=Math.min(minArea,dx*dy0,dx*dy1);}for(const x of [0,700,1600])for(const y of [0,100,270,315,500,740,940,1000])maxInverse=Math.max(maxInverse,Math.abs(s.inverseY(x,s.mapPoint(x,y)[1])-y));}
assert.ok(maxDiff<1e-8&&minArea>0&&minDet>0&&maxInverse<1e-8);
const timing=(fn,out)=>{const start=performance.now();for(let f=0;f<=60;f++)fn(compile(p,f/30),out);return performance.now()-start;};
const batch=(s,out)=>s.mapGrid(xs,ys,out);timing(baseline,A);timing(batch,B); // warm-up, excluded
const direct=[],fast=[];
for(let i=0;i<6;i++){if(i%2===0){direct.push(timing(baseline,A));fast.push(timing(batch,B));}else{fast.push(timing(batch,B));direct.push(timing(baseline,A));}}
const median=a=>{const s=[...a].sort((x,y)=>x-y);return (s[2]+s[3])/2;};
const d=median(direct),g=median(fast);
console.log(JSON.stringify({scope:'SYNTHETIC_PURE_GEOMETRY_GRID_ONLY',width:p.width,height:p.height,x_count:xs.length,y_count:ys.length,vertices:xs.length*ys.length,triangles:2*(xs.length-1)*(ys.length-1),samples:61,repeats:6,
 max_coordinate_difference:maxDiff,min_signed_double_triangle_area:minArea,min_analytic_jacobian_bound:minDet,max_inverse_roundtrip_error:maxInverse,
 direct_point_mapping_ms:direct,batched_grid_mapping_ms:fast,direct_median_ms:d,batched_median_ms:g,observed_ratio:d/g,
 includes_profile_compile_per_frame:true,pure_geometry_only:true,texture_rendered:false,full_render_time_measured:false,production_ready:false},null,2));
