// Original bounded CPU-side studio backdrop geometry. No assets, renderer or dependencies.
export function cycloramaGrid(width=40,front=10,curveStart=-2.6,radius=3,height=20,segments=32){
 const values=[width,front,curveStart,radius,height,segments];
 if(!values.every(Number.isFinite)||width<.5||width>100||front<=curveStart||Math.abs(front)>100||Math.abs(curveStart)>100||radius<.1||radius>20||height<=radius||height>100||!Number.isInteger(segments)||segments<8||segments>128)throw new RangeError('invalid backdrop geometry parameters');
 const p=[[front,0],[curveStart,0]];
 for(let j=1;j<=segments;j++){const a=j/segments*Math.PI/2;p.push([curveStart-radius*Math.sin(a),radius*(1-Math.cos(a))]);}
 p.push([curveStart-radius,height]);
 const positions=new Float32Array(p.length*6),indices=new Uint16Array((p.length-1)*6);
 for(let i=0;i<p.length;i++){
  const [z,y]=p[i];positions.set([-width/2,y,z,width/2,y,z],i*6);
  if(i){const a=(i-1)*2,b=i*2;indices.set([a,a+1,b,a+1,b+1,b],(i-1)*6);}
 }
 return {positions,indices,vertices:p.length*2,triangles:(p.length-1)*2};
}
