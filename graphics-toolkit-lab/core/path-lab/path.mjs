// Original 2D cubic path math. No upstream imports or mutable global cache.
const LIMIT = Object.freeze({ segments: 128, samplesPerSegment: 1024, totalSamples: 65536, coordinateAbs: 1e9 });
const EPS = 32 * Number.EPSILON;
const finite = Number.isFinite;
const norm = Math.hypot;
const freeze = Object.freeze;
const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
const lerp = (a,b,t) => a + (b-a)*t;
const samePoint = (a,b) => a[0] === b[0] && a[1] === b[1];
const distance = (a,b) => norm(a[0]-b[0], a[1]-b[1]);

function point(input) {
  if (!Array.isArray(input) || input.length!==2 || !input.every(x=>finite(x)&&Math.abs(x)<=LIMIT.coordinateAbs)) throw new RangeError("finite bounded [x,y] required");
  // Normalize negative zero: equal geometry must have an equal canonical key.
  return freeze(input.map(x=>Object.is(x,-0)?0:x));
}
function validate(segments) {
  if (!Array.isArray(segments)||!segments.length||segments.length>LIMIT.segments) throw new RangeError("segment count outside limits");
  const result = segments.map(segment=>{
    if (!Array.isArray(segment)||segment.length!==4) throw new RangeError("cubic requires four points");
    return freeze(segment.map(point));
  });
  for (let i=1;i<result.length;i++) if (!samePoint(result[i-1][3],result[i][0])) throw new RangeError("discontinuous path");
  return freeze(result);
}
function value(segment,t) {
  const [a,b,c,d]=segment;
  return [0,1].map(k=>{
    const ab=lerp(a[k],b[k],t), bc=lerp(b[k],c[k],t), cd=lerp(c[k],d[k],t);
    return lerp(lerp(ab,bc,t),lerp(bc,cd,t),t);
  });
}
function derivative(segment,t) {
  const z=1-t;
  return [0,1].map(k=>3*(z*z*(segment[1][k]-segment[0][k])+2*z*t*(segment[2][k]-segment[1][k])+t*t*(segment[3][k]-segment[2][k])));
}
function roots(a,b,c) {
  const scale=Math.max(Math.abs(a),Math.abs(b),Math.abs(c));
  if (scale===0) return []; // derivative identically zero
  a/=scale;b/=scale;c/=scale;
  if (Math.abs(a)<=EPS) return Math.abs(b)<=EPS?[]:[-c/b];
  const disc=b*b-4*a*c;
  if (disc < -EPS) return [];
  const q=-.5*(b+(b>=0?1:-1)*Math.sqrt(Math.max(disc,0)));
  return q===0?[-b/(2*a)]:[q/a,c/q];
}
function segmentExtrema(segment,dim) {
  // Derivative coefficients in Bernstein differences; no unstable expansion of large translations.
  const d0=segment[1][dim]-segment[0][dim],d1=segment[2][dim]-segment[1][dim],d2=segment[3][dim]-segment[2][dim];
  const candidates=[0,1,...roots(d0-2*d1+d2,2*(d1-d0),d0).filter(x=>x>0&&x<1)];
  const values=candidates.map(t=>value(segment,t)[dim]);
  return [Math.min(...values),Math.max(...values)];
}
function boundsFor(segments) {
  const out={minX:Infinity,maxX:-Infinity,minY:Infinity,maxY:-Infinity};
  for(const segment of segments) {
    const [minX,maxX]=segmentExtrema(segment,0),[minY,maxY]=segmentExtrema(segment,1);
    out.minX=Math.min(out.minX,minX);out.maxX=Math.max(out.maxX,maxX);
    out.minY=Math.min(out.minY,minY);out.maxY=Math.max(out.maxY,maxY);
  }
  return freeze(out);
}
export function cubicBounds(segments) { return boundsFor(validate(segments)); }

export function preparePath(input,{samplesPerSegment=128}={}) {
  const segments=validate(input);
  if(!Number.isInteger(samplesPerSegment)||samplesPerSegment<4||samplesPerSegment>LIMIT.samplesPerSegment||
     segments.length*(samplesPerSegment+1)>LIMIT.totalSamples) throw new RangeError("sample budget exceeded");
  let length=0;
  const rows=[];
  for(let s=0;s<segments.length;s++) {
    let prev;
    for(let j=0;j<=samplesPerSegment;j++) {
      const t=j/samplesPerSegment,p=value(segments[s],t);
      if(j>0) length+=distance(prev,p);
      rows.push({seg:s,t,s:length,p:freeze(p)});
      prev=p;
    }
  }
  // Group adjacent equal-position rows. Store the nearest distinct neighbor per
  // side once so seeks at stationary points never scan the entire sample table.
  for(let first=0;first<rows.length;) {
    let last=first;
    while(last+1<rows.length&&samePoint(rows[first].p,rows[last+1].p)) last++;
    for(let i=first;i<=last;i++){rows[i].prev=first-1; rows[i].next=last+1<rows.length?last+1:-1; freeze(rows[i]);}
    first=last+1;
  }
  // The canonical key contains every control coordinate and all sampling parameters.
  // It is an exact string, not a lossy hash; consumers may use it for a bounded external store.
  const key=JSON.stringify({version:1,samplesPerSegment,segments});
  return freeze({key,segments,samplesPerSegment,length,bounds:boundsFor(segments),rows:freeze(rows)});
}
function unit(v) {
  const mag=norm(...v);
  return mag>0&&finite(mag)?[v[0]/mag,v[1]/mag]:null;
}
function difference(a,b){return [a[0]-b[0],a[1]-b[1]];}
function lowerBound(rows,target) {
  let lo=0,hi=rows.length-1;
  while(lo<hi){const middle=(lo+hi)>>1;if(rows[middle].s<target)lo=middle+1;else hi=middle;}
  return lo;
}
export function seekPath(path,fraction,{reverse=false}={}) {
  if(!finite(fraction)||typeof reverse!=="boolean"||!path?.rows?.length) throw new TypeError("valid path, fraction and direction required");
  const f=clamp(fraction,0,1), u=reverse?1-f:f, wanted=path.length*u;
  const rows=path.rows;
  let i,t,seg;
  if(u===0){ i=0;seg=0;t=0;}
  else if(u===1){ i=rows.length-1;seg=rows[i].seg;t=1;}
  else if(path.length===0){i=0;seg=0;t=0;}
  else {
    i=lowerBound(rows,wanted);
    const right=rows[i],left=rows[Math.max(0,i-1)];
    seg=right.seg;t=right.t;
    if(right.seg===left.seg&&right.s>left.s) t=lerp(left.t,right.t,clamp((wanted-left.s)/(right.s-left.s),0,1));
  }
  const p=value(path.segments[seg],t), d=derivative(path.segments[seg],t);
  // At zero-speed samples choose forward chord, then backward; entire
  // zero-length path uses a deterministic conventional positive x tangent.
  let tangent=unit(d);
  if(!tangent){
    const row=rows[i];
    if(row.next>=0) tangent=unit(difference(rows[row.next].p,p));
    if(!tangent&&row.prev>=0) tangent=unit(difference(p,rows[row.prev].p));
    if(!tangent)tangent=[1,0];
  }
  if(reverse)tangent=tangent.map(x=>x===0?0:-x);
  return freeze({position:freeze(p),tangent:freeze(tangent),segment:seg,t,distance:wanted,fraction:f,reverse});
}
export const pathLimits=LIMIT;
