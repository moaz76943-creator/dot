// Original narrow adapter for trusted, absolute-frame scenes. No renderer launch.
import {performance} from 'node:perf_hooks';
import {types} from 'node:util';

const PROBE = '({ready:window.SCENE_READY===true,frame:window.DOT_CAPTURE_STATE?.frame??null,revision:window.DOT_CAPTURE_STATE?.revision??null})';
const issued = new WeakSet();
function tuple(raw) {
  if (!raw || typeof raw !== 'object' || types.isProxy(raw) ||
      ![Object.prototype,null].includes(Object.getPrototypeOf(raw))) throw Error('STATE_INVALID');
  const ds = Object.getOwnPropertyDescriptors(raw);
  if (Reflect.ownKeys(ds).length !== 3 || !['ready','frame','revision'].every(k=>Object.hasOwn(ds,k)&&Object.hasOwn(ds[k],'value'))) throw Error('STATE_INVALID');
  const {ready,frame,revision} = Object.fromEntries(Object.entries(ds).map(([k,d])=>[k,d.value]));
  if (typeof ready !== 'boolean') throw Error('STATE_INVALID');
  if (!ready && frame===null && revision===null) return Object.freeze({ready,frame,revision});
  if (!Number.isSafeInteger(frame)||frame<0||!Number.isSafeInteger(revision)||revision<0) throw Error('STATE_INVALID');
  return Object.freeze({ready,frame,revision});
}
const pause = ms=>new Promise(resolve=>setTimeout(resolve,ms));

/**
 * One guard per trusted Givemotion page. Caller must own exclusive use of page.
 * Scene publishes frame/revision after it has applied/rendered the requested state.
 * Output held in memory until after capture verification. No retry after failure.
 */
export function createCaptureGuard(page,{fps=30,totalFrames,timeoutMs=15000,pollMs=10}={}) {
  if (!page || typeof page!=='object' || issued.has(page) ||
      !['evaluate','seek','capture'].every(k=>typeof page[k]==='function')) throw Error('PAGE_INVALID_OR_ALREADY_OWNED');
  if (!Number.isSafeInteger(totalFrames)||totalFrames<1||totalFrames>1e7||fps!==30||
      !Number.isSafeInteger(timeoutMs)||timeoutMs<5||timeoutMs>60000||
      !Number.isSafeInteger(pollMs)||pollMs<1||pollMs>1000) throw Error('CONFIG_INVALID');
  issued.add(page);
  let busy=false, poisoned=false, lastRevision=-1;
  async function captureFrame(frame) {
    if (poisoned) throw Error('PAGE_POISONED_DISCARD');
    if (busy) { poisoned=true; throw Error('CONCURRENT_CAPTURE_DISCARD'); }
    if (!Number.isSafeInteger(frame)||frame<0||frame>=totalFrames) throw Error('FRAME_INVALID');
    busy=true;
    const deadline = performance.now()+timeoutMs;
    async function phase(name, fn) {
      const left=deadline-performance.now();
      if (left<=0) throw Error('TIMEOUT_'+name);
      let timer;
      try {
        const result=await Promise.race([
          Promise.resolve().then(fn),
          new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('TIMEOUT_'+name)),Math.ceil(left));})
        ]);
        if (performance.now()>deadline) throw Error('TIMEOUT_'+name);
        return result;
      } finally {clearTimeout(timer);}
    }
    const probe=name=>phase(name,()=>page.evaluate(PROBE,{timeoutMs:Math.max(1,Math.floor(deadline-performance.now()))})).then(tuple);
    function healthy() {
      if (poisoned) throw Error('PAGE_POISONED_DISCARD');
      if (page.errors?.length) throw Error('PAGE_ERRORS');
    }
    try {
      let initial=await probe('READY');
      while (!initial.ready) {
        await phase('READY',()=>pause(Math.min(pollMs,Math.max(1,deadline-performance.now()))));
        initial=await probe('READY');
      }
      healthy();
      if (initial.revision<lastRevision) throw Error('REVISION_RESET_DISCARD');
      await phase('SEEK',()=>page.seek(frame/fps));
      const before=await probe('BEFORE_CAPTURE');
      healthy();
      if (!before.ready||before.frame!==frame) throw Error('REQUESTED_FRAME_NOT_READY');
      if (before.revision<=Math.max(initial.revision,lastRevision)) throw Error('FRESH_COMMIT_MISSING');
      const buffer=await phase('CAPTURE',()=>page.capture('png'));
      const after=await probe('AFTER_CAPTURE');
      healthy();
      if (!after.ready||after.frame!==frame||after.revision!==before.revision) throw Error('CAPTURE_STATE_DRIFT');
      if (!Buffer.isBuffer(buffer)||!buffer.length) throw Error('CAPTURE_BYTES_INVALID');
      lastRevision=after.revision;
      return {buffer,receipt:Object.freeze({status:'STATE_CHECK_PASS',frame,fps,revision:after.revision})};
    }catch(e){poisoned=true;throw e;}
    finally{busy=false;}
  }
  return Object.freeze({captureFrame});
}
