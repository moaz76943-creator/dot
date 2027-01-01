import assert from 'node:assert/strict';import test from 'node:test';
import {settings,state,bubbleSeeds,bubbleAt} from './state.mjs';
import {T} from '../src/studio.mjs';
import {createLiquidEffect} from './liquid.mjs';
test('preset budgets and input validation',()=>{assert.ok(settings({quality:'preview'}).bubbles<settings({quality:'balanced'}).bubbles);assert.ok(settings({quality:'detail'}).bubbles<=72);assert.throws(()=>settings({quality:'production-wild'}));assert.throws(()=>settings({effect:'unsupported'}));});
test('absolute deterministic traversal',()=>{const opts={quality:'balanced',seed:1},first=state(.73,opts);state(1.9,opts);assert.deepEqual(state(.73,opts),first);assert.deepEqual(bubbleSeeds(opts),bubbleSeeds(opts));assert.equal(state(-5).time,0);assert.equal(state(3).time,2);});
test('preset topology and seek idempotence',()=>{const scene=new T.Scene(),o=createLiquidEffect(scene,{quality:'preview',seed:11});assert.ok(o.geometryStats.surfaceVertices<=257);const a=o.seek(.4),matA=[...o.group.children.find(x=>x.isInstancedMesh).instanceMatrix.array];o.seek(1.9);assert.deepEqual(o.seek(.4),a);assert.deepEqual([...o.group.children.find(x=>x.isInstancedMesh).instanceMatrix.array],matA);o.dispose();assert.equal(scene.children.length,0);});
test('bubbles remain bounded',()=>{const seed=bubbleSeeds({seed:99});for(let i=0;i<61;i++)for(const b of seed){const s=state(i/30),v=bubbleAt(s,b);assert.ok(Math.hypot(v.position[0],v.position[2])<=.56+1e-8);assert.ok(v.position[1]-v.scale>=-1e-9);assert.ok(v.position[1]+v.scale<=s.height+1e-9);assert.ok(v.scale>=0);}});
