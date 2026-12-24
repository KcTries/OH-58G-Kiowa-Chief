// navdump.js <prefab.yaml> <guid map dir>: lists every NavLights entry, lights, light renderers and rotor components with their object paths
const fs=require("fs"),path=require("path");const root=process.argv[3];const G={};
(function walk(d){for(const f of fs.readdirSync(d,{withFileTypes:true})){const p=path.join(d,f.name);if(f.isDirectory())walk(p);else if(f.name.endsWith(".meta")){const m=/guid: (\w+)/.exec(fs.readFileSync(p,"utf8"));if(m)G[m[1]]=f.name.replace(".meta","")}}})(root);
const docs={};for(const d of fs.readFileSync(process.argv[2],"utf8").split(/^--- /m).slice(1)){const m=/^!u!(\d+) &(-?\d+)/.exec(d);docs[m[2]]={t:+m[1],s:d}}
const go={},tr={};for(const [id,d] of Object.entries(docs)){if(d.t===1)go[id]=/m_Name: (.*)/.exec(d.s)[1];if(d.t===4||d.t===224)tr[id]={go:(/m_GameObject: \{fileID: (-?\d+)/.exec(d.s)||[])[1],f:(/m_Father: \{fileID: (-?\d+)/.exec(d.s)||[])[1]}}
const g2t={};for(const [id,t] of Object.entries(tr))g2t[t.go]=id;const P=g=>{let r=[],t=g2t[g];while(t&&tr[t]){r.unshift(go[tr[t].go]);t=tr[t].f}return r.slice(1).join("/")};
const name=id=>{const d=docs[id];if(!d)return "?"+id;if(d.t===1)return P(id);const g=(/m_GameObject: \{fileID: (-?\d+)/.exec(d.s)||[])[1];return P(g)+"#"+d.t};
const res=s=>s.replace(/\{fileID: (-?\d+), guid: (\w+), type: \d+\}/g,(m,a,b)=>"<"+(G[b]||b)+">").replace(/\{fileID: (-?\d+)\}/g,(m,a)=>a==="0"?"null":"["+name(a)+"]");
const pat=new RegExp(process.argv[4]||"zzz","i");
for(const [id,d] of Object.entries(docs)){const g=(/m_GameObject: \{fileID: (-?\d+)/.exec(d.s)||[])[1];const r=res(d.s);
 if(d.t===114&&/navLights:/.test(d.s))console.log("== NavLights\n"+r.slice(r.indexOf("navLights:")));
 else if(d.t===108)console.log("== Light "+P(g)+"\n"+(r.match(/  m_(Type|Color|Intensity|Range|SpotAngle|InnerSpotAngle|RenderMode|Enabled): .*/g)||[]).join(";"));
 else if((d.t===23||d.t===199)&&pat.test(r+P(g)))console.log("== Renderer"+d.t+" "+P(g)+" en="+/m_Enabled: (\d)/.exec(d.s)[1]+" mats="+(/m_Materials:\n((?:  - .*\n)*)/.exec(r)||["",""])[1].trim().replace(/\n/g,""));}
