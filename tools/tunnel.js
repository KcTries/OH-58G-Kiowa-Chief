// node tunnel.js <shape: kiowa|nosight|nohub|sphere> <cell m> <nose-down deg> <steps> : wind tunnel (lattice Boltzmann, large-eddy) on the graphics card through headless Edge.
// Prints the equivalent flat-plate drag area f = drag / (1/2 rho v^2), in m2 and sq ft, split into airframe / hub / sight.
const fs=require('fs'),http=require('http'),path=require('path'),{spawn}=require('child_process');const [shape='kiowa',dxs='0.05',al='5',st='12000']=process.argv.slice(2);const dx=+dxs,W=path.join(__dirname,'../work/tunnel');
const L=[21,8,8].map(m=>Math.round(m/dx/4)*4),[nx,ny,nz]=L,N=nx*ny*nz;const S=new Uint8Array(N);
// --- voxels: twice as fine, flood fill from outside, a cell is solid when at least half of it is
{const h=dx/2,fx=nx*2,fy=ny*2,fz=nz*2,F=new Uint8Array(fx*fy*fz);let T;
 if(shape==='sphere'){const r=1;for(let k=0;k<nz;k++)for(let j=0;j<ny;j++)for(let i=0;i<nx;i++)if(Math.hypot((i+.5)*dx-6,(j+.5)*dx-4,(k+.5)*dx-4)<r)S[i+nx*(j+ny*k)]=1}
 else{const b=fs.readFileSync(W+'/kiowa.bin');T=new Float32Array(b.buffer,b.byteOffset,b.length/4);const a=al*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
  const map=(x,y,z)=>{z-=1.4;const yy=y*c+z*s,zz=z*c-y*s;return[(6.8-yy)/h,(x+4)/h,(zz+4)/h]};         // nose (+y) meets the wind; nose tipped down
  for(let t=0;t<T.length;t+=10){const lab=T[t+9];if(!({kiowa:[1,2,3,6],nosight:[1,2,6],nohub:[1,6],radar:[1,2,4,6],jammer:[1,2,5,6],nopylon:[1,2,3]})[shape].includes(lab))continue;const A=map(T[t],T[t+1],T[t+2]),B=map(T[t+3],T[t+4],T[t+5]),C=map(T[t+6],T[t+7],T[t+8]);
   const d=(p,q)=>Math.hypot(p[0]-q[0],p[1]-q[1],p[2]-q[2]),n=Math.max(1,Math.ceil(Math.max(d(A,B),d(B,C),d(A,C))*2));
   for(let i=0;i<=n;i++)for(let j=0;j<=n-i;j++){const u=i/n,v=j/n,w=1-u-v,x=Math.floor(A[0]*w+B[0]*u+C[0]*v),y=Math.floor(A[1]*w+B[1]*u+C[1]*v),z=Math.floor(A[2]*w+B[2]*u+C[2]*v);F[x+fx*(y+fy*z)]=lab}}
  const Q=new Int32Array(fx*fy*fz);let q=0,e=0;Q[e++]=0;F[0]=9;const fxy=fx*fy;while(q<e){const p=Q[q++],x=p%fx,y=Math.floor(p/fx)%fy,z=Math.floor(p/fxy);const go=(r)=>{if(F[r]===0){F[r]=9;Q[e++]=r}};if(x)go(p-1);if(x<fx-1)go(p+1);if(y)go(p-fx);if(y<fy-1)go(p+fx);if(z)go(p-fxy);if(z<fz-1)go(p+fxy)}
  for(let k=0;k<nz;k++)for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){let n=0,l=1;for(let m=0;m<8;m++){const v=F[(2*i+(m&1))+fx*((2*j+(m>>1&1))+fy*(2*k+(m>>2)))];if(v!==9){n++;if(v>l)l=v}}if(n>=4)S[i+nx*(j+ny*k)]=l}}}
let front=0;for(let k=0;k<nz;k++)for(let j=0;j<ny;j++){for(let i=0;i<nx;i++)if(S[i+nx*(j+ny*k)]){front++;break}}front*=dx*dx;
const page=`<script type="module">
const post=(p,o)=>fetch(p,{method:'POST',body:typeof o==='string'?o:JSON.stringify(o)});try{
const [nx,ny,nz]=[${L}],N=nx*ny*nz,U=.08,STEPS=${+st};const ad=await navigator.gpu.requestAdapter({powerPreference:'high-performance'});const l=ad.limits;
const dev=await ad.requestDevice({requiredLimits:{maxStorageBufferBindingSize:l.maxStorageBufferBindingSize,maxBufferSize:l.maxBufferSize}});dev.onuncapturederror=e=>post('/err',e.error.message);await post('/log',(ad.info?.description||ad.info?.vendor)+' cells '+(N/1e6).toFixed(1)+'M');
const u=GPUBufferUsage,mk=(s,f)=>dev.createBuffer({size:s,usage:f});const fa=mk(N*76,u.STORAGE),fb=mk(N*76,u.STORAGE),so=mk(N*4,u.STORAGE|u.COPY_DST),bin=mk(8*4*4096,u.STORAGE|u.COPY_SRC|u.COPY_DST),rd=mk(8*4*4096,u.MAP_READ|u.COPY_DST);
{const s=new Uint8Array(await(await fetch('/solid')).arrayBuffer());dev.queue.writeBuffer(so,0,Uint32Array.from(s))}
const code=\`const nx=\${nx}u;const ny=\${ny}u;const nz=\${nz}u;const N=\${N}u;const U=\${U};
@group(0)@binding(0)var<storage,read_write>a:array<f32>;@group(0)@binding(1)var<storage,read_write>b:array<f32>;@group(0)@binding(2)var<storage,read>so:array<u32>;@group(0)@binding(3)var<storage,read_write>bin:array<atomic<i32>>;
const C=array<vec3i,19>(vec3i(0,0,0),vec3i(1,0,0),vec3i(-1,0,0),vec3i(0,1,0),vec3i(0,-1,0),vec3i(0,0,1),vec3i(0,0,-1),vec3i(1,1,0),vec3i(-1,-1,0),vec3i(1,-1,0),vec3i(-1,1,0),vec3i(1,0,1),vec3i(-1,0,-1),vec3i(1,0,-1),vec3i(-1,0,1),vec3i(0,1,1),vec3i(0,-1,-1),vec3i(0,1,-1),vec3i(0,-1,1));
fn w(i:u32)->f32{if(i==0u){return 1./3.;}if(i<7u){return 1./18.;}return 1./36.;}
fn op(i:u32)->u32{if(i==0u){return 0u;}return ((i-1u)^1u)+1u;}
fn eq(i:u32,dr:f32,v:vec3f)->f32{let c=vec3f(C[i]);let cu=dot(c,v);return w(i)*(dr+(1.+dr)*(3.*cu+4.5*cu*cu-1.5*dot(v,v)));}
@compute @workgroup_size(64)fn init(@builtin(global_invocation_id)g:vec3u){let x=g.x+g.y*\${64*1024}u;if(x>=N){return;}var v=vec3f(U,0.,0.);if(so[x]!=0u){v=vec3f(0.);}let s=f32((x*1664525u+1013904223u)>>8u)/16777216.-.5;v.y+=s*.002;for(var i=0u;i<19u;i++){a[i*N+x]=eq(i,0.,v);}}
@compute @workgroup_size(8,8,4)fn main(@builtin(global_invocation_id)g:vec3u){if(g.x>=nx||g.y>=ny||g.z>=nz){return;}let x=g.x+nx*(g.y+ny*g.z);if(so[x]!=0u){return;}
 if(g.x==0u||g.y==0u||g.z==0u||g.y==ny-1u||g.z==nz-1u){for(var i=0u;i<19u;i++){b[i*N+x]=eq(i,0.,vec3f(U,0.,0.));}return;}
 var f:array<f32,19>;let last=g.x==nx-1u;
 for(var i=0u;i<19u;i++){if(last){f[i]=a[i*N+x-1u];continue;}let p=vec3i(g)-C[i];let q=u32(p.x)+nx*(u32(p.y)+ny*u32(p.z));let s=so[q];if(s!=0u){let o=op(i);f[i]=a[o*N+x];let m=2.*f[i]*f32(C[o].x)*1e6;atomicAdd(&bin[s*4096u+(x%4096u)],i32(m));}else{f[i]=a[i*N+q];}}
 var dr=0.;var v=vec3f(0.);for(var i=0u;i<19u;i++){dr+=f[i];v+=f[i]*vec3f(C[i]);}v/=1.+dr;v=clamp(v,vec3f(-.3),vec3f(.3));
 if(last){dr=0.;}
 var P=array<f32,6>(0.,0.,0.,0.,0.,0.);for(var i=1u;i<19u;i++){let n=f[i]-eq(i,dr,v);let c=vec3f(C[i]);P[0]+=n*c.x*c.x;P[1]+=n*c.y*c.y;P[2]+=n*c.z*c.z;P[3]+=n*c.x*c.y;P[4]+=n*c.x*c.z;P[5]+=n*c.y*c.z;}
 let mag=sqrt(P[0]*P[0]+P[1]*P[1]+P[2]*P[2]+2.*(P[3]*P[3]+P[4]*P[4]+P[5]*P[5]));let t0=.5005;let tau=.5*(t0+sqrt(t0*t0+25.46*.0144*mag/(1.+dr)));let k=1.-1./tau;
 for(var i=0u;i<19u;i++){let c=vec3f(C[i]);let r=4.5*w(i)*((c.x*c.x-1./3.)*P[0]+(c.y*c.y-1./3.)*P[1]+(c.z*c.z-1./3.)*P[2]+2.*(c.x*c.y*P[3]+c.x*c.z*P[4]+c.y*c.z*P[5]));b[i*N+x]=eq(i,dr,v)+k*r;}}\`;
const m=dev.createShaderModule({code});const bl=dev.createBindGroupLayout({entries:[0,1,2,3].map(i=>({binding:i,visibility:4,buffer:{type:i===2?'read-only-storage':'storage'}}))}),lay=dev.createPipelineLayout({bindGroupLayouts:[bl]});
const P=e=>dev.createComputePipelineAsync({layout:lay,compute:{module:m,entryPoint:e}}),pi=await P('init'),pm=await P('main');const bg=(p,q)=>dev.createBindGroup({layout:bl,entries:[p,q,so,bin].map((b,i)=>({binding:i,resource:{buffer:b}}))}),g=[bg(fa,fb),bg(fb,fa)];
{const e=dev.createCommandEncoder(),c=e.beginComputePass();c.setPipeline(pi);c.setBindGroup(0,g[0]);c.dispatchWorkgroups(1024,Math.ceil(N/65536));c.end();dev.queue.submit([e.finish()])}
let s=0;const B=100;while(s<STEPS){const e=dev.createCommandEncoder();e.clearBuffer(bin);for(let i=0;i<B;i++,s++){const c=e.beginComputePass();c.setPipeline(pm);c.setBindGroup(0,g[s&1]);c.dispatchWorkgroups(Math.ceil(nx/8),Math.ceil(ny/8),Math.ceil(nz/4));c.end()}e.copyBufferToBuffer(bin,0,rd,0,rd.size);dev.queue.submit([e.finish()]);
 await rd.mapAsync(1);const r=new Int32Array(rd.getMappedRange());const F=[0,1,2,3,4,5,6,7].map(l=>{let t=0;for(let i=0;i<4096;i++)t+=r[l*4096+i];return t/1e6/B/(.5*U*U)});rd.unmap();await post('/f',{s,F})}
await post('/done','')}catch(e){await post('/err',String(e.stack||e))}</script>`;
const H=[];const t0=Date.now();let ed;const end=c=>{try{ed.kill()}catch{}srv.close();process.exit(c)};
const srv=http.createServer((q,r)=>{if(q.url==='/'){r.setHeader('content-type','text/html');return r.end(page)}if(q.url==='/solid')return r.end(Buffer.from(S.buffer));let b='';q.on('data',d=>b+=d);q.on('end',()=>{r.end('ok');if(q.url==='/log')console.log(shape,b,'front area',front.toFixed(2),'m2');if(q.url==='/err'){console.log('ERR',b.slice(0,900));end(1)}if(q.url==='/f')H.push(JSON.parse(b));
 if(q.url==='/done'){const h=H.slice(Math.floor(H.length*.5)),av=l=>h.reduce((t,o)=>t+o.F[l],0)/h.length*dx*dx,tot=[1,2,3,4,5,6].reduce((t,l)=>t+av(l),0);const hv=n=>{const p=n?h.slice(h.length/2):h.slice(0,h.length/2);return p.reduce((t,o)=>t+o.F.slice(1).reduce((x,y)=>x+y),0)/p.length*dx*dx};
  console.log(`${shape} cell ${dx} m nose-down ${al}: f = ${tot.toFixed(3)} m2 = ${(tot*10.764).toFixed(1)} sq ft | airframe ${(av(1)*10.764).toFixed(1)}, hub+mast ${(av(2)*10.764).toFixed(1)}, mast head ${((av(3)+av(4)+av(5))*10.764).toFixed(1)}, pylons ${(av(6)*10.764).toFixed(1)} | Cd on front area ${(tot/front).toFixed(2)} | halves ${(hv(0)*10.764).toFixed(1)} / ${(hv(1)*10.764).toFixed(1)} | ${((Date.now()-t0)/1000).toFixed(0)} s`);end(0)}})});
srv.listen(0,'127.0.0.1',()=>{ed=spawn('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',['--headless=new','--enable-unsafe-webgpu','--enable-features=Vulkan','--force-high-performance-gpu','--user-data-dir='+W+'/prof_'+process.pid,'http://127.0.0.1:'+srv.address().port+'/'],{stdio:'ignore'})});
setTimeout(()=>{console.log('TIMEOUT after',H.length*100,'steps, last',JSON.stringify(H[H.length-1]));end(1)},(+process.env.TMAX||100)*1000);
