// lists every FuelTank/joint/part with owner names in a prefab
const fs=require('fs');const t=fs.readFileSync(process.argv[2],'utf8').split(/^--- /m);const o={};for(const d of t){const m=d.match(/^!u!(\d+) &(-?\d+)/);if(m)o[m[2]]={c:m[1],d}}
const go=id=>{const x=o[id];if(!x)return'?';if(x.c==='1')return(x.d.match(/m_Name: (.*)/)||[])[1]+(/(m_IsActive: 0)/.test(x.d)?' (off)':'');const g=x.d.match(/m_GameObject: \{fileID: (-?\d+)/);return g?go(g[1]):'?'};
for(const k in o){const d=o[k].d;if(/\n  fuelCapacity:/.test(d))console.log('TANK on',go(k),'part',go((d.match(/\n  part: \{fileID: (-?\d+)/)||[])[1]),(d.match(/fuelCapacity: .*/)||[])[0]);
if(/\n  joints:/.test(d)&&/\n  mass:/.test(d))console.log('PART',go(k),(d.match(/\n  mass: (.*)/)||[])[1],'joints',[...d.matchAll(/connectedPart: \{fileID: (-?\d+)\}[\s\S]*?breakForce: (.*)\r?\n\s+breakTorque: (.*)/g)].map(m=>go(m[1])+' '+m[2].trim()+'/'+m[3].trim()).join(', '))}
