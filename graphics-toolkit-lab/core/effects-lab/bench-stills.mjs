import {mkdir,writeFile} from 'node:fs/promises';
import {performance} from 'node:perf_hooks';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';
const [rendererPath,chromePath,inputPath,outputDir]=process.argv.slice(2);
if(!rendererPath||!chromePath||!inputPath||!outputDir)throw new Error('usage: bench-stills.mjs <trusted render.js> <trusted chromium> <input.html> <output /tmp directory>');
const {openComposition}=await import(pathToFileURL(resolve(rendererPath)).href);
const results=[];
for(const quality of ['preview','balanced','detail']){
 const dir=resolve(outputDir,quality);await mkdir(dir,{recursive:true});
 const t=performance.now();
 const ctx=await openComposition(resolve(inputPath),{mode:'render',chrome:resolve(chromePath),data:{quality},capture:'beginframe',scale:.5,width:1080,height:1920,fps:30});
 const initMs=performance.now()-t;
 try{
  const stats=await ctx.page.evaluate('window.DOT_LIQUID_STATS');
  if(stats?.quality!==quality)throw new Error('preset not applied: '+JSON.stringify(stats));
  const frames=[];
  for(const frame of [5,26,51]){
   const sec=frame/30,a=performance.now();
   await ctx.page.seek(sec);
   const b=performance.now(),png=await ctx.page.capture('png'),c=performance.now();
   await writeFile(join(dir,'frame-'+frame+'.png'),png);
   frames.push({frame,sec,seekMs:+(b-a).toFixed(3),captureMs:+(c-b).toFixed(3),combinedMs:+(c-a).toFixed(3),bytes:png.length});
  }
  if(ctx.page.errors.length)throw new Error(JSON.stringify(ctx.page.errors));
  results.push({quality,initMs:+initMs.toFixed(3),stats,frames,pageErrors:ctx.page.errors});
 }finally{await ctx.page.close();await ctx.server.close()}
}
await writeFile(join(resolve(outputDir),'measurements.json'),JSON.stringify({status:'PASS',width:540,height:960,fps:30,capture:'beginframe',timing:'host monotonic wall clock; init includes browser and PMREM startup, page.seek and capture timings separate',results},null,2)+'\n');
console.log(JSON.stringify(results,null,2));
