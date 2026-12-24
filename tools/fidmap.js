// map component fileIDs to GameObject names in a Unity YAML prefab: node fidmap.js prefab id1 id2 ...
const fs=require('fs');const t=fs.readFileSync(process.argv[2],'utf8');
const docs=t.split(/^--- !u!/m).slice(1);const comp={},go={};
for(const d of docs){const m=d.match(/^(\d+) &(-?\d+)/);if(!m)continue;const id=m[2];
 const g=d.match(/m_GameObject: \{fileID: (-?\d+)\}/);if(g)comp[id]={go:g[1],type:d.split('\n')[1]};
 const n=d.match(/^GameObject:[\s\S]*?m_Name: (.*)$/m);if(d.split('\n')[1].startsWith('GameObject'))go[id]=n?n[1]:'?';}
for(const id of process.argv.slice(3)){const c=comp[id];console.log(id, c?(go[c.go]+' '+c.type):(go[id]?'GO '+go[id]:'?'));}
