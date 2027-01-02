// Data-only matched-still receipt check. No renderer, pixels, runtime probing or publishing.
export const recipe=Object.freeze({resolution:Object.freeze([540,960]),fps:30,frames:Object.freeze([0,15,45]),variants:Object.freeze(['A','B'])});
const own=(o,k)=>Object.hasOwn(o,k);
const dense=(a,n)=>Array.isArray(a)&&a.length===n&&Array.from({length:n},(_,i)=>own(a,i)).every(Boolean);
function plain(o,keys){if(!o||typeof o!=='object'||Object.getPrototypeOf(o)!==Object.prototype||Object.keys(o).length!==keys.length||!keys.every(k=>own(o,k)))throw Error('FIELDS');}
function integer(v,min,max){if(!Number.isSafeInteger(v)||v<min||v>max)throw Error('INTEGER');return v;}
function finite(v,min,max){if(typeof v!=='number'||!Number.isFinite(v)||v<min||v>max)throw Error('FINITE');return v;}
function vec(v){if(!dense(v,3))throw Error('VECTOR');return Array.from(v,n=>finite(n,-10000,10000));}
const hash=s=>{if(typeof s!=='string'||!/^[a-f0-9]{64}$/.test(s))throw Error('SHA256');return s};
function row(r,variant,frame){
 plain(r,['variant','frame','before','after','width','height','pngSha256','captureElapsedMs','sceneDrawElapsedMs','camera','geometry']);
 if(r.variant!==variant||r.frame!==frame||r.width!==540||r.height!==960)throw Error('SAMPLE');
 for(const state of [r.before,r.after]){plain(state,['ready','frame','revision']);if(state.ready!==true||state.frame!==frame)throw Error('STATE');integer(state.revision,1,1e9)}
 if(r.before.revision!==r.after.revision)throw Error('STATE_CHANGED');hash(r.pngSha256);finite(r.captureElapsedMs,.001,60000);if(r.sceneDrawElapsedMs!==null)finite(r.sceneDrawElapsedMs,.001,60000);
 plain(r.camera,['p','target','span']);const camera={p:vec(r.camera.p),target:vec(r.camera.target),span:finite(r.camera.span,.001,10000)};
 if(!dense(r.geometry,3))throw Error('GEOMETRY');
 const ids=['rubber','steel','cap'];const geometry=r.geometry.map((g,i)=>{plain(g,['id','position','min','max','verts']);if(g.id!==ids[i])throw Error('ID');let lo=vec(g.min),hi=vec(g.max);if(!lo.every((v,k)=>v<hi[k]))throw Error('BOUNDS');return{id:g.id,position:vec(g.position),min:lo,max:hi,verts:integer(g.verts,4,1000000)}});
 return{revision:r.after.revision,camera,geometry};
}
export function inspectReceipt(data){
 plain(data,['schema','sourceSha256','runtimeSha256','rows']);if(data.schema!=='material-still-receipt-v1')throw Error('SCHEMA');hash(data.sourceSha256);hash(data.runtimeSha256);
 if(!dense(data.rows,6))throw Error('ROWS');
 const matches=[];for(let v=0;v<2;v++){let old=0;for(let i=0;i<3;i++){const k=v*3+i,r=row(data.rows[k],recipe.variants[v],recipe.frames[i]);if(r.revision<=old)throw Error('REVISION_ORDER');old=r.revision;const state=JSON.stringify([r.camera,r.geometry]);if(v===0)matches.push(state);else if(matches[i]!==state)throw Error('MATCHED_GEOMETRY_CAMERA');}}
 return{status:'DECLARED_MATCHED_RECEIPT_UNVERIFIED',frames:6,pixelHashesVerified:false,sourceRuntimeVerified:false,actualVisualReviewVerified:false,productionReady:false};
}
