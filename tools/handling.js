// node handling.js : stick and pedal steps with the game's helicopter stabiliser (HeloControlsFilter) in the loop, Kiowa vs Chicane. Rotation only (as in a hover).
const s=require('./flightsim.js'),{cr}=0||{cr:(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]};const cl=(x,a,b)=>Math.min(b,Math.max(a,x)),dt=s.dt;
const I={kiowa:[5000,4200,1200],chicane:[53600,53600,10700]},hov={kiowa:.27,chicane:.13},arm={kiowa:6.31,chicane:8.5};const MAXR=[.8,1,1.2],Pf=[2,2,2],Df=[.03,.6,.03],K=.7;
function run(h,cmd,o={}){const p={...s.H[h],...o};const x=new s.Heli(p);let w=[0,0,0],comp=[0,0,0],prev=[0,0,0],log=[];const A=s.Rx(0);const n=8/dt;
 for(let i=0;i<n;i++){const t=i*dt,on=t>4?1:0,raw=cmd.map(c=>c*on);const want=[raw[0]*MAXR[0],raw[1]*MAXR[1],-raw[2]*MAXR[2]];const e=w.map((v,k)=>v-want[k]);const a=e.map((v,k)=>(v-prev[k])/dt);prev=e;
  comp=comp.map((c,k)=>cl(c-(e[k]*Pf[k]+a[k]*Df[k])*dt,-1,1));const inp=[cl(-e[0]*K+comp[0],-1,1),cl(-e[1]*K+comp[1],-1,1),-cl(-e[2]*K+comp[2],-1,1)];
  const r=x.step(A,[inp[0],inp[2],hov[h]],w);const T=[...r.T];const gy=x.w*.5*x.I;T[0]-=gy*w[0];T[2]-=gy*w[2];
  // yaw: engine reaction + tail rotor
  const trim=(x.tqe||0)/p.tailD,max=Math.cbrt(2.4*p.tailA*p.tailP**2);let f=trim+inp[1]*p.yaw;f=Math.sign(f)*Math.min(Math.abs(f),max);const rp=x.w/x.wn,side=h==='kiowa'?-1:1;T[1]=-(x.tqe||0)*p.dir+side*f*arm[h]*Math.min(rp*rp,1);
  for(let k=0;k<3;k++)w[k]+=T[k]/I[h][k]*dt;log.push([t,...w,...inp]);if(Math.abs(w[1])>20)break}
 return log}
module.exports=run;
if(require.main===module)for(const [h,o,name] of [['chicane',{},'Chicane'],['kiowa',{},'Kiowa NOW'],['kiowa',{yaw:-4000},'Kiowa, pedals fixed']]){console.log('== '+name);
 for(const [ax,cmd,k] of [['pitch',[1,0,0],0],['yaw',[0,1,0],1],['roll',[0,0,1],2]]){const l=run(h,cmd,o);const e=l[l.length-1];if(Math.abs(e[2])>20){console.log('  '+ax+': SPINS OUT OF CONTROL after '+e[0].toFixed(1)+' s, hands off the pedals');continue}
  const tgt=e[k+1],i4=l.findIndex(q=>q[0]>4),t63=l.slice(i4).find(q=>Math.abs(q[k+1])>.63*Math.abs(tgt)),pk=Math.max(...l.slice(i4).map(q=>Math.abs(q[k+1])));const oth=[0,1,2].filter(j=>j!==k).map(j=>Math.max(...l.slice(i4).map(q=>Math.abs(q[j+1]))));
  const rip=Math.max(...l.slice(-60).map(q=>q[k+1]))-Math.min(...l.slice(-60).map(q=>q[k+1]));console.log(`  ${ax}: settles at ${(tgt/s.rad).toFixed(0)} deg/s, 63% after ${(t63[0]-4).toFixed(2)} s, peak ${(pk/s.rad).toFixed(0)}, shake ${(rip/s.rad).toFixed(1)}, spill into other axes ${oth.map(q=>(q/s.rad).toFixed(0))} deg/s`)}}
