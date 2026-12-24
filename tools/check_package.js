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
console.log(M.Patches.length+' vanilla assets, '+locs+' places; checked '+n+' uses, '+bad+' not reconnected');for(const u in unk)console.log('unknown guid:',u);
