// node make_boot_video.js [frame,frame,...] : the start-up film on the cockpit screens (1024 x 512, 60 fps, 240 frames, same timing and look as the
// game's own: seen from above it draws itself from tail to nose, turns to the front, holds, swings to the side). No mast attachment, no blades.
// Without frame numbers it writes work/boot/OH58D_Bootvideo.webm; with them a contact sheet work/boot/kiowa_sheet.png.
const {spawnSync,spawn}=require('child_process'),path=require('path'),fs=require('fs');
const OUT=path.join(__dirname,'../work/boot/'),FF=process.env.FFMPEG||'ffmpeg';
const W=1024,H=512,SS=3,SW=W*SS,SH=H*SS,SCALE=66,GREY=88,LINE=3.3,C=[0,-2.15,1.6];
// ---- the simplified aircraft: x right, y forward, z up, metres
const V=[],F=[],E=new Map();
const v=(x,y,z)=>V.push([x,y,z])-1, face=(...i)=>{F.push(i);i.forEach((a,k)=>edge(a,i[(k+1)%i.length]))}, edge=(a,b,w=1)=>{const k=a<b?a+'_'+b:b+'_'+a;if(!E.has(k))E.set(k,[a,b,w])};
const loft=(secs)=>{let prev;secs.forEach(([y,...p],n)=>{const r=p.map(q=>v(q[0],q[2]??y,q[1])),l=p.map(q=>v(-q[0],q[2]??y,q[1])),ring=[...r,...l.reverse()],m=ring.length;
  if(prev)for(let i=0;i<m;i++)face(prev[i],prev[(i+1)%m],ring[(i+1)%m],ring[i]);if(n===0||n===secs.length-1)face(...ring);prev=ring})};
// fuselage: belly edge, chine, belt line (bottom of the windows), top of the windows, roof edge
loft([[3.42,[.12,.70],[.16,.78],[.18,.86],[.15,.93],[.09,.98]],
 [3.05,[.20,.56],[.42,.72],[.50,.90],[.44,1.03],[.26,1.13]],
 [2.72,[.32,.49,2.66],[.62,.68,2.74],[.70,.99,2.82],[.60,1.25,2.74],[.39,1.40,2.72]],
 [2.18,[.42,.49,2.30],[.70,.68,2.38],[.73,1.12,2.48],[.68,1.60,2.20],[.50,1.80,2.06]],
 [1.15,[.46,.48,1.28],[.70,.68,1.24],[.73,1.12,1.20],[.68,1.60,1.10],[.52,1.82,1.08]],
 [.30,[.48,.47],[.69,.68],[.72,1.12],[.68,1.60],[.52,1.82]],
 [-.70,[.40,.56],[.56,.76],[.61,1.12],[.57,1.60],[.46,1.81]],
 [-1.60,[.20,.77],[.37,.94],[.46,1.22],[.45,1.60],[.41,1.80]],
 [-2.33,[.10,1.33],[.19,1.42],[.25,1.55],[.25,1.72],[.13,1.94]]]);
edge(v(0,3.05,1.13),v(0,2.72,1.40));edge(v(0,2.72,1.40),v(0,2.06,1.80));                       // windscreen centre post
// tail boom with the drive shaft cover on top, tail cone
loft([[-2.33,[.09,1.37],[.24,1.64],[.09,1.95]],[-3.55,[.08,1.47],[.21,1.68],[.09,1.97]],[-4.60,[.07,1.54],[.18,1.71],[.09,1.98]],[-5.60,[.05,1.62],[.14,1.77],[.08,1.99]],[-6.65,[.04,1.70],[.10,1.82],[.06,2.00]],[-7.21,[.02,1.80],[.04,1.83],[.02,1.87]]]);
// cowling: front fairing and air intakes, then the narrower engine cover
loft([[1.46,[.20,1.81],[.20,1.86],[.12,1.90]],[.78,[.42,1.81],[.49,2.10],[.33,2.32]],[.30,[.43,1.81],[.57,2.22],[.46,2.43]],[-.58,[.43,1.81],[.57,2.24],[.47,2.46]]]);
loft([[-.58,[.43,1.80],[.43,2.20],[.35,2.47]],[-1.45,[.42,1.79],[.41,2.20],[.34,2.46]],[-2.05,[.36,1.74],[.36,2.10],[.28,2.40]],[-2.35,[.25,1.72],[.29,2.00],[.20,2.12]]]);
const prism=(cx,cy,z0,z1,r0,r1,n,off=.5)=>{const a=[...Array(n)].map((_,i)=>(i+off)*2*Math.PI/n),b=a.map(t=>v(cx+r0*Math.cos(t),cy+r0*Math.sin(t),z0)),t=a.map(q=>v(cx+r1*Math.cos(q),cy+r1*Math.sin(q),z1));for(let i=0;i<n;i++)face(b[i],b[(i+1)%n],t[(i+1)%n],t[i]);face(...t);face(...b)};
prism(0,-1.57,2.42,2.52,.23,.21,8);                       // exhaust
prism(0,-2.40,1.95,2.30,.15,.12,6,0);                     // beacon
prism(0,0,2.44,2.98,.13,.08,6,0);                         // mast
const box=(p,q,w,h,p2w=w,p2h=h)=>{const d=[q[0]-p[0],q[1]-p[1]],l=Math.hypot(...d)||1,n=[-d[1]/l,d[0]/l];const ring=(c,w,h)=>[[1,1],[-1,1],[-1,-1],[1,-1]].map(([s,t])=>v(c[0]+n[0]*s*w/2,c[1]+n[1]*s*w/2,c[2]+t*h/2));const a=ring(p,w,h),b=ring(q,p2w,p2h);for(let i=0;i<4;i++)face(a[i],a[(i+1)%4],b[(i+1)%4],b[i]);face(...a);face(...b)};
prism(0,0,2.98,3.18,.20,.17,8);                           // rotor hub and its four grips
for(let k=0;k<4;k++){const t=(k+.5)*Math.PI/2,c=Math.cos(t),s=Math.sin(t);box([.18*c,.18*s,3.08],[.52*c,.52*s,3.08],.17,.12,.13,.10)}
const plate=(pts,axis,t)=>{const a=pts.map(p=>v(...(axis==='x'?[p[0]-t,p[1],p[2]]:[p[0],p[1],p[2]-t]))),b=pts.map(p=>v(...(axis==='x'?[p[0]+t,p[1],p[2]]:[p[0],p[1],p[2]+t]))),n=pts.length;face(...a);face(...b);for(let i=0;i<n;i++)face(a[i],a[(i+1)%n],b[(i+1)%n],b[i])};
for(const s of [1,-1]){
 plate([[.14*s,-3.69,1.645],[1.28*s,-3.69,1.645],[1.28*s,-4.0,1.645],[.14*s,-4.0,1.645]],'z',.025);plate([[.14*s,-4.0,1.645],[1.28*s,-4.0,1.645],[1.28*s,-4.31,1.645],[.14*s,-4.31,1.645]],'z',.025);
 // weapon pylon
 box([.62*s,.40,.80],[1.0*s,.40,.93],.34,.24,.34,.16);box([1.0*s,.38,1.0],[1.26*s,.38,1.03],.56,.17,.56,.14);
 // skids: runner with the turned-up toe, two bent cross tubes
 const run=[[.97*s,-.54,.06],[.97*s,1.72,.06],[.95*s,1.95,.13],[.92*s,2.09,.28]];for(let i=0;i<3;i++)tube(run[i],run[i+1]);
 for(const y of [-.12,1.45]){tube([.95*s,y,.08],[.84*s,y,.28]);tube([.84*s,y,.28],[.58*s,y,.46]);tube([.58*s,y,.46],[0,y,.50])}
}
function tube(p,q){edge(v(...p),v(...q),1.75)}
// swept fin above and below the boom, tail skid wire, tail rotor gearbox
const fx=.17;plate([[fx,-6.17,1.92],[fx,-6.87,3.05],[fx,-7.02,3.10],[fx,-6.43,1.90]],'x',.03);plate([[fx,-6.43,1.90],[fx,-7.02,3.10],[fx,-7.17,3.05],[fx,-6.70,1.90]],'x',.03);
plate([[fx,-6.13,1.84],[fx,-6.62,.96],[fx,-6.78,.96],[fx,-6.41,1.84]],'x',.03);plate([[fx,-6.41,1.84],[fx,-6.78,.96],[fx,-6.93,.98],[fx,-6.67,1.84]],'x',.03);
tube([fx,-6.68,.97],[fx,-7.74,.66]);box([-.06,-6.49,1.965],[-.34,-6.49,1.965],.20,.20,.14,.14);
const edges=[...E.values()];
// ---- drawing
const col=new Uint8Array(SW*SH),zb=new Float32Array(SW*SH);
const tri=(a,b,c,g,bias)=>{const ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);if(Math.abs(ar)<1e-6)return;const x0=Math.max(0,Math.floor(Math.min(a[0],b[0],c[0]))),x1=Math.min(SW-1,Math.ceil(Math.max(a[0],b[0],c[0]))),y0=Math.max(0,Math.floor(Math.min(a[1],b[1],c[1]))),y1=Math.min(SH-1,Math.ceil(Math.max(a[1],b[1],c[1])));
 for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){const px=x+.5,py=y+.5,u=((b[0]-px)*(c[1]-py)-(b[1]-py)*(c[0]-px))/ar,w=((c[0]-px)*(a[1]-py)-(c[1]-py)*(a[0]-px))/ar,t=1-u-w;if(u<0||w<0||t<0)continue;const z=u*a[2]+w*b[2]+t*c[2]+bias,i=y*SW+x;if(z>zb[i]){zb[i]=z;col[i]=g}}};
const disc=(p,r,g,bias)=>{for(let y=Math.max(0,Math.floor(p[1]-r));y<=Math.min(SH-1,p[1]+r);y++)for(let x=Math.max(0,Math.floor(p[0]-r));x<=Math.min(SW-1,p[0]+r);x++){const dx=x+.5-p[0],dy=y+.5-p[1];if(dx*dx+dy*dy<=r*r){const i=y*SW+x,z=p[2]+bias;if(z>zb[i]){zb[i]=z;col[i]=g}}}};
const line=(a,b,w)=>{const dx=b[0]-a[0],dy=b[1]-a[1],l=Math.hypot(dx,dy),r=w*SS/2;disc(a,r,250,.014);disc(b,r,250,.014);if(l<.01)return;const nx=-dy/l*r,ny=dx/l*r,q=[[a[0]+nx,a[1]+ny,a[2]],[b[0]+nx,b[1]+ny,b[2]],[b[0]-nx,b[1]-ny,b[2]],[a[0]-nx,a[1]-ny,a[2]]];tri(q[0],q[1],q[2],250,.014);tri(q[0],q[2],q[3],250,.014)};
const ease=t=>{t=Math.max(0,Math.min(1,t));return t*t*(3-2*t)},rad=Math.PI/180,Y0=-7.80,Y1=3.45;
function frame(f,box){col.fill(0);zb.fill(-1e9);
 let yaw=0,el=90;if(f>=120){yaw=90*ease((f-120)/56);el=90-yaw}if(f>=208){yaw=90*(1-ease((f-208)/24));el=0}
 const wire=Y0+(Y1-Y0)*(f-6)/88,fill=Y0+(Y1-Y0)*(f-22)/92;                                    // how far the drawing has come, lines first, then the skin
 const ca=Math.cos(yaw*rad),sa=Math.sin(yaw*rad),ce=Math.cos(el*rad),se=Math.sin(el*rad),Hh=[-ca,sa,0],R=[-sa,-ca,0],VV=[ce*Hh[0],ce*Hh[1],se],U=[-se*Hh[0],-se*Hh[1],ce];
 const pr=p=>{const d=[p[0]-C[0],p[1]-C[1],p[2]-C[2]],m=a=>a[0]*d[0]+a[1]*d[1]+a[2]*d[2];return[(W/2+SCALE*m(R))*SS,(H/2-SCALE*m(U))*SS,m(VV)]};const P=V.map(pr);if(box){for(const p of P){box[0]=Math.min(box[0],p[0]/SS);box[1]=Math.max(box[1],p[0]/SS);box[2]=Math.min(box[2],p[1]/SS);box[3]=Math.max(box[3],p[1]/SS)}return}
 for(const i of F){if(Math.max(...i.map(k=>V[k][1]))>fill)continue;for(let k=1;k<i.length-1;k++)tri(P[i[0]],P[i[k]],P[i[k+1]],GREY,0)}
 for(const [a,b,w] of edges){let p=V[a],q=V[b];if(p[1]>q[1])[p,q]=[q,p];if(p[1]>wire)continue;if(q[1]>wire){const t=(wire-p[1])/(q[1]-p[1]);q=p.map((c,k)=>c+(q[k]-c)*t)}line(pr(p),pr(q),LINE*w)}
 const o=Buffer.alloc(W*H);for(let y=0;y<H;y++)for(let x=0;x<W;x++){let s=0;for(let j=0;j<SS;j++)for(let i=0;i<SS;i++)s+=col[(y*SS+j)*SW+x*SS+i];o[y*W+x]=Math.round(s/(SS*SS))}return o}
const pick=process.argv[2]&&process.argv[2].split(',').map(Number);
console.log(V.length+' points, '+F.length+' faces, '+edges.length+' lines');
{let b=[1e9,-1e9,1e9,-1e9];for(let f=0;f<240;f+=2)frame(f,b);console.log('stays within x '+b[0].toFixed(0)+'..'+b[1].toFixed(0)+' of 1024, y '+b[2].toFixed(0)+'..'+b[3].toFixed(0)+' of 512')}
if(pick){const n=Math.ceil(Math.sqrt(pick.length));const r=spawnSync(FF,['-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',W+'x'+H,'-i','-','-vf','tile='+n+'x'+Math.ceil(pick.length/n)+':padding=4:color=0x303030','-frames:v','1',OUT+'kiowa_sheet.png'],{input:Buffer.concat(pick.map(f=>frame(f))),maxBuffer:1e9});console.log(String(r.stderr))}
else{const p=spawn(FF,['-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',W+'x'+H,'-r','60','-i','-','-c:v','libvpx','-pix_fmt','yuv420p','-b:v','2200k','-crf','6','-deadline','good','-cpu-used','1','-g','60','-auto-alt-ref','0','-an',OUT+'OH58D_Bootvideo.webm'],{stdio:['pipe','inherit','inherit']});
 (async()=>{for(let f=0;f<240;f++)if(!p.stdin.write(frame(f)))await new Promise(r=>p.stdin.once('drain',r));p.stdin.end()})();p.on('close',c=>console.log('exit',c,fs.statSync(OUT+'OH58D_Bootvideo.webm').size))}
