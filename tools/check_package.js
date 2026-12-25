// node check_package.js : every stand-in (_PLACEHOLDER) used by the mod's prefabs/materials must have a reconnect entry in Blueprinter's
// manifest, otherwise it is silently empty in the game. Run after KiowaBuild.Package.
const fs=require('fs'),path=require('path');const A='C:/Users/user/Desktop/BlueprinterEditor_035/Blueprinter-Editor-0.35/Assets/Blueprinter/';
const walk=d=>fs.readdirSync(d,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(d+'/'+e.name):[d+'/'+e.name]);
const G={};for(const f of walk(A+'_donotship').filter(f=>f.endsWith('.meta')))G[/guid: (\w+)/.exec(fs.readFileSync(f,'utf8'))[1]]=path.basename(f,'.meta');
const own=new Set(walk(A+'Mods/OH58D_Kiowa').filter(f=>f.endsWith('.meta')).map(f=>/guid: (\w+)/.exec(fs.readFileSync(f,'utf8'))[1]));
const M=JSON.parse(fs.readFileSync(A+'Generated/patch_manifest.json','utf8').replace(/^\uFEFF/,''));const by={};let locs=0;
for(const p of M.Patches)for(const l of p.PatchLocations){locs++;const a=l.asset.locator.split('/').pop();(by[a]=by[a]||{})[p.GameAsset.asset.name]=((by[a]||{})[p.GameAsset.asset.name]||0)+1}
let bad=0,n=0,unk={};
for(const f of walk(A+'Mods/OH58D_Kiowa').filter(f=>/\.(prefab|mat|asset)$/.test(f))){const t=fs.readFileSync(f,'latin1');if(!t.startsWith('%YAML'))continue;const b=path.basename(f),c={};
 for(const m of t.matchAll(/(\w+): \{fileID: -?\d+, guid: (\w{32}), type: \d\}/g)){if(m[1]==='m_Script'||own.has(m[2])||/^0{16}/.test(m[2]))continue;const g=G[m[2]];if(!g){unk[b+' '+m[1]+' '+m[2]]=1;continue}c[g]=c[g]||new Set();c[g].add(m[1])}
 for(const g in c){n++;const nm=g.replace(/_PLACEHOLDER\.\w+$/,'').replace(/^Shader Graphs_/,'Shader Graphs/');const have=by[b]||{};if(!Object.keys(have).some(k=>k===nm||k.replace(/[\/: ]/g,'_')===nm.replace(/[\/: ]/g,'_')||k.split('/').pop()===nm.split('_').pop())){bad++;console.log('NOT RECONNECTED',b,g,[...c[g]].join(','))}}}
console.log(M.Patches.length+' vanilla assets, '+locs+' places; checked '+n+' uses, '+bad+' not reconnected');
// Blueprinter looks parts up by name path and only finds the first of two brothers with the same name: the other one stays empty in the game.
let same=0;for(const f of walk(A+'Mods/OH58D_Kiowa').filter(f=>f.endsWith('.prefab'))){const o={};for(const m of fs.readFileSync(f,'latin1').split(/^--- /m).slice(1)){const h=/^!u!(\d+) &(-?\d+)/.exec(m);if(h)o[h[2]]=m}
 const name=t=>{const g=/m_GameObject: \{fileID: (-?\d+)/.exec(o[t]||'');return g&&o[g[1]]?/m_Name: (.*)/.exec(o[g[1]])[1].trim():'?'+t};
 for(const i in o){const c=/m_Children:([\s\S]*?)m_Father/.exec(o[i]);if(!c)continue;const n=[...c[1].matchAll(/fileID: (-?\d+)/g)].map(x=>name(x[1]));for(const d of new Set(n.filter((x,k)=>n.indexOf(x)!==k))){same++;console.log('SAME NAME',path.basename(f),name(i)+'/'+d)}}}
console.log(same+' parts with the same name next to each other');
for(const u in unk)console.log('unknown guid:',u);
