import {mkdir,writeFile} from 'node:fs/promises';
import {performance} from 'node:perf_hooks';import {resolve,join} from 'node:path';import {pathToFileURL} from 'node:url';
const [renderer,chrome,input,out]=process.argv.slice(2);if(!renderer||!chrome||!input||!out)throw new Error('usage: bench-stills <trusted render.js> <trusted chromium> <demo> <tmp out>');
const {openComposition}=await import(pathToFileURL(resolve(renderer)).href),results=[];
for(const quality of ['alpha','physical-half','physical-quarter']){
 const dir=resolve(out,quality);await mkdir(dir,{recursive:true});
 const a=performance.now();
 const ctx=await openComposition(resolve(input),{mode:'render',chrome:resolve(chrome),data:{quality},capture:'beginframe',scale:.5,width:1080,height:1920,fps:30});
 const initMs=performance.now()-a;
 try{
  const stats=await ctx.page.evaluate('window.DOT_GLASS_STATS');
  if(!stats||stats.transmissionScale!==({alpha:null,'physical-half':.5,'physical-quarter':.25}[quality]))throw new Error('incorrect material mode');
  const frames=[];
  for(const frame of [9,45]){const start=performance.now();await ctx.page.seek(frame/30);const seek=performance.now();const png=await ctx.page.capture('png');const end=performance.now();await writeFile(join(dir,'frame-'+frame+'.png'),png);frames.push({frame,seconds:frame/30,seekMs:+(seek-start).toFixed(3),captureMs:+(end-seek).toFixed(3),combinedMs:+(end-start).toFixed(3),bytes:png.length})}
  if(ctx.page.errors.length)throw new Error(JSON.stringify(ctx.page.errors));results.push({quality,initMs:+initMs.toFixed(3),stats,frames,pageErrors:ctx.page.errors});
 }finally{await ctx.page.close();await ctx.server.close()}
}
await writeFile(resolve(out,'measurements.json'),JSON.stringify({status:'PASS_STILLS_ONLY',resolution:[540,960],fps:30,framesPerMode:2,geometryCameraLighting:'identical except reference alpha reflection strips and optical material/scale',timing:'host performance.now wall clock',results},null,2)+'\n');console.log(JSON.stringify(results,null,2));
