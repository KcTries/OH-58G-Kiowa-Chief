// node perf.js '{"Pe":485000,...}' [alt] : performance of the Kiowa with these settings, compared with the published OH-58D figures
const s=require('./flightsim.js');const o=JSON.parse(process.argv[2]||'{}');Object.assign(s.H.kiowa,o);const K=s.H.kiowa;const out=[JSON.stringify(o)];const kw=p=>(p/1000).toFixed(0);
const total=q=>q.p+Math.min(Math.sqrt(Math.abs(q.p/41.4/K.tailD)**3/(2*(K.rho??1.225)*K.tailA)),K.tailP);
const D0=K.drag;for(const [n,l] of (process.argv.includes('--all')?[['light 1920',540],['armed 2270',890],['max 2495',1115]]:[['armed 2270',890]])){
 K.drag=D0+(l>600?.15:0);const h=s.fly('kiowa',l,0,null,25),f=s.fly('kiowa',l,0,1,25);let top=null,cr=null;
 for(let a=5;a<=16;a+=.5){const q=s.fly('kiowa',l,a,null,45,50);if(Math.abs(q.vy)>.4||q.w<.97)break;q.a=a;if(!cr||Math.abs(q.vx*3.6-204)<Math.abs(cr.vx*3.6-204))cr=q;if(!top||q.vx>top.vx)top=q}
 let cl=null;for(const a of [3,5,7]){let lo=.05,hi=1;for(let i=0;i<6;i++){const m=(lo+hi)/2,q=s.fly('kiowa',l,a,m,25,30);if(q.w>=.97){lo=m;if(!cl||q.vy>cl.vy){cl=q;cl.a=a}}else hi=m}}
 out.push(`  ${n}: hover ${(h.c*100).toFixed(0)}% ${kw(total(h))}kW rpm ${(h.w*100).toFixed(0)} | top ${top?(top.vx*3.6).toFixed(0)+' km/h nose -'+top.a+' coll '+(top.c*100).toFixed(0)+'% '+kw(total(top))+'kW':'-'} | cruise ${cr?(cr.vx*3.6).toFixed(0)+' km/h '+kw(total(cr))+'kW coll '+(cr.c*100).toFixed(0)+'%, fuel '+(340/((total(cr)/K.Pe)**2*(o.ff||.05))/3600).toFixed(1)+' h':'-'} | climb ${cl?cl.vy.toFixed(1)+' m/s at '+(cl.vx*3.6).toFixed(0)+' km/h coll '+(cl.c*100).toFixed(0)+'%':'-'} | full coll from hover ${f.vy.toFixed(1)} m/s rpm ${(f.w*100).toFixed(0)}`)}
console.log(out.join('\n'));
