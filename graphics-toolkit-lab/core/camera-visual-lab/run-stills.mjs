import {mkdir,copyFile,writeFile} from 'node:fs/promises';
import {join,resolve,dirname} from 'node:path';import {pathToFileURL,fileURLToPath} from 'node:url';
import {performance} from 'node:perf_hooks';
const here=dirname(fileURLToPath(import.meta.url)),lab=resolve(here,'../..');
const [renderer,chrome,output]=process.argv.slice(2);
if(!renderer||!chrome||!output||!resolve(output).startsWith('/tmp/'))throw new Error('usage: run-stills.mjs <trusted render.js> <trusted Chromium> <output /tmp folder>');
const out=resolve(output),stage=join(out,'stage');await mkdir(join(stage,'three'),{recursive:true});
await copyFile(join(here,'demo.html'),join(stage,'demo.html'));await copyFile(join(here,'adapter.mjs'),join(stage,'adapter.mjs'));
await copyFile(join(lab,'core/camera-lab/camera.mjs'),join(stage,'camera.mjs'));
for(const f of ['three.module.js','three.core.js'])await copyFile(join(lab,'vendor/sources/three/build',f),join(stage,'three',f));
const {openComposition}=await import(pathToFileURL(resolve(renderer)).href),records=[];
for(const cameraMode of ['planned','fixed']){
 const a=performance.now(),ctx=await openComposition(join(stage,'demo.html'),{mode:'render',chrome:resolve(chrome),data:{cameraMode},capture:'beginframe',scale:.5,width:1080,height:1920,fps:30});
 const startupMs=performance.now()-a;
 try{
  for(const frame of [0,30,60]){
   await ctx.page.seek(frame/30);
   const stats=await ctx.page.evaluate('window.DOT_CAMERA_VISUAL');
   if(!stats||stats.mode!==cameraMode||Math.abs(stats.f-frame/60)>1e-8)throw new Error('frame identity mismatch');
   const png=await ctx.page.capture('png'),name=cameraMode+'-'+frame+'.png';
   await writeFile(join(out,name),png);
   records.push({frame,cameraMode,name,bytes:png.length,startupMs,stats});
  }
  if(ctx.page.errors.length)throw new Error(JSON.stringify(ctx.page.errors));
 }finally{await ctx.page.close();await ctx.server.close()}
}
await writeFile(join(out,'capture.json'),JSON.stringify({status:'CAPTURED_STILLS_ONLY',records},null,2)+'\n');
console.log('captured',records.length,'stills');
