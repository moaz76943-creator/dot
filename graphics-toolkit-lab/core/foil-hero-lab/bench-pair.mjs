import {mkdir,writeFile} from 'node:fs/promises';import {performance} from 'node:perf_hooks';import {resolve,join} from 'node:path';import {pathToFileURL} from 'node:url';
const [renderer,chrome,a,b,out]=process.argv.slice(2);if(!renderer||!chrome||!a||!b||!out)throw new Error('usage: trusted render.js chrome A.html B.html tmp-out');
const {openComposition}=await import(pathToFileURL(resolve(renderer)).href);await mkdir(resolve(out),{recursive:true});const results=[];
for(const [mode,input]of [['A',a],['B',b]]){
 const start=performance.now(),ctx=await openComposition(resolve(input),{mode:'render',chrome:resolve(chrome),capture:'beginframe',scale:.5,width:1080,height:1920,fps:30}),init=performance.now()-start;
 try{
  const stats=await ctx.page.evaluate('window.DOT_FOIL_STATS');if(stats.mode!==mode)throw new Error('wrong preset');
  const frame=45,s=performance.now();await ctx.page.seek(frame/30);const seek=performance.now();const p=await ctx.page.capture('png'),end=performance.now();if(ctx.page.errors.length)throw new Error(JSON.stringify(ctx.page.errors));
  await writeFile(join(resolve(out),mode+'-45.png'),p);results.push({mode,stats,frame,seconds:frame/30,initMs:+init.toFixed(3),seekMs:+(seek-s).toFixed(3),captureMs:+(end-seek).toFixed(3),combinedMs:+(end-s).toFixed(3),bytes:p.length,pageErrors:ctx.page.errors});
 }finally{await ctx.page.close();await ctx.server.close()}
}
await writeFile(join(resolve(out),'measurements.json'),JSON.stringify({status:'PASS_TWO_STILLS_ONLY',resolution:[540,960],fps:30,timing:'host monotonic, cold captures, not throughput',results},null,2)+'\n');console.log(JSON.stringify(results,null,2));
