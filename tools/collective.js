// node collective.js '{"cl":..}' : steady climb (+) or sink (-) in m/s at each collective setting, level attitude, out of ground effect
const s=require('./flightsim.js');Object.assign(s.H.kiowa,JSON.parse(process.argv[2]||'{}'));const cs=[0,.05,.1,.15,.2,.3,.4,.5,.6,.8,1];
console.log('collective %'.padEnd(26)+cs.map(c=>String(c*100).padStart(6)).join('')+'   hover at');
for(const [h,n,l] of [['kiowa','kiowa 1650 kg',270],['kiowa','kiowa 1990 kg',610],['kiowa','kiowa 2270 kg',890],...(process.argv[3]?[]:[['chicane','Chicane crew+fuel',1250],['chicane','Chicane armed',2950]])])console.log(n.padEnd(26)+cs.map(c=>s.fly(h,l,0,c,20).vy.toFixed(1).padStart(6)).join('')+'   '+(s.fly(h,l,0,null,20).c*100).toFixed(0)+'%');
