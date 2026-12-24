// node inertia.js <prefab>... : mass, centre of mass and turning inertia from the part masses
const fs=require('fs');for(const f of process.argv.slice(2)){const D={};for(const b of fs.readFileSync(f,'utf8').replace(/\r/g,'').split(/^--- !u!/m).slice(1))D[/^(\d+) &(-?\d+)/.exec(b)[2]]=b;
const num=(b,k,n)=>{const m=new RegExp(k+': \\{([^}]*)').exec(b);return m[1].split(',').map(s=>+s.split(':')[1])};const G={};for(const id in D)if(/^4 /.test(D[id]))G[/m_GameObject: \{fileID: (-?\d+)/.exec(D[id])[1]]=id;
const mul=(a,b)=>[a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]];
const rot=(q,v)=>{const [x,y,z,w]=q,t=[2*(y*v[2]-z*v[1]),2*(z*v[0]-x*v[2]),2*(x*v[1]-y*v[0])];return [v[0]+w*t[0]+y*t[2]-z*t[1],v[1]+w*t[1]+z*t[0]-x*t[2],v[2]+w*t[2]+x*t[1]-y*t[0]]};
const world=id=>{const F=(/m_Father: \{fileID: (-?\d+)/.exec(D[id])||[0,'0'])[1];if(F==='0'||!D[F])return{p:[0,0,0],q:[0,0,0,1]};const P=world(F),l=rot(P.q,num(D[id],'m_LocalPosition'));return{p:l.map((c,i)=>c+P.p[i]),q:mul(P.q,num(D[id],'m_LocalRotation'))}};
const P=[];for(const id in D){const b=D[id],m=/\n  mass: (.*)/.exec(b);if(m&&/\n  dragArea:/.test(b)){const w=world(G[/m_GameObject: \{fileID: (-?\d+)/.exec(b)[1]]),cm=/centerOfMass: \{fileID: (?!0)(-?\d+)/.exec(b);P.push([+m[1],cm&&D[cm[1]]?world(cm[1]).p:w.p])}}
const M=P.reduce((s,p)=>s+p[0],0),c=[0,1,2].map(i=>P.reduce((s,p)=>s+p[0]*p[1][i],0)/M),I=[0,0,0];for(const[m,w]of P){const d=w.map((q,i)=>q-c[i]);I[0]+=m*(d[1]**2+d[2]**2);I[1]+=m*(d[0]**2+d[2]**2);I[2]+=m*(d[0]**2+d[1]**2)}
console.log(f.split('/').pop(),'mass',M,'centre (x,y,z)',c.map(q=>q.toFixed(2)).join(),'inertia pitch,yaw,roll',I.map(Math.round).join())}
