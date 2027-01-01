import {mkdir,writeFile} from 'node:fs/promises';import {performance} from 'node:perf_hooks';import {resolve,join} from 'node:path';import {pathToFileURL} from 'node:url';
const [renderer,chrome,input,out]=process.argv.slice(2);if(!renderer||!chrome||!input||!out)throw new Error('usage: bench-refined <trusted render.js> <trusted chromium> <demo> <tmp out>');
const {openComposition}=await import(pathToFileURL(resolve(renderer)).href);await mkdir(resolve(out),{recursive:true});const a=performance.now();
const ctx=await openComposition(resolve(input),{mode:'render',chrome:resolve(chrome),capture:'beginframe',scale:.5,width:1080,height:1920,fps:30});
const initMs=performance.now()-a;
try{
 const stats=await ctx.page.evaluate('window.DOT_GLASS_STATS');if(stats?.variant!=='refined'||stats?.contained!==true)throw new Error('wrong candidate');
 const frames=[];
 for(const frame of [9,45]){const start=performance.now();await ctx.page.seek(frame/30);const seek=performance.now();const png=await ctx.page.capture('png');const end=performance.now();await writeFile(join(resolve(out),'frame-'+frame+'.png'),png);frames.push({frame,seconds:frame/30,seekMs:+(seek-start).toFixed(3),captureMs:+(end-seek).toFixed(3),combinedMs:+(end-start).toFixed(3),bytes:png.length})}
 if(ctx.page.errors.length)throw new Error(JSON.stringify(ctx.page.errors));
 const report={status:'PASS_STILLS_ONLY',resolution:[540,960],fps:30,initMs:+initMs.toFixed(3),stats,frames,pageErrors:ctx.page.errors,baseline:'prior B physical-half, same camera/lighting/geometry of glass; liquid geometry and optical glass parameters intentionally changed. Not repeated controlled timing.'};
 await writeFile(resolve(out,'measurements.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));
}finally{await ctx.page.close();await ctx.server.close()}
