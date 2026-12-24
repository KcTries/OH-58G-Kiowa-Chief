// node huddump.js <prefab|scene> [rootName] : positions, sizes and texts of the game's 3D HUD objects + script settings (out: JSON to stdout with --json)
const fs=require('fs'),path=require('path');const R='C:/Users/user/Desktop/NuclearOptionAssetRipperOutput_035/AssetRipper_export_0351/ExportedProject/Assets';
const [f,root]=process.argv.slice(2).filter(a=>!a.startsWith('--'));const J=process.argv.includes('--json');
const walk=(d,o=[])=>{for(const e of fs.readdirSync(d,{withFileTypes:true})){const p=d+'/'+e.name;e.isDirectory()?walk(p,o):p.endsWith('.meta')&&o.push(p)}return o};
const G={};for(const d of ['Mesh','Material','Texture2D','Sprite','Scripts','Font','MonoBehaviour'])if(fs.existsSync(R+'/'+d))for(const m of walk(R+'/'+d)){const g=/guid: (\w+)/.exec(fs.readFileSync(m,'utf8'));if(g)G[g[1]]=m.slice(0,-5)}
const D={};for(const b of fs.readFileSync(f,'utf8').replace(/\r/g,'').split(/^--- !u!/m).slice(1)){const m=/^(\d+) &(-?\d+)/.exec(b);if(m)D[m[2]]={t:+m[1],s:b,id:m[2]}}
const v=(s,k)=>{const m=new RegExp('\\b'+k+': \\{([^}]*)\\}').exec(s);if(!m)return null;const o={};for(const q of m[1].split(',')){const [a,b]=q.split(':');o[a.trim()]=+b}return o};
const n=(s,k)=>{const m=new RegExp('^  '+k+': (.*)$','m').exec(s);return m?m[1]:null};const ref=(s,k)=>{const m=new RegExp('\\b'+k+': \\{fileID: (-?\\d+)(?:, guid: (\\w+))?').exec(s);return m?{id:m[1],g:m[2]}:null};
const qm=(q,p)=>{const {x,y,z,w}=q,tx=2*(y*p[2]-z*p[1]),ty=2*(z*p[0]-x*p[2]),tz=2*(x*p[1]-y*p[0]);return [p[0]+w*tx+y*tz-z*ty,p[1]+w*ty+z*tx-x*tz,p[2]+w*tz+x*ty-y*tx]};
const qq=(a,b)=>({w:a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z,x:a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y,y:a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x,z:a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w});
const out=[];
function go(tid,P,depth,on,par){const T=D[tid];if(!T)return;const g=D[ref(T.s,'m_GameObject').id];const name=n(g.s,'m_Name'),act=on&&n(g.s,'m_IsActive')==='1';const lp=v(T.s,'m_LocalPosition'),lq=v(T.s,'m_LocalRotation'),ls=v(T.s,'m_LocalScale');const an=v(T.s,'m_AnchoredPosition');
 let p=[(an?an.x:lp.x),(an?an.y:lp.y),lp.z];const w=qm(P.q,p.map((c,i)=>c*P.s[i])).map((c,i)=>c+P.p[i]);const N={p:depth?w:[0,0,0],q:depth?qq(P.q,lq):{x:0,y:0,z:0,w:1},s:depth?[P.s[0]*ls.x,P.s[1]*ls.y,P.s[2]*ls.z]:[1,1,1]};
 const o={name:par+'/'+name,act,p:N.p.map(c=>+c.toFixed(3)),q:N.q,s:N.s.map(c=>+c.toFixed(3)),rect:v(T.s,'m_SizeDelta'),pivot:v(T.s,'m_Pivot'),mb:[]};
 for(const c of g.s.matchAll(/component: \{fileID: (-?\d+)\}/g)){const C=D[c[1]];if(!C)continue;if(C.t===33){const m=ref(C.s,'m_Mesh');o.mesh=m.g?path.basename(G[m.g]||m.g):m.id}
  if(C.t===23){o.on=n(C.s,'m_Enabled')==='1';const m=/m_Materials:\n\s+- \{fileID: -?\d+(?:, guid: (\w+))?/.exec(C.s);o.mat=m&&m[1]?path.basename(G[m[1]]||m[1]):null}
  if(C.t===114){const sg=ref(C.s,'m_Script');const sn=path.basename(G[sg.g]||sg.g,'.cs');if(/m_text:/.test(C.s)&&/m_fontSize:/.test(C.s)){o.text=n(C.s,'m_text');o.fs=+n(C.s,'m_fontSize');o.auto=n(C.s,'m_enableAutoSizing');o.ha=+n(C.s,'m_HorizontalAlignment');o.va=+n(C.s,'m_VerticalAlignment');o.col=v(C.s,'m_fontColor');const fa=ref(C.s,'m_fontAsset');o.font=fa&&path.basename(G[fa.g]||'?');const mg=v(C.s,'m_margin');o.margin=mg}
   else{const body=C.s.split('\n').filter(l=>/^  \w+: [^{]/.test(l)&&!/^  (m_|serial)/.test(l)).map(l=>l.trim());o.mb.push(sn+(body.length?' ('+body.join(', ')+')':''))}}}
 out.push(o);for(const c of (/m_Children:\n((?:  - \{fileID: -?\d+\}\n)*)/.exec(T.s)||['',''])[1].matchAll(/fileID: (-?\d+)/g))go(c[1],N,depth+1,act,depth?par+'/'+name:name)}
let r;for(const id in D){const d=D[id];if(d.t!==4&&(d.t!==224||process.argv.includes('--t4')))continue;const g=D[(ref(d.s,'m_GameObject')||{}).id];if(!g)continue;if(root?n(g.s,'m_Name')===root:ref(d.s,'m_Father').id==='0'){r=id;break}}
go(r,{p:[0,0,0],q:{x:0,y:0,z:0,w:1},s:[1,1,1]},0,true,'');
if(J)console.log(JSON.stringify(out));else for(const o of out)console.log((o.act?'':'(off) ')+o.name.split('/').slice(1).join('/')+' @'+o.p.map(c=>c.toFixed(2)).join(',')+' s'+o.s.slice(0,2)+(o.mesh?' mesh='+o.mesh+' mat='+o.mat+(o.on?'':' HIDDEN'):'')+(o.text!==undefined?' "'+o.text+'" fs'+o.fs+' ha'+o.ha+' va'+o.va+' '+o.font+' rect '+(o.rect?o.rect.x+'x'+o.rect.y:''):'')+(o.mb.length?' | '+o.mb.join(' | '):''));
