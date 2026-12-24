// print YAML of components on a named GameObject: node compyaml.js prefab goName [filterSubstr]
const fs=require('fs');const t=fs.readFileSync(process.argv[2],'utf8');
const docs=t.split(/^--- !u!/m).slice(1);const byId={};
for(const d of docs){const m=d.match(/^(\d+) &(-?\d+)/);if(m)byId[m[2]]=d;}
for(const id in byId){const d=byId[id];if(!d.split('\n')[1].startsWith('GameObject'))continue;
 const n=(d.match(/m_Name: (.*)$/m)||[])[1];if(n!==process.argv[3])continue;
 const comps=[...d.matchAll(/component: \{fileID: (-?\d+)\}/g)].map(x=>x[1]);
 for(const c of comps){const cd=byId[c];if(!cd)continue;if(process.argv[4]&&!cd.includes(process.argv[4]))continue;console.log('--- '+c+'\n'+cd.split('\n').filter(l=>!/^\s+(serializedVersion|time|value|inSlope|outSlope|tangentMode|weightedMode|inWeight|outWeight): /.test(l)).join('\n'));}}
