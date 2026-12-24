// node check_hooks.js <decompiled dir> : every [HarmonyPatch] method and FieldRefAccess field in plugin/Plugin.cs must be declared, with that type, in the class it names
const fs=require('fs'),path=require('path');const D=process.argv[2],s=fs.readFileSync(path.join(__dirname,'../plugin/Plugin.cs'),'utf8');const F={};
const walk=d=>{for(const e of fs.readdirSync(d,{withFileTypes:true}))e.isDirectory()?walk(d+'/'+e.name):e.name.endsWith('.cs')&&(F[e.name.slice(0,-3)]??=d+'/'+e.name)};walk(D);
let n=0,bad=0;const say=(ok,t)=>{n++;if(!ok){bad++;console.log('MISSING',t)}};const src=c=>F[c]?fs.readFileSync(F[c],'utf8'):'';
for(const m of s.matchAll(/\[HarmonyPatch\(typeof\((\w+)\), (?:"(\w+)"|nameof\(\w+\.(\w+)\))/g)){const k=m[2]||m[3];say(new RegExp('(?:public|private|protected|internal)[^;=\\n]*\\b'+k+'\\(').test(src(m[1])),m[1]+'.'+k+'()')}
for(const m of s.matchAll(/FieldRefAccess<([\w.]+), ([^>]+(?:<[^>]*>)?(?:\[\])?)>\("(\w+)"\)/g)){const c=m[1].split('.')[0],t=m[2].split('.').pop().replace(/[\[\]<>]/g,'\\$&');say(new RegExp('^\\t+(?:public|private|protected|internal)[^(\\n]*\\b'+t+' '+m[3]+'(?:;| =)','m').test(src(c)),m[1]+'.'+m[3]+' : '+m[2])}
console.log(n+' hooks checked, '+bad+' missing');
