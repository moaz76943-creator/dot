import {mkdir,writeFile} from 'node:fs/promises';import {performance} from 'node:perf_hooks';import {resolve,join} from 'node:path';import {pathToFileURL} from 'node:url';
const [renderer,chrome,input,out]=process.argv.slice(2);if(!renderer||!chrome||!input||!out)throw new Error('usage: trusted render.js chrome C.html tmp-out');
const {openComposition}=await import(pathToFileURL(resolve(renderer)).href);await mkdir(resolve(out),{recursive:true});const start=performance.now(),ctx=await openComposition(resolve(input),{mode:'render',chrome:resolve(chrome),capture:'beginframe',scale:.5,width:1080,height:1920,fps:30}),init=performance.now()-start;
try{
 const stats=await ctx.page.evaluate('window.DOT_FOIL_STATS');if(stats.mode!=='C')throw new Error('wrong preset');
 const frame=45,a=performance.now();await ctx.page.seek(frame/30);const b=performance.now();const p=await ctx.page.capture('png'),e=performance.now();if(ctx.page.errors.length)throw new Error(JSON.stringify(ctx.page.errors));
 await writeFile(join(resolve(out),'C-45.png'),p);const m={status:'PASS_ONE_STILL_ONLY',resolution:[540,960],fps:30,frame,seconds:frame/30,stats,initMs:+init.toFixed(3),seekMs:+(b-a).toFixed(3),captureMs:+(e-b).toFixed(3),combinedMs:+(e-a).toFixed(3),bytes:p.length,pageErrors:ctx.page.errors,timing:'one cold sample, not throughput'};await writeFile(join(resolve(out),'measurements.json'),JSON.stringify(m,null,2)+'\n');console.log(JSON.stringify(m,null,2));
}finally{await ctx.page.close();await ctx.server.close()}
