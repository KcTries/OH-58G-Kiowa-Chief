// balance point of a prefab the way the game's PartMerger works it out: every part's mass at its CenterOfMass marker, else at its own origin
const fs=require('fs');const t=fs.readFileSync(process.argv[2],'utf8').split(/^--- /m);const o={};for(const d of t){const m=d.match(/^!u!(\d+) &(-?\d+)/);if(m)o[m[2]]={c:m[1],d}}
const f=(d,k)=>(d.match(new RegExp('\\n  '+k+': \\{fileID: (-?\\d+)'))||[])[1],v=(d,k)=>{const m=d.match(new RegExp('\\n  '+k+': \\{x: ([^,]+), y: ([^,]+), z: ([^,}]+)(?:, w: ([^}]+))?'));return m.slice(1).filter(x=>x!==undefined).map(Number)};
const tr={};for(const k in o)if(o[k].c==='4')tr[f(o[k].d,'m_GameObject')]=k;const nm=g=>(o[g].d.match(/m_Name: (.*)/)||[])[1].trim();
const rot=(q,p)=>{const [x,y,z,w]=q,[a,b,c]=p;const tx=2*(y*c-z*b),ty=2*(z*a-x*c),tz=2*(x*b-y*a);return[a+w*tx+y*tz-z*ty,b+w*ty+z*tx-x*tz,c+w*tz+x*ty-y*tx]};
const world=k=>{let p=[0,0,0],c=k;while(c&&c!=='0'){const d=o[c].d,s=v(d,'m_LocalScale'),q=v(d,'m_LocalRotation'),l=v(d,'m_LocalPosition'),par=f(d,'m_Father');if(par==='0')break;p=rot(q,p.map((x,i)=>x*s[i])).map((x,i)=>x+l[i]);c=par}return p};
let M=0,C=[0,0,0];const add=(n,m,p)=>{M+=m;C=C.map((x,i)=>x+m*p[i]);console.log(n.padEnd(20),String(m).padStart(5),'kg at',p.map(x=>x.toFixed(2)).join(', '))};
for(const k in o){const d=o[k].d;if(!/\n  wingArea:/.test(d)||!/\n  joints:/.test(d)||!/\n  dragArea:/.test(d))continue;const com=f(d,'centerOfMass');add(nm(f(d,'m_GameObject')),+(d.match(/\n  mass: (.*)/)||[])[1],world(com&&com!=='0'?com:tr[f(d,'m_GameObject')]))}
console.log('TOTAL',M,'kg, balance',C.map(x=>(x/M).toFixed(3)).join(', '));
