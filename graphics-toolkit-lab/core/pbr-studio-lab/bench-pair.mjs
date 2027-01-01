import {mkdir,writeFile} from 'node:fs/promises';import {performance} from 'node:perf_hooks';import {resolve,join} from 'node:path';import {pathToFileURL} from 'node:url';
const [renderer,chrome,baseInput,testInput,out]=process.argv.slice(2);if(!renderer||!chrome||!baseInput||!testInput||!out)throw new Error('usage: bench-pair <trusted render.js> <trusted chromium> <D demo> <E demo> <tmp out>');
const {openComposition}=await import(pathToFileURL(resolve(renderer)).href);await mkdir(resolve(out),{recursive:true});const results=[];
for(const [quality,input]of [['refined',baseInput],['pbr-studio',testInput]]){
 const a=performance.now(),ctx=await openComposition(resolve(input),{mode:'render',chrome:resolve(chrome),capture:'beginframe',scale:.5,width:1080,height:1920,fps:30});
 const initMs=performance.now()-a;
 try{
  const stats=await ctx.page.evaluate('window.DOT_SURFACE_STATS');if(stats?.mode!==quality||!stats.projection.pass)throw new Error('wrong candidate');
  const frame=59,start=performance.now();await ctx.page.seek(frame/30);const seek=performance.now();const png=await ctx.page.capture('png');const end=performance.now();
  await writeFile(join(resolve(out),quality+'-59.png'),png);
  if(ctx.page.errors.length)throw new Error(JSON.stringify(ctx.page.errors));
  results.push({mode:quality,initMs:+initMs.toFixed(3),stats,frame,seconds:frame/30,seekMs:+(seek-start).toFixed(3),captureMs:+(end-seek).toFixed(3),combinedMs:+(end-start).toFixed(3),bytes:png.length,pageErrors:ctx.page.errors});
 }finally{await ctx.page.close();await ctx.server.close()}
}
await writeFile(join(resolve(out),'measurements.json'),JSON.stringify({status:'PASS_STILLS_ONLY',resolution:[540,960],fps:30,cameraGeometry:'same D camera and mesh geometry, combined material and PMREM rig change',timing:'host monotonic wall, one cold capture per mode, no warm throughput claim',results},null,2)+'\n');console.log(JSON.stringify(results,null,2));
