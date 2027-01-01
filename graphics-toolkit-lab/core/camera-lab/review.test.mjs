import test from 'node:test';
import assert from 'node:assert/strict';
import {PerspectiveCamera, Vector3} from '../../vendor/sources/three/build/three.module.js';
import {planCamera, poseAt} from './camera.mjs';

const near = 0.25, far = 75;
const input = {
  bounds: {min:[-2,-1,-1.4], max:[3,1.6,2]},
  boundsEnd: {min:[1,-2,-1.6], max:[5,.8,1.3]},
  target: [.1,.2,.35], targetEnd: [3,-.4,.3],
  viewport: {width:1080,height:1920},
  safeZone:[.12,.14,.87,.81], anchor:[.36,.58],
  motion:{yaw:[-37,48],pitch:[-19,28],dolly:[1.12,.96]},
  fovY:48, near, far, samples:121, allowFallback:false
};
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-10,`${a} != ${b}`);

test('off-axis planner projects actual Three perspective matrix consistently',()=>{
  const plan=planCamera(input);
  assert.equal(plan.status,'PLANNED');
  // Include non-keyframe seeks. This is numerical projection only, not a render.
  for(const t of [0,.073,.314159,.5,.863,1]){
    const p=poseAt(plan,t);
    assert.ok(p.safe);
    const camera=new PerspectiveCamera(p.fovY,p.aspect,p.near,p.far);
    camera.position.fromArray(p.position);
    camera.up.fromArray(p.up);
    camera.lookAt(new Vector3(...p.target));
    camera.updateMatrixWorld(true);
    // Clip W is -camera Z, hence opposite sign in the projection-matrix Z column.
    camera.projectionMatrix.elements[8]=-p.opticalShiftNDC[0];
    camera.projectionMatrix.elements[9]=-p.opticalShiftNDC[1];
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
    const mix=(a,b)=>a.map((v,i)=>v+(b[i]-v)*t);
    const min=mix(input.bounds.min,input.boundsEnd.min);
    const max=mix(input.bounds.max,input.boundsEnd.max);
    for(let i=0;i<8;i++){
      const world=new Vector3(...min.map((v,k)=>(i&(1<<k))?max[k]:v));
      const ndc=world.clone().project(camera);
      close((ndc.x+1)/2,p.projectedCorners[i].x);
      close((1-ndc.y)/2,p.projectedCorners[i].y);
      close(-world.applyMatrix4(camera.matrixWorldInverse).z,p.projectedCorners[i].depth);
      assert.ok(ndc.z>=-1-1e-10&&ndc.z<=1+1e-10);
    }
  }
});

test('near/far conflict rejects near-plane-crossing candidate without fallback',()=>{
  const plan=planCamera({...input,near:3,far:3.5,allowFallback:false});
  assert.equal(plan.status,'REJECTED');
  assert.throws(()=>poseAt(plan,.5));
});
