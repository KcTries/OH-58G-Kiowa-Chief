// who references objects of GO name X (GO or its components): node refsto.js prefab goName
const fs=require('fs');const t=fs.readFileSync(process.argv[2],'utf8');
const docs=t.split(/^--- !u!/m).slice(1);const byId={},goName={},owner={};
for(const d of docs){const m=d.match(/^(\d+) &(-?\d+)/);if(!m)continue;byId[m[2]]=d;
 if(d.split('\n')[1].startsWith('GameObject'))goName[m[2]]=(d.match(/m_Name: (.*)$/m)||[])[1];
 const g=d.match(/m_GameObject: \{fileID: (-?\d+)\}/);if(g)owner[m[2]]=g[1];}
const targets=new Set();for(const id in goName)if(goName[id]===process.argv[3]){targets.add(id);for(const c in owner)if(owner[c]===id)targets.add(c);}
for(const id in byId){const d=byId[id];const typ=d.split('\n')[1];if(typ.startsWith('Transform')||typ.startsWith('GameObject'))continue;
 const lines=d.split('\n');let field='';for(const l of lines){const f=l.match(/^\s*-?\s*([A-Za-z_]+):/);if(f)field=f[1];const r=[...l.matchAll(/fileID: (-?\d+)/g)];for(const x of r)if(targets.has(x[1])&&id!==x[1])console.log(goName[owner[id]]+' '+typ+' field '+field+' -> '+x[1]);}}
