// node ceiling.js '{settings}' : hover and climb of the armed (2270 kg) Kiowa at altitude. p = engine power left there, for two altitude curves
const s=require('./flightsim.js');Object.assign(s.H.kiowa,JSON.parse(process.argv[2]));const P0=s.H.kiowa.Pe,D=s.H.kiowa.drag;
const h=(t,t0,v0,m0,t1,v1,m1)=>{const d=t1-t0,u=(t-t0)/d;return (2*u**3-3*u*u+1)*v0+(u**3-2*u*u+u)*d*m0+(-2*u**3+3*u*u)*v1+(u**3-u*u)*d*m1};
const rho=k=>h(k,0,1.225,-.09815,9.9828,.40308,-.05888);const cv={old:k=>k<1.5?1:h(k,1.5,1,-.00072,8,0,0),flat:k=>k<4?1:h(k,4,1,0,8,0,0)};
for(const n in cv)for(const k of [0,1.5,3,4,4.57,5.5]){const r=rho(k),p=P0*cv[n](k)*r/1.225;Object.assign(s.H.kiowa,{rho:r,Pe:p,drag:D+.15});const q=s.fly('kiowa',890,0,null,30);let b=-99;for(const a of [3,5]){let lo=.05,hi=1;for(let i=0;i<6;i++){const m=(lo+hi)/2,z=s.fly('kiowa',890,a,m,25,28);if(z.w>=.95){lo=m;b=Math.max(b,z.vy)}else hi=m}}
console.log(`${n} ${(k*3281).toFixed(0)} ft: air ${r.toFixed(2)}, engine ${(p/1000).toFixed(0)} kW | hover ${q.w>.95&&Math.abs(q.vy)<.3?'yes, '+(q.c*100).toFixed(0)+'% '+(q.p/1000).toFixed(0)+'kW':'NO'} | best climb ${b.toFixed(1)} m/s`)}
