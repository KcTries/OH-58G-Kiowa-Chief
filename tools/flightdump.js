// node flightdump.js <prefab>... : rotor, engine, tail rotor, control and mass settings of helicopters side by side
const fs=require('fs');for(const f of process.argv.slice(2)){const D={};for(const b of fs.readFileSync(f,'utf8').replace(/\r/g,'').split(/^--- !u!/m).slice(1)){const m=/^(\d+) &(-?\d+)/.exec(b);D[m[2]]=b}
const nm=b=>{const g=/m_GameObject: \{fileID: (-?\d+)/.exec(b);return g&&D[g[1]]?/m_Name: (.*)/.exec(D[g[1]])[1]:'?'};console.log('\n=== '+f.split('/').pop());let mass=0,drag=0;const parts=[];
for(const id in D){const b=D[id];const show=(t,re)=>console.log(t+' ['+nm(b)+'] '+b.split('\n').filter(l=>/^  \w+: -?[\d.e+-]+$/.test(l)&&!/^  (m_|serial)/.test(l)&&(!re||re.test(l))).map(l=>l.trim()).join(', '));
if(/\n  liftNumber:/.test(b))show('ROTOR');if(/\n  maxFuelConsumption:/.test(b))show('ENGINE');if(/\n  yawCoef:/.test(b))show('TAIL');if(/\n  tailRotorDist:/.test(b)){console.log('CONTROLS ['+nm(b)+']');console.log(b.split('\n').slice(14).filter(l=>!/fileID|^\s*$/.test(l)).map(l=>l.trim()).join(', '))}
if(/\n  fuelCapacity:/.test(b))show('FUEL');if(/\n  dragArea:/.test(b)&&/\n  mass:/.test(b)){const g=k=>+(new RegExp('\\n  '+k+': (.*)').exec(b)||[0,0])[1];mass+=g('mass');drag+=g('dragArea');parts.push(nm(b)+' m'+g('mass')+' d'+g('dragArea')+' w'+g('wingArea'))}}
console.log('MASS',mass.toFixed(0),'DRAG',drag.toFixed(2),'\n '+parts.join('; '))}
