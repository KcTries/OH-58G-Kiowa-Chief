// node statusdump.js <prefab> : prints a status display prefab (hierarchy, rects, sprites, colours, scripts)
const fs=require('fs'),path=require('path');const A='C:/Users/user/Desktop/BlueprinterEditor_035/Blueprinter-Editor-0.35/Assets/Blueprinter/';
const G={};for(const d of ['_donotship/Sprite','_donotship/Texture2D','_donotship/GameObject','_donotship/AudioClip','_donotship/Material','_donotship/MonoBehaviour'])if(fs.existsSync(A+d))for(const f of fs.readdirSync(A+d))if(f.endsWith('.meta')){const m=/guid: (\w+)/.exec(fs.readFileSync(A+d+'/'+f,'utf8'));if(m)G[m[1]]=f.replace(/_PLACEHOLDER.*/,'')}
const t=fs.readFileSync(process.argv[2],'utf8').replace(/\r/g,'');const o={};for(const b of t.split(/^--- /m).slice(1)){const m=/^!u!(\d+) &(-?\d+)[^\n]*\n(\w+):/.exec(b);if(m)o[m[2]]={c:m[1],n:m[3],b}}
const g=(b,k)=>{const m=new RegExp('^  '+k+': (.*)$','m').exec(b);return m&&m[1]},id=s=>/fileID: (-?\d+)/.exec(s||'')?.[1];
const go={};for(const i in o){const x=o[i];if(x.c==='1')go[i]={name:g(x.b,'m_Name'),act:g(x.b,'m_IsActive'),c:[]}}
for(const i in o){const p=id(g(o[i].b,'m_GameObject'));if(p&&go[p])go[p].c.push(i)}
const rn=r=>{const x=o[r];return x?go[id(g(x.b,'m_GameObject'))]?.name:r};
const v=s=>(s||'').replace(/[{}]/g,'').replace(/[xyzwrgba]: /g,'');
function pr(ti,d){const x=o[ti],e=go[id(g(x.b,'m_GameObject'))];console.log('  '.repeat(d)+e.name+(e.act==='0'?' [off]':'')+' pos('+v(g(x.b,'m_AnchoredPosition')||g(x.b,'m_LocalPosition'))+') size('+v(g(x.b,'m_SizeDelta'))+') scl('+v(g(x.b,'m_LocalScale'))+') rot('+v(g(x.b,'m_LocalEulerAnglesHint'))+')');
 for(const c of e.c){const y=o[c];if(y.c==='114'){const s=/m_Sprite: .*guid: (\w+)/.exec(y.b);let l='';if(s)l='Image '+(G[s[1]]||s[1])+' col '+v(g(y.b,'m_Color'))+' pres '+g(y.b,'m_PreserveAspect');else l=y.b.split('\n').slice(11).map(q=>q.trim()).join(' | ').replace(/fileID: (-?\d+)/g,(m,q)=>o[q]?'->'+(rn(q)||q):m).slice(0,1500);console.log('  '.repeat(d)+'  * '+l)}}
 for(const m of x.b.matchAll(/^  - \{fileID: (-?\d+)\}/gm))if(o[m[1]]&&/224|^4$/.test(o[m[1]].c))pr(m[1],d+1)}
for(const i in o)if((o[i].c==='224'||o[i].c==='4')&&id(g(o[i].b,'m_Father'))==='0')pr(i,0);
