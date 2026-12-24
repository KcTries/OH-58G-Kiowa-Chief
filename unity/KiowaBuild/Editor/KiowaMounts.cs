// Hangs every pylon option of the built Kiowa on its hardpoints, photographs it and measures clearances.
// Batch: KiowaCheck.sh-style entry KiowaMounts.Run -> work/unity_mounts.txt, work/mounts/<mount>_{front,side,close}.png
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static class KiowaMounts
{
    const string Mod = "Assets/Blueprinter/Mods/OH58D_Kiowa", Work = @"C:\Users\user\Desktop\KiowaMod\work";
    const float Ground = -1.25f;                                                    // skid bottom, root space
    static readonly StringBuilder sb = new StringBuilder();
    static void Rep(string s) => sb.AppendLine(s);

    static WeaponMount Vanilla(string n) => AssetDatabase.FindAssets(n + "_PLACEHOLDER").Select(AssetDatabase.GUIDToAssetPath).Where(p => Path.GetFileNameWithoutExtension(p) == n + "_PLACEHOLDER").Select(AssetDatabase.LoadAssetAtPath<WeaponMount>).FirstOrDefault(x => x != null);

    public static void Run()
    {
        try { Go(); } catch (Exception e) { Rep("FAILED " + e); }
        File.WriteAllText(Path.Combine(Work, Environment.GetEnvironmentVariable("KIOWA_SIDE") == "L" ? "unity_mounts_L.txt" : "unity_mounts.txt"), sb.ToString());
    }

    // same, with texture coordinates and the texture files each material uses: for rendering the armed aircraft in Blender
    public static void Textured()
    {
        var dir = Path.Combine(Work, "mounts", "tex"); Directory.CreateDirectory(dir); var ci = System.Globalization.CultureInfo.InvariantCulture; var mats = new HashSet<Material>();
        foreach (var n in new[] { "IRMS1_single", "ECMPod1", "Kiowa_AGM_scanner1_quad", "AGM1_single", "AGM1_double_compact", "RocketPod1_single", "Rocket2_4Pod", "gun_12.7mm_pod", "gun_20mm_pod", "ATGM1_quad", "IRMS1_double", "AGM1_quad", "AGM_heavy_single", "AGM_heavy_double", "RocketPod1_triple", "AAM3_double", "AAM3_double_internal", "IRMS1_triple", "AAM1_single", "Kiowa_ATGM1_octo", "Kiowa_RocketPod1_double", "Kiowa_AAM3_double" })
        {
            var pf = n.StartsWith("Kiowa") ? AssetDatabase.LoadAssetAtPath<GameObject>(Mod + "/" + n + ".prefab") : Vanilla(n).prefab; var go = Object.Instantiate(pf); go.transform.position = Vector3.zero; var o = new StringBuilder(); int off = 1;
            foreach (var r in go.GetComponentsInChildren<MeshRenderer>(false))
            {
                var mf = r.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null || !r.enabled) continue; var m = mf.sharedMesh; var uv = m.uv; var nr = m.normals; o.AppendLine("o " + r.name.Replace(" ", "_"));
                for (int i = 0; i < m.vertexCount; i++)
                {
                    var w = r.transform.TransformPoint(m.vertices[i]); var u = uv.Length > i ? uv[i] : Vector2.zero; var q = nr.Length > i ? r.transform.TransformDirection(nr[i]) : Vector3.up;
                    o.AppendLine(string.Format(ci, "v {0:F5} {1:F5} {2:F5}\nvt {3:F5} {4:F5}\nvn {5:F4} {6:F4} {7:F4}", w.x, w.z, w.y, u.x, u.y, q.x, q.z, q.y));
                }
                bool flip = r.transform.lossyScale.x * r.transform.lossyScale.y * r.transform.lossyScale.z > 0;
                for (int k = 0; k < m.subMeshCount; k++)
                {
                    var mt = r.sharedMaterials[Mathf.Min(k, r.sharedMaterials.Length - 1)]; if (mt == null) continue; mats.Add(mt); o.AppendLine("usemtl " + mt.name.Replace(" ", "_")); var t = m.GetTriangles(k);
                    for (int i = 0; i < t.Length; i += 3) { int x = t[i] + off, y = t[i + (flip ? 2 : 1)] + off, z = t[i + (flip ? 1 : 2)] + off; o.AppendLine("f " + x + "/" + x + "/" + x + " " + y + "/" + y + "/" + y + " " + z + "/" + z + "/" + z); }
                }
                off += m.vertexCount;
            }
            File.WriteAllText(Path.Combine(dir, n + ".obj"), o.ToString()); Object.DestroyImmediate(go);
        }
        foreach (var mt in mats) { Rep("MAT " + mt.name.Replace(" ", "_") + " shader " + mt.shader.name + (mt.HasProperty("_BaseColor") ? " color " + mt.GetColor("_BaseColor") : "")); foreach (var t in mt.GetTexturePropertyNames()) if (mt.GetTexture(t) != null) Rep("  " + t + " = " + AssetDatabase.GetAssetPath(mt.GetTexture(t))); }
        File.WriteAllText(Path.Combine(dir, "materials.txt"), sb.ToString());
    }

    // writes each vanilla mount as an OBJ in hardpoint space (Blender axes: x right, y forward, z up) for fitting the adapters
    public static void Shapes()
    {
        Directory.CreateDirectory(Path.Combine(Work, "mounts")); var ci = System.Globalization.CultureInfo.InvariantCulture;
        foreach (var n in new[] { "RocketPod1_single", "Rocket2_4Pod", "AGM1_double_compact", "AGM_scanner1_double_compact", "IRMS1_double", "gun_12.7mm_pod", "gun_20mm_pod", "ATGM1_quad", "AGM1_quad", "IRMS1_single", "IRMS1_triple", "ECMPod1" })
        {
            var go = Object.Instantiate(Vanilla(n).prefab); go.transform.position = Vector3.zero; var o = new StringBuilder(); int off = 1;
            foreach (var r in go.GetComponentsInChildren<MeshRenderer>(false))
            {
                var mf = r.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null || !r.enabled) continue; o.AppendLine("o " + r.name + "_" + (r.sharedMaterial != null ? r.sharedMaterial.name.Replace(" ", "_") : "none"));
                foreach (var v in mf.sharedMesh.vertices) { var w = r.transform.TransformPoint(v); o.AppendLine(string.Format(ci, "v {0:F5} {1:F5} {2:F5}", w.x, w.z, w.y)); }
                var t = mf.sharedMesh.triangles; bool flip = r.transform.lossyScale.x * r.transform.lossyScale.y * r.transform.lossyScale.z > 0; for (int i = 0; i < t.Length; i += 3) o.AppendLine("f " + (t[i] + off) + " " + (t[i + (flip ? 1 : 2)] + off) + " " + (t[i + (flip ? 2 : 1)] + off)); off += mf.sharedMesh.vertexCount;
                Rep(n + "/" + r.name + " mat " + (r.sharedMaterial != null ? r.sharedMaterial.name : "-") + " at " + r.transform.position.ToString("F3") + " bounds " + r.bounds.min.ToString("F2") + r.bounds.max.ToString("F2"));
            }
            File.WriteAllText(Path.Combine(Work, "mounts", n + ".obj"), o.ToString()); Object.DestroyImmediate(go);
        }
        File.WriteAllText(Path.Combine(Work, "unity_mount_shapes.txt"), sb.ToString());
    }

    static void Go()
    {
        Directory.CreateDirectory(Path.Combine(Work, "mounts"));
        UnityEditor.SceneManagement.EditorSceneManager.NewScene(UnityEditor.SceneManagement.NewSceneSetup.EmptyScene);
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(Mod + "/OH58D_Kiowa.prefab"); var go = Object.Instantiate(prefab); go.transform.position = Vector3.zero; go.name = "OH58D_Kiowa";
        var wm = go.GetComponentInChildren<WeaponManager>(true); int side = Environment.GetEnvironmentVariable("KIOWA_SIDE") == "L" ? 0 : 1; float sx = side == 1 ? 1f : -1f; var set = wm.hardpointSets[side];                     // right pylon
        var list = set.weaponOptions.Where(x => x != null).ToList();
        foreach (var n in Environment.GetEnvironmentVariable("KIOWA_MOUNTS")?.Split(',') ?? new string[0]) { var v = Vanilla(n); if (v == null) Rep("no such mount " + n); else if (!list.Contains(v)) list.Add(v); }
        var hp = set.hardpoints[0]; Rep("hardpoint at " + hp.transform.position.ToString("F3") + " up " + hp.transform.up + " fwd " + hp.transform.forward + ", ground clearance of rack " + (hp.transform.position.y - Ground).ToString("F2"));
        var ac = new SerializedObject(go.GetComponent<Aircraft>());
        List<Renderer> L(string p) { var a = ac.FindProperty(p); return Enumerable.Range(0, a.arraySize).Select(i => a.GetArrayElementAtIndex(i).objectReferenceValue as Renderer).Where(r => r != null).ToList(); }
        foreach (var r in L("cockpitRenderers")) r.enabled = false; foreach (var r in L("exteriorRenderers")) r.enabled = true;
        // exact surfaces of the airframe to measure against
        foreach (var c in go.GetComponentsInChildren<Collider>(true)) c.enabled = false;
        var body = new Dictionary<Collider, string>();
        foreach (var part in go.GetComponentsInChildren<UnitPart>(true))
        {
            if (!part.TryGetComponent<MeshFilter>(out var mf) || mf.sharedMesh == null || part.name.StartsWith("rotor") || part.name.StartsWith("tail")) continue;
            var h = new GameObject("probe"); h.transform.SetPositionAndRotation(part.transform.position, part.transform.rotation); h.transform.localScale = part.transform.lossyScale; h.layer = 31; var mc = h.AddComponent<MeshCollider>(); mc.sharedMesh = mf.sharedMesh; body[mc] = part.name;
        }
        Physics.queriesHitBackfaces = true; Physics.SyncTransforms();
        var sun = new GameObject("sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 1.4f; sun.transform.eulerAngles = new Vector3(40, 200, 0);
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(0.55f, 0.58f, 0.62f);
        var cam = new GameObject("cam").AddComponent<Camera>(); cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(0.62f, 0.7f, 0.78f); cam.nearClipPlane = 0.1f; cam.farClipPlane = 60;
        void Shot(string name, Vector3 pos, Vector3 look, float ortho, float fov)
        {
            cam.orthographic = ortho > 0; cam.orthographicSize = ortho; cam.fieldOfView = fov; cam.transform.position = pos; cam.transform.LookAt(look);
            var rt = new RenderTexture(900, 640, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 }; cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt; var t = new Texture2D(900, 640, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 900, 640), 0, 0); t.Apply();
            File.WriteAllBytes(Path.Combine(Work, "mounts", name + ".png"), t.EncodeToPNG()); RenderTexture.active = null; cam.targetTexture = null; rt.Release();
        }
        // the end pylon and its tube first (against the airframe), then left hanging and measured against every main weapon
        var ends = new List<(MeshFilter mf, string what)>(); int endLeft = wm.hardpointSets[2 + side].weaponOptions.Count(x => x != null);
        var jobs = wm.hardpointSets[2 + side].weaponOptions.Where(x => x != null).Select(x => (m: x, bs: 2)).Concat(list.Select(x => (m: x, bs: 0))).ToList();
        foreach (var (m, bs) in jobs)
        {
            hp = wm.hardpointSets[bs + side].hardpoints[0];
            var objs = new List<GameObject>();
            foreach (int k in new[] { 0, 1 }) { var s = Object.Instantiate(m.prefab, wm.hardpointSets[bs + k].hardpoints[0].transform); var seat = s.transform.parent.Find("seat_" + m.jsonKey); if (seat != null) s.transform.localPosition = seat.localPosition; else if (bs == 0) Rep("NO SEAT for " + m.name); objs.Add(s); foreach (var c in s.GetComponentsInChildren<Collider>(true)) c.enabled = false; }
            foreach (int k in new[] { 0, 1 }) { var h = wm.hardpointSets[bs + k].hardpoints[0]; h.mount = default; ShowFor(h, m); }
            Physics.SyncTransforms();
            var inst = objs[side]; Bounds b = default; bool first = true; var hits = new Dictionary<string, int>(); float near = 9f; string nearWhat = "-"; int tris = 0;
            foreach (var r in inst.GetComponentsInChildren<Renderer>(false))
            {
                if (!(r is MeshRenderer) || !r.enabled || !r.TryGetComponent<MeshFilter>(out var mf) || mf.sharedMesh == null) continue;
                var v = mf.sharedMesh.vertices.Select(r.transform.TransformPoint).ToArray(); var t = mf.sharedMesh.triangles; tris += t.Length / 3;
                foreach (var p in v) { if (first) { b = new Bounds(p, Vector3.zero); first = false; } else b.Encapsulate(p); }
                for (int i = 0; i < t.Length; i += 3) for (int e = 0; e < 3; e++)
                    { var a = v[t[i + e]]; var c = v[t[i + (e + 1) % 3]]; if (Physics.Linecast(a, c, out var hit, 1 << 31)) { hits.TryGetValue(body[hit.collider], out int n); hits[body[hit.collider]] = n + 1; } }
                for (int i = 0; i < v.Length; i += Mathf.Max(1, v.Length / 400))
                    foreach (var c in Physics.OverlapSphere(v[i], Mathf.Min(near, 0.4f), 1 << 31))
                    {
                        if (body[c].StartsWith("pylon")) continue; float lo = 0, hi = Mathf.Min(near, 0.4f);
                        for (int q = 0; q < 9; q++) { float mid = (lo + hi) / 2; if (Physics.OverlapSphere(v[i], mid, 1 << 31).Contains(c)) hi = mid; else lo = mid; }
                        if (hi < near) { near = hi; nearWhat = body[c]; }
                    }
            }
            // a turret swings: which angles touch the airframe or would shoot it (yaw +outboard)
            var tur = inst.GetComponentInChildren<Turret>(); var elT = tur != null ? inst.GetComponentsInChildren<Transform>().FirstOrDefault(x => x.name == "elevation") : null;
            if (elT != null)
            {
                Physics.SyncTransforms(); var edges = new List<(Transform t, Vector3 a, Vector3 b)>();
                foreach (var mf in inst.GetComponentsInChildren<MeshFilter>()) { var v = mf.sharedMesh.vertices; var t = mf.sharedMesh.triangles; for (int i = 0; i < t.Length; i += 3) for (int e = 0; e < 3; e++) if (t[i + e] < t[i + (e + 1) % 3]) edges.Add((mf.transform, v[t[i + e]], v[t[i + (e + 1) % 3]])); }
                Rep("    swing (rows elevation, columns yaw outboard; # touches, x shoots the airframe, . free)"); Rep("      yaw " + string.Join("", Enumerable.Range(0, 25).Select(i => ((i - 12) * 10).ToString().PadLeft(5))));
                foreach (int el in new[] { 10, 0, -10, -20, -30, -45 })
                {
                    var row = new StringBuilder();
                    for (int yw = -120; yw <= 120; yw += 10)
                    {
                        tur.transform.localEulerAngles = new Vector3(0, sx * yw, 0); elT.localEulerAngles = new Vector3(-el, 0, 0);
                        bool touch = edges.Any(q => Physics.Linecast(q.t.TransformPoint(q.a), q.t.TransformPoint(q.b), 1 << 31)); var gn = inst.GetComponentInChildren<Weapon>().transform; bool shoot = Physics.SphereCast(gn.position, .12f, elT.forward, out _, 15f, 1 << 31);
                        row.Append((touch ? "#" : "") .PadLeft(4) + (shoot ? "x" : touch ? " " : "."));
                    }
                    Rep("      " + el.ToString().PadLeft(3) + " " + row);
                }
                tur.transform.localEulerAngles = Vector3.zero; elT.localEulerAngles = Vector3.zero;
            }
            // line of fire: a round as fat as the missile, straight ahead from every weapon
            var block = new List<string>();
            foreach (var w in inst.GetComponentsInChildren<Weapon>())
            {
                var rad = 0.09f; var o = w.transform.position + w.transform.forward * 0.1f; if (Physics.SphereCast(o, rad, w.transform.forward, out var hit, 12f, 1 << 31)) block.Add(w.name + " hits " + body[hit.collider] + " after " + hit.distance.ToString("F2"));
            }
            Rep($"{m.name.Replace("_PLACEHOLDER", "")} \"{m.mountName}\": box x {b.min.x:F2}..{b.max.x:F2} y {b.min.y:F2}..{b.max.y:F2} z {b.min.z:F2}..{b.max.z:F2}; top is {(b.max.y - hp.transform.position.y) * 100:F0} cm above rack bottom, ground {(b.min.y - Ground) * 100:F0} cm, nearest {nearWhat} {near * 100:F0} cm, {tris} tris");
            Rep("    crosses: " + (hits.Count == 0 ? "nothing" : string.Join(", ", hits.Select(x => x.Key + " x" + x.Value))) + "; fire: " + (block.Count == 0 ? "clear" : string.Join("; ", block.Distinct())));
            string nm = (side == 0 ? "L_" : "") + m.name.Replace("_PLACEHOLDER", ""); var hpP = hp.transform.position;
            Shot(nm + "_front", new Vector3(hpP.x - sx * .15f, hpP.y - .2f, 9f), new Vector3(hpP.x - sx * .15f, hpP.y - .2f, 0f), .75f, 0);
            Shot(nm + "_side", new Vector3(sx * 8f, hpP.y - .15f, hpP.z), new Vector3(0, hpP.y - .15f, hpP.z), 1.15f, 0);
            Shot(nm + "_close", hpP + new Vector3(sx * 1.5f, .35f, 1.9f), hpP + new Vector3(sx * -.05f, -.13f, 0), 0, 42);
            if (bs == 0) { foreach (var x in objs) Object.DestroyImmediate(x); continue; }
            foreach (var mf in inst.GetComponentsInChildren<MeshFilter>().Concat(go.GetComponentsInChildren<MeshFilter>().Where(q => q.name == "endpylon_" + (side == 0 ? "L_" : "R_") + m.jsonKey))) ends.Add((mf, mf.name.StartsWith("endpylon") ? "end_arm" : "end_" + m.jsonKey));
            if (--endLeft > 0) { foreach (var x in objs) x.SetActive(false); continue; }          // measured against every end store, photographed with the last one
            foreach (var (mf, what) in ends)
            { var h = new GameObject("probe"); h.transform.SetPositionAndRotation(mf.transform.position, mf.transform.rotation); h.transform.localScale = mf.transform.lossyScale; h.layer = 31; var mc = h.AddComponent<MeshCollider>(); mc.sharedMesh = mf.sharedMesh; body[mc] = what; }
        }
    }

    // same choice the game makes in Hardpoint.ShowPylon
    static void ShowFor(Hardpoint h, WeaponMount m)
    {
        var f = typeof(Hardpoint).GetField("pylonOptions", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance); if (!(f.GetValue(h) is Array a)) return; bool done = false;
        foreach (var o in a)
        {
            var mt = (WeaponMount)o.GetType().GetField("mount", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).GetValue(o); var rr = (Renderer)o.GetType().GetField("renderer", System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance).GetValue(o);
            bool on = !done && (mt == null || mt == m); if (rr != null) rr.enabled = on; done |= on;
        }
    }
}
