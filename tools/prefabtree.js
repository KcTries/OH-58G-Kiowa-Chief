// Dump a Unity YAML prefab (AssetRipper export) as a hierarchy with components.
// usage: node prefabtree.js <prefab> [--fields Type1,Type2] [--pos]
const fs = require('fs'), path = require('path');
const file = process.argv[2];
const args = process.argv.slice(3);
const fieldTypes = (args.includes('--fields') ? args[args.indexOf('--fields') + 1] : '').split(',').filter(Boolean);
const showPos = args.includes('--pos');
const assetsRoot = file.slice(0, file.replace(/\\/g, '/').lastIndexOf('/Assets/') + 8);

// guid -> script name
const guidName = {};
function scanMeta(dir) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) scanMeta(p);
    else if (e.name.endsWith('.cs.meta')) {
      const m = /guid: ([0-9a-f]+)/.exec(fs.readFileSync(p, 'utf8'));
      if (m) guidName[m[1]] = e.name.slice(0, -8);
    }
  }
}
const cache = path.join(__dirname, 'guidcache.json');
if (fs.existsSync(cache)) Object.assign(guidName, JSON.parse(fs.readFileSync(cache, 'utf8')));
else { scanMeta(path.join(assetsRoot, 'Scripts')); fs.writeFileSync(cache, JSON.stringify(guidName)); }

const text = fs.readFileSync(file, 'utf8');
const docs = {};
for (const chunk of text.split(/^--- /m).slice(1)) {
  const h = /^!u!(\d+) &(-?\d+)/.exec(chunk);
  if (!h) continue;
  const body = chunk.slice(chunk.indexOf('\n') + 1);
  const type = /^(\w+):/.exec(body)[1];
  docs[h[2]] = { cls: +h[1], id: h[2], type, body };
}
const ref = (s, key) => { const m = new RegExp('\\b' + key + ': \\{fileID: (-?\\d+)').exec(s); return m ? m[1] : null; };
const goName = id => { const m = /m_Name: (.*)/.exec(docs[id].body); return m ? m[1] : '?'; };
const transforms = Object.values(docs).filter(d => d.type === 'Transform' || d.type === 'RectTransform');
const byGO = {};
for (const d of Object.values(docs)) {
  const go = ref(d.body, 'm_GameObject');
  if (go && d.type !== 'Transform' && d.type !== 'RectTransform') (byGO[go] = byGO[go] || []).push(d);
}
function compLabel(d) {
  if (d.type === 'MonoBehaviour') {
    const g = /m_Script: \{fileID: -?\d+, guid: ([0-9a-f]+)/.exec(d.body);
    return g ? (guidName[g[1]] || 'MB:' + g[1].slice(0, 6)) : 'MB?';
  }
  return d.type;
}
function vec(s, key) {
  const m = new RegExp(key + ': \\{x: ([-\\d.e]+), y: ([-\\d.e]+), z: ([-\\d.e]+)').exec(s);
  return m ? `(${(+m[1]).toFixed(3)},${(+m[2]).toFixed(3)},${(+m[3]).toFixed(3)})` : '';
}
function print(t, depth) {
  const go = ref(t.body, 'm_GameObject');
  const comps = (byGO[go] || []).map(compLabel);
  let line = '  '.repeat(depth) + goName(go) + (comps.length ? '  [' + comps.join(', ') + ']' : '');
  if (showPos) line += '  p' + vec(t.body, 'm_LocalPosition') + ' r' + vec(t.body, 'm_LocalRotation');
  console.log(line);
  for (const d of byGO[go] || []) {
    if (fieldTypes.includes(compLabel(d)) || fieldTypes.includes('*')) {
      const lines = d.body.split('\n').filter(l => !/m_ObjectHideFlags|m_CorrespondingSourceObject|m_PrefabInstance|m_PrefabAsset|m_GameObject|m_Enabled|m_EditorHideFlags|m_Script|m_EditorClassIdentifier|^\w+:$/.test(l));
      for (const l of lines) if (l.trim()) console.log('  '.repeat(depth + 2) + '| ' + l.trim());
    }
  }
  const kids = [...t.body.matchAll(/- \{fileID: (-?\d+)\}/g)].map(m => m[1]);
  const childBlock = /m_Children:\n((?:\s+- \{fileID: -?\d+\}\n)*)/.exec(t.body);
  const childIds = childBlock ? [...childBlock[1].matchAll(/fileID: (-?\d+)/g)].map(m => m[1]) : [];
  for (const c of childIds) if (docs[c]) print(docs[c], depth + 1);
}
const roots = transforms.filter(t => ref(t.body, 'm_Father') === '0');
for (const r of roots) print(r, 0);
