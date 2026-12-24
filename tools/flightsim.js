// node flightsim.js : the game's own rotor / engine / drag formulas (RotorShaft, SwashRotor, Transmission, AeroJob) run for the Kiowa and the Chicane.
// Body held at a set attitude, cyclic trimmed to zero moment (what the stabiliser does). Unity axes: x right, y up, z forward.
const dt=1/60,G=9.81,RHO=1.225,rad=Math.PI/180;
const H={
 // body, hub and pylon drag from NASA TP-2420 (OH-58D prototype); add .572 for the mast sight. Old untuned: cl .031 wash 8 travel 12 Tq 23000 Pn 780000 Pe 950000 drag .79 yaw +4000
 kiowa:{L:4.915,m:38,ks:60000,kd:8000,cl:.036,wash:5,travel:6,cmin:-1/6,rate:20,hub:.42,phase:45,dir:-1,Tq:13000,fr:800,Pn:441000,rpm:395,Pe:485000,tailD:6.5,tailA:2.14,tailP:200000,drag:2.79,wing:3.2,mass:1380,yaw:-4000},
 chicane:{L:6.4,m:90,ks:40000,kd:16000,cl:.09,hub:.7071,phase:-50,dir:1,Tq:130000,fr:3000,Pn:3200000,rpm:280,Pe:3440000,tailD:8,tailA:2.5,tailP:900000,drag:1.74,wing:14.6,mass:7550,yaw:14000}};
const C={stall:13,d0:.0015,de:.85,wash:8,cyc:10,col:12,fs:4,rs:3,vt:4,vs:25};
const add=(a,b,k=1)=>[a[0]+b[0]*k,a[1]+b[1]*k,a[2]+b[2]*k],sc=(a,k)=>a.map(c=>c*k),dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cr=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],len=a=>Math.hypot(...a),cl=(x,a,b)=>Math.min(b,Math.max(a,x));
const Rx=a=>{const c=Math.cos(a*rad),s=Math.sin(a*rad);return[[1,0,0],[0,c,-s],[0,s,c]]},Ry=a=>{const c=Math.cos(a*rad),s=Math.sin(a*rad);return[[c,0,s],[0,1,0],[-s,0,c]]},Rz=a=>{const c=Math.cos(a*rad),s=Math.sin(a*rad);return[[c,-s,0],[s,c,0],[0,0,1]]};
const mm=(A,B)=>A.map(r=>[0,1,2].map(j=>r[0]*B[0][j]+r[1]*B[1][j]+r[2]*B[2][j])),mv=(A,v)=>A.map(r=>dot(r,v)),col=(A,i)=>[A[0][i],A[1][i],A[2][i]];
const ss=(a,b,t)=>{t=cl(t,0,1);t=t*t*(3-2*t);return a+(b-a)*t};
class Heli{constructor(h){Object.assign(this,h);this.wn=h.rpm*.10472;this.w=this.wn;this.ang=0;this.fl=[0,0,0,0].map(()=>[0,0]);this.dd=0;this.vrs=0;this.thr=.5;this.v=[0,0,0];this.I=4/3*h.m*(h.L+h.hub)**2;this.sp=[0,0,0];this.alt=100}
 step(att,inp,omega=[0,0,0]){const B=att,up=col(B,1);const rt=(this.rate??3)*dt,cm=this.cmin??0;for(let i=0;i<3;i++)this.sp[i]+=cl(inp[i]-this.sp[i],-rt,rt);this.sp[2]=cl(this.sp[2]+cm,cm,1.1);/* as the game does it: needs |cmin| < rate/60 */const[pit,rol,colv]=[cl(this.sp[0],-1,1),cl(this.sp[1],-1,1),this.sp[2]];
  const sw=mm(B,Ry(this.phase)),sf=col(sw,2),sr=col(sw,0);let air=sc(up,-this.dd-this.vrs*C.vs);let F=[0,0,0],T=[0,0,0];const d=dt/C.fs;this.ang=(this.ang+this.w*this.dir*dt/rad)%360;let a=this.ang;
  for(let s=0;s<C.fs;s++){a+=this.w*this.dir*d/rad;for(let b=0;b<4;b++){const hi=mm(B,Ry(a+45+90*b)),hf=col(hi,2),hr=col(hi,0),hp=sc(hf,this.hub);const f=this.fl[b];
   const pa=(dot(hf,sf)*pit*-(this.cyc??C.cyc)+dot(hf,sc(sr,-1))*rol*(this.cyc??C.cyc)+colv*(this.travel??C.col))*this.dir;const S=mm(hi,mm(Rx(-f[0]/rad),Rz(pa)));const sfw=col(S,2),tr=sc(sfw,-this.dir),fd=cr(sfw,hr);let z=[0,0,0],z2=[0,0,0],M=0;
   for(let i=0;i<C.rs;i++){const r=this.L*(i+1)/C.rs,pos=add(hp,sfw,r),P=mm(S,mm(Ry(90*this.dir),Rx(-(this.wash??C.wash)*(1-r/this.L))));const vt=this.w*(r+this.hub)*Math.cos(Math.abs(f[0]));
    let v=add(add(sc(hr,vt*this.dir),air,-1),add(this.v,cr(omega,pos)));v=add(v,fd,r*f[1]);const n0=cr(v,sc(tr,-1)),n=sc(n0,1/len(n0)),q=dot(v,v);const lv=[dot(v,col(P,0)),dot(v,col(P,1)),dot(v,col(P,2))];const aoa=Math.atan2(lv[1],lv[2])/rad;
    let c=aoa*this.cl;if(Math.abs(aoa)>C.stall)c=ss(c,Math.sin(2*aoa*rad)*this.cl*C.stall,(Math.abs(aoa)-C.stall)*.1);const cd=(this.d0??C.d0)+(this.de??C.de)*(1-Math.cos(2*aoa*rad));
    let f1=add(sc(n,c*q),v,-cd*Math.sqrt(q));f1=add(f1,[0,1,0],-this.m/3*G);f1=add(f1,hf,this.m/3*vt*vt/(r+this.hub));M+=dot(f1,fd)*r;z=add(z,f1);z2=add(z2,cr(f1,sc(pos,-1)))}
   z=sc(z,this.rho??RHO);const k=this.ks*(Math.abs(f[0])>.5?5:1);M+=-k*f[0]-f[1]*this.kd;f[1]+=d*M/(this.m*this.L**2/3);f[0]+=d*f[1];const n8=M/(this.L*.7);z=add(z,fd,-n8);z2=add(z2,cr(sc(fd,n8),sc(add(hp,sfw,this.L),-1)),-.7);F=add(F,z);T=add(T,z2)}}
  F=sc(F,1/C.fs);T=sc(T,1/C.fs);let tq=dot(T,up);T=add(T,up,-tq);tq*=this.dir;const th=dot(F,up);const hs=Math.abs(dot(col(B,2),this.v))+Math.abs(dot(col(B,0),this.v));
  const ge=cl(1/this.alt,0,1);const t=cl((hs-8.2)/(12.3-8.2),0,1);let n5=1; /* game calls InverseLerp(speed,8.2,12.3) with swapped arguments; evaluated below as written */
  {const A=hs,Bb=8.2,val=12.3;const tt=A===Bb?0:cl((val-A)/(Bb-A),0,1);n5=ss(1,0,tt)}n5*=cl(1-ge*.15,0,1);
  this.dd+=(n5*th*.015/(Math.PI*this.L**2)-this.dd)*dt;const vb=cl(Math.min(dot(this.v,sc(up,-1)),10)-(C.vt+hs*.4),0,1);this.vrs+=(vb-this.vrs)*.25*dt;
  const err=(this.wn-this.w)/this.wn;const pr=cl(this.Pn*(1+err*30),0,this.Pn*1.1),tt=(this.tqe||0)/this.tailD,pt=Math.min(Math.sqrt(Math.abs(tt)**3/(2*(this.rho??RHO)*this.tailA)),this.tailP),tot=pr+pt;const Pout=Math.min(this.thr,1)*this.Pe;this.thr+=(Math.min(tot/this.Pe,3)-this.thr)*dt/.5;this.pw=pr*Pout/Math.max(tot,1);
  this.tqe=Math.min(this.pw/Math.max(this.w,1),this.Tq);this.w+=(this.tqe+tq-this.fr)*dt/this.I;this.tailT=tt;this.tailMax=Math.cbrt(2.4*this.tailA*this.tailP**2);return{F,T,tq,th}}
 dragF(){const s=len(this.v);if(s<.1)return[0,0,0];return sc(this.v,-s*.25*(this.rho??RHO)*this.drag-s*.5*(this.rho??RHO)*this.wing*.02)}}
// fly(): nose-down angle, collective (number, or null = hold height), returns averages of the last second
function fly(h,load,nose,coll,secs=40,v0=0){const x=new Heli(H[h]);x.v=[0,0,v0];const M=H[h].mass+load;let c=coll??.5,I=coll??.5,tr=[0,0],a={n:0,vx:0,vy:0,c:0,w:0,p:0,cy:[0,0],t:0};const A=Rx(nose),N=secs/dt;const scale=M*G*2;
 for(let i=0;i<N;i++){const r=x.step(A,[tr[0],tr[1],c]);const mx=dot(r.T,col(A,0)),mz=dot(r.T,col(A,2));x.mx=(x.mx||0)*.9+mx*.1;x.mz=(x.mz||0)*.9+mz*.1;
  tr[0]=cl(tr[0]-x.mx/scale*dt*1.5,-1,1);tr[1]=cl(tr[1]+x.mz/scale*dt*1.5,-1,1);
  const acc=add(sc(add(r.F,x.dragF()),1/M),[0,-G,0]);x.v=[0,x.v[1]+acc[1]*dt,x.v[2]+acc[2]*dt];if(coll==null){const e=-x.v[1];I=cl(I+e*.03*dt*3,0,1);c=cl(I+e*.03,0,1)}
  if(i>N-1/dt){a.n++;a.vx+=x.v[2];a.vy+=x.v[1];a.c+=c;a.w+=x.w/x.wn;a.p+=x.tqe*x.w;a.cy[0]+=tr[0];a.cy[1]+=tr[1];a.t+=x.tailT/x.tailMax}}
 for(const k of['vx','vy','c','w','p','t'])a[k]/=a.n;a.cy=a.cy.map(q=>q/a.n);return a}
module.exports={Heli,H,fly,Rx,Ry,Rz,dot,col,sc,add,rad,dt,G};
if(require.main===module){const L={kiowa:[['light (crew, full fuel)',540],['armed (~2270 kg)',890],['max weight 2495 kg',1115]],chicane:[['crew + fuel',1250],['armed (10.5 t)',2950]]};
 for(const h in L){if(process.argv[2]&&process.argv[2]!==h)continue;for(const[n,l]of L[h]){const o=fly(h,l,0,null);const f=fly(h,l,0,1);console.log(`${h} ${n}: hover collective ${(o.c*100).toFixed(0)}% rpm ${(o.w*100).toFixed(0)}% power ${(o.p/1000).toFixed(0)} kW tail ${(o.t*100).toFixed(0)}% drift vy ${o.vy.toFixed(2)} cyc ${o.cy.map(q=>q.toFixed(2))} | full collective climb ${f.vy.toFixed(1)} m/s rpm ${(f.w*100).toFixed(0)}%`);
  let best=[0,0];for(const a of[3,6,9,12,15,18,22,26,30,35]){const s=fly(h,l,a,null,50,30);const ok=Math.abs(s.vy)<.5;console.log(`   nose down ${a}: ${(s.vx*3.6).toFixed(0)} km/h, collective ${(s.c*100).toFixed(0)}%, rpm ${(s.w*100).toFixed(0)}%, ${(s.p/1000).toFixed(0)} kW, vertical ${s.vy.toFixed(1)} cyc ${s.cy.map(q=>q.toFixed(2))}`);if(!ok)break}}}}
