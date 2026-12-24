// node startup.js : rotor start from standstill on the ground, with the game's soft start (torque limit grows 3 %/s while the rotor is slow), Kiowa and Chicane
const s=require('./flightsim.js');const cl=(x,a,b)=>Math.min(b,Math.max(a,x)),dt=s.dt;
function start(h,o={},wind=[0,0,0]){const p={...s.H[h],...o};const x=new s.Heli(p);x.w=0;x.thr=0;x.alt=1;x.v=wind;let prog=0,rpm=0,started=0,thr=0,av=0;const out=[];const A=s.Rx(0);const orig=p.Tq;
 for(let i=0;i<70/dt;i++){const t=i*dt;rpm+=(1-rpm)*dt/4*(rpm<800/3000?.5:1);started=Math.min(1,started+dt/15);const Pe=(rpm>800/3000?rpm:0)*p.Pe*thr*started;
  const err=(x.wn-x.w)/x.wn,pr=cl(p.Pn*(1+err*30),0,p.Pn*1.1);thr+=(pr/p.Pe-thr)*dt/.5;thr=cl(thr,0,3);av=Pe;const w0=x.w;const r=x.step(A,[0,0,0]);
  let lim=orig;if(prog<1){lim*=cl(prog,0,1);if(av>p.Pn*.1)prog+=(x.w/(x.wn*1.06)<.9?.03:.2)*dt}
  const te=Math.min(av/Math.max(w0,1),lim);x.w=w0+(te+r.tq-p.fr*cl(w0*20,-1,1))*dt/x.I;if(i%Math.round(5/dt)===0)out.push(`${t.toFixed(0)}s ${(x.w/x.wn*100).toFixed(0)}% (engine ${te.toFixed(0)} rotor ${r.tq.toFixed(0)} Nm)`)}
 console.log(h,JSON.stringify(o),out.join(' | '))}
start('kiowa');start('kiowa',{},[5,0,5]);start('chicane');
