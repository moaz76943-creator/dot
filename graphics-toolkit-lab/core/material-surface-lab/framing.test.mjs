import assert from 'node:assert/strict';import test from 'node:test';import {framingBounds,materialCameraPlan,verifyMaterialPlan} from './framing.mjs';
test('projection detects actual C clipping before rendering',()=>{const a=framingBounds({fov:48,targetX:-.08});assert.equal(a.pass,false);assert.ok(a.minX<-1)});
test('proposed FOV 56 target -.20 preserves 5% image safe margins across sampled 61 frames',()=>{const a=framingBounds({fov:56,targetX:-.2});assert.equal(a.pass,true);assert.ok(a.minX>=-.9&&a.maxX<=.9);assert.throws(()=>framingBounds({frames:1000}))});

test('shared planner actual product AABB and exact projected vertices pass safe zone',()=>{const plan=materialCameraPlan();assert.equal(plan.status,'PLANNED');const p=verifyMaterialPlan(plan);assert.equal(p.pass,true);assert.ok(p.worst.margin>=0);assert.ok(p.worst.frame>=0&&p.worst.frame<=60)});
