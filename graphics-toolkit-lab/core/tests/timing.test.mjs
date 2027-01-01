import assert from 'node:assert/strict';
import test from 'node:test';
import {clamp,smooth,smoother,spring,progress,evaluateTrack,seededRandom,frameTime} from '../src/timing.mjs';
import {roundedBox,ring,gear,material} from '../src/studio.mjs';
test('bounded deterministic easing endpoints',()=>{for(const f of [smooth,smoother,spring]){assert.equal(f(-1),0);assert.equal(f(2),1)}assert.equal(clamp(.5),.5);assert.equal(progress(.5,0,1),.5)});
test('key track absolute-time deterministic',()=>{const keys=[{at:0,value:[0,0]},{at:2,value:[2,4]}];const a=evaluateTrack(1,keys);evaluateTrack(1.8,keys);assert.deepEqual(a,[1,2]);assert.deepEqual(evaluateTrack(1,keys),a);assert.throws(()=>evaluateTrack(1,[...keys,{at:2,value:8}]))});
test('seeded deterministic and frame clock',()=>{const a=seededRandom(17),b=seededRandom(17);assert.deepEqual(Array.from({length:32},a),Array.from({length:32},b));assert.equal(frameTime(45,30),1.5);assert.throws(()=>frameTime(-1,30))});
test('centered bevel box fits requested dimensions',()=>{const g=roundedBox(2,1,.5,.07);g.computeBoundingBox();const b=g.boundingBox;for(const [a,v] of [[b.max.x,1],[b.max.y,.5],[b.max.z,.25]])assert.ok(Math.abs(a-v)<.025);assert.throws(()=>roundedBox(1,1,1,.5))});
test('gear geometry and ring finite, deterministic and parametric',()=>{function signature(g){const a=g.attributes.position.array;assert.ok(a.length>0&&a.every(Number.isFinite));return [...a.slice(0,90)]}assert.deepEqual(signature(gear()),signature(gear()));assert.notDeepEqual(signature(gear()),signature(gear({teeth:18})));signature(ring(1,.4,.2));assert.throws(()=>gear({teeth:3}));assert.throws(()=>ring(1,1,.2));assert.throws(()=>material('undefined'))});
