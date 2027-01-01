import {mkdir,writeFile} from 'node:fs/promises';import {performance} from 'node:perf_hooks';import {resolve,join} from 'node:path';import {pathToFileURL} from 'node:url';
const [renderer,chrome,fixture,out]=process.argv.slice(2);if(!renderer||!chrome||!fixture||!out)throw new Error('usage: bench-neutral <trusted render.js> <trusted chromium> <prepared local fixture dir> <tmp out>');
const {openComposition}=await import(pathToFileURL(resolve(renderer)).href);await mkdir(resolve(out),{recursive:true});const a=performance.now();
const ctx=await openComposition(join(resolve(fixture),'neutral.html'),{mode:'render',chrome:resolve(chrome),capture:'beginframe',scale:.5,width:1080,height:1920,fps:30});const initMs=performance.now()-a;
try{
 const frame=45,start=performance.now();await ctx.page.seek(frame/30);const seek=performance.now();const png=await ctx.page.capture('png');const end=performance.now();
 await writeFile(join(resolve(out),'neutral-45.png'),png);if(ctx.page.errors.length)throw new Error(JSON.stringify(ctx.page.errors));
 const r={status:'PASS_ONE_STILL_ONLY',resolution:[540,960],fps:30,frame,seconds:frame/30,initMs:+initMs.toFixed(3),seekMs:+(seek-start).toFixed(3),captureMs:+(end-seek).toFixed(3),combinedMs:+(end-start).toFixed(3),bytes:png.length,pageErrors:ctx.page.errors,note:'one cold host monotonic sample, no warm/full render claim'};
 await writeFile(join(resolve(out),'measurements.json'),JSON.stringify(r,null,2)+'\n');console.log(JSON.stringify(r,null,2));
}finally{await ctx.page.close();await ctx.server.close()}
