import {mkdir,copyFile,readFile,writeFile} from 'node:fs/promises';import {createHash} from 'node:crypto';
import {join,resolve,dirname} from 'node:path';import {pathToFileURL,fileURLToPath} from 'node:url';import {performance} from 'node:perf_hooks';
const here=dirname(fileURLToPath(import.meta.url)),lab=resolve(here,'../..');
const [renderer,chrome,output]=process.argv.slice(2);
if(!renderer||!chrome||!output||!resolve(output).startsWith('/tmp/'))throw new Error('trusted runtime paths + /tmp output required');
const out=resolve(output),stage=join(out,'stage');await mkdir(stage,{recursive:true});
const stagePaths=['core/src/studio.mjs','core/src/timing.mjs','core/glass-realism-lab/glass.mjs','core/material-surface-lab/products.mjs',
'core/material-surface-lab/surface.mjs','core/material-surface-lab/corrected-surface.mjs','core/material-surface-lab/refined-surface.mjs','core/material-surface-lab/framing.mjs',
'core/pbr-studio-lab/presets.mjs','core/camera-lab/camera.mjs','core/camera-visual-lab/adapter.mjs','core/composition-lab/composition.mjs',
'vendor/sources/three/build/three.module.js','vendor/sources/three/build/three.core.js'];
const hash=b=>createHash('sha256').update(b).digest('hex'),pinned=[];
for(const rel of stagePaths){const src=join(lab,rel),dest=join(stage,rel);await mkdir(dirname(dest),{recursive:true});await copyFile(src,dest);pinned.push({path:rel,sha256:hash(await readFile(src))})}
await copyFile(join(here,'pilot.mjs'),join(stage,'pilot.mjs'));
const raw=await readFile(join(lab,'pbr-studio-demo.html'),'utf8'),sourceHash=hash(raw);
if(sourceHash!=='f9151fae87fbccb3674493f97ae3ed512bd7d7aba8df26c425f454b6d048a1eb')throw new Error('E source changed; stop pilot');
function once(s,a,b){if(s.split(a).length!==2)throw new Error('E camera anchor mismatch');return s.replace(a,b)}
let generated=once(raw,"import {smoother} from './core/src/timing.mjs';","import {smoother} from './core/src/timing.mjs';import {makePilot} from './pilot.mjs';");
generated=once(generated,"const pbr=applyPBRPresets(st,scene.children.filter(o=>o.isMesh&&!before.has(o)));","const products=scene.children.filter(o=>o.isMesh&&!before.has(o));const pbr=applyPBRPresets(st,products);");
generated=once(generated,"function render(t){applyMaterialPose(camera,t,proof.plan);st.render()}","const pilot=makePilot(st,proof,products);function render(t){pilot.render(t)}");
await writeFile(join(stage,'demo.html'),generated);
const {openComposition}=await import(pathToFileURL(resolve(renderer)).href);
const t0=performance.now(),ctx=await openComposition(join(stage,'demo.html'),{mode:'render',chrome:resolve(chrome),capture:'beginframe',scale:.5,width:1080,height:1920,fps:30});
const initMs=performance.now()-t0,records=[];
try{
 for(const [frame,order] of [[5,['baseline','candidate']],[30,['candidate','baseline']],[59,['baseline','candidate']]]){
  for(const mode of order){
   const t=performance.now();await ctx.page.evaluate(`window.__pilotSet(${JSON.stringify(mode)},false)`);await ctx.page.seek(frame/30);
   const state=await ctx.page.evaluate('window.DOT_CAMERA_PILOT'),seekMs=performance.now()-t;
   if(state?.mode!==mode||state.mask||Math.abs(state.seconds-frame/30)>1e-8)throw new Error('pilot frame mismatch');
   const captureStart=performance.now(),png=await ctx.page.capture('png'),captureMs=performance.now()-captureStart;
   const name=mode+'-'+frame+'.png';await writeFile(join(out,name),png);
   await ctx.page.evaluate(`window.__pilotSet(${JSON.stringify(mode)},true)`);
   const mask=await ctx.page.capture('png');await writeFile(join(out,mode+'-'+frame+'-mask.png'),mask);
   await ctx.page.evaluate(`window.__pilotSet(${JSON.stringify(mode)},false)`);
   records.push({frame,mode,name,mask:mode+'-'+frame+'-mask.png',pngSha256:hash(png),maskSha256:hash(mask),seekMs,captureMs,combinedMs:seekMs+captureMs,state});
  }
 }
 if(ctx.page.errors.length)throw new Error(JSON.stringify(ctx.page.errors));
}finally{await ctx.page.close();await ctx.server.close()}
await writeFile(join(out,'capture.json'),JSON.stringify({status:'CAPTURED_STILLS_ONLY',sourceHash,stagedSourceHash:hash(generated),localSources:pinned,initMs,records},null,2)+'\n');
console.log('captured '+records.length+' regular stills and corresponding masks');
