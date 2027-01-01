import {mkdir,writeFile} from 'node:fs/promises';import {performance} from 'node:perf_hooks';import {resolve,join} from 'node:path';import {pathToFileURL} from 'node:url';
const [renderer,chrome,fixture,out]=process.argv.slice(2);if(!renderer||!chrome||!fixture||!out)throw new Error('usage: bench-pair <trusted render.js> <trusted chromium> <prepared local fixture dir> <tmp out>');
const {openComposition}=await import(pathToFileURL(resolve(renderer)).href);await mkdir(resolve(out),{recursive:true});const results=[];
for(const [mode,file]of [['baseline','reveal.html'],['refined','refined.html']]){
 const a=performance.now(),ctx=await openComposition(join(resolve(fixture),file),{mode:'render',chrome:resolve(chrome),capture:'beginframe',scale:.5,width:1080,height:1920,fps:30});const initMs=performance.now()-a;
 try{
 const frame=45,start=performance.now();await ctx.page.seek(frame/30);const seek=performance.now();const png=await ctx.page.capture('png');const end=performance.now();
 await writeFile(join(resolve(out),mode+'-45.png'),png);if(ctx.page.errors.length)throw new Error(JSON.stringify(ctx.page.errors));
 results.push({mode,initMs:+initMs.toFixed(3),frame,seconds:frame/30,seekMs:+(seek-start).toFixed(3),captureMs:+(end-seek).toFixed(3),combinedMs:+(end-start).toFixed(3),bytes:png.length,pageErrors:ctx.page.errors});
 }finally{await ctx.page.close();await ctx.server.close()}
}
await writeFile(join(resolve(out),'measurements.json'),JSON.stringify({status:'PASS_STILLS_ONLY',resolution:[540,960],fps:30,timing:'one cold host monotonic still per mode, no warm/full throughput claim',results},null,2)+'\n');console.log(JSON.stringify(results,null,2));
