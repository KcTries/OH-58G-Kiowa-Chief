// Inspects the built Kiowa prefab and photographs it. Batch entry point: KiowaCheck.Run -> KiowaMod/work/unity_check.txt + unity_shot_*.png
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static class KiowaCheck
{
    const string Mod = "Assets/Blueprinter/Mods/OH58D_Kiowa", Work = @"C:\Users\user\Desktop\KiowaMod\work";
    static readonly StringBuilder sb = new StringBuilder();
    static void Rep(string s) => sb.AppendLine(s);
    static string PathOf(Transform t) { var s = t.name; while (t.parent != null) { t = t.parent; s = t.name + "/" + s; } return s; }

    public static void Run()
    {
        try
        {
            foreach (var f in new[] { "OH58D_Kiowa", "Kiowa_MMS", "Kiowa_MMR", "Kiowa_MMJ", "Kiowa_AGM_scanner1_quad", "Kiowa_ATGM1_octo", "Kiowa_RocketPod1_double", "Kiowa_AAM3_double", "tacScreen_Kiowa", "StatusDisplay_Kiowa" }) Scan(AssetDatabase.LoadAssetAtPath<GameObject>(Mod + "/" + f + ".prefab"));
            var kiowa = AssetDatabase.LoadAssetAtPath<GameObject>(Mod + "/OH58D_Kiowa.prefab");
            foreach (var n in AssetDatabase.FindAssets("AttackHelo1_PLACEHOLDER t:Prefab").Select(AssetDatabase.GUIDToAssetPath).Where(p => p.EndsWith("/AttackHelo1_PLACEHOLDER.prefab"))) Blades(AssetDatabase.LoadAssetAtPath<GameObject>(n), "Chicane");
            Blades(kiowa, "Kiowa"); Mast(kiowa); Doors(kiowa); Views(kiowa);
            var ui = AssetDatabase.LoadAssetAtPath<GameObject>(Mod + "/tacScreen_Kiowa.prefab");
            foreach (var e in ui.GetComponentsInChildren<EngineTelemetry>(true))
            {
                var name = new SerializedObject(e).FindProperty("engineName").stringValue;
                var hit = kiowa.GetComponentsInChildren<UnitPart>(true).Where(p => p.name == name && p.GetComponent<IEngine>() != null).ToList();
                Rep((hit.Count == 1 ? "ok   " : "BAD  ") + "engine page " + e.name + " -> " + name + " (" + string.Join(",", hit.Select(h => h.GetComponent<IEngine>().GetType().Name)) + ")");
            }
            var cp = kiowa.GetComponentInChildren<Cockpit>(true); Rep("cockpit screen prefab: " + new SerializedObject(cp).FindProperty("tacScreenUIPrefab").objectReferenceValue);
            var ts = kiowa.GetComponentsInChildren<Transform>(true).First(t => t.name == "tacScreen");
            var m = ts.GetComponent<MeshFilter>().sharedMesh; Rep("dash glass: " + m.triangles.Length / 3 + " tris, material " + ts.GetComponent<Renderer>().sharedMaterial.name);
            // seen by the pilots (looking +Z), screen u must grow to the right (+X) and v upward (+Y)
            var v = m.vertices; var uv = m.uv; var tr = m.triangles; int good = 0, bad = 0, side = 0;
            for (int i = 0; i < tr.Length; i += 3)
            {
                Vector3 a = v[tr[i]], b = v[tr[i + 1]], c = v[tr[i + 2]]; Vector2 p = uv[tr[i]], q = uv[tr[i + 1]], r = uv[tr[i + 2]];
                float pa = (b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y), ua = (q.x - p.x) * (r.y - p.y) - (r.x - p.x) * (q.y - p.y);
                if (Mathf.Abs(pa) < 1e-7f || Mathf.Abs(ua) < 1e-9f) side++; else if (Mathf.Sign(pa) == Mathf.Sign(ua)) good++; else bad++;
            }
            Rep((bad == 0 ? "ok   " : "BAD  ") + "screens the right way round: " + good + " good, " + bad + " mirrored, " + side + " edge-on");
            foreach (var j in kiowa.GetComponentsInChildren<AeroPart>(true)) if (j.GetComponent<Collider>() == null) Rep("note part without collider: " + j.name);
            foreach (var f in Directory.GetFiles(Mod, "*.png", SearchOption.AllDirectories)) { var t = AssetDatabase.LoadAssetAtPath<Texture2D>(f.Replace('\\', '/')); Rep("tex " + Path.GetFileName(f) + " " + t.width + "x" + t.height + " " + t.format + (t.width < 32 ? "  PLACEHOLDER" : "")); }
            Status(kiowa);
            Shots(kiowa);
        }
        catch (Exception e) { Rep("CHECK FAILED " + e); }
        File.WriteAllText(Path.Combine(Work, "unity_check.txt"), sb.ToString());
    }

    // what is drawn at spawn, after entering the cockpit view and after leaving it, switched in the order Aircraft.SetCockpitRenderers uses
    static void Views(GameObject prefab)
    {
        var go = Object.Instantiate(prefab); var ac = new SerializedObject(go.GetComponent<Aircraft>());
        List<Renderer> L(string p) { var a = ac.FindProperty(p); return Enumerable.Range(0, a.arraySize).Select(i => a.GetArrayElementAtIndex(i).objectReferenceValue as Renderer).Where(r => r != null).ToList(); }
        var inside = L("cockpitRenderers"); var outside = L("exteriorRenderers"); var kit = go.GetComponentsInChildren<Renderer>(true).Where(r => r.name == "dash_smokes" || r.name == "rack_frame").ToList();
        var guns = go.GetComponentsInChildren<Renderer>(true).Where(r => r.name.StartsWith("rack_rifle_")).ToList();
        Rep((guns.Count == 2 && guns.All(r => !r.enabled && r.GetComponent<MeshFilter>().sharedMesh.name == "utilityHelo1_troops_F" && r.gameObject.layer == 14) ? "ok   " : "BAD  ") + "rifles: the game's troop mesh, off until the plugin cuts them out");
        void Say(string when, bool fp)
        {
            var wrong = (fp ? outside : inside).Where(r => r.enabled).Concat((fp ? inside : outside).Concat(kit).Where(r => !r.enabled)).Select(r => r.name).Distinct().ToList();
            Rep((wrong.Count == 0 && kit.Count == 2 ? "ok   " : "BAD  ") + "view " + when + ": grenades and rack " + (kit.All(r => r.enabled) ? "shown" : "HIDDEN") + (wrong.Count > 0 ? "; wrong: " + string.Join(", ", wrong) : ""));
        }
        void Switch(bool fp) { foreach (var r in inside) r.enabled = fp; foreach (var r in outside) r.enabled = !fp; }
        var worn = new HashSet<Material>(go.GetComponentsInChildren<Renderer>(true).SelectMany(r => r.sharedMaterials)); var bare = new HashSet<string>();
        foreach (var c in go.GetComponentsInChildren<MonoBehaviour>(true)) { if (c == null) continue; var p = new SerializedObject(c).GetIterator(); while (p.Next(true)) if (p.propertyType == SerializedPropertyType.ObjectReference && p.objectReferenceValue is Material pm && pm.name.StartsWith("Kiowa_") && !worn.Contains(pm)) bare.Add(pm.name); }
        Rep(bare.Count == 0 ? "ok   every Kiowa material gets the game's shader" : "BAD  keeps the editor's stand-in shader in the game: " + string.Join(", ", bare));
        foreach (var lm in worn.Where(x => x != null && x.name.StartsWith("Kiowa_") && x.name.EndsWith("Lit"))) Rep((lm.shaderKeywords.Contains("_EMISSION") ? "ok   " : "BAD  ") + lm.name + " glows");
        var unseen = inside.Concat(kit).Where(r => r.gameObject.layer != 3 && r.gameObject.layer != 14).Select(r => r.name).ToList(); Rep(unseen.Count == 0 ? "ok   everything in the cabin is on a layer the cockpit camera draws" : "BAD  the cockpit camera does not draw: " + string.Join(", ", unseen));
        Say("at spawn (outside)", false); Switch(true); Say("first person", true); Switch(false); Say("back outside", false);
        Object.DestroyImmediate(go);
    }

    // crew doors, turned the way Canopy.Animate does it: must swing out and up, leave the cabin and stay on both hinges
    static void Doors(GameObject prefab)
    {
        var go = Object.Instantiate(prefab); go.transform.position = Vector3.zero; go.transform.rotation = Quaternion.identity;
        foreach (var c in go.GetComponentsInChildren<Canopy>(true))
        {
            var h = new SerializedObject(c).FindProperty("canopyHinges").GetArrayElementAtIndex(0); var hinge = (Transform)h.FindPropertyRelative("transform").objectReferenceValue; float ang = h.FindPropertyRelative("hingeAngle").floatValue;
            var mf = hinge.GetChild(0).GetComponent<MeshFilter>(); var v = mf.sharedMesh.vertices; float sd = mf.name.EndsWith("R") ? 1 : -1; Func<List<Vector3>> pts = () => v.Select(p => go.transform.InverseTransformPoint(mf.transform.TransformPoint(p))).ToList();
            hinge.localEulerAngles = Vector3.zero; var a = pts(); hinge.localEulerAngles = Vector3.right * ang; var b = pts(); int rear = Enumerable.Range(0, a.Count).OrderBy(i => a[i].z - a[i].y * 0.2f).First();
            var ax = go.transform.InverseTransformDirection(hinge.right); float still = Enumerable.Range(0, a.Count).Min(i => (a[i] - b[i]).magnitude);
            bool ok = (b[rear].x - a[rear].x) * sd > 0.4f && b[rear].y > a[rear].y + 0.03f && b.Min(p => p.x * sd) > 0.6f && still < 0.02f && Mathf.Abs(Mathf.Atan2(-ax.z, ax.y) * Mathf.Rad2Deg - 32.4f) < 1.5f;
            Rep((ok ? "ok   " : "BAD  ") + "door " + mf.name + " " + ang + " deg: rear edge moves out " + ((b[rear].x - a[rear].x) * sd).ToString("F2") + " m, up " + (b[rear].y - a[rear].y).ToString("F2") + " m; innermost point x " + b.Min(p => p.x * sd).ToString("F2") + "; hinge line leans " + (Mathf.Atan2(-ax.z, ax.y) * Mathf.Rad2Deg).ToString("F1") + " deg back; least-moving point " + (still * 1000).ToString("F0") + " mm");
        }
        Object.DestroyImmediate(go);
    }

    // the mast choices: what each one brings, that the bare aircraft brings neither radar nor jammer, and that nothing sweeps through the blades
    static void Mast(GameObject kiowa)
    {
        Rep((kiowa.GetComponentsInChildren<Radar>(true).Length == 0 && kiowa.GetComponentsInChildren<RadarJammer>(true).Length == 0 ? "ok   " : "BAD  ") + "no radar or jammer built into the aircraft");
        var fe = new SerializedObject(kiowa.GetComponent<FlareEjector>()); var pts = fe.FindProperty("ejectionPoints"); string fp = ""; bool fok = pts.arraySize == 2 && fe.FindProperty("ammo").intValue == 16 && fe.FindProperty("ejectionGrouping").intValue == 1;
        for (int i = 0; i < pts.arraySize; i++)
        {
            var t = (Transform)pts.GetArrayElementAtIndex(i).FindPropertyRelative("transform").objectReferenceValue; var part = (UnitPart)pts.GetArrayElementAtIndex(i).FindPropertyRelative("part").objectReferenceValue; var d = t.forward; var bk = kiowa.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "flareBucket_" + (t.position.x < 0 ? "L" : "R"));
            fok &= d.y < -0.4f && d.x * t.position.x > 0f && Mathf.Abs(d.x) > 0.4f && t.IsChildOf(part.transform) && bk != null && Vector3.Distance(bk.position, t.position) < 0.2f;
            fp += " | " + t.name + " at " + t.position.ToString("F2") + " fires " + d.ToString("F2") + " part " + part.name + " bucket " + (bk != null ? bk.GetComponent<MeshFilter>().sharedMesh.triangles.Length / 3 + " tris " + bk.GetComponent<Renderer>().sharedMaterial.name : "MISSING");
        }
        Rep((fok ? "ok   " : "BAD  ") + "MAST flares: " + fe.FindProperty("ammo").intValue + ", " + fe.FindProperty("ejectionGrouping").intValue + " per press" + fp);
        var las = kiowa.GetComponentsInChildren<LaserDesignator>(true); var eyes = kiowa.GetComponent<TargetDetector>();
        Rep((las.Length == 1 && las[0].GetMaxTargets() == 1 && eyes != null && eyes.GetVisualRange() == 10000f ? "ok   " : "BAD  ") + "MAST bare hull: " + las.Length + " designator, " + las.Sum(l => l.GetMaxTargets()) + " laser marker, optical range " + (eyes != null ? eyes.GetVisualRange() : -1) + " m");
        var set = kiowa.GetComponentInChildren<WeaponManager>(true).hardpointSets.First(h => h.name == "Mast"); var at = set.hardpoints[0].transform;
        var hub = kiowa.GetComponentsInChildren<Transform>(true).First(t => t.name == "rotorhub");
        float top = hub.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.name.StartsWith("blade")).Select(r => r.bounds.max.y).DefaultIfEmpty(0f).Max();
        foreach (var o in set.weaponOptions)
        {
            if (o == null) { Rep("MAST option: Empty"); continue; }
            var p = o.prefab; var r = p.GetComponentInChildren<Radar>(true); var j = p.GetComponentInChildren<RadarJammer>(true); var b = p.GetComponentsInChildren<MeshRenderer>(true).Select(x => x.sharedMaterial.name + "/" + x.GetComponent<MeshFilter>().sharedMesh.triangles.Length / 3);
            var wide = p.GetComponentsInChildren<MeshFilter>(true).Where(x => x.sharedMesh.bounds.extents.x > 0.2f).Select(x => at.position.y + (x.transform.position.y - p.transform.position.y) + x.sharedMesh.bounds.min.y);
            Rep((o.radar == (r != null) && o.countermeasure == (j != null) ? "ok   " : "BAD  ") + "MAST option: " + o.mountName + " [" + o.jsonKey + "] radar " + (r != null ? r.RadarParameters.maxRange + " m, scanner " + (r.GetScanPoint() != null) : "no") + ", jammer " + (j != null ? "yes" : "no") + ", " + o.emptyMass + " kg, cost " + o.emptyCost + ", lod " + p.GetComponent<LODGroup>().lodCount + ", " + string.Join(" ", b) + ", blade tops y " + top.ToString("F2") + ", mount y " + at.position.y.ToString("F2"));
        }
    }

    // draws the saved damage display the way the game does (sprites add light): as drawn, then every part damaged in turn, then all failure markers
    static void Status(GameObject kiowa)
    {
        var def = AssetDatabase.LoadAssetAtPath<AircraftDefinition>(Mod + "/OH58D_Kiowa.asset"); var prefab = def.aircraftParameters.StatusDisplay;
        Rep((prefab.name == "StatusDisplay_Kiowa" ? "ok   " : "BAD  ") + "damage display: " + prefab.name + ", map icon " + def.mapIcon.name + " " + def.mapIcon.rect.size + " size " + def.mapIconSize);
        var ui = Object.Instantiate(prefab); ui.transform.localScale = Vector3.one; ui.transform.position = Vector3.zero; ui.transform.position = -ui.transform.TransformPoint(((RectTransform)ui.transform).rect.center);
        const int K = 4, W = 200 * K, H = 300 * K; var o = new Color[W * 3 * H]; var texts = new StringBuilder();
        var so = new SerializedObject(ui.GetComponent<StatusDisplay>()); var list = so.FindProperty("statusDisplays"); var parts = new HashSet<string>(); 
        var names = new HashSet<string>(kiowa.GetComponentsInChildren<UnitPart>(true).Select(x => x.name));
        for (int i = 0; i < list.arraySize; i++) { var im = (Component)list.GetArrayElementAtIndex(i).FindPropertyRelative("partImage").objectReferenceValue; if (!names.Contains(im.name) || !parts.Add(im.name)) Rep("BAD  damage shape without its own part: " + im.name); }
        Rep((parts.SetEquals(names) ? "ok   " : "BAD  ") + "damage shapes " + parts.Count + " of " + names.Count + " parts");
        int k = 0;
        foreach (var im in ui.GetComponentsInChildren<UnityEngine.UI.Image>(true))
        {
            var rt = (RectTransform)im.transform; bool part = parts.Contains(im.name), marker = !part && im.gameObject != ui; Texture2D t = null;
            var path = im.sprite != null ? AssetDatabase.GetAssetPath(im.sprite) : ""; if (path.EndsWith(".png")) { t = new Texture2D(2, 2); t.LoadImage(File.ReadAllBytes(path)); } 
            var tint = part ? Color.HSVToRGB(k++ * 0.381f % 1f, 0.8f, 1f) : marker ? Color.red : Color.white;
            for (int panel = part ? 1 : marker ? 2 : 0; panel < (part || marker ? (part ? 2 : 3) : 3); panel++)
                for (int y = 0; y < H; y++) for (int x = 0; x < W; x++)
                {
                    var l = rt.InverseTransformPoint(new Vector3((x + 0.5f - W / 2) / K, (y + 0.5f - H / 2) / K, 0)); var r = rt.rect; if (!r.Contains(l)) continue;
                    var c = t != null ? t.GetPixelBilinear((l.x - r.x) / r.width, (l.y - r.y) / r.height) : Color.white * 0.55f; int q = y * W * 3 + x + panel * W; o[q] += new Color(c.r * tint.r, c.g * tint.g, c.b * tint.b);
                }
        }
        foreach (var x in ui.GetComponentsInChildren<UnityEngine.UI.Text>(true)) { var w = x.transform.position; texts.AppendLine(w.x + "|" + w.y + "|" + x.fontSize * x.transform.lossyScale.x + "|" + x.fontSize * x.transform.lossyScale.y + "|" + x.text.Replace("\n", "/") + "|" + (x.font != null ? x.font.name : "?")); }
        var pic = new Texture2D(W * 3, H, TextureFormat.RGB24, false); pic.SetPixels(o.Select(c => new Color(Mathf.Clamp01(Mathf.Max(c.r, .03f)), Mathf.Clamp01(Mathf.Max(c.g, .05f)), Mathf.Clamp01(Mathf.Max(c.b, .09f)))).ToArray());
        File.WriteAllBytes(Path.Combine(Work, "unity_status.png"), pic.EncodeToPNG()); File.WriteAllText(Path.Combine(Work, "unity_status.txt"), texts.ToString()); Object.DestroyImmediate(ui);
    }

    static void Scan(GameObject go)
    {
        int miss = 0, nomesh = 0, nomat = 0, badref = 0;
        foreach (var t in go.GetComponentsInChildren<Transform>(true))
            foreach (var c in t.GetComponents<Component>())
            {
                if (c == null) { miss++; Rep("BAD  missing script on " + PathOf(t)); continue; }
                if (c is MeshFilter mf && mf.sharedMesh == null) { nomesh++; Rep("note no mesh: " + PathOf(t)); }
                if (c is MeshRenderer r && r.sharedMaterials.Any(m => m == null)) { nomat++; Rep("BAD  no material: " + PathOf(t)); }
                if (c is Transform) continue;
                var it = new SerializedObject(c).GetIterator();
                while (it.Next(true)) if (it.propertyType == SerializedPropertyType.ObjectReference && it.objectReferenceValue == null && it.objectReferenceInstanceIDValue != 0) { badref++; Rep("BAD  dangling " + PathOf(t) + " " + c.GetType().Name + "." + it.propertyPath); }
            }
        Rep(go.name + ": missing scripts " + miss + ", no mesh " + nomesh + ", no material " + nomat + ", dangling references " + badref);
    }

    static void Blades(GameObject go, string who)
    {
        var inLod = new HashSet<Renderer>(go.GetComponentsInChildren<LODGroup>(true).SelectMany(g => g.GetLODs()).SelectMany(l => l.renderers));
        var hub = go.GetComponentsInChildren<Transform>(true).First(t => t.name == "rotorhub");
        foreach (var r in hub.GetComponentsInChildren<Renderer>(true)) Rep("LODBLADE " + who + " " + (inLod.Contains(r) ? "in  " : "out ") + (r.enabled ? "" : "(off) ") + PathOf(r.transform).Substring(who.Length));
    }

    static void Shots(GameObject prefab)
    {
        var scene = UnityEditor.SceneManagement.EditorSceneManager.NewScene(UnityEditor.SceneManagement.NewSceneSetup.EmptyScene);
        var go = Object.Instantiate(prefab); go.transform.position = Vector3.zero;
        var mms = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Mod + "/Kiowa_MMS.prefab"), go.GetComponentsInChildren<Transform>(true).First(t => t.name == "mmsMount"), false);
        var sun = new GameObject("sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 1.3f; sun.transform.eulerAngles = new Vector3(45, 150, 0); sun.shadows = LightShadows.Soft;
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(0.45f, 0.48f, 0.52f);
        var ac = new SerializedObject(go.GetComponent<Aircraft>());
        List<Renderer> L(string p) { var a = ac.FindProperty(p); return Enumerable.Range(0, a.arraySize).Select(i => a.GetArrayElementAtIndex(i).objectReferenceValue as Renderer).Where(r => r != null).ToList(); }
        var inside = L("cockpitRenderers"); var outside = L("exteriorRenderers");
        var cam = new GameObject("cam").AddComponent<Camera>(); cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(0.55f, 0.63f, 0.72f); cam.farClipPlane = 500;
        void Shot(string name, Vector3 pos, Vector3 look, float fov, bool fp)
        {
            foreach (var r in inside) r.enabled = fp; foreach (var r in outside) r.enabled = !fp;               // the game's own order
            cam.nearClipPlane = fp ? 0.05f : 0.2f; cam.fieldOfView = fov; cam.transform.position = pos; cam.transform.LookAt(look);
            var rt = new RenderTexture(1280, 800, 24, RenderTextureFormat.ARGB32); cam.targetTexture = rt;
            if (!fp) { cam.clearFlags = CameraClearFlags.SolidColor; cam.cullingMask = ~0; cam.Render(); }
            else                                                                                         // the game's two cameras: the world without layer 3, then only layers 3 and 14 on top
            { cam.clearFlags = CameraClearFlags.SolidColor; cam.cullingMask = ~((1 << 3) | (1 << 7) | (1 << 8) | (1 << 16) | (1 << 18)); cam.nearClipPlane = 0.2f; cam.Render(); cam.clearFlags = CameraClearFlags.Depth; cam.cullingMask = (1 << 3) | (1 << 14); cam.nearClipPlane = 0.01f; cam.Render(); }
           
            RenderTexture.active = rt; var t = new Texture2D(1280, 800, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 1280, 800), 0, 0); t.Apply(); File.WriteAllBytes(Path.Combine(Work, "unity_shot_" + name + ".png"), t.EncodeToPNG()); RenderTexture.active = null; cam.targetTexture = null;
        }
        Shot("outside", new Vector3(5.5f, 1.8f, 7.5f), new Vector3(0, 0.6f, -0.8f), 45, false);
        Shot("rear", new Vector3(-6.5f, 2.5f, -8.5f), new Vector3(0, 0.5f, -2f), 45, false);
        Shot("side", new Vector3(11f, 1.6f, -2.2f), new Vector3(0, 0.6f, -2.2f), 50, false);
        Shot("pilot", new Vector3(0.36f, 0.37f, 1.42f), new Vector3(0.25f, 0.05f, 2.6f), 75, true);
        Shot("seats", new Vector3(0.36f, 0.42f, 1.42f), new Vector3(0.0f, -0.35f, 1.75f), 75, true);
        var hide = go.GetComponentsInChildren<SkinnedMeshRenderer>(true).ToList(); hide.ForEach(r => r.enabled = false);
        Shot("nopilot", new Vector3(0.36f, 0.37f, 1.42f), new Vector3(0.25f, 0.05f, 2.6f), 75, true);
        Shot("seats_nopilot", new Vector3(0.36f, 0.42f, 1.42f), new Vector3(0.0f, -0.35f, 1.75f), 75, true);
        hide.ForEach(r => r.enabled = true);
        foreach (var alt in new[] { "MMR", "MMJ" })
        {
            Object.DestroyImmediate(mms); mms = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(Mod + "/Kiowa_" + alt + ".prefab"), go.GetComponentsInChildren<Transform>(true).First(t => t.name == "mmsMount"), false);
            Shot("mast_" + alt, new Vector3(2.4f, 3.2f, 2.6f), new Vector3(0, 2.3f, 0), 40, false);
        }
        Shot("flare", new Vector3(1.9f, -0.75f, -2.9f), new Vector3(0.36f, -0.36f, -1.7f), 28, false);
        Shot("far", new Vector3(120f, 25f, 120f), new Vector3(0, 0.5f, -1.5f), 6, false);
        // the lamps at dusk, switched the way the game does it (glass takes its glowing material, glow objects on), rotors turning and standing (no bloom here: that is the game camera's)
        sun.intensity = 0.06f; RenderSettings.ambientLight = new Color(0.030f, 0.036f, 0.050f); cam.backgroundColor = new Color(0.016f, 0.022f, 0.036f);
        Shot("lights_off", new Vector3(5.5f, 1.8f, 7.5f), new Vector3(0, 0.6f, -0.8f), 45, false);
        var nl = new SerializedObject(go.GetComponent<NavLights>()).FindProperty("navLights");
        for (int i = 0; i < nl.arraySize; i++)
        {
            var e = nl.GetArrayElementAtIndex(i); ((Renderer)e.FindPropertyRelative("renderer").objectReferenceValue).sharedMaterial = (Material)e.FindPropertyRelative("litMaterial").objectReferenceValue;
            var o = e.FindPropertyRelative("objects"); for (int k = 0; k < o.arraySize; k++) { var g = (GameObject)o.GetArrayElementAtIndex(k).objectReferenceValue; g.SetActive(true); foreach (var p in g.GetComponentsInChildren<ParticleSystem>(true)) p.Simulate(1f, true, true); }
        }
        var lit = go.transform.Find("tipLights").GetComponent<MeshRenderer>().sharedMaterials;
        void Spin(bool fast)
        {
            foreach (var b in go.GetComponentsInChildren<SwashRotor>(true))
            {
                var a = new SerializedObject(b).FindProperty("segments");
                for (int i = 0; i < a.arraySize; i++) { var e = a.GetArrayElementAtIndex(i); ((MeshFilter)e.FindPropertyRelative("meshFilter").objectReferenceValue).sharedMesh = (Mesh)e.FindPropertyRelative(fast ? "fastMesh" : "slowMesh").objectReferenceValue; ((Renderer)e.FindPropertyRelative("meshRenderer").objectReferenceValue).sharedMaterial = i == a.arraySize - 1 ? lit[fast ? 1 : 0] : (Material)e.FindPropertyRelative(fast ? "fastMaterial" : "slowMaterial").objectReferenceValue; }
            }
            foreach (var d in go.GetComponentsInChildren<DuctedFan>(true))
            {
                var so = new SerializedObject(d); var mr = so.FindProperty("meshRenderer").objectReferenceValue as Renderer; if (mr == null) continue;
                ((MeshFilter)so.FindProperty("meshFilter").objectReferenceValue).sharedMesh = (Mesh)so.FindProperty(fast ? "fastMesh" : "slowMesh").objectReferenceValue; mr.sharedMaterial = lit[fast ? 3 : 2];
            }
        }
        Spin(false); Shot("lights_slow", new Vector3(5.5f, 1.8f, 7.5f), new Vector3(0, 0.6f, -0.8f), 45, false);
        Spin(true); Shot("lights_front", new Vector3(5.5f, 1.8f, 7.5f), new Vector3(0, 0.6f, -0.8f), 45, false);
        Shot("lights_rear", new Vector3(-6.5f, 2.9f, -10.5f), new Vector3(0, 0.6f, -2.5f), 45, false);
        Shot("lights_tail", new Vector3(-2.6f, 1.4f, -9.6f), new Vector3(0, 0.6f, -6.2f), 40, false);
        Shot("lights_nose", new Vector3(1.6f, 0.1f, 5.6f), new Vector3(0, -0.4f, 2.9f), 40, false);
        Shot("lights_top", new Vector3(0.1f, 14f, -0.6f), new Vector3(0, 0f, -0.6f), 50, false);
    }
}
