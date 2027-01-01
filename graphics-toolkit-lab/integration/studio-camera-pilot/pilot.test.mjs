import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {T} from '../../core/src/studio.mjs';
import {smoother} from '../../core/src/timing.mjs';
import {productGeometry} from '../../core/material-surface-lab/products.mjs';
import {materialCameraPlan} from '../../core/material-surface-lab/framing.mjs';
import {planComposition,compositionPoseAt} from '../../core/composition-lab/composition.mjs';
const read=p=>readFileSync(new URL(p,import.meta.url));
const sha=b=>createHash('sha256').update(b).digest('hex');
test('production E entrypoint remains byte-identical; candidate declares same bounds/lens/motion',()=>{
 assert.equal(sha(read('../../pbr-studio-demo.html')),'f9151fae87fbccb3674493f97ae3ed512bd7d7aba8df26c425f454b6d048a1eb');
 const g=productGeometry(),objects=[[g.bearing,[-.72,0,.4]],[g.cup,[.56,0,-.2]]].map(([geo,o])=>{
  geo.computeBoundingBox();const b=geo.boundingBox.clone().translate(new T.Vector3(...o));geo.dispose();return{bounds:{min:b.min.toArray(),max:b.max.toArray()}}
 });
 const baseline=materialCameraPlan(),c=baseline.config;
 const candidate=planComposition({camera:{bounds:c.bounds,target:[-.22,.25,.4],viewport:{width:c.width,height:c.height},safeZone:c.safe,
 fovY:c.fovY,near:c.near,far:c.far,maxDistance:c.maxDistance,minDistance:c.minDistance,motion:{yaw:c.yaw,pitch:c.pitch,dolly:c.dolly},samples:61},
 objects,minOccupancy:.12,minMarginPixels:6,focalAnchor:[.5,.47],maxFocalAnchorShift:.25});
 assert.equal(candidate.status,'PLANNED');assert.ok(candidate.plan.base<baseline.base);
 for(let i=0;i<=60;i++)assert.ok(compositionPoseAt(candidate,smoother(i/60)).safe);
 assert.equal(candidate.plan.config.fovY,c.fovY);assert.deepEqual(candidate.plan.config.yaw,c.yaw);
});
test('actual captured compact evidence hashes and pixel improvement records match',()=>{
 const d=JSON.parse(read('./evidence.json'));
 assert.equal(d.status,'PASS_CONTROLLED_THREE_STILL_COMPARISON_HOLD_PRODUCTION');
 assert.equal(d.records.length,6);
 assert.ok(d.relative.every(r=>r.relative_pixel_area_gain_percent>0));
 assert.ok(d.candidate_min_actual_margin_px_540>=3);
 for(const name of ['baseline-59-mask.png','candidate-59-mask.png','candidate-59.png']){
  const row=d.records.find(r=>name.startsWith(r.name.replace('.png',''))&&r.frame===59);
  const expected=name.endsWith('-mask.png')?row.mask_sha256:row.beauty_sha256;
  assert.equal(sha(read('./evidence/'+name)),expected);
 }
});
