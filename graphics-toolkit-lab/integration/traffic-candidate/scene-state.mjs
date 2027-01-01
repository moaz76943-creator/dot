// Original illustrative animation math, NOT a calibrated traffic model.
const F=Object.freeze;
export const SPEC=F({fps:30,totalFrames:900,simulationSeconds:9,count:9,frontStartX:4,spacing:2.5,bodyLength:1.65,
 bodyWidth:.75,bodyHeight:.58,wheelRadius:.17,baseSpeed:1.55,firstBrake:1.2,delay:.55,pulseSeconds:3.2,
 firstAmplitude:.45,amplitudeStep:.12,roadMinX:-22,roadMaxX:25});
const checked=(condition,message)=>{if(!condition)throw new RangeError(message)};
export const SHOTS=F([
 F({id:'traffic-hook',start:0,end:60,simFrom:2.4,simTo:4.4,camera:'locked',scale:'wide'}),
 F({id:'clear-road',start:60,end:210,simFrom:0,simTo:1.9,camera:'locked',scale:'wide'}),
 F({id:'delayed-reaction',start:210,end:330,simFrom:1.15,simTo:3.9,camera:'macro_push',scale:'close'}),
 F({id:'wave-reveal',start:330,end:495,simFrom:1.2,simTo:7,camera:'locked',scale:'wide'}),
 F({id:'moving-car',start:495,end:675,simFrom:2.5,simTo:8.5,camera:'tracked',scale:'close',focusCar:4}),
 F({id:'clear-ahead',start:675,end:900,simFrom:4.5,simTo:9,camera:'locked',scale:'wide'})
]);
function pulseIntegral(u,T){
 if(u<=0)return 0;if(u>=T)return T/2;
 return u/2-T*Math.sin(2*Math.PI*u/T)/(4*Math.PI);
}
export function sampleTraffic(time){
 checked(Number.isFinite(time)&&time>=0&&time<=SPEC.simulationSeconds,'simulation time outside illustrative window');
 const s=SPEC,cars=[];
 for(let index=0;index<s.count;index++){
  const amplitude=s.firstAmplitude+s.amplitudeStep*index,u=time-s.firstBrake-s.delay*index,T=s.pulseSeconds;
  const active=u>0&&u<T,v=s.baseSpeed-(active?amplitude*Math.sin(Math.PI*u/T)**2:0);
  const deceleration=active?Math.max(0,amplitude*(Math.PI/T)*Math.sin(2*Math.PI*u/T)):0;
  const x=s.frontStartX-index*s.spacing+s.baseSpeed*time-amplitude*pulseIntegral(u,T);
  // Only the deceleration half of the smooth pulse illuminates the actual rear lights.
  // No strobe, no red markers floating off the vehicles.
  const brakeLight=deceleration===0?0:Math.min(1,deceleration/(s.firstAmplitude*Math.PI/T));
  const wheelPhase=(x-(s.frontStartX-index*s.spacing))/s.wheelRadius;
  cars.push(F({index,x,velocity:v,deceleration,brakeLight,wheelPhase}));
 }
 let minGap=Infinity;
 for(let i=1;i<cars.length;i++)minGap=Math.min(minGap,cars[i-1].x-cars[i].x-s.bodyLength);
 return F({time,cars:F(cars),minGap});
}
export function stateAt(frame){
 checked(Number.isInteger(frame)&&frame>=0&&frame<SPEC.totalFrames,'invalid absolute frame');
 const shot=SHOTS.find(s=>frame>=s.start&&frame<s.end);
 const phase=(frame-shot.start)/(shot.end-shot.start-1);
 const simTime=shot.simFrom+(shot.simTo-shot.simFrom)*phase;
 return F({frame,seconds:frame/SPEC.fps,shot:shot.id,camera:shot.camera,scale:shot.scale,
  phase,traffic:sampleTraffic(simTime),focusCar:shot.focusCar??null});
}
export function peakDecelerationEvents(){
 return F(Array.from({length:SPEC.count},(_,index)=>{
  const time=SPEC.firstBrake+index*SPEC.delay+SPEC.pulseSeconds/4;
  const {x,velocity,deceleration}=sampleTraffic(time).cars[index];
  return F({index,time,x,velocity,deceleration});
 }));
}
