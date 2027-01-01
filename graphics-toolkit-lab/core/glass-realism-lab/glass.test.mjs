import assert from 'node:assert/strict';import test from 'node:test';
import {T} from '../src/studio.mjs';
import {MODES,glassMaterial,vesselGeometry,mountGlass} from './glass.mjs';
test('glass modes retain nonmetal physical optical settings',()=>{assert.equal(glassMaterial('alpha').transparent,true);for(const q of MODES.slice(1)){const m=glassMaterial(q);assert.equal(m.transmission,.96);assert.equal(m.metalness,0);assert.equal(m.ior,1.47);assert.equal(m.thickness,.14)}assert.throws(()=>glassMaterial('unknown'))});
test('bounded finite closed profile and identical geometry modes',()=>{const a=vesselGeometry();assert.ok(a.attributes.position.array.every(Number.isFinite));assert.ok(a.index.count<12000);assert.throws(()=>vesselGeometry(768));const b=vesselGeometry();assert.deepEqual(a.index.array,b.index.array);assert.deepEqual(a.attributes.position.array,b.attributes.position.array)});
test('explicit CPU transmission render scale',()=>{for(const [mode,scale] of [['alpha',null],['physical-half',.5],['physical-quarter',.25]]){const scene=new T.Scene(),r={};const g=mountGlass({scene,renderer:r},mode);assert.equal(g.stats.transmissionScale,scale);assert.ok(g.stats.triangles>0)}});
