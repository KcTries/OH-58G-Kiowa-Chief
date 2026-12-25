// Builds the OH-58G Kiowa Chief mod from the Blender export (KiowaMod/work) by cloning the
// vanilla SAH-46 Chicane prefab and rebuilding it around the Kiowa meshes.
// Batch entry points: KiowaBuild.Import, KiowaBuild.Build, KiowaBuild.Package.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;
using Object = UnityEngine.Object;

public static class KiowaBuild
{
    const string ModName = "OH58D_Kiowa";
    const string Mod = "Assets/Blueprinter/Mods/" + ModName;
    const string Work = @"C:\Users\user\Desktop\KiowaMod\work";
    const string OutDir = @"C:\Users\user\Desktop\KiowaMod\build";
    const string JsonKey = "OH58D_Kiowa";
    // the version is written once, in the plugin
    static string Version => System.Text.RegularExpressions.Regex.Match(File.ReadAllText(@"C:\Users\user\Desktop\KiowaMod\plugin\Plugin.cs"), "Version = \"([0-9.]+)\"").Groups[1].Value;
    const float GroundY = -1.25f;          // ground plane in prefab space (root sits 1.25 m above it)

    static void Log(string s) => Debug.Log("[Kiowa] " + s);
    static readonly StringBuilder report = new StringBuilder();
    static void Rep(string s) { report.AppendLine(s); Log(s); }

    // ------------------------------------------------------------------ assets
    static T FindPlaceholder<T>(string name) where T : Object
    {
        foreach (var guid in AssetDatabase.FindAssets(name + "_PLACEHOLDER"))
        {
            var path = AssetDatabase.GUIDToAssetPath(guid);
            if (Path.GetFileNameWithoutExtension(path) != name + "_PLACEHOLDER") continue;
            var asset = AssetDatabase.LoadAssetAtPath<T>(path);
            if (asset != null) return asset;
            foreach (var sub in AssetDatabase.LoadAllAssetsAtPath(path))
                if (sub is T t) return t;
        }
        throw new Exception("Placeholder not found: " + name + " (" + typeof(T).Name + ")");
    }

    static void EnsureFolder(string path)
    {
        if (AssetDatabase.IsValidFolder(path)) return;
        var parent = Path.GetDirectoryName(path).Replace('\\', '/');
        EnsureFolder(parent);
        AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
    }

    // Create or overwrite in place (keeps GUIDs stable between builds).
    static T SaveAsset<T>(T obj, string path) where T : Object
    {
        var existing = AssetDatabase.LoadAssetAtPath<T>(path);
        if (existing == null) { AssetDatabase.CreateAsset(obj, path); return obj; }
        obj.name = existing.name;
        EditorUtility.CopySerialized(obj, existing);
        EditorUtility.SetDirty(existing);
        return existing;
    }

    // ------------------------------------------------------------------ step 1: import
    public static void Import()
    {
        foreach (var f in new[] { Mod, Mod + "/Model", Mod + "/Materials", Mod + "/Textures", Mod + "/Liveries" })
            EnsureFolder(f);
        foreach (var fbx in new[] { "Kiowa.fbx", "Kiowa_Parts.fbx", "Kiowa_LOD.fbx", "Kiowa_Pylons.fbx", "Kiowa_Mast.fbx" })
            File.Copy(Path.Combine(Work, fbx), Mod + "/Model/" + fbx, true);
        var texSrc = Path.Combine(Work, "tex");
        if (Directory.Exists(texSrc))
            foreach (var png in Directory.GetFiles(texSrc, "*.png"))
                File.Copy(png, Mod + "/Textures/" + Path.GetFileName(png), true);
        File.Copy(@"C:\Users\user\Desktop\KiowaMod\ref\tex\kiowa_front_ortho.png", Mod + "/Textures/kiowa_front_ortho.png", true);
        File.Copy(StatusSrc + "../kiowa_mapicon.png", Mod + "/Textures/kiowa_mapicon.png", true);
        foreach (var png in Directory.GetFiles(StatusSrc, "*.png")) File.Copy(png, Mod + "/Textures/" + Path.GetFileName(png), true);
        AssetDatabase.Refresh();
        foreach (var fbx in new[] { "Kiowa.fbx", "Kiowa_Parts.fbx", "Kiowa_LOD.fbx", "Kiowa_Pylons.fbx", "Kiowa_Mast.fbx" })
        {
            var imp = (ModelImporter)AssetImporter.GetAtPath(Mod + "/Model/" + fbx);
            imp.globalScale = 1f;
            imp.useFileScale = true;
            imp.bakeAxisConversion = true;
            imp.importAnimation = false;
            imp.animationType = ModelImporterAnimationType.None;
            imp.importBlendShapes = false;
            imp.importCameras = false;
            imp.importLights = false;
            imp.addCollider = false;
            imp.isReadable = false;
            imp.meshCompression = ModelImporterMeshCompression.Off;
            imp.importNormals = ModelImporterNormals.Import;
            imp.importTangents = ModelImporterTangents.CalculateMikk;
            imp.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
            imp.SaveAndReimport();
        }
        Log("Import done");
    }

    // ------------------------------------------------------------------ textures / materials
    static Texture2D Tex(string file, Color fill, bool linear = false, bool normal = false)
    {
        string path = Mod + "/Textures/" + file + ".png";
        if (!File.Exists(path))
        {
            var t = new Texture2D(16, 16, TextureFormat.RGBA32, false);
            var px = Enumerable.Repeat((Color32)fill, 256).ToArray();
            t.SetPixels32(px); t.Apply();
            File.WriteAllBytes(path, t.EncodeToPNG());
            Object.DestroyImmediate(t);
            AssetDatabase.ImportAsset(path);
            Log("generated placeholder texture " + file);
        }
        var imp = (TextureImporter)AssetImporter.GetAtPath(path);
        bool dirty = false;
        if (normal && imp.textureType != TextureImporterType.NormalMap) { imp.textureType = TextureImporterType.NormalMap; dirty = true; }
        if (!normal && imp.sRGBTexture == linear) { imp.sRGBTexture = !linear; dirty = true; }
        if (imp.maxTextureSize < 4096) { imp.maxTextureSize = 4096; dirty = true; }
        if (dirty) imp.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
    }

    static Material SaveMat(Material m) => SaveAsset(m, Mod + "/Materials/" + m.name + ".mat");

    static Material LitMat(string name, Material template, Texture2D baseMap, Texture2D metal, Texture2D normal, Texture2D ao)
    {
        var m = new Material(template) { name = name };
        m.SetTexture("_BaseMap", baseMap); m.SetTexture("_MainTex", baseMap);
        m.SetTexture("_MetallicGlossMap", metal);
        m.SetTexture("_BumpMap", normal);
        m.SetTexture("_OcclusionMap", ao);
        foreach (var kw in new[] { "_DetailAlbedoMap", "_DetailNormalMap", "_EmissionMap", "_ParallaxMap", "_SpecGlossMap" })
            if (m.HasProperty(kw)) m.SetTexture(kw, null);
        if (metal != null) m.EnableKeyword("_METALLICSPECGLOSSMAP"); else m.DisableKeyword("_METALLICSPECGLOSSMAP");
        if (normal != null) m.EnableKeyword("_NORMALMAP"); else m.DisableKeyword("_NORMALMAP");
        if (ao != null) m.EnableKeyword("_OCCLUSIONMAP"); else m.DisableKeyword("_OCCLUSIONMAP");
        return SaveMat(m);
    }

    static Dictionary<string, Material> mats;
    static Texture2D liveryDefault;

    static void BuildMaterials()
    {
        mats = new Dictionary<string, Material>();
        var skinT = FindPlaceholder<Material>("AttackHelo1_skin");
        liveryDefault = Tex("livery_boscali_drab", new Color(0.30f, 0.32f, 0.22f));
        var skin = new Material(skinT) { name = "Kiowa_Skin" };
        skin.SetTexture("_Basecolor", liveryDefault);
        skin.SetTexture("_Livery", liveryDefault);
        skin.SetTexture("_AO", Tex("skin_ao", Color.white, true));
        skin.SetTexture("_Metallic", Tex("skin_metal", new Color(0f, 0f, 0f, 0.35f), true));
        skin.SetTexture("_Normal", Tex("skin_normal", new Color(0.5f, 0.5f, 1f), true, true));
        mats["Kiowa_Skin"] = SaveMat(skin);

        var cockT = FindPlaceholder<Material>("AttackHelo1_cockpit");
        mats["Kiowa_Cockpit"] = LitMat("Kiowa_Cockpit", cockT, Tex("cockpit_base", new Color(0.22f, 0.23f, 0.24f)),
            Tex("cockpit_metal", new Color(0f, 0f, 0f, 0.3f), true), Tex("cockpit_normal", new Color(0.5f, 0.5f, 1f), true, true),
            Tex("cockpit_ao", Color.white, true));
        var rotT = FindPlaceholder<Material>("attackHelo1_rotor");
        mats["Kiowa_Rotor"] = LitMat("Kiowa_Rotor", rotT, Tex("rotor_base", new Color(0.12f, 0.12f, 0.12f)),
            Tex("rotor_metal", new Color(0f, 0f, 0f, 0.35f), true), Tex("rotor_normal", new Color(0.5f, 0.5f, 1f), true, true), null);
        mats["Kiowa_Pylons"] = LitMat("Kiowa_Pylons", rotT, Tex("pylons_base", new Color(0.03f, 0.03f, 0.03f)),
            Tex("pylons_metal", new Color(0f, 0f, 0f, 0.35f), true), Tex("pylons_normal", new Color(0.5f, 0.5f, 1f), true, true), null);
        // mast-top radar and jammer: the game's own pod paint shader, so the game tints them to the aircraft's livery like the ECM pod
        var mast = new Material(FindPlaceholder<Material>("Weapons5")) { name = "Kiowa_Mast" };
        mast.SetTexture("_BaseColor", Tex("mast_base", new Color(0.4f, 0.4f, 0.4f))); mast.SetTexture("_Metallic", Tex("mast_metal", new Color(0f, 0f, 0f, 0.3f), true));
        mast.SetTexture("_Normal", Tex("mast_normal", new Color(0.5f, 0.5f, 1f), true, true)); mast.SetTexture("_AO", Tex("mast_ao", Color.white, true)); mast.SetTexture("_Paint", Tex("mast_paint", Color.white, true));
        mast.SetColor("_Color", new Color(0.286f, 0.302f, 0.2f)); mats["Kiowa_Mast"] = SaveMat(mast);
        // the Ibis tail rotor's blur sheet: plain and matt. (The Chicane's carries a gloss map that would make ours shine like a mirror.)
        var blur = new Material(FindPlaceholder<Material>("UtilityHelo1_fan_blur")) { name = "Kiowa_RotorBlur" };
        var blurTex = Tex("rotorblur_base", new Color(0.1f, 0.1f, 0.1f, 0.25f));
        blur.SetTexture("_BaseMap", blurTex); blur.SetTexture("_MainTex", blurTex);
        mats["Kiowa_RotorBlur"] = SaveMat(blur);
        // blade-tip lights: twins of the rotor materials with a green light at the tip, swapped in by the plugin while the nav lights are on.
        // Same recipe (and shader options, so the game has them) as the Ibis's always-lit rotor blur; the plugin finds them on the hidden "tipLights" object
        var green = new Color(0f, 11.984315f, 0.48901832f);
        var rotLit = new Material(mats["Kiowa_Rotor"]) { name = "Kiowa_RotorLit" };
        foreach (var kw in new[] { "_METALLICSPECGLOSSMAP", "_NORMALMAP", "_OCCLUSIONMAP" }) rotLit.DisableKeyword(kw);
        foreach (var t in new[] { "_MetallicGlossMap", "_BumpMap", "_OcclusionMap" }) rotLit.SetTexture(t, null);
        rotLit.SetFloat("_Metallic", 0f); rotLit.SetFloat("_Smoothness", 0.3f);
        rotLit.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;      // with the "black" flag Unity drops the glow keyword on import
        rotLit.EnableKeyword("_EMISSION"); rotLit.SetTexture("_EmissionMap", Tex("rotor_e", Color.black)); rotLit.SetColor("_EmissionColor", green * 0.65f); mats["Kiowa_RotorLit"] = SaveMat(rotLit);
        foreach (var (n, file) in new[] { ("Kiowa_RotorBlurLit", "rotorblur_lit"), ("Kiowa_TailBlurLit", "tailblur_lit") })
        {
            var lit = new Material(FindPlaceholder<Material>("UtilityHelo1_rotor_blur")) { name = n }; var b = Tex(file, new Color(0.1f, 0.1f, 0.1f, 0.25f));
            lit.SetTexture("_BaseMap", b); lit.SetTexture("_MainTex", b); lit.SetColor("_BaseColor", blur.GetColor("_BaseColor")); lit.SetFloat("_Smoothness", blur.GetFloat("_Smoothness"));
            lit.EnableKeyword("_EMISSION"); lit.SetTexture("_EmissionMap", Tex(file + "_e", Color.black)); lit.SetColor("_EmissionColor", green * 0.25f); mats[n] = SaveMat(lit);      // the Ibis sheet is 15 % opaque, ours is fully opaque at the light
        }
        // lit formation strips on the rear doors: the green lamp material, much dimmer
        var strip = new Material(FindPlaceholder<Material>("navlight_R")) { name = "Kiowa_FormationLit" }; strip.SetColor("_EmissionColor", new Color(0.30f, 1.15f, 0.42f)); mats["Kiowa_FormationLit"] = SaveMat(strip);
        // outside-view interior: plain low-poly stand-in coloured from a small palette (vanilla uses flat Matte_black here)
        var simpleTex = Tex("interior_simple", new Color(0.07f, 0.08f, 0.08f));
        simpleTex.filterMode = FilterMode.Point; simpleTex.wrapMode = TextureWrapMode.Clamp;
        var simple = LitMat("Kiowa_SimpleInterior", cockT, simpleTex, null, null, null);
        if (simple.HasProperty("_Smoothness")) simple.SetFloat("_Smoothness", 0.25f);
        if (simple.HasProperty("_Metallic")) simple.SetFloat("_Metallic", 0f);
        EditorUtility.SetDirty(simple); mats["Kiowa_SimpleInterior"] = simple;
        mats["Kiowa_Glass"] = FindPlaceholder<Material>("AttackHelo1_glass");
        // the Chicane's sheet has seals painted for ITS windows; ours is made from our own pane edges (kglass.py)
        var glassInt = new Material(FindPlaceholder<Material>("AttackHelo1_glass_int")) { name = "Kiowa_GlassInterior" };
        glassInt.SetTexture("Texture2D_15033af04b7f42909945f09cd1b851a9", Tex("glass_int_b", new Color(0.46f, 0.51f, 0.50f, 0f)));
        mats["Kiowa_GlassInterior"] = SaveMat(glassInt);
        // window vents: the same glass, lighter and nearly colourless
        var vent = new Material(FindPlaceholder<Material>("AttackHelo1_glass")) { name = "Kiowa_Vent" }; vent.SetColor("_Color", new Color(0.86f, 0.90f, 0.89f, 0.20f)); mats["Kiowa_Vent"] = SaveMat(vent);
        mats["Kiowa_TacScreen"] = FindPlaceholder<Material>("tacScreenDisplay");
        // internals use the game's own shared materials, as the vanilla aircraft do; Kiowa_SkinInner falls through to Kiowa_Skin
        foreach (var shared in new[] { "jet_mechanical", "aircraft_structure", "honeycomb", "Matte_black" }) mats[shared] = FindPlaceholder<Material>(shared);
        mats["Kiowa_Rifle"] = FindPlaceholder<Material>("soldier1");
        mats["LOD"] = FindPlaceholder<Material>("LOD"); mats["Mirror"] = FindPlaceholder<Material>("Mirror");      // distance shells, as on the vanilla craft
    }

    static Material MapMat(Material fbxMat)
    {
        string n = fbxMat != null ? fbxMat.name : "";
        foreach (var key in mats.Keys.OrderByDescending(k => k.Length))
            if (n.StartsWith(key)) return mats[key];
        throw new Exception("Unmapped FBX material " + n);
    }

    // ------------------------------------------------------------------ fbx node access
    static Dictionary<string, Transform> nodes;

    static void IndexFbx(string path)
    {
        var go = AssetDatabase.LoadAssetAtPath<GameObject>(path);
        if (go == null) throw new Exception("FBX not imported: " + path);
        foreach (var t in go.GetComponentsInChildren<Transform>(true))
        {
            if (t == go.transform && t.GetComponent<MeshFilter>() == null) continue;
            if (nodes.ContainsKey(t.name) && nodes[t.name].GetComponent<MeshFilter>() != null) continue;
            nodes[t.name] = t;
        }
    }

    static Transform N(string name)
    {
        if (!nodes.TryGetValue(name, out var t)) throw new Exception("FBX node missing: " + name);
        return t;
    }
    static Vector3 W(string name) => N(name).position;
    static Mesh M(string name)
    {
        var mf = N(name).GetComponent<MeshFilter>();
        if (mf == null || mf.sharedMesh == null) throw new Exception("FBX node has no mesh: " + name);
        return mf.sharedMesh;
    }
    static Material[] MatsOf(string name) => N(name).GetComponent<MeshRenderer>().sharedMaterials.Select(MapMat).ToArray();

    // ------------------------------------------------------------------ hierarchy helpers
    static Transform root;

    static Transform Find(string path)
    {
        var t = root.Find(path);
        if (t == null) throw new Exception("Chicane path missing: " + path);
        return t;
    }

    static Transform FindDeep(Transform parent, string name)
    {
        foreach (var t in parent.GetComponentsInChildren<Transform>(true)) if (t.name == name) return t;
        return null;
    }

    static readonly HashSet<int> destroyed = new HashSet<int>();
    static void Gone(Object o)
    {
        if (o == null) return;
        if (o is GameObject g)
            foreach (var c in g.GetComponentsInChildren<Component>(true)) { if (c != null) { destroyed.Add(c.GetInstanceID()); destroyed.Add(c.gameObject.GetInstanceID()); } }
        destroyed.Add(o.GetInstanceID());
        Object.DestroyImmediate(o);
    }
    static void Kill(Transform t) { if (t != null) Gone(t.gameObject); }
    static void Kill(string path) { var t = root.Find(path); if (t == null) Rep("WARN delete: missing " + path); else Kill(t); }

    static void KillComp<T>(Component c) where T : Component
    {
        var x = c.GetComponent<T>();
        if (x != null) Gone(x);
    }

    static void Place(Transform t, Vector3 world, Quaternion? worldRot = null)
    {
        t.position = world;
        t.rotation = worldRot ?? Quaternion.identity;
    }

    static void SetMesh(Transform t, string node, bool setMats = true)
    {
        var mf = t.GetComponent<MeshFilter>(); if (mf == null) mf = t.gameObject.AddComponent<MeshFilter>();
        mf.sharedMesh = M(node);
        var mr = t.GetComponent<MeshRenderer>(); if (mr == null) mr = t.gameObject.AddComponent<MeshRenderer>();
        if (setMats) mr.sharedMaterials = MatsOf(node);
    }

    static Transform AddRenderer(Transform parent, string node, string name = null)
    {
        var go = new GameObject(name ?? node);
        go.transform.SetParent(parent, false);
        Place(go.transform, W(node));
        SetMesh(go.transform, node);
        return go.transform;
    }

    static IEnumerable<Renderer> Prop2(SerializedObject so, string name) { var a = Prop(so, name); return Enumerable.Range(0, a.arraySize).Select(i => (Renderer)a.GetArrayElementAtIndex(i).objectReferenceValue).ToList(); }

    static Transform Opt(Transform parent, string node) => nodes.TryGetValue(node, out var n) && n.TryGetComponent<MeshFilter>(out var mf) && mf.sharedMesh != null && mf.sharedMesh.vertexCount > 0 ? AddRenderer(parent, node) : null;

    // A new breakable part: its own object with mesh, hull and an AeroPart copied from an existing vanilla part.
    static Transform NewPart(Transform parent, string node, AeroPart template)
    {
        var go = new GameObject(node) { layer = template.gameObject.layer, tag = template.gameObject.tag };
        go.transform.SetParent(parent, false);
        Place(go.transform, W(node));
        SetMesh(go.transform, node);
        var part = go.AddComponent<AeroPart>();
        EditorUtility.CopySerialized(template, part);
        Set(part, so => { O(so, "centerOfMass", null); O(so, "liftNormal", null); O(so, "connectedAnchor", null); Prop(so, "damageEffects").arraySize = 0; Prop(so, "disintegrateObjects").arraySize = 0; });
        SetCollider(go.transform, node + "_col");
        go.GetComponent<MeshCollider>().sharedMaterial = template.GetComponent<Collider>().sharedMaterial;
        return go.transform;
    }

    // Collision hull for an object that is turned in the world: same shape, vertices re-expressed in the object's own axes.
    static Mesh TurnedMesh(string node, Quaternion rot)
    {
        var m = Object.Instantiate(M(node)); m.name = node + "_turned"; var inv = Quaternion.Inverse(rot);
        m.vertices = m.vertices.Select(v => inv * v).ToArray(); m.RecalculateNormals(); m.RecalculateBounds();
        var path = Mod + "/Model/" + m.name + ".asset"; AssetDatabase.DeleteAsset(path); AssetDatabase.CreateAsset(m, path); return m;
    }

    static void SetCollider(Transform t, string node, bool convex = true)
    {
        var mc = t.GetComponent<MeshCollider>(); if (mc == null) mc = t.gameObject.AddComponent<MeshCollider>();
        mc.sharedMesh = M(node);
        mc.convex = convex;
    }

    static Transform Empty(Transform parent, string name, Vector3 world, Quaternion? rot = null)
    {
        var go = new GameObject(name);
        go.transform.SetParent(parent, false);
        Place(go.transform, world, rot);
        return go.transform;
    }

    // ------------------------------------------------------------------ serialized helpers
    static SerializedProperty Prop(SerializedObject so, string path)
    {
        var p = so.FindProperty(path);
        if (p == null) throw new Exception("No property " + path + " on " + so.targetObject.GetType().Name);
        return p;
    }
    static void Set(Object o, Action<SerializedObject> f)
    {
        var so = new SerializedObject(o);
        f(so);
        so.ApplyModifiedPropertiesWithoutUndo();
    }
    static void F(SerializedObject so, string p, float v) { var x = Prop(so, p); if (x.propertyType == SerializedPropertyType.Integer) x.intValue = Mathf.RoundToInt(v); else x.floatValue = v; }
    static void I(SerializedObject so, string p, int v) => Prop(so, p).intValue = v;
    static void B(SerializedObject so, string p, bool v) => Prop(so, p).boolValue = v;
    static void S(SerializedObject so, string p, string v) => Prop(so, p).stringValue = v;
    static void O(SerializedObject so, string p, Object v) => Prop(so, p).objectReferenceValue = v;
    static void V3(SerializedObject so, string p, Vector3 v) => Prop(so, p).vector3Value = v;
    static void Arr(SerializedObject so, string p, IList<Object> v)
    {
        var a = Prop(so, p);
        a.arraySize = v.Count;
        for (int i = 0; i < v.Count; i++) a.GetArrayElementAtIndex(i).objectReferenceValue = v[i];
    }

    // ------------------------------------------------------------------ step 2: build
    public static void Build()
    {
        report.Clear();
        destroyed.Clear();
        nodes = new Dictionary<string, Transform>();
        IndexFbx(Mod + "/Model/Kiowa.fbx");
        IndexFbx(Mod + "/Model/Kiowa_Parts.fbx");
        IndexFbx(Mod + "/Model/Kiowa_LOD.fbx");
        IndexFbx(Mod + "/Model/Kiowa_Pylons.fbx");
        IndexFbx(Mod + "/Model/Kiowa_Mast.fbx");
        Rep("FBX nodes: " + nodes.Count + "  Kiowa root at " + W("Kiowa") + " cockpit at " + W("cockpit") + " hinge1 " + W("hinge1"));
        BuildMaterials();

        var chicaneDef = FindPlaceholder<AircraftDefinition>("AttackHelo1");
        var chicaneParams = FindPlaceholder<AircraftParameters>("AttackHelo1_Parameters");

        // definition + parameters first (the prefab references the definition)
        var defPath = Mod + "/" + JsonKey + ".asset";
        var paramsPath = Mod + "/" + JsonKey + "_Parameters.asset";
        var liveries = BuildLiveries();
        var mms = BuildMMS(); mastHeads = new List<WeaponMount> { mms, BuildMastRadar(), BuildMastJammer() }; eyeQuad = BuildEyeballQuad(); BuildPairs();
        var prms = BuildParameters(chicaneParams, liveries, mms, paramsPath);
        var def = BuildDefinition(chicaneDef, prms, defPath);

        var prefabAsset = FindPlaceholder<GameObject>("AttackHelo1");
        var go = (GameObject)PrefabUtility.InstantiatePrefab(prefabAsset);
        PrefabUtility.UnpackPrefabInstance(go, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
        root = go.transform;
        try
        {
            Restructure(mms);
            Set(root.GetComponent<Aircraft>(), so => O(so, "definition", def));
            FixMissingRefs();
            var prefabPath = Mod + "/" + JsonKey + ".prefab";
            go.name = JsonKey;
            var status = BuildStatusDisplay(go); Set(prms, so => O(so, "StatusDisplay", status));
            var saved = PrefabUtility.SaveAsPrefabAsset(go, prefabPath);
            Set(def, so => O(so, "unitPrefab", saved));
            DumpTree(saved.transform, Path.Combine(Work, "unity_tree.txt"));
        }
        finally { Object.DestroyImmediate(go); }

        AssetDatabase.SaveAssets();
        File.WriteAllText(Path.Combine(Work, "unity_build_report.txt"), report.ToString());
        Log("Build done");
    }

    // ------------------------------------------------------------------ restructure the Chicane
    static AeroPart P(Transform t) => t.GetComponent<AeroPart>();

    static void Restructure(WeaponMount mms)
    {
        // ---- grab everything we keep before anything moves or dies
        lodKeepOut = new HashSet<Renderer>(root.GetComponentsInChildren<Renderer>(true));
        foreach (var g in root.GetComponentsInChildren<LODGroup>(true)) foreach (var l in g.GetLODs()) lodKeepOut.ExceptWith(l.renderers);
        lodChicane = new HashSet<Renderer>(root.GetComponentsInChildren<Renderer>(true).Where(r => !lodKeepOut.Contains(r)));
        var cockpit = Find("cockpit_R");
        var cockF = Find("cockpit_R/cockpit_F");
        var pilot = Find("cockpit_R/pilot");
        var gunner = Find("cockpit_R/cockpit_F/gunner");
        var nose = Find("cockpit_R/cockpit_F/nose");
        var spot = Find("cockpit_R/cockpit_F/shoulder_R/spotlight_R/spotlight_R_effects");
        var canopyGO = Find("cockpit_R/canopyframe");
        var cockInt = Find("cockpit_R/cockpit_R_interior");
        var tacScreen = Find("cockpit_R/cockpit_R_interior/tacScreen");
        var warnM = Find("cockpit_R/cockpit_R_interior/warningLightMissile");
        var warnT = Find("cockpit_R/cockpit_R_interior/warningLightTerrain");
        var tacAudio = Find("cockpit_R/cockpit_R_interior/TacScreenAudioSource");
        var engine = Find("engine_L");
        var exhaust = Find("engine_L/exhaust_L");
        var heatBlur = Find("engine_L/exhaust_L/HeatBlur_L");
        var irSrc = Find("engine_L/exhaust_L/IRSource_exhaustL");
        var failFx = Find("engine_L/engineFailEffect_L");
        var rotorhub = Find("rotorhub");
        var hubVis = Find("rotorhub/rotorhub_visible");
        var thrustDir = Find("rotorhub/thrustDirection");
        var tailF = Find("tail_F");
        var tailFLift = Find("tail_F/tail_F_liftNormal");
        var tailR = Find("tail_F/tail_R");
        var tailrotor = Find("tail_F/tail_R/tailrotor");
        var trLift = Find("tail_F/tail_R/tailrotor/tailRotor_liftNormal");
        var trBlades = Find("tail_F/tail_R/tailrotor/tailRotorBlades");
        var trThrust = Find("tail_F/tail_R/tailrotor/tailRotorThrustVector");
        var taillight = Find("tail_F/tail_R/tailrotor/tailfin/taillight");
        var gearTemplate = Find("tail_F/tail_R/tailrotor/gearHinge_R");
        var joystick = Find("joystick");
        var collective = Find("collective");
        var downwash = Find("downwash");
        var pyl = new Dictionary<string, Transform>();
        var hp = new Dictionary<string, Transform>();
        var nav = new Dictionary<string, Transform>();
        var flare = new Dictionary<string, Transform>();
        foreach (var s in new[] { "L", "R" })
        {
            pyl[s] = Find($"weaponbay_{s}/wing_{s}");
            hp[s] = Find($"weaponbay_{s}/wing_{s}/pylon_{s}");
            nav[s] = Find($"weaponbay_{s}/wing_{s}/wingtip_{s}/navlight_{s}");
            flare[s] = Find($"weaponbay_{s}/flareEjector{s}");
        }

        // ---- reparent what changes owner
        foreach (var t in new[] { pilot, gunner, nose, spot, joystick, collective }) t.SetParent(cockpit, true);
        foreach (var s in new[] { "L", "R" })
        {
            pyl[s].SetParent(root, true);
            nav[s].SetParent(Find("tail_F"), true);      // position lights sit on the stabiliser tips
            flare[s].SetParent(root, true);
        }
        taillight.SetParent(tailR, true);

        // ---- delete the Chicane-only structure
        Kill(cockF);
        Kill("cockpit_R/cockpit_R_exterior"); Kill("cockpit_R/cockpit_R_lod1");
        foreach (Transform c in canopyGO.Cast<Transform>().ToList()) Kill(c);
        Kill("engine_L/intake_L"); Kill("engine_L/exhaust_L/exhaust_L_lod1"); Kill("engine_L/engine_L_lod1");
        Kill("engine_R"); Kill("weaponbay_L"); Kill("weaponbay_R");
        foreach (var s in new[] { "L", "R" })
            foreach (Transform c in pyl[s].Cast<Transform>().ToList()) if (c != hp[s]) Kill(c);
        Kill("rotorhub/rotorhub_lod1");
        Kill("tail_F/tail_F_lod1"); Kill("tail_F/tail_R/tail_R_lod1"); Kill("tail_F/tail_R/tailrotor/tailrotor_lod1");
        Kill("tail_F/tail_R/tailrotor/tailfin");
        Kill("tail_F/tail_R/tailrotor/tailgeardoorrhinge_RLa"); Kill("tail_F/tail_R/tailrotor/tailgeardoorrhinge_RRa");
        Kill("helmetCamPoint (1)"); Kill("fuselage_lod1"); Kill("ladder");
        Kill(FindDeep(nose, "nose_lod1"));
        foreach (var lod in root.GetComponentsInChildren<LODGroup>(true)) Gone(lod);
        foreach (var t in root.GetComponentsInChildren<Transform>(true).Where(t => t.name.EndsWith("_lod1")).ToList()) Kill(t);

        // ---- strip components from objects that become plain holders
        foreach (var c in new Component[] { nose.GetComponent<MeshCollider>(), nose.GetComponent<AeroPart>(), nose.GetComponent<MeshRenderer>(), nose.GetComponent<MeshFilter>(),
                                            canopyGO.GetComponent<MeshRenderer>(), canopyGO.GetComponent<MeshFilter>() })
            if (c != null) Gone(c);
        var camFwd = nose.Find("targetCamForward");
        KillComp<MeshRenderer>(camFwd); KillComp<MeshFilter>(camFwd);

        // ---- root / fuselage
        root.name = JsonKey;
        SetMesh(root, "Kiowa");
        SetCollider(root, "Kiowa_col");
        var fusInt = AddRenderer(root, "Kiowa_interior");
        var fusSimple = AddRenderer(root, "Kiowa_int_simple");
        var guts = new List<Transform>();
        void Guts(Transform t, string node) { var g = Opt(t, node + "_guts"); if (g != null) guts.Add(g); }
        Guts(root, "Kiowa");

        // ---- cockpit
        cockpit.name = "cockpit";
        Place(cockpit, W("cockpit"));
        SetMesh(cockpit, "cockpit");
        SetCollider(cockpit, "cockpit_col");
        cockInt.name = "cockpit_interior";
        Place(cockInt, W("cockpit_interior"));
        SetMesh(cockInt, "cockpit_interior");
        var cockSimple = AddRenderer(cockpit, "cockpit_int_simple");
        var cockGlass = AddRenderer(cockpit, "cockpit_glass");
        var cockGlassInt = AddRenderer(cockpit, "cockpit_glass_interior");
        foreach (var (t, n) in new[] { (tacScreen, "tacScreen"), (warnM, "warningLightMissile"), (warnT, "warningLightTerrain") })
        {
            Place(t, W(n));
            t.GetComponent<MeshFilter>().sharedMesh = M(n);       // keep the vanilla screen / warning materials
        }
        Place(tacAudio, W("TacScreenAudioSource"));
        Place(pilot, W("pilot"));
        Place(gunner, W("copilot"));
        // leaving the aircraft works as on the Ibis: no ejection seats, each climbs out on their own side (0 = left, 1 = right)
        Set(pilot.GetComponent<Pilot>(), so => { B(so, "ejectionSeat", false); Prop(so, "exitDirection").intValue = 1; });
        Set(gunner.GetComponent<Pilot>(), so => { B(so, "ejectionSeat", false); Prop(so, "exitDirection").intValue = 0; });
        foreach (var seat in new[] { pilot, gunner })
        {
            var es = FindDeep(seat, "EjectionSeat");
            if (es != null && es.GetComponent<MeshRenderer>() != null) es.GetComponent<MeshRenderer>().enabled = false;
        }
        Rep("cockpitViewPoint -> " + PathOf(new SerializedObject(root.GetComponent<Aircraft>()).FindProperty("cockpitViewPoint").objectReferenceValue as Transform));

        // sticks: joystick/collective become the right-seat controls, copies for the left seat
        joystick.name = "stick_R"; Place(joystick, W("stick_R")); SetMesh(joystick, "stick_R");
        collective.name = "collective_R"; Place(collective, W("collective_R")); SetMesh(collective, "collective_R");
        var stickL = AddRenderer(cockpit, "stick_L");
        var collL = AddRenderer(cockpit, "collective_L");

        Guts(cockpit, "cockpit");
        // smoke grenades, rifles and their rack: seen from both views, so they belong in NEITHER list below (the game turns one list on, then the other off: a part in both ends up hidden in first person)
        foreach (var n in new[] { "dash_smokes", "rack_frame" }) AddRenderer(cockpit, n);
        // the rifles are the game's own model, so they are not in the mod: Blueprinter hands over the Ibis troops' mesh when the game loads, and the plugin
        // (RackRifles) cuts one rifle out of it. Switched off until then, or eight soldiers would sit in the cabin.
        var troops = FindPlaceholder<Mesh>("utilityHelo1_troops_F");
        foreach (var (n, x) in new[] { ("rack_rifle_R", 0.31272f), ("rack_rifle_L", 0.22472f) })
        {
            var g = new GameObject(n); g.transform.SetParent(cockpit, false); Place(g.transform, new Vector3(x, -0.56805f, 0.87735f), Quaternion.Euler(0, 180, 0));
            g.AddComponent<MeshFilter>().sharedMesh = troops; var gr = g.AddComponent<MeshRenderer>(); gr.sharedMaterials = new[] { mats["Kiowa_Rifle"] }; gr.enabled = false;
        }

        // new breakable parts (the vanilla cockpit_R part is the template: no lift, no damage effects of its own)
        var np = new Dictionary<string, Transform>();
        Transform New(string node, Transform parent) { np[node] = NewPart(parent, node, P(cockpit)); Guts(np[node], node); return np[node]; }
        New("nose", cockpit); New("cowl_F", root); New("fuselage_aft", root); New("cowl_A", np["fuselage_aft"]); New("jammer", np["fuselage_aft"]); New("skid_L", root); New("skid_R", root);
        New("hstab_L", tailF); New("hstab_R", tailF); New("fin", tailR);
        var aft = np["fuselage_aft"];
        engine.SetParent(aft, true); tailF.SetParent(aft, true);
        foreach (var s in new[] { "L", "R" }) { nav[s].SetParent(np["hstab_" + s], true); flare[s].SetParent(aft, true); }
        taillight.SetParent(tailR, true); nose.SetParent(np["nose"], true); spot.SetParent(np["nose"], true);
        var noseInt = AddRenderer(np["nose"], "nose_interior"); var noseSimple = AddRenderer(np["nose"], "nose_int_simple");
        var noseGlass = AddRenderer(np["nose"], "nose_glass"); var noseGlassInt = AddRenderer(np["nose"], "nose_glass_interior");

        // targeting camera holder (nose sensor position; the plugin moves it to the MMS when fitted)
        nose.name = "targetCam";
        Place(nose, W("targetCamNose"));
        camFwd.localPosition = Vector3.zero; camFwd.localRotation = Quaternion.identity;
        var landCam = nose.Find("landingCam");
        landCam.position = W("targetCamNose") + new Vector3(0, .2f, -5.8f); landCam.localEulerAngles = new Vector3(32f, 0f, 0f);      // under the root of the tail boom, looking forward and down past both skids
        var camRear = nose.Find("targetCamRear");
        camRear.position = W("targetCamNose") + new Vector3(0, 0, -12.4f);
        Set(nose.GetComponent<TargetCam>(), so => O(so, "attachedPart", P(np["nose"])));


        // doors: hingeA (local X = hinge axis, which follows the slanted door pillar: both hinges sit on it, so the door swings out and up) -> hingeB (animated by Canopy) -> door
        // each door is a part of its own, as on the Chicane: Canopy + AeroPart + hull on one object, hinge below it. The object's Y axis points outwards, which is where the ejection force pushes it.
        canopyGO.name = "door_part_R"; canopyGO.SetParent(cockpit, true);
        var canopyL = Object.Instantiate(canopyGO.gameObject, cockpit).transform; canopyL.name = "door_part_L";
        var canopies = new Dictionary<string, Transform> { { "R", canopyGO }, { "L", canopyL } };
        var doorParts = new Dictionary<string, Transform>();
        var doorGlass = new Dictionary<string, List<Renderer>>();
        var doorCols = new Dictionary<string, Collider>();
        var hingeB = new Dictionary<string, Transform>();
        var hingeA = new Dictionary<string, Transform>();
        var doorInt = new Dictionary<string, Renderer>(); var doorSimple = new Dictionary<string, Renderer>();
        foreach (var s in new[] { "R", "L" })
        {
            var turn = Quaternion.Euler(0, 0, s == "R" ? -90f : 90f);
            Place(canopies[s], W("door_" + s), turn);
            var a = Empty(canopies[s], "doorHingeA_" + s, W("door_" + s), Quaternion.FromToRotation(Vector3.up, W("doorHingeTop_" + s) - W("door_" + s)) * Quaternion.Euler(0, 0, 90));
            var b = new GameObject("doorHingeB_" + s).transform; b.SetParent(a, false);
            var door = new GameObject("door_" + s).transform; door.SetParent(b, false);
            Place(door, W("door_" + s));
            SetMesh(door, "door_" + s);
            doorInt[s] = AddRenderer(door, "door_" + s + "_interior").GetComponent<Renderer>();
            doorSimple[s] = AddRenderer(door, "door_" + s + "_int_simple").GetComponent<Renderer>();
            var g = AddRenderer(door, "door_" + s + "_glass");
            var gi = AddRenderer(door, "door_" + s + "_glass_interior");
            AddRenderer(door, "door_" + s + "_vent");
            var col = canopies[s].GetComponent<MeshCollider>(); col.sharedMesh = TurnedMesh("door_" + s + "_col", turn); col.convex = true;
            doorParts[s] = door; doorCols[s] = col; hingeA[s] = a; hingeB[s] = b;
            doorGlass[s] = new List<Renderer> { g.GetComponent<Renderer>(), gi.GetComponent<Renderer>() };
        }
        doorGlass["R"].Add(cockGlass.GetComponent<Renderer>());
        doorGlass["R"].Add(cockGlassInt.GetComponent<Renderer>());

        // canopies (one per door; ejection jettisons the door)
        foreach (var s in new[] { "R", "L" })
        {
            var c = canopies[s];
            Set(c.GetComponent<Canopy>(), so =>
            {
                O(so, "ejectionTransform", c);
                O(so, "attachedPart", P(c));
                F(so, "mass", 18f);
                Prop(so, "ejectionForce").vector3Value = Vector3.zero; Prop(so, "forcePosition").vector3Value = Vector3.zero;      // the doors are let go, not blown off (Ibis)
                O(so, "ejectionCollider", doorCols[s]);
                var h = Prop(so, "canopyHinges");
                h.arraySize = 1;
                h.GetArrayElementAtIndex(0).FindPropertyRelative("transform").objectReferenceValue = hingeB[s];
                h.GetArrayElementAtIndex(0).FindPropertyRelative("hingeAngle").floatValue = s == "R" ? -75f : 75f;
                Arr(so, "glassRenderers", doorGlass[s].Cast<Object>().ToList());
            });
        }

        // ---- engine + exhaust
        engine.name = "engine";
        Place(engine, W("engine"));
        KillComp<MeshRenderer>(engine); KillComp<MeshFilter>(engine);      // bare machinery: must not take the livery, so it hangs below as an ordinary renderer
        Guts(engine, "engine");
        SetCollider(engine, "engine_col");
        exhaust.name = "exhaust";
        Place(exhaust, W("exhaust"));
        SetMesh(exhaust, "exhaust");
        SetCollider(exhaust, "exhaust");
        heatBlur.name = "HeatBlur"; Place(heatBlur, W("heatBlur"), Quaternion.Euler(-70f, 180f, 0f));
        irSrc.name = "IRSource_exhaust"; Place(irSrc, W("exhaustIR"), Quaternion.Euler(-60f, 180f, 0f));
        failFx.name = "engineFailEffect"; failFx.position = W("engineFailEffect");

        // ---- pylons + hardpoints
        foreach (var s in new[] { "L", "R" })
        {
            pyl[s].name = "pylon_" + s;
            hp[s].name = "hardpoint_" + s;
            Place(pyl[s], W("pylon_" + s));
            SetMesh(pyl[s], "pylon_" + s);
            SetCollider(pyl[s], "pylon_" + s + "_col");
            Place(hp[s], W("hardpoint_" + s));
            flare[s].position = W("flareEjector" + s);
        }

        // ---- main rotor
        Place(rotorhub, W("rotorhub"));
        Guts(rotorhub, "rotorhub"); SetMesh(rotorhub, "rotorhub");                       // static mast / mast fairing
        SetCollider(rotorhub, "rotorhub_col");
        hubVis.localPosition = Vector3.zero; hubVis.localRotation = Quaternion.identity;
        SetMesh(hubVis, "rotorhub_visible");
        var mmsMount = Empty(rotorhub, "mmsMount", W("mmsMount"));
        var blades = new List<Transform>();
        for (int i = 1; i <= 4; i++)
        {
            var hinge = hubVis.Find("hinge" + i);
            var lp = W("hinge" + i) - W("rotorhub");
            hinge.localPosition = lp;
            hinge.localRotation = Quaternion.Euler(0f, Mathf.Atan2(lp.x, lp.z) * Mathf.Rad2Deg, 0f);
            var blade = hinge.Find("blade" + i);
            blade.localPosition = Vector3.zero; blade.localRotation = Quaternion.identity;
            blades.Add(blade);
            var segs = new List<Transform>();
            var seg = blade.Find("segment1");
            while (seg != null) { segs.Add(seg); seg = seg.Cast<Transform>().FirstOrDefault(c => c.name.StartsWith("segment")); }
            for (int k = 4; k < segs.Count; k++) { Kill(segs[k]); }
            segs = segs.Take(4).ToList();
            for (int k = 0; k < 4; k++)
            {
                segs[k].localPosition = k == 0 ? Vector3.zero : new Vector3(0, 0, 1.229f);
                segs[k].localRotation = Quaternion.identity;
                segs[k].GetComponent<MeshFilter>().sharedMesh = M("blade_seg" + (k + 1));
                segs[k].GetComponent<MeshRenderer>().sharedMaterial = mats["Kiowa_Rotor"];
            }
            var tip = blade.Find("rotorTip");
            tip.localPosition = new Vector3(0, 0, 4.915f);
            var box = blade.GetComponent<BoxCollider>();
            box.center = new Vector3(0, 0, 2.46f); box.size = new Vector3(0.30f, 0.08f, 4.92f);
            Set(blade.GetComponent<SwashRotor>(), so =>
            {
                var a = Prop(so, "segments");
                a.arraySize = 4;
                for (int k = 0; k < 4; k++)
                {
                    var e = a.GetArrayElementAtIndex(k);
                    e.FindPropertyRelative("transform").objectReferenceValue = segs[k];
                    e.FindPropertyRelative("meshFilter").objectReferenceValue = segs[k].GetComponent<MeshFilter>();
                    e.FindPropertyRelative("meshRenderer").objectReferenceValue = segs[k].GetComponent<MeshRenderer>();
                    e.FindPropertyRelative("slowMaterial").objectReferenceValue = mats["Kiowa_Rotor"];
                    e.FindPropertyRelative("fastMaterial").objectReferenceValue = mats["Kiowa_RotorBlur"];
                    e.FindPropertyRelative("slowMesh").objectReferenceValue = M("blade_seg" + (k + 1));
                    e.FindPropertyRelative("fastMesh").objectReferenceValue = M("blade_seg" + (k + 1) + "_blur");
                }
                O(so, "tip", tip);
            });
        }
        thrustDir.localPosition = Vector3.zero;

        // ---- tail
        Place(tailF, W("tail_F")); SetMesh(tailF, "tail_F"); Guts(tailF, "tail_F"); SetCollider(tailF, "tail_F_col");
        Kill(tailFLift);                                                     // the stabiliser halves carry the lift now
        Place(tailR, W("tail_R")); SetMesh(tailR, "tail_R"); Guts(tailR, "tail_R"); SetCollider(tailR, "tail_R_col");
        foreach (var n in new[] { "hstab_L", "hstab_R", "fin" }) Place(np[n], W(n));   // they hang on the tail boom, which has only now reached its place
        var finLift = Empty(np["fin"], "fin_liftNormal", new Vector3(0f, 1.2f, -6.9f), Quaternion.Euler(0, 0, 90));
        var stabLift = new[] { "L", "R" }.ToDictionary(s => s, s => Empty(np["hstab_" + s], "hstab_" + s + "_liftNormal", new Vector3(s == "R" ? 0.70f : -0.70f, 0.41f, -4.0f)));
        Place(tailrotor, W("tailrotor")); SetMesh(tailrotor, "tailrotor"); SetCollider(tailrotor, "tailrotor_col");
        Place(trLift, W("tailrotor"), Quaternion.Euler(0, 0, 90));
        trBlades.position = W("tailRotorBlades");
        trBlades.localRotation = Quaternion.Euler(0f, 90f, 0f);
        // The game swaps this whole mesh for the blur disc at speed. Shaft, hub and pitch links must stay in sight, so they are an object of their own that turns with it
        var (trBlade, trHub) = SplitTailRotor(M("tailRotorBlades_mesh"));
        trBlades.GetComponent<MeshFilter>().sharedMesh = trBlade;
        trBlades.GetComponent<MeshRenderer>().sharedMaterial = mats["Kiowa_Rotor"];
        var hubT = new GameObject("tailRotorHub") { layer = trBlades.gameObject.layer }.transform; hubT.SetParent(trBlades, false);
        hubT.gameObject.AddComponent<MeshFilter>().sharedMesh = trHub; hubT.gameObject.AddComponent<MeshRenderer>().sharedMaterial = mats["Kiowa_Rotor"];
        Place(trThrust, W("tailRotorThrustVector"), Quaternion.LookRotation(Vector3.right));
        // ---- lamps, rigged like the vanilla ones: the glass is an object of its own whose material the game swaps for a glowing one (that is what blooms),
        // and a glow sprite with a real light sits just in front of it. All of them follow the nav-light key and the landing mode (Gear key).
        void Lamp(Transform t, string mesh, string glow, Vector3 at) { Place(t, W(mesh)); SetMesh(t, mesh); var g = FindDeep(t, glow); if (g == null) throw new Exception("no lamp glow " + glow); g.position = at; }
        foreach (var s in new[] { "L", "R" }) Lamp(nav[s], "lamp_nav" + s, "navlight_effects_" + s, W("navlight_" + s));
        Lamp(taillight, "lamp_tail", "taillight_effects", W("taillight"));
        var landing = AddRenderer(np["nose"], "lamp_land", "landinglight"); spot.SetParent(landing, true); spot.name = "landinglight_effects"; Place(spot, W("spotlight"), Quaternion.Euler(38f, 0f, 0f));
        Set(spot.GetComponent<Light>(), so => { F(so, "m_Intensity", 1500f); F(so, "m_SpotAngle", 40f); F(so, "m_InnerSpotAngle", 20f); });      // between the Chicane's and the Ibis's lamp
        var beacons = new List<Transform>();
        foreach (var (n, owner, up) in new[] { ("lamp_top", np["cowl_A"], 0.07f), ("lamp_belly", root, -0.06f) })
        {
            var b = AddRenderer(owner, n); var g = Object.Instantiate(FindDeep(nav["L"], "navlight_effects_L").gameObject, b).transform; g.name = n + "_effects"; g.position = W(n) + new Vector3(0, up, 0);
            foreach (var l in g.GetComponentsInChildren<Light>(true)) Kill(l.transform);                                // glow only: two real lights less to draw
            beacons.Add(b);
        }
        var strips = AddRenderer(root, "lamp_form");
        Set(root.GetComponent<NavLights>(), so =>
        {
            var a = Prop(so, "navLights"); var L = new (Transform lamp, string lit, AeroPart part)[] { (nav["L"], "navlight_L", P(np["hstab_L"])), (nav["R"], "navlight_R", P(np["hstab_R"])), (taillight, "gearLight", P(tailR)),
                (landing, "gearLight", P(np["nose"])), (beacons[0], "navlight_L", P(np["cowl_A"])), (beacons[1], "navlight_L", null), (strips, null, null) };
            a.arraySize = L.Length;
            for (int i = 0; i < L.Length; i++)
            {
                var e = a.GetArrayElementAtIndex(i); var glow = L[i].lamp.GetComponentsInChildren<ParticleSystem>(true).Select(p => p.gameObject).ToList();
                e.FindPropertyRelative("renderer").objectReferenceValue = L[i].lamp.GetComponent<Renderer>(); e.FindPropertyRelative("litMaterial").objectReferenceValue = L[i].lit == null ? mats["Kiowa_FormationLit"] : FindPlaceholder<Material>(L[i].lit);
                e.FindPropertyRelative("part").objectReferenceValue = L[i].part; e.FindPropertyRelative("gear").objectReferenceValue = null; e.FindPropertyRelative("controlState").intValue = 1;
                var o = e.FindPropertyRelative("objects"); o.arraySize = glow.Count; for (int k = 0; k < glow.Count; k++) o.GetArrayElementAtIndex(k).objectReferenceValue = glow[k];
                Rep("LAMP " + L[i].lamp.name + " glass " + M(L[i].lamp == nav["L"] ? "lamp_navL" : L[i].lamp == nav["R"] ? "lamp_navR" : L[i].lamp == taillight ? "lamp_tail" : L[i].lamp == landing ? "lamp_land" : L[i].lamp.name).triangles.Length / 3 + " tris, glow " + glow.Count + ", goes out with " + (L[i].part != null ? L[i].part.name : "nothing"));
            }
        });

        // ---- skid contacts: 4 copies of the Chicane tail-wheel gear, wheels hidden
        var gears = new List<LandingGear>();
        foreach (var g in new[] { "FL", "FR", "RL", "RR" })
        {
            var skid = np["skid_" + g[1]];
            var clone = Object.Instantiate(gearTemplate.gameObject, skid).transform;
            clone.name = "gear_" + g;
            Place(clone, W("gear_" + g));
            var lg = clone.GetComponentInChildren<LandingGear>(true);
            lg.transform.localPosition = Vector3.zero; lg.transform.localRotation = Quaternion.identity;
            foreach (var r in lg.GetComponentsInChildren<Renderer>(true).Where(r => !(r is ParticleSystemRenderer)).ToList())
            {
                var mf = r.GetComponent<MeshFilter>();
                Gone(r); if (mf != null) Gone(mf);
            }
            foreach (var t in lg.GetComponentsInChildren<Transform>(true).Where(t => t.name.StartsWith("chocks")).ToList()) Kill(t);
            var gp = W("gear_" + g);
            var bump = FindDeep(lg.transform, "bumpstop_R");
            Place(bump, new Vector3(gp.x, GroundY + 0.27f, gp.z));
            var hub = FindDeep(lg.transform, "hub_R");
            Place(hub, new Vector3(gp.x, GroundY + 0.05f, gp.z));
            var axle = lg.transform.Cast<Transform>().FirstOrDefault(c => c.name == "attackHelo1_gear_R");
            if (axle != null) Place(axle, new Vector3(gp.x, GroundY + 0.05f, gp.z), root.rotation);
            var box = lg.GetComponent<BoxCollider>();
            box.center = lg.transform.InverseTransformPoint(new Vector3(gp.x, GroundY + 0.08f, gp.z));
            box.size = new Vector3(0.10f, 0.10f, 0.60f);
            Set(lg, so =>
            {
                O(so, "attachedPart", P(skid));                // skid lost = its two contacts are lost with it
                F(so, "extendedDrag", 0.05f);
                F(so, "suspensionTravel", 0.30f);
                F(so, "springRate", 204000f);
                F(so, "dampingRate", 15000f);
                F(so, "wheelRadius", 0.05f);
                F(so, "frictionCoef", 0.8f);
                F(so, "contactArea", 0.15f);
                F(so, "rollingResistance", 0.6f);
                F(so, "maxCompression", 0.28f);
                F(so, "mass", 10f);
                F(so, "foldDegrees", 0f);
                V3(so, "hingeFoldMotion", Vector3.zero);
                Prop(so, "gearDoors").arraySize = 0;
                B(so, "steering", false);
                foreach (var snd in new[] { "tireNoiseSound", "tireSkidSound" }) if (Prop(so, snd).objectReferenceValue is AudioSource au) au.mute = true;      // skids: no rolling or screeching tyres
                B(so, "braked", true);
                F(so, "steeringLock", 0f);
            });
            gears.Add(lg);
        }
        Kill(gearTemplate);

        // ---- effects at root
        downwash.position = W("downwash");

        // ---- components: aircraft-wide wiring
        var aircraft = root.GetComponent<Aircraft>();
        Set(aircraft, so =>
        {
            // the game shows one list in first person and the other from outside (Aircraft.SetCockpitRenderers), as on the Ibis
            Arr(so, "cockpitRenderers", new Object[] { noseInt.GetComponent<Renderer>(), noseGlassInt.GetComponent<Renderer>(), cockGlassInt.GetComponent<Renderer>(),
                doorGlass["R"][1], doorGlass["L"][1], cockInt.GetComponent<Renderer>(), fusInt.GetComponent<Renderer>(), doorInt["R"], doorInt["L"],
                joystick.GetComponent<Renderer>(), collective.GetComponent<Renderer>(), stickL.GetComponent<Renderer>(), collL.GetComponent<Renderer>(),
                tacScreen.GetComponent<Renderer>() });
            // layers as on the Chicane: in first person a second camera draws only layers 3 (cockpit) and 14 (cockpit + outside) over the normal picture, so anything
            // in the cabin on another layer disappears behind the seats and floor
            foreach (var r in Prop2(so, "cockpitRenderers")) r.gameObject.layer = r.name.StartsWith("stick_") || r.name.StartsWith("collective_") ? 14 : 3;
            foreach (var r in cockpit.GetComponentsInChildren<Renderer>(true)) if (r.name == "dash_smokes" || r.name.StartsWith("rack_")) r.gameObject.layer = 14;
            foreach (var d in doorParts.Values) foreach (var r in d.GetComponentsInChildren<MeshRenderer>(true)) if (r.gameObject.layer == 0 && !r.name.EndsWith("_glass") && !r.name.EndsWith("_int_simple")) r.gameObject.layer = 14;      // door frames and window vents
            // as on the Chicane: switched off until somebody gets into the cockpit view
            var fp = Prop(so, "cockpitRenderers"); for (int i = 0; i < fp.arraySize; i++) ((Renderer)fp.GetArrayElementAtIndex(i).objectReferenceValue).enabled = false;
            Arr(so, "exteriorRenderers", new Object[] { noseSimple.GetComponent<Renderer>(), noseGlass.GetComponent<Renderer>(), cockGlass.GetComponent<Renderer>(),
                doorGlass["R"][0], doorGlass["L"][0], cockSimple.GetComponent<Renderer>(), fusSimple.GetComponent<Renderer>(), doorSimple["R"], doorSimple["L"] });
            Prop(so, "groundEquipment").arraySize = 0;
            Arr(so, "canopies", new Object[] { canopies["R"].GetComponent<Canopy>(), canopies["L"].GetComponent<Canopy>() });
            Arr(so, "dopplerSounds", new Object[] { engine.GetComponent<AudioSource>(), rotorhub.GetComponent<AudioSource>() });
        });
        foreach (var c in root.GetComponents<MonoBehaviour>())
        {
            var so = new SerializedObject(c);
            var ps = so.FindProperty("powerSources");
            if (ps != null) { Arr(so, "powerSources", new Object[] { engine.gameObject }); so.ApplyModifiedPropertiesWithoutUndo(); }
        }
        Set(cockpit.GetComponent<Cockpit>(), so =>
        {
            O(so, "tacScreenUIPrefab", BuildTacScreen(engine.name, rotorhub.name, tailrotor.name));      // the dash glass is cut for this layout
            Arr(so, "engineSources", new Object[] { engine.gameObject });
            var js = Prop(so, "joysticks"); js.arraySize = 2;
            js.GetArrayElementAtIndex(0).FindPropertyRelative("transform").objectReferenceValue = joystick;
            js.GetArrayElementAtIndex(1).FindPropertyRelative("transform").objectReferenceValue = stickL;
            js.GetArrayElementAtIndex(1).FindPropertyRelative("range").floatValue = js.GetArrayElementAtIndex(0).FindPropertyRelative("range").floatValue;
            var th = Prop(so, "throttles"); th.arraySize = 2;
            th.GetArrayElementAtIndex(0).FindPropertyRelative("transform").objectReferenceValue = collective;
            var e1 = th.GetArrayElementAtIndex(1);
            e1.FindPropertyRelative("transform").objectReferenceValue = collL;
            e1.FindPropertyRelative("rotation").boolValue = true;
            e1.FindPropertyRelative("motion").boolValue = false;
            e1.FindPropertyRelative("range").floatValue = th.GetArrayElementAtIndex(0).FindPropertyRelative("range").floatValue;
        });
        Set(engine.GetComponent<TurbineEngine>(), so =>
        {
            F(so, "maxPower", 485000f);                       // T703-AD-700A: 650 shp
            // full rating (less thin air, which the game takes off itself) up to 4 km, so it still flies high like the real one
            Prop(so, "powerAltitudeCurve").animationCurveValue = new AnimationCurve(new Keyframe(0f, 1f, 0f, 0f), new Keyframe(4f, 1f, 0f, 0f), new Keyframe(8f, 0f, 0f, 0f));
            F(so, "maxFuelConsumption", 0.05f);
            Arr(so, "criticalParts", new Object[] { P(engine), P(exhaust) });
            S(so, "failureMessage", "ENGINE FAILURE");
        });
        Set(rotorhub.GetComponent<RotorShaft>(), so =>
        {
            Arr(so, "rotors", blades.Select(b => (Object)b.GetComponent<SwashRotor>()).ToList());
            B(so, "detachOnEject", false);                    // the rotor stays on when the crew bails out (Ibis)
            F(so, "bladeLength", 4.915f);
            F(so, "bladeMass", 38f);
            F(so, "flapSpringUp", 60000f);
            F(so, "flapSpringDown", 60000f);
            F(so, "flapDamp", 8000f);
            F(so, "liftNumber", 0.036f);
            F(so, "washout", 5f);
            // lever down = blades at -1 degree, lever up = +5. The game adds collectiveMin (a share of the travel) every step, so the top is 1 - 1/6 of 6 = 5 degrees.
            // Hover at 24-31 % lever (tools/collective.js), light to armed; before, the blades sat at 0 and she still made 60 % of her weight with the lever down.
            F(so, "collectiveTravel", 6f);
            F(so, "collectiveMin", -1f / 6f);
            F(so, "maxInputRate", 20f);                       // the Ibis' value; collectiveMin only works when this / 60 is larger than it
            F(so, "hubRadius", 0.42f);
            F(so, "phaseLag", 45f);
            Prop(so, "turnDirection").intValue = 1;          // anticlockwise seen from above (Bell)
            F(so, "torqueLimit", 13000f);
            F(so, "shaftFriction", 800f);
            F(so, "nominalPower", 441000f);
            F(so, "nominalRPM", 395f);
            F(so, "pitch", 0.95f);
        });
        Set(tailrotor.GetComponent<DuctedFan>(), so =>
        {
            F(so, "yawCoef", -4000f);                         // negative: the rotor turns opposite to the Chicane's
            F(so, "maxRPM", 2500f);
            F(so, "gearing", 6f);
            F(so, "nominalPower", 200000f);
            F(so, "area", 2.14f);
            O(so, "rotator", trBlades);
            O(so, "thrustVector", trThrust);
            O(so, "meshFilter", trBlades.GetComponent<MeshFilter>());
            O(so, "meshRenderer", trBlades.GetComponent<MeshRenderer>());
            O(so, "slowMesh", trBlade);
            O(so, "fastMesh", M("tailRotorBlades_blur"));
            O(so, "slowMaterial", mats["Kiowa_Rotor"]);
            O(so, "fastMaterial", mats["Kiowa_RotorBlur"]);
            F(so, "rpmThreshold", 1200f);
        });
        var hcf = cockpit.GetComponent<HeloControlsFilter>();
        Set(hcf, so => F(so, "tailRotorDist", 6.5f));
        Set(downwash.GetComponent<Downwash>(), so => F(so, "downwashSources.Array.data[0].maxThrust", 25000f));
        foreach (var ft in root.GetComponents<FuelTank>())
            Set(ft, so => { F(so, "fuelCapacity", 340f); F(so, "fuelMass", 340f); });

        // ---- parts: mass, aero, joints, livery renderers
        void Part(Transform t, float mass, float wingArea, float drag, int airfoil, Transform liftNormal, AeroPart parent, float breakF, params Renderer[] skinRenderers)
        {
            Set(P(t), so =>
            {
                F(so, "mass", mass);
                F(so, "wingArea", wingArea);
                F(so, "dragArea", drag);
                I(so, "airfoil", airfoil);
                if (liftNormal != null) O(so, "liftNormal", liftNormal);
                var j = Prop(so, "joints");
                if (parent == null) j.arraySize = 0;
                else
                {
                    if (j.arraySize == 0) j.arraySize = 1; else j.arraySize = 1;
                    var e = j.GetArrayElementAtIndex(0);
                    e.FindPropertyRelative("connectedPart").objectReferenceValue = parent;
                    e.FindPropertyRelative("tensor").objectReferenceValue = null;
                    e.FindPropertyRelative("solverIterations").intValue = t == tailF || t == tailR || t == tailrotor || t == np["fin"] ? 16 : 6;      // the long tail sags on its joints with fewer
                    e.FindPropertyRelative("breakForce").floatValue = breakF;
                    e.FindPropertyRelative("breakTorque").floatValue = breakF;
                    e.FindPropertyRelative("anchor").objectReferenceValue = null;
                }
                var rr = Prop(so, "damageMaterial.renderers");
                rr.arraySize = skinRenderers.Length;
                for (int i = 0; i < skinRenderers.Length; i++) rr.GetArrayElementAtIndex(i).objectReferenceValue = skinRenderers[i];
            });
        }
        Renderer R(Transform t) => t.GetComponent<Renderer>();
        // livery and damage go to a part's painted surfaces: its own mesh plus the inner skin (a guts mesh whose first material is the skin)
        Renderer[] Skin(params Transform[] ts) => ts.Select(R).Concat(guts.Where(g => ts.Any(x => g.parent == x) && R(g).sharedMaterials[0] == mats["Kiowa_Skin"]).Select(R)).ToArray();
        // second attachment, as the vanilla parts have: joins two parts that share a parent, or a part to its grandparent
        void Brace(Transform t, AeroPart to, float breakF, int solver = 6) => Set(P(t), so =>
        {
            var j = Prop(so, "joints"); j.arraySize++; var e = j.GetArrayElementAtIndex(j.arraySize - 1);
            e.FindPropertyRelative("connectedPart").objectReferenceValue = to;
            e.FindPropertyRelative("tensor").objectReferenceValue = j.GetArrayElementAtIndex(0).FindPropertyRelative("connectedPart").objectReferenceValue;
            e.FindPropertyRelative("solverIterations").intValue = solver;
            e.FindPropertyRelative("breakForce").floatValue = breakF;
            e.FindPropertyRelative("breakTorque").floatValue = breakF;
            e.FindPropertyRelative("anchor").objectReferenceValue = null;
        });
        var rootPart = P(root); var aftPart = P(aft); const int none = -1;
        // drag areas: NASA TP-2420 wind-tunnel test of the OH-58D prototype. Body 9.26 sq ft, hub 5.20, mast sight 3.08 (flat plate); the game's dragArea = 2 x that in m2.
        // Pylons and the other mast heads from tools/tunnel.js, scaled to NASA's sight figure.
        // Masses: total 1380 kg. The cockpit carries the crew and the nose the avionics and batteries, so the aircraft balances just ahead of the mast (as the real one)
        // and well inside its skids (contacts from 0.35 m behind to 1.55 m ahead of the mast). KiowaPhysics.Balance and .Stand check it.
        Part(root, 282f, 0.8f, 0.577f, 0, null, null, 0f, Skin(root));
        Part(cockpit, 270f, 0f, 0.069f, none, null, rootPart, 120000f, Skin(cockpit));
        Part(np["nose"], 70f, 0f, 0.069f, none, null, P(cockpit), 40000f, Skin(np["nose"]));
        foreach (var s in new[] { "L", "R" }) Part(canopies[s], 15f, 0f, 0.023f, none, null, P(cockpit), 12000f, R(doorParts[s]));
        Part(aft, 80f, 0f, 0.115f, none, null, rootPart, 90000f, Skin(aft));
        // the covers' mounts hold about 140 g, between the Ibis's and the Chicane's intakes for their weight (four to seven times that before: no crash ever tore them off)
        Part(np["cowl_F"], 25f, 0f, 0.069f, none, null, rootPart, 3500f, Skin(np["cowl_F"]));
        Part(np["cowl_A"], 15f, 0f, 0.046f, none, null, aftPart, 2100f, Skin(np["cowl_A"]));
        // thin covers, not the armoured cabin wall they were copied from: the Chicane's intake values
        foreach (var n in new[] { "cowl_F", "cowl_A" }) Set(P(np[n]), so => { F(so, "armorProperties.pierceArmor", 70f); F(so, "armorProperties.blastArmor", 80f); F(so, "armorProperties.blastTolerance", 5f); });
        Part(engine, 120f, 0f, 0.046f, none, null, aftPart, 25000f); Brace(engine, rootPart, 15000f);
        Part(exhaust, 10f, 0f, 0.023f, none, null, P(engine), 10000f, R(exhaust));
        Part(np["jammer"], 8f, 0f, 0.023f, none, null, aftPart, 8000f, Skin(np["jammer"]));
        Part(rotorhub, 230f, 0f, 0.966f, none, null, rootPart, 150000f, R(rotorhub), R(hubVis));
        Part(tailF, 35f, 0f, 0.046f, none, null, aftPart, 30000f, Skin(tailF));
        foreach (var s in new[] { "L", "R" }) Part(np["hstab_" + s], 7f, 0.7f, 0.012f, 0, stabLift[s], P(tailF), 12000f, Skin(np["hstab_" + s]));
        Brace(np["hstab_R"], P(np["hstab_L"]), 6000f);
        Part(tailR, 22f, 0f, 0.069f, none, null, P(tailF), 20000f, Skin(tailR));
        Part(np["fin"], 7f, 0.6f, 0.046f, 0, finLift, P(tailR), 15000f, Skin(np["fin"]));
        Part(tailrotor, 12f, 0.4f, 0.231f, 0, trLift, P(tailR), 30000f, R(tailrotor));
        // the tail bent 2.4 degrees at full pedal on one joint per section; tied to several parts as the Chicane's it stays straight (KIOWA_TAIL=1). A brace lets go when the part in front does; one brace per part, as from afar the game only lets one go (AeroPart.Part_OnTensorBreak).
        Brace(tailF, rootPart, 15000f, 16); Brace(tailR, rootPart, 15000f, 16); Brace(tailrotor, P(tailF), 15000f, 16); Brace(np["fin"], P(tailF), 7500f, 16);
        // the skids carry the landing loads through their joints, so they are heavier than real and solved more finely
        foreach (var s in new[] { "L", "R" })
        {
            Part(np["skid_" + s], 60f, 0f, 0.046f, none, null, rootPart, 40000f, Skin(np["skid_" + s]));
            Set(P(np["skid_" + s]), so => Prop(so, "joints").GetArrayElementAtIndex(0).FindPropertyRelative("solverIterations").intValue = 12);
        }
        Brace(np["skid_R"], P(np["skid_L"]), 20000f, 12);
        foreach (var s in new[] { "L", "R" }) Part(pyl[s], 15f, 0f, 0.116f, none, null, rootPart, 30000f, R(pyl[s]));
        Rep("parts " + root.GetComponentsInChildren<AeroPart>(true).Length + ", dry mass " + root.GetComponentsInChildren<AeroPart>(true).Sum(p => p.mass) + ", internals " + guts.Count);

        // ---- weapons
        // menu order: guns, guided missiles, rockets, air-to-air, jammer
        var own = new Dictionary<string, WeaponMount> { ["Kiowa_AGM_scanner1_quad"] = eyeQuad, ["Kiowa_ATGM1_octo"] = atgmOcto, ["Kiowa_RocketPod1_double"] = rocketTwin, ["Kiowa_AAM3_double"] = irmTwin };
        var stores = new[] { "gun_12.7mm_pod", "gun_20mm_pod", "AGM1_double_compact", "AGM1_quad", "AGM_scanner1_double_compact", "Kiowa_AGM_scanner1_quad", "AGM_heavy_single", "ATGM1_quad", "Kiowa_ATGM1_octo", "RocketPod1_single", "Kiowa_RocketPod1_double", "Rocket2_4Pod", "IRMS1_double", "IRMS1_triple", "Kiowa_AAM3_double", "AAM1_single", "ECMPod1" }.Select(n => own.TryGetValue(n, out var o) ? o : FindPlaceholder<WeaponMount>(n)).ToList();
        HardpointSet Pylon(string name, bool sym, Transform t, AeroPart part, int index) => new HardpointSet
        {
            name = name,
            precludingHardpointSets = new List<byte>(),
            SymmetryWithPrev = sym,
            SymmetryName = "Pylons",
            weaponOptions = new WeaponMount[] { null }.Concat(stores).ToList(),
            hardpoints = new List<Hardpoint> { new Hardpoint { transform = t, part = part, bayDoors = new BayDoor[0], BuiltInWeapons = new Weapon[0], BuiltInTurrets = new Turret[0], HardpointIndex = index } },
        };
        var tipJson = JsonUtility.FromJson<PylonUses>(File.ReadAllText(Path.Combine(Work, "kiowa_pylons.json"))).tip;
        var endStores = new[] { "IRMS1_single", "AGM1_single" }.Select(n => FindPlaceholder<WeaponMount>(n)).ToList(); var endHp = new Dictionary<string, Transform>();
        foreach (var s in new[] { "L", "R" }) { endHp[s] = new GameObject("hardpoint_end_" + s).transform; endHp[s].SetParent(hp[s], false); endHp[s].localPosition = new Vector3(s == "R" ? tipJson[0] : -tipJson[0], tipJson[2], tipJson[1]); endHp[s].localRotation = Quaternion.Euler(0, 0, s == "R" ? 90 : -90); }   // rolled: the store lies outboard of the shoe
        // outer pylons: index -1 keeps them off the game's pylon display, which only knows its own boxes and would fail on a new number
        HardpointSet End(string name, bool sym, string s) => new HardpointSet { name = name, precludingHardpointSets = new List<byte>(), SymmetryWithPrev = sym, SymmetryName = "End Pylons", weaponOptions = new WeaponMount[] { null }.Concat(endStores).ToList(),
            hardpoints = new List<Hardpoint> { new Hardpoint { transform = endHp[s], part = P(pyl[s]), bayDoors = new BayDoor[0], BuiltInWeapons = new Weapon[0], BuiltInTurrets = new Turret[0], HardpointIndex = -1 } } };
        var wm = cockpit.GetComponent<WeaponManager>();
        wm.hardpointSets = new[]
        {
            Pylon("Left Pylon", false, hp["L"], P(pyl["L"]), 1),
            Pylon("Right Pylon", true, hp["R"], P(pyl["R"]), 0),
            End("Left End Pylon", false, "L"),
            End("Right End Pylon", true, "R"),
            new HardpointSet
            {
                name = "Mast", precludingHardpointSets = new List<byte>(), SymmetryName = "",
                weaponOptions = new List<WeaponMount> { null }.Concat(mastHeads).ToList(),
                hardpoints = new List<Hardpoint> { new Hardpoint { transform = mmsMount, part = P(rotorhub), bayDoors = new BayDoor[0], BuiltInWeapons = new Weapon[0], BuiltInTurrets = new Turret[0], HardpointIndex = 2 } },
            },
        };
        EditorUtility.SetDirty(wm);
        // every weapon has its own adapter under the rack, shown by the game's own per-weapon pylon switch, and a seat: the point the plugin hangs it from
        var uses = JsonUtility.FromJson<PylonUses>(File.ReadAllText(Path.Combine(Work, "kiowa_pylons.json"))).mounts;
        for (int k = 0; k < 2; k++)
        {
            string s = k == 0 ? "L" : "R"; var opts = new List<(WeaponMount m, Renderer r)>();
            foreach (var m in stores)
            {
                var u = uses.FirstOrDefault(x => x.mount == m.name.Replace("_PLACEHOLDER", "")) ?? throw new Exception("no adapter for " + m.name);
                if (string.IsNullOrEmpty(m.jsonKey)) throw new Exception("no key on " + m.name);
                var a = new GameObject("adapter_" + m.jsonKey) { layer = pyl[s].gameObject.layer }.transform; a.SetParent(hp[s], false); SetMesh(a, "adapter_" + u.adapter + "_" + s);
                var r = a.GetComponent<MeshRenderer>(); r.enabled = false; opts.Add((m, r));                    // own object each: the game hides an adapter again if two weapons share it
                var seat = new GameObject("seat_" + m.jsonKey).transform; seat.SetParent(hp[s], false); seat.localPosition = new Vector3(s == "R" ? u.@out : -u.@out, -u.drop, 0f);
            }
            Set(wm, so =>
            {
                string path = "hardpointSets.Array.data[" + k + "].hardpoints.Array.data[0].pylonOptions"; Prop(so, path).arraySize = opts.Count;
                for (int i = 0; i < opts.Count; i++) { string q = path + ".Array.data[" + i + "]."; B(so, q + "cargo", false); O(so, q + "mount", opts[i].m); O(so, q + "renderer", opts[i].r); }
            });
        }
        for (int k = 0; k < 2; k++)
        {
            string s = k == 0 ? "L" : "R";
            var arms = endStores.Select(m => { var a = new GameObject("endpylon_" + s + "_" + m.jsonKey) { layer = pyl[s].gameObject.layer }.transform; a.SetParent(hp[s], false); SetMesh(a, "adapter_endpylon_" + s); var r = a.GetComponent<MeshRenderer>(); r.enabled = false; return r; }).ToList();   // one arm object per weapon, same reason as above
            Set(wm, so => { string path = "hardpointSets.Array.data[" + (2 + k) + "].hardpoints.Array.data[0].pylonOptions"; Prop(so, path).arraySize = arms.Count; for (int i = 0; i < arms.Count; i++) { string q = path + ".Array.data[" + i + "]."; B(so, q + "cargo", false); O(so, q + "mount", endStores[i]); O(so, q + "renderer", arms[i]); } });
        }
        // flare buckets low on both rear quarters: eight flares each, fired one at a time, left and right in turn (one per button press: plugin OneFlarePerPress)
        var fl = JsonUtility.FromJson<PylonUses>(File.ReadAllText(Path.Combine(Work, "kiowa_pylons.json")));
        foreach (var s in new[] { "L", "R" })
        {
            float side = s == "L" ? -1f : 1f; var at = new Vector3(side * fl.flareAt[0], fl.flareAt[2] - 1.25f, fl.flareAt[1]); var dir = new Vector3(side * fl.flareDir[0], fl.flareDir[2], fl.flareDir[1]);
            var b = new GameObject("flareBucket_" + s) { layer = aft.gameObject.layer }.transform; b.SetParent(aft, false); b.position = root.TransformPoint(at); b.rotation = root.rotation; SetMesh(b, "adapter_flarebucket_" + s);
            flare[s].position = root.TransformPoint(at + dir * (fl.flareMouth + 0.05f)); flare[s].rotation = root.rotation * Quaternion.LookRotation(dir);
        }
        Set(root.GetComponent<FlareEjector>(), so => { I(so, "ammo", 16); I(so, "ejectionGrouping", 1); F(so, "ejectionInterval", 0.1f);
            for (int i = 0; i < 2; i++) { O(so, "ejectionPoints.Array.data[" + i + "].transform", flare[i == 0 ? "L" : "R"]); O(so, "ejectionPoints.Array.data[" + i + "].part", P(aft)); } });
        // no jammer of its own: the Chicane's built-in one goes, only the ECM pod brings one (as on the Ibis)
        foreach (var l in root.GetComponentsInChildren<LaserDesignator>(true)) Set(l, so => I(so, "maxTargets", 1));                     // the bare helicopter marks one target; the mast sight adds four (plugin MastOptics)
        foreach (var j in root.GetComponentsInChildren<RadarJammer>(true)) { Rep("removed built-in jammer on " + PathOf(j.transform)); Object.DestroyImmediate(j); }
        Rep("pylon weapons " + stores.Count + ": " + string.Join(", ", stores.Select(m => m.mountName)));
        Rep("gears " + gears.Count + ", blades " + blades.Count);

        FitHulls();
        CheckPlaces();

        // ---- distance model
        var lodParts = new Dictionary<string, Transform> { { "fuselage", root }, { "cockpit", cockpit }, { "canopy", cockpit }, { "exhaust", exhaust }, { "rotorhub", rotorhub },
                                                           { "fuselage_aft", aft }, { "tail_F", tailF }, { "tail_R", tailR }, { "pylon_L", pyl["L"] }, { "pylon_R", pyl["R"] } };
        foreach (var n in new[] { "nose", "cowl_F", "cowl_A", "jammer", "fin", "hstab_L", "hstab_R", "skid_L", "skid_R" }) lodParts[n] = np[n];
        AddLods(cockpit, lodParts);
        // The loader gives the game's shaders only to materials it finds on a renderer; one that only a script field names keeps the editor's stand-in shader (no transparency:
        // the rotor blur painted over the clouds). So those sit on a hidden renderer too. KiowaCheck tests that none is missing
        var keep = new GameObject("shaderCarrier"); keep.transform.SetParent(root, false); keep.SetActive(false);
        var kr = keep.AddComponent<MeshRenderer>(); kr.enabled = false; kr.sharedMaterials = new[] { mats["Kiowa_RotorBlur"], mats["Kiowa_FormationLit"] };
        // hidden carrier of the lit rotor materials, so they travel with the aircraft: main slow, main fast, tail slow, tail fast
        var carrier = new GameObject("tipLights"); carrier.transform.SetParent(root, false); carrier.SetActive(false);
        var cr = carrier.AddComponent<MeshRenderer>(); cr.enabled = false; cr.sharedMaterials = new[] { mats["Kiowa_RotorLit"], mats["Kiowa_RotorBlurLit"], mats["Kiowa_RotorLit"], mats["Kiowa_TailBlurLit"] };
    }

    // ------------------------------------------------------------------ tail rotor
    // Sorts the loose pieces of the tail rotor into the two blades (with their roots and root bolts) and everything that sits on the shaft
    static (Mesh blades, Mesh hub) SplitTailRotor(Mesh src)
    {
        var v = src.vertices; var tr = src.triangles; var par = Enumerable.Range(0, v.Length).ToArray();
        int F(int a) { while (par[a] != a) a = par[a] = par[par[a]]; return a; }
        var at = new Dictionary<Vector3Int, int>();                              // the import splits corners at hard edges: same place = same corner
        for (int i = 0; i < v.Length; i++) { var k = Vector3Int.RoundToInt(v[i] * 20000f); if (at.TryGetValue(k, out var j)) par[F(i)] = F(j); else at[k] = i; }
        for (int i = 0; i < tr.Length; i += 3) { par[F(tr[i])] = F(tr[i + 1]); par[F(tr[i + 1])] = F(tr[i + 2]); }
        var ax = src.bounds.size; int s = ax.x < ax.y && ax.x < ax.z ? 0 : ax.y < ax.z ? 1 : 2;       // axes of the mesh: spin axis; span = the longest
        int l = ax.x > ax.y && ax.x > ax.z ? 0 : ax.y > ax.z ? 1 : 2, c = 3 - s - l;
        var blade = new HashSet<int>();
        foreach (var g in Enumerable.Range(0, v.Length).GroupBy(F))
        {
            var lo = v[g.First()]; var hi = lo; foreach (var i in g) { lo = Vector3.Min(lo, v[i]); hi = Vector3.Max(hi, v[i]); }
            var m = (lo + hi) / 2f; float far = Mathf.Max(Mathf.Abs(lo[l]), Mathf.Abs(hi[l]));
            if (far > 0.24f || Mathf.Abs(m[l]) > 0.11f && Mathf.Abs(m[c]) < 0.03f && Mathf.Abs(m[s]) < 0.03f) blade.Add(g.Key);
        }
        Mesh Part(string name, bool wantBlade)
        {
            var t = new List<int>(); for (int i = 0; i < tr.Length; i += 3) if (blade.Contains(F(tr[i])) == wantBlade) { t.Add(tr[i]); t.Add(tr[i + 1]); t.Add(tr[i + 2]); }
            var used = t.Distinct().OrderBy(i => i).ToArray(); var map = new Dictionary<int, int>(); for (int i = 0; i < used.Length; i++) map[used[i]] = i;
            T[] Pick<T>(T[] a) => a == null || a.Length != v.Length ? null : used.Select(i => a[i]).ToArray();
            var m = new Mesh { name = name, vertices = Pick(v), normals = Pick(src.normals), tangents = Pick(src.tangents), uv = Pick(src.uv) }; m.triangles = t.Select(i => map[i]).ToArray(); m.RecalculateBounds();
            var path = Mod + "/Model/" + name + ".asset"; AssetDatabase.DeleteAsset(path); AssetDatabase.CreateAsset(m, path); return m;
        }
        var b = Part("tailRotorBlades_only", true); var h = Part("tailRotorHub", false);
        Rep("tail rotor split: blades " + b.triangles.Length / 3 + " tris " + b.bounds.size.ToString("F3") + ", hub " + h.triangles.Length / 3 + " tris " + h.bounds.size.ToString("F3") + ", whole " + tr.Length / 3);
        if (b.triangles.Length + h.triangles.Length != tr.Length || h.bounds.size[l] > 0.45f || b.triangles.Length == 0) throw new Exception("tail rotor split went wrong");
        return (b, h);
    }

    // ------------------------------------------------------------------ hitboxes
    // In the game every part is a rigid body of its own and parts collide with each other unless a joint links them, so hulls of parts that are not joined
    // must not overlap (they would push each other off the aircraft). Each overlapping pair is separated by one cut plane.
    static void FitHulls()
    {
        AeroPart Owner(Transform t) { while (t != null) { var p = t.GetComponent<AeroPart>(); if (p != null) return p; t = t.parent; } return null; }
        var cols = root.GetComponentsInChildren<MeshCollider>(true).Where(c => c.enabled && !c.isTrigger && c.gameObject.layer == 14 && c.sharedMesh != null).ToList(); var own = cols.ToDictionary(c => c, c => Owner(c.transform));
        var linked = new HashSet<(AeroPart, AeroPart)>();
        foreach (var p in root.GetComponentsInChildren<AeroPart>(true)) { var a = new SerializedObject(p).FindProperty("joints"); for (int i = 0; i < a.arraySize; i++) if (a.GetArrayElementAtIndex(i).FindPropertyRelative("connectedPart").objectReferenceValue is AeroPart o) { linked.Add((p, o)); linked.Add((o, p)); } }
        var pts = new Dictionary<MeshCollider, Vector3[]>();
        void Trim(MeshCollider c, Vector3 n, float limit)                    // n: world direction, nothing of the hull may lie further than limit along it
        {
            if (!pts.TryGetValue(c, out var v)) { pts[c] = v = c.sharedMesh.vertices.Select(q => c.transform.TransformPoint(q)).ToArray(); }
            for (int i = 0; i < v.Length; i++) { var over = Vector3.Dot(v[i], n) - limit; if (over > 0) v[i] -= n * over; }
            var m = new Mesh { name = c.gameObject.name + "_hull" }; m.vertices = v.Select(q => c.transform.InverseTransformPoint(q)).ToArray(); m.triangles = c.sharedMesh.triangles; m.RecalculateBounds(); c.sharedMesh = m;
        }
        foreach (var c in cols.Where(c => c.name == "skid_L" || c.name == "skid_R")) Trim(c, Vector3.down, -(root.position.y + GroundY + 0.05f));      // the four contacts carry the weight, the tubes must not grind on the ground
        // cut plane for a pair: over many directions, the one that costs the two hulls the smallest share of their volume (squared, so a small part is not eaten by a big one)
        Physics.SyncTransforms(); var rnd = new System.Random(7); var inside = new Dictionary<MeshCollider, List<Vector3>>();
        List<Vector3> Fill(MeshCollider c) { if (inside.TryGetValue(c, out var l)) return l; l = new List<Vector3>(); var bb = c.bounds; for (int i = 0; i < 2500; i++) { var q = bb.min + Vector3.Scale(bb.size, new Vector3((float)rnd.NextDouble(), (float)rnd.NextDouble(), (float)rnd.NextDouble())); if ((c.ClosestPoint(q) - q).sqrMagnitude < 1e-9f) l.Add(q); } inside[c] = l; return l; }
        Vector3[] Pts(MeshCollider c) => pts.TryGetValue(c, out var v) ? v : pts[c] = c.sharedMesh.vertices.Select(q => c.transform.TransformPoint(q)).ToArray();
        var dirs = Enumerable.Range(0, 700).Select(i => { float y = 1 - 2 * (i + .5f) / 700, r = Mathf.Sqrt(1 - y * y), g = i * 2.39996f; return new Vector3(Mathf.Cos(g) * r, y, Mathf.Sin(g) * r); }).Concat(new[] { Vector3.up, Vector3.down, Vector3.left, Vector3.right, Vector3.forward, Vector3.back }).ToArray();
        bool Pushes(MeshCollider A, MeshCollider B) => own[A] != own[B] && !linked.Contains((own[A], own[B])) && Physics.ComputePenetration(A, A.transform.position, A.transform.rotation, B, B.transform.position, B.transform.rotation, out _, out var d) && d > 0.0005f;
        var share = new Dictionary<MeshCollider, float>(); const float gap = 0.005f; int left = 0;
        for (int i = 0; i < cols.Count; i++) for (int k = i + 1; k < cols.Count; k++)
        {
            var A = cols[i]; var B = cols[k]; if (!Pushes(A, B)) continue;
            var pa = Pts(A); var pb = Pts(B); var ia = Fill(A); var ib = Fill(B); float best = float.MaxValue, bt = 0; var bn = Vector3.up;
            foreach (var n in dirs)
            {
                float hi = pa.Max(q => Vector3.Dot(q, n)), lo = pb.Min(q => Vector3.Dot(q, n));                          // A stays below the plane, B above it
                for (int m = 0; m <= 6; m++) { float t = Mathf.Lerp(lo, hi, m / 6f), la = ia.Count(q => Vector3.Dot(q, n) > t) / (float)Mathf.Max(ia.Count, 1), lb = ib.Count(q => Vector3.Dot(q, n) < t) / (float)Mathf.Max(ib.Count, 1), cost = la * la + lb * lb + 1e-4f * Mathf.Abs(hi - lo); if (cost < best) { best = cost; bn = n; bt = t; } }
            }
            int na = ia.Count, nb = ib.Count; Trim(A, bn, bt - gap); Trim(B, -bn, -bt - gap); ia.RemoveAll(q => Vector3.Dot(q, bn) > bt - gap); ib.RemoveAll(q => Vector3.Dot(q, bn) < bt + gap);
            float fa = 1 - ia.Count / (float)na, fb = 1 - ib.Count / (float)nb; share[A] = 1 - (1 - (share.TryGetValue(A, out var sa) ? sa : 0)) * (1 - fa); share[B] = 1 - (1 - (share.TryGetValue(B, out var sb) ? sb : 0)) * (1 - fb);
            Rep("hulls " + A.name + " " + (fa * 100).ToString("0") + "% / " + B.name + " " + (fb * 100).ToString("0") + "% given up, plane " + bn.ToString("F2"));
        }
        Physics.SyncTransforms(); for (int i = 0; i < cols.Count; i++) for (int k = i + 1; k < cols.Count; k++) if (Pushes(cols[i], cols[k])) { left++; Rep("STILL OVERLAPS " + cols[i].name + " / " + cols[k].name); }
        var worst = share.Where(x => x.Value > 0.4f).ToList(); if (worst.Count > 0) throw new Exception("hull lost too much: " + string.Join(", ", worst.Select(x => x.Key.name + " " + (x.Value * 100).ToString("0") + "%")));
        foreach (var c in pts.Keys) { var path = Mod + "/Model/" + c.sharedMesh.name + ".asset"; AssetDatabase.DeleteAsset(path); AssetDatabase.CreateAsset(c.sharedMesh, path); var b = c.sharedMesh.bounds.size; Rep("hull " + c.name + " now " + b.ToString("F2")); if (Mathf.Min(b.x, b.y, b.z) < 0.02f) throw new Exception("hull trimmed away: " + c.name); }
        Rep("hull share given up: " + string.Join(", ", share.Select(x => x.Key.name + " " + (x.Value * 100).ToString("0") + "%")));
        if (left > 0) throw new Exception(left + " hull pairs still overlap");
    }

    // Every part must sit where the model has it.
    static void CheckPlaces()
    {
        int n = 0; var bad = new List<string>();
        foreach (var t in root.GetComponentsInChildren<Transform>(true))
        {
            var mf = t.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null || t.name.StartsWith("segment") || !nodes.TryGetValue(mf.sharedMesh.name, out var node) || node.GetComponent<MeshFilter>()?.sharedMesh != mf.sharedMesh && !mf.sharedMesh.name.EndsWith("_lod1")) continue;
            if (node.position.magnitude < 0.001f && t != root) continue;                     // shared pieces modelled around zero (weapon adapters, end pylons, flare buckets, tail blades): placed by their own code
            n++; var d = (t.position - root.position) - node.position; if (d.magnitude > 0.01f) bad.Add(PathOf(t) + " off by " + d.ToString("F2"));
        }
        Rep("places checked " + n); if (bad.Count > 0) throw new Exception("MISPLACED: " + string.Join("; ", bad));
    }

    // ------------------------------------------------------------------ distance model
    // Vanilla set-up: one LODGroup on the cockpit; under 4 % of the screen height every full-detail renderer is swapped for
    // one tiny closed shell per breakable part (so losing a part still shows), and nothing is drawn under 0.1 %.
    [Serializable] class PylonUse { public string mount, adapter; public float drop, @out; }
    [Serializable] class PylonUses { public PylonUse[] mounts; public float[] tip; public float[] flareAt, flareDir; public float flareMouth; }
    static HashSet<Renderer> lodKeepOut, lodChicane;                        // what the Chicane leaves out of / has in its LOD group
    static readonly Vector3 LodCentre = new Vector3(0f, 0.35f, -2.2f);      // middle of the aircraft, root space
    const float LodSize = 11.4f;                                            // its largest dimension; the mast sight uses the same numbers so both swap together
    static void SetLods(GameObject owner, Vector3 localCentre, Renderer[] near, Renderer[] far)
    {
        var g = owner.AddComponent<LODGroup>();
        g.fadeMode = LODFadeMode.None;
        g.SetLODs(new[] { new LOD(0.04f, near), new LOD(0.001f, far) });
        g.localReferencePoint = localCentre; g.size = LodSize;
    }
    // The game's "LOD" material has no colour of its own: it shows the colour stored in the mesh, and white when there is none (the Chicane stores 8, 8, 8, the Ibis 30, 30, 30).
    // Ours is the mean of the four liveries, measured in linear light as the shader reads it.
    static readonly Color32 LodPaint = new Color32(16, 15, 11, 255);
    static Mesh Painted(Mesh shell)
    {
        var m = Object.Instantiate(shell); m.name = shell.name; m.colors32 = Enumerable.Repeat(LodPaint, m.vertexCount).ToArray();
        var path = Mod + "/Model/" + m.name + "_painted.asset"; AssetDatabase.DeleteAsset(path); AssetDatabase.CreateAsset(m, path); return m;
    }
    static Transform LodShell(string name, Transform parent)
    {
        var t = new GameObject(name + "_lod1").transform; t.SetParent(parent, false);
        t.gameObject.layer = parent.gameObject.layer;
        t.gameObject.AddComponent<MeshFilter>().sharedMesh = name == "canopy" ? M(name + "_lod1") : Painted(M(name + "_lod1"));
        t.gameObject.AddComponent<MeshRenderer>().sharedMaterial = mats[name == "canopy" ? "Mirror" : "LOD"];
        return t;
    }
    static void AddLods(Transform cockpit, Dictionary<string, Transform> parts)
    {
        // full detail: everything visible now, except the effects the Chicane also leaves out of its group (they stay visible at any range)
        var near = root.GetComponentsInChildren<Renderer>(true).Where(r => !lodKeepOut.Contains(r) && (r is MeshRenderer || r is SkinnedMeshRenderer || lodChicane.Contains(r))).ToArray();
        var far = parts.Select(p => LodShell(p.Key, p.Value).GetComponent<Renderer>()).ToArray();
        SetLods(cockpit.gameObject, cockpit.InverseTransformPoint(root.TransformPoint(LodCentre)), near, far);
        var b = new Bounds(root.position, Vector3.zero); bool any = false;
        foreach (var r in near.Where(r => r is MeshRenderer && r.enabled)) { if (any) b.Encapsulate(r.bounds); else { b = r.bounds; any = true; } }
        Rep("LOD: near " + near.Length + " renderers, far " + far.Length + " renderers / " + far.Sum(r => (int)r.GetComponent<MeshFilter>().sharedMesh.GetIndexCount(0) / 3) + " tris; bounds centre "
            + root.InverseTransformPoint(b.center).ToString("F2") + " size " + b.size.ToString("F2") + " (using " + LodCentre.ToString("F2") + " / " + LodSize + ")");
        foreach (var r in root.GetComponentsInChildren<Renderer>(true).Except(near).Except(far)) Rep("LOD: always drawn " + PathOf(r.transform));
    }

    // Destroyed objects leave "Missing" references; null them (UnitPart refs fall back to the owning part,
    // object arrays are compacted).
    static void FixMissingRefs()
    {
        foreach (var c in root.GetComponentsInChildren<Component>(true))
        {
            if (c == null || c is Transform) continue;
            var so = new SerializedObject(c);
            var it = so.GetIterator();
            var missing = new List<string>();
            while (it.Next(true))
                if (it.propertyType == SerializedPropertyType.ObjectReference && it.objectReferenceValue == null && destroyed.Contains(it.objectReferenceInstanceIDValue))
                    missing.Add(it.propertyPath);
            if (missing.Count == 0) continue;
            var owner = c.GetComponentInParent<AeroPart>(true);
            foreach (var path in missing.OrderByDescending(p => System.Text.RegularExpressions.Regex.Replace(p, @"\[(\d+)\]", m => "[" + m.Groups[1].Value.PadLeft(6, '0') + "]"), StringComparer.Ordinal))
            {
                var p = so.FindProperty(path);
                if (path.EndsWith("]"))
                {
                    int open = path.LastIndexOf(".Array.data[", StringComparison.Ordinal);
                    var arr = so.FindProperty(path.Substring(0, open));
                    int idx = int.Parse(path.Substring(open + 12, path.Length - open - 13));
                    p.objectReferenceValue = null;
                    arr.DeleteArrayElementAtIndex(idx);
                    Rep($"fix {PathOf(c.transform)} {c.GetType().Name}.{path}: removed");
                }
                else if ((p.type.Contains("UnitPart") || p.type.Contains("AeroPart")) && owner != null)
                {
                    p.objectReferenceValue = owner;
                    Rep($"fix {PathOf(c.transform)} {c.GetType().Name}.{path}: -> {owner.name}");
                }
                else
                {
                    p.objectReferenceValue = null;
                    Rep($"fix {PathOf(c.transform)} {c.GetType().Name}.{path}: null");
                }
            }
            so.ApplyModifiedPropertiesWithoutUndo();
        }
    }

    static string PathOf(Transform t)
    {
        if (t == null) return "<null>";
        var s = t.name;
        while (t.parent != null) { t = t.parent; s = t.name + "/" + s; }
        return s;
    }

    static void DumpTree(Transform t, string file)
    {
        var sb = new StringBuilder();
        void Walk(Transform x, int d)
        {
            var comps = string.Join(", ", x.GetComponents<Component>().Where(c => !(c is Transform)).Select(c => c == null ? "MISSING" : c.GetType().Name));
            sb.AppendLine($"{new string(' ', d * 2)}{x.name}  [{comps}]  p{x.localPosition.ToString("F3")} r{x.localEulerAngles.ToString("F1")}");
            foreach (Transform ch in x) Walk(ch, d + 1);
        }
        Walk(t, 0);
        File.WriteAllText(file, sb.ToString());
    }

    // ------------------------------------------------------------------ cockpit screens
    // Copy of the Ibis screen page with the Kiowa's changes (same list as kiowa() in KiowaMod/tools/make_tac_mock.js):
    // two pylon boxes + our own front drawing, engine pages for one turbine / main rotor / tail rotor, smaller attitude page.
    static GameObject BuildTacScreen(string turbine, string mainRotor, string tailRotor)
    {
        GameObject Open(string n) { var g = (GameObject)PrefabUtility.InstantiatePrefab(FindPlaceholder<GameObject>(n)); PrefabUtility.UnpackPrefabInstance(g, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction); return g; }
        var ui = Open("tacScreen_UtilityHelo1"); var donor = Open("tacScreen_AttackHelo1");
        try
        {
            ui.name = "tacScreen_Kiowa";
            RectTransform Rt(Transform p, string path) { var t = p.Find(path); if (t == null) throw new Exception("tacScreen path missing: " + path); return (RectTransform)t; }
            void Text(Transform t, string text, float fitWidth = 0f, float size = 0f)
            {
                Set(Tmp(t), so =>
                {
                    if (text != null) S(so, "m_text", text);
                    if (size > 0f) { F(so, "m_fontSize", size); F(so, "m_fontSizeBase", size); }
                    if (fitWidth <= 0f) return;
                    float max = Prop(so, "m_fontSize").floatValue;                                   // shrinks to its box instead of running over the border
                    F(so, "m_fontSizeMax", max); F(so, "m_fontSizeMin", 8f); B(so, "m_enableAutoSizing", true);
                    ((RectTransform)t).sizeDelta = new Vector2(fitWidth, max * 1.6f);
                });
            }
            var canvas = FindDeep(ui.transform, "Canvas"); var donorPanel = FindDeep(donor.transform, "WeaponPanel");

            var panel = Rt(canvas, "LeftPanel/WeaponPanel");
            foreach (Transform c in panel.Cast<Transform>().ToList()) if (c.name != "frontProfile") Object.DestroyImmediate(c.gameObject);
            var front = Rt(panel, "frontProfile"); front.localScale = Vector3.one * 1.32f; front.anchoredPosition = new Vector2(0f, -4f);
            front.GetComponent<UnityEngine.UI.Image>().sprite = UiSprite("kiowa_front_ortho");
            var sets = new List<(Object[] images, Object[] texts)>();
            foreach (var (box, sign) in new[] { ("Box_PylonR", -1f), ("Box_PylonL", 1f) })          // order = Hardpoint.HardpointIndex (0 right, 1 left)
            {
                var b = (RectTransform)Object.Instantiate(donorPanel.Find(box).gameObject, panel, false).transform; b.name = box;
                b.anchoredPosition = new Vector2(sign * 102f, 7f); b.sizeDelta = new Vector2(204f, 84f);
                foreach (var t in new[] { "Title", "WPN", "Value" }) Text(Rt(b, t), null, 370f, 46f);
                var dot = new GameObject("hardpoint_" + box.Substring(4), typeof(RectTransform), typeof(CanvasRenderer), typeof(UnityEngine.UI.Image)); dot.layer = panel.gameObject.layer;
                var d = (RectTransform)dot.transform; d.SetParent(panel, false); d.anchorMin = d.anchorMax = new Vector2(0.5f, 1f); d.anchoredPosition = new Vector2(sign * 63f, -158f); d.sizeDelta = new Vector2(13f, 13f);
                dot.GetComponent<UnityEngine.UI.Image>().color = Color.green;
                sets.Add((new Object[] { dot.GetComponent<UnityEngine.UI.Image>(), b.GetComponent<UnityEngine.UI.Image>(), Rt(b, "Border").GetComponent<UnityEngine.UI.Image>() },
                          new[] { "Title", "WPN", "Value" }.Select(t => (Object)Tmp(Rt(b, t))).ToArray()));
            }
            sets.Add((new Object[0], new Object[0]));                                              // index 2 = mast: nothing to light up, but the game indexes into this list
            Set(panel.GetComponent<PylonIndicator>(), so =>
            {
                var a = Prop(so, "pylonElementSets"); a.arraySize = sets.Count;
                for (int i = 0; i < sets.Count; i++) { Arr(so, "pylonElementSets.Array.data[" + i + "].pylonImages", sets[i].images); Arr(so, "pylonElementSets.Array.data[" + i + "].pylonTexts", sets[i].texts); }
            });

            var cm = Rt(canvas, "LeftPanel/WeaponCMStatus"); var wn = Rt(cm, "WeaponName");
            Text(wn, null, 134f); wn.anchoredPosition = new Vector2(71f, wn.anchoredPosition.y);
            ((RectTransform)FindDeep(cm, "EWValueBox")).sizeDelta = new Vector2(46f, 18f);
            Rt(canvas, "BasicFlightInstrument").localScale = Vector3.one * 0.75f;

            void Engine(string path, string title, string source, float max, bool thrust)
            {
                var e = Rt(canvas, path); Text(Rt(e, "Title"), title);
                var g = e.Find("PowerGauge1") ?? e.Find("ThrustGauge"); Text(Rt(g, "PowerTitle"), thrust ? "THRUST [kN]" : "POWER [KW]");
                Set(e.GetComponent<EngineTelemetry>(), so => { S(so, "engineName", source); F(so, "thrustGauge.maxValue", max); B(so, "preferDisplayThrust", thrust); });
            }
            Engine("TelemetryPanel_L/TelemetryTurbineL", "TURBINE", turbine, 1000f, false);         // needle ends: kW for power, N for thrust
            Engine("TelemetryPanel_L/TelemetryShaftL", "DRIVE SHAFT", turbine, 1000f, false);
            Engine("TelemetryPanel_L/TelemetryFanL", "MAIN ROTOR", mainRotor, 40000f, true);
            Engine("TelemetryPanel_R/TelemetryTurbineR", "XMSN", mainRotor, 1000f, false);
            Engine("TelemetryPanel_R/TelemetryShaftU", "TAIL SHAFT", tailRotor, 250f, false);
            Engine("TelemetryPanel_R/TelemetryFanR", "TAIL ROTOR", tailRotor, 6000f, true);

            var film = AssetDatabase.LoadAssetAtPath<UnityEngine.Video.VideoClip>(Mod + "/OH58D_Bootvideo.webm"); if (film == null) throw new Exception("start-up film missing");   // tools/make_boot_video.js
            ui.GetComponentInChildren<UnityEngine.Video.VideoPlayer>(true).clip = film;

            foreach (var c in ui.GetComponentsInChildren<Component>(true)) if (c == null) Rep("WARN tacScreen: missing script");
            Rep("tacScreen: " + ui.GetComponentsInChildren<EngineTelemetry>(true).Length + " engine pages, " + sets.Count + " pylon sets");
            return PrefabUtility.SaveAsPrefabAsset(ui, Mod + "/tacScreen_Kiowa.prefab");
        }
        finally { Object.DestroyImmediate(ui); Object.DestroyImmediate(donor); }
    }

    // ------------------------------------------------------------------ damage display on the HUD (drawings from blender/make_status.py)
    const string StatusSrc = @"C:\Users\user\Desktop\KiowaMod\ref\tex\status\";
    [Serializable] class StatusRect { public float x, y, w, h; }

    static GameObject BuildStatusDisplay(GameObject aircraft)
    {
        var ui = (GameObject)PrefabUtility.InstantiatePrefab(FindPlaceholder<GameObject>("StatusDisplay_UtilityHelo1")); PrefabUtility.UnpackPrefabInstance(ui, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
        try
        {
            ui.name = "StatusDisplay_Kiowa";
            ui.GetComponent<UnityEngine.UI.Image>().sprite = UiSprite("kiowa_status");
            var template = ui.transform.Find("nose").gameObject; template.transform.SetParent(null, false);
            // failure markers: the game looks them up by the exact failure message of the engine / rotor
            RectTransform Marker(string old, string message, Vector2 pos, Vector2 size, string text, Vector2 textPos)
            {
                var m = (RectTransform)ui.transform.Find(old); m.SetParent(null, false); m.name = message; var sc = m.localScale;
                m.anchoredPosition = pos; m.sizeDelta = new Vector2(size.x / sc.x, size.y / sc.y);
                var t = (RectTransform)m.GetComponentInChildren<UnityEngine.UI.Text>(true).transform; t.anchoredPosition = new Vector2((textPos.x - pos.x) / sc.x, (textPos.y - pos.y) / sc.y); t.GetComponent<UnityEngine.UI.Text>().text = text;
                return m;
            }
            var markers = new[] {
                Marker("MAIN ROTOR DAMAGE", "MAIN ROTOR DAMAGE", new Vector2(0f, 45.9f), new Vector2(29f, 29f), "MAIN ROTOR DAMAGE", new Vector2(0f, 135f)),
                Marker("RIGHT ENGINE FAIL", "ENGINE FAILURE", new Vector2(0f, 15.5f), new Vector2(16f, 35f), "ENG\nFAIL", new Vector2(40f, 6f)),
                Marker("L FAN FAIL", "TAIL ROTOR FAILURE", new Vector2(-6f, -96.2f), new Vector2(9f, 38f), "TAIL ROTOR\nFAIL", new Vector2(-46f, -96f)) };
            foreach (Transform c in ui.transform.Cast<Transform>().ToList()) Object.DestroyImmediate(c.gameObject);

            var rects = new Dictionary<string, StatusRect>();
            foreach (System.Text.RegularExpressions.Match m in System.Text.RegularExpressions.Regex.Matches(File.ReadAllText(StatusSrc + "kiowa_status.json"), "\"(\\w+)\": (\\{[^}]*\\})")) rects[m.Groups[1].Value] = JsonUtility.FromJson<StatusRect>(m.Groups[2].Value);
            var images = new List<Object>();
            foreach (var kv in rects)
            {
                var g = Object.Instantiate(template, ui.transform, false); g.name = kv.Key; var r = (RectTransform)g.transform;
                r.localScale = Vector3.one; r.localRotation = Quaternion.identity; r.anchoredPosition = new Vector2(kv.Value.x, kv.Value.y); r.sizeDelta = new Vector2(kv.Value.w, kv.Value.h);
                var im = g.GetComponent<UnityEngine.UI.Image>(); im.sprite = UiSprite("kiowa_status_" + kv.Key); images.Add(im);
            }
            foreach (var m in markers) m.SetParent(ui.transform, false);
            Object.DestroyImmediate(template);
            Set(ui.GetComponent<StatusDisplay>(), so =>
            {
                var a = Prop(so, "statusDisplays"); a.arraySize = images.Count;
                for (int i = 0; i < images.Count; i++) { O(so, "statusDisplays.Array.data[" + i + "].partImage", images[i]); F(so, "statusDisplays.Array.data[" + i + "].redStatusThreshold", 30f); }
                O(so, "aircraftBackground", ui.GetComponent<UnityEngine.UI.Image>());
                Arr(so, "failureIndicators", markers.Select(m => (Object)m.gameObject).ToList());
            });
            // both directions: every part has a shape, every shape and marker has a part / message
            var parts = aircraft.GetComponentsInChildren<UnitPart>(true).Select(x => x.name == aircraft.name ? JsonKey : x.name).ToList();
            foreach (var x in parts.Except(rects.Keys)) Rep("WARN status display: no shape for part " + x);
            foreach (var x in rects.Keys.Except(parts)) Rep("WARN status display: no part for shape " + x);
            var messages = aircraft.GetComponentsInChildren<MonoBehaviour>(true).Where(c => c is IReportDamage).Select(c => new SerializedObject(c).FindProperty("failureMessage")?.stringValue).Where(x => !string.IsNullOrEmpty(x)).Distinct().ToList();
            foreach (var x in messages.Except(markers.Select(m => m.name))) Rep("WARN status display: no marker for message " + x);
            foreach (var x in markers.Select(m => m.name).Except(messages)) Rep("WARN status display: marker never used " + x);
            Rep("status display: " + rects.Count + " shapes / " + parts.Count + " parts, markers " + string.Join(", ", messages));
            return PrefabUtility.SaveAsPrefabAsset(ui, Mod + "/StatusDisplay_Kiowa.prefab");
        }
        finally { Object.DestroyImmediate(ui); }
    }

    static Component Tmp(Transform t) => t.GetComponents<Component>().First(c => c != null && c.GetType().Name == "TextMeshProUGUI");

    static Sprite UiSprite(string file)
    {
        string path = Mod + "/Textures/" + file + ".png";
        var imp = (TextureImporter)AssetImporter.GetAtPath(path);
        if (imp == null) throw new Exception("UI picture not imported: " + file);
        if (imp.textureType != TextureImporterType.Sprite || !imp.mipmapEnabled) { imp.textureType = TextureImporterType.Sprite; imp.spriteImportMode = SpriteImportMode.Single; imp.alphaIsTransparency = true; imp.npotScale = TextureImporterNPOTScale.None; imp.mipmapEnabled = true; imp.wrapMode = TextureWrapMode.Clamp; imp.SaveAndReimport(); }
        return AssetDatabase.LoadAssetAtPath<Sprite>(path);
    }

    // ------------------------------------------------------------------ liveries, MMS, parameters, definition
    static List<(string name, string faction, LiveryData data)> BuildLiveries()
    {
        var list = new List<(string, string, LiveryData)>();
        foreach (var (name, faction, file, col, gloss) in new[]
        {
            ("Boscali Drab", "Boscali", "livery_boscali_drab", new Color(0.286f, 0.302f, 0.200f), 0.15f),
            ("Boscali Navy", "Boscali", "livery_boscali_navy", new Color(0.357f, 0.396f, 0.427f), 0.2f),
            ("Primeva Black", "Primeva", "livery_primeva_black", new Color(0.145f, 0.153f, 0.157f), 0.25f),
            ("Primeva Desert", "Primeva", "livery_primeva_desert", new Color(0.635f, 0.541f, 0.388f), 0.15f),
        })
        {
            var tex = Tex(file, col);
            var d = ScriptableObject.CreateInstance<LiveryData>();
            d.name = "Kiowa_" + file;
            d.Texture = tex;
            d.Glossiness = gloss;
            d.Colors = new[] { new LiveryData.TextureColor { Color = col, Count = 1 } };
            list.Add((name, faction, SaveAsset(d, Mod + "/Liveries/Kiowa_" + file + ".asset")));
        }
        return list;
    }

    // The vanilla four-missile AGM-48 rack with Eyeball Mk.II reconnaissance missiles on its rails. Everything stays vanilla: rack, missiles, info.
    static WeaponMount eyeQuad;
    static WeaponMount BuildEyeballQuad()
    {
        var rack = FindPlaceholder<WeaponMount>("AGM1_quad"); var eye = FindPlaceholder<WeaponMount>("AGM_scanner1_double_compact");
        var go = Object.Instantiate(rack.prefab); go.name = "Kiowa_AGM_scanner1_quad";
        var src = eye.prefab.GetComponentsInChildren<MountedMissile>(true)[0].gameObject; var old = go.GetComponentsInChildren<MountedMissile>(true); int k = 0;
        foreach (var o in old)
        {
            var n = Object.Instantiate(src, o.transform.parent); n.name = "eyeball" + ++k; n.transform.SetSiblingIndex(o.transform.GetSiblingIndex());
            n.transform.localPosition = o.transform.localPosition; n.transform.localRotation = o.transform.localRotation; n.transform.localScale = o.transform.localScale;
            var a = new SerializedObject(o); var b = new SerializedObject(n.GetComponent<MountedMissile>());          // leaves the rail the way the rack's own missile does
            foreach (var f in new[] { "railDirection", "railLength", "railSpeed", "railDelay" }) b.CopyFromSerializedProperty(a.FindProperty(f));
            b.ApplyModifiedPropertiesWithoutUndo(); Object.DestroyImmediate(o.gameObject);
        }
        if (k != 4) throw new Exception("AGM1_quad has " + k + " missiles");
        var prefab = PrefabUtility.SaveAsPrefabAsset(go, Mod + "/Kiowa_AGM_scanner1_quad.prefab"); Object.DestroyImmediate(go);
        var m = Object.Instantiate(rack); m.name = "Kiowa_AGM_scanner1_quad"; m.jsonKey = "Kiowa_AGM_scanner1_quad"; m.prefab = prefab; m.info = eye.info; m.mountName = "Eyeball Mk.II x4"; m.ammo = 4;
        m.mass = eye.mass * 2f; m.emptyCost = eye.emptyCost * 2f;
        return SaveAsset(m, Mod + "/Kiowa_AGM_scanner1_quad.asset");
    }

    // Three more racks put together from the game's own launchers and missiles.
    static WeaponMount atgmOcto, rocketTwin, irmTwin;
    static WeaponMount OwnMount(string key, string title, GameObject go, WeaponMount like, int ammo, float times)
    {
        int n = go.GetComponentsInChildren<MountedMissile>(true).Length; if (n != ammo) throw new Exception(key + " has " + n + " missiles, wanted " + ammo);
        foreach (var t in go.GetComponentsInChildren<Transform>(true)) if (t.Cast<Transform>().GroupBy(c => c.name).Any(g => g.Count() > 1)) throw new Exception(key + ": parts with the same name under " + t.name + ", Blueprinter would only fill the first");
        go.name = key; var prefab = PrefabUtility.SaveAsPrefabAsset(go, Mod + "/" + key + ".prefab"); Object.DestroyImmediate(go);
        var m = Object.Instantiate(like); m.name = key; m.jsonKey = key; m.prefab = prefab; m.mountName = title; m.ammo = ammo;
        m.mass *= times; m.emptyMass *= times; m.emptyCost *= times; m.drag *= times; m.emptyDrag *= times; m.RCS *= times; m.emptyRCS *= times;
        return SaveAsset(m, Mod + "/" + key + ".asset");
    }
    static void BuildPairs()
    {
        // Eight AT-145: two of the four-tube launchers side by side, laid out like the Knockout's. Blueprinter hands the game's data back by name path and
        // only finds the first of two parts with the same name. The game's launcher has two missiles called "atgm", so every missile gets its own name here;
        // otherwise the second one arrives without weapon data and the loadout screen stops on it. The livery colour is only read from the top object.
        var quad = FindPlaceholder<WeaponMount>("ATGM1_quad"); var go = new GameObject("octo") { layer = quad.prefab.layer };
        foreach (float x in new[] { -.19f, .19f }) { var q = Object.Instantiate(quad.prefab, go.transform); q.name = x < 0 ? "launcher_L" : "launcher_R"; q.transform.localPosition = new Vector3(x, 0, 0); q.transform.localRotation = Quaternion.identity; int i = 0; foreach (var w in q.GetComponentsInChildren<MountedMissile>(true)) w.name = "atgm_0" + ++i; foreach (var c in q.GetComponentsInChildren<ColorableMount>(true)) Object.DestroyImmediate(c); }
        var tint = new SerializedObject(go.AddComponent<ColorableMount>()); var list = tint.FindProperty("colorableRenderers"); list.arraySize = go.transform.childCount; for (int i = 0; i < list.arraySize; i++) list.GetArrayElementAtIndex(i).objectReferenceValue = go.transform.GetChild(i).GetComponent<MeshRenderer>(); tint.ApplyModifiedPropertiesWithoutUndo();
        atgmOcto = OwnMount("Kiowa_ATGM1_octo", "AT-145 x8", go, quad, 8, 2f);
        // two Lynchpin pods: the three-pod rack without its lowest pod
        var three = FindPlaceholder<WeaponMount>("RocketPod1_triple"); go = Object.Instantiate(three.prefab);
        var groups = go.GetComponentsInChildren<MountedMissile>(true).GroupBy(w => w.transform.parent).OrderBy(g => g.Average(w => go.transform.InverseTransformPoint(w.transform.position).y)).ToList();
        if (groups.Count != 3 || groups[0].Key == go.transform) throw new Exception("three-pod rack: rockets sit on " + string.Join(", ", groups.Select(g => g.Key.name + " x" + g.Count())));
        Object.DestroyImmediate(groups[0].Key.gameObject);
        rocketTwin = OwnMount("Kiowa_RocketPod1_double", "AGR-18 Lynchpin x14", go, three, 14, 2f / 3f);
        // two IRM-S2 close together: the pair from the game's weapon bays, released the way its outside double rack does it. Our adapter brings the rails.
        var pair = FindPlaceholder<WeaponMount>("AAM3_double"); go = Object.Instantiate(FindPlaceholder<WeaponMount>("AAM3_double_internal").prefab); var from = new SerializedObject(pair.prefab.GetComponentsInChildren<MountedMissile>(true)[0]);
        foreach (var w in go.GetComponentsInChildren<MountedMissile>(true)) { var so = new SerializedObject(w); foreach (var f in new[] { "railDirection", "railLength", "railSpeed", "railDelay" }) so.CopyFromSerializedProperty(from.FindProperty(f)); so.ApplyModifiedPropertiesWithoutUndo(); }
        irmTwin = OwnMount("Kiowa_AAM3_double", "IRM-S2 x2", go, pair, 2, 1f);
    }

    static WeaponMount BuildMMS()
    {
        var radome = FindPlaceholder<WeaponMount>("Radome1");
        var info = Object.Instantiate(radome.info);
        info.name = "Kiowa_MMS_info";
        info.weaponName = "Mast-Mounted Sight";
        info.shortName = "MMS";
        info.description = "Stabilized optical system and laser designator mounted atop the rotor. Carries some of the world's most advanced optical technology and can spot targets out to 20 km. Adds 4 laser markers to designate targets for laser-guided weapons or artillery while remaining mostly behind cover.";
        info = SaveAsset(info, Mod + "/Kiowa_MMS_info.asset");

        var rootGo = new GameObject("Kiowa_MMS");
        var body = new GameObject("mms").transform; body.SetParent(rootGo.transform, false);
        body.gameObject.AddComponent<MeshFilter>().sharedMesh = M("MMS");
        body.gameObject.AddComponent<MeshRenderer>().sharedMaterial = mats["Kiowa_Skin"];
        // moving stages, driven by the plugin: mms_yaw turns on the column (local Y), mms_pitch tilts in it (local X)
        var ballCentre = new Vector3(0f, 0.74f, 0f);        // kshape.MMS_C above the mount
        var yaw = new GameObject("mms_yaw").transform; yaw.SetParent(rootGo.transform, false); yaw.localPosition = ballCentre;
        yaw.gameObject.AddComponent<MeshFilter>().sharedMesh = M("MMS_yaw");
        yaw.gameObject.AddComponent<MeshRenderer>().sharedMaterial = mats["Kiowa_Skin"];
        var ball = new GameObject("mms_pitch").transform; ball.SetParent(yaw, false);
        ball.gameObject.AddComponent<MeshFilter>().sharedMesh = M("MMS_pitch");
        ball.gameObject.AddComponent<MeshRenderer>().sharedMaterial = mats["Kiowa_Skin"];
        var glass = new GameObject("mms_glass").transform; glass.SetParent(ball, false);
        glass.gameObject.AddComponent<MeshFilter>().sharedMesh = M("MMS_glass");
        glass.gameObject.AddComponent<MeshRenderer>().sharedMaterial = mats["Kiowa_Glass"];
        var sight = new GameObject("sightPoint").transform; sight.SetParent(rootGo.transform, false);
        sight.localPosition = ballCentre;        // the ball turns about this point; the target camera draws nothing nearer than 2 m, so the ball never blocks it
        SetLods(rootGo, W("Kiowa") + LodCentre - W("mmsMount"), new[] { body, yaw, ball, glass }.Select(t => t.GetComponent<Renderer>()).ToArray(), new[] { LodShell("MMS", rootGo.transform).GetComponent<Renderer>() });
        // vanilla component: on fitting, the game gives these renderers the aircraft's livery texture, so the sight always matches the paint
        var so = new SerializedObject(rootGo.AddComponent<ColorableMount>());
        var skins = so.FindProperty("skinnableRenderers"); var painted = new[] { body, yaw, ball };
        so.FindProperty("colorableRenderers").arraySize = 0; skins.arraySize = painted.Length;
        for (int i = 0; i < painted.Length; i++) skins.GetArrayElementAtIndex(i).objectReferenceValue = painted[i].GetComponent<Renderer>();
        so.ApplyModifiedPropertiesWithoutUndo();
        var prefab = PrefabUtility.SaveAsPrefabAsset(rootGo, Mod + "/Kiowa_MMS.prefab");
        Object.DestroyImmediate(rootGo);

        var m = ScriptableObject.CreateInstance<WeaponMount>();
        m.name = "Kiowa_MMS";
        m.prefab = prefab;
        m.jsonKey = "Kiowa_MMS";
        m.info = info;
        m.mountName = "Mast-Mounted Sight";
        m.description = info.description;
        m.ammo = 0;
        m.sortWeapons = true;
        m.GearSafety = false;
        m.GroundSafety = false;
        m.emptyCost = 2f;                                                    // $2m: the most effective mast option (user's price)
        m.emptyMass = 73f;
        m.mass = 73f;
        m.drag = 0.572f;
        m.emptyDrag = 0.572f;
        m.RCS = 0.03f;
        m.emptyRCS = 0.03f;
        return SaveAsset(m, Mod + "/Kiowa_MMS.asset");
    }

    static List<WeaponMount> mastHeads;

    // Shared by the mast-top radar and jammer: model + far model, painted in the livery colour by the game (as on its own pods), then the loadout entry.
    static WeaponMount MastHead(string key, string mesh, string title, string text, float cost, float mass, float drag, float rcs, Action<GameObject> equip, Action<WeaponMount> flags)
    {
        var go = new GameObject(key);
        var body = new GameObject("body").transform; body.SetParent(go.transform, false);
        body.gameObject.AddComponent<MeshFilter>().sharedMesh = M(mesh);
        body.gameObject.AddComponent<MeshRenderer>().sharedMaterial = mats["Kiowa_Mast"];
        SetLods(go, W("Kiowa") + LodCentre - W("mmsMount"), new[] { body.GetComponent<Renderer>() }, new[] { LodShell(mesh, go.transform).GetComponent<Renderer>() });
        var so = new SerializedObject(go.AddComponent<ColorableMount>());
        so.FindProperty("skinnableRenderers").arraySize = 0; var c = so.FindProperty("colorableRenderers"); c.arraySize = 1; c.GetArrayElementAtIndex(0).objectReferenceValue = body.GetComponent<Renderer>();
        so.ApplyModifiedPropertiesWithoutUndo();
        equip(go);
        var prefab = PrefabUtility.SaveAsPrefabAsset(go, Mod + "/" + key + ".prefab"); Object.DestroyImmediate(go);
        var m = ScriptableObject.CreateInstance<WeaponMount>();
        m.name = key; m.jsonKey = key; m.prefab = prefab; m.mountName = title; m.description = text; m.colorable = true; m.sortWeapons = false; m.GearSafety = false; m.GroundSafety = false;
        m.emptyCost = cost; m.emptyMass = m.mass = mass; m.drag = m.emptyDrag = drag; m.RCS = m.emptyRCS = rcs;
        flags(m);
        return SaveAsset(m, Mod + "/" + key + ".asset");
    }

    // The game's Radar component as the EW-25's radome carries it, scaled down to a scout helicopter's mast.
    static WeaponMount BuildMastRadar()
    {
        var radome = FindPlaceholder<WeaponMount>("Radome1");
        var info = Object.Instantiate(radome.info); info.name = "Kiowa_MMR_info"; info.weaponName = "Mast-Mounted Radar"; info.shortName = "MMR";
        info.description = "A medium-power air-search radar mounted atop the rotor. Searches 360 degrees out to 40 km to spot aircraft and weapons. Use of EMCON in contested airspace is recommended.";
        info = SaveAsset(info, Mod + "/Kiowa_MMR_info.asset");
        return MastHead("Kiowa_MMR", "mast_radar", "Mast-Mounted Radar", info.description, 0.8f, 110f, 0.467f, 0.02f, go =>
        {
            var eye = new GameObject("scanner").transform; eye.SetParent(go.transform, false); eye.localPosition = new Vector3(0f, 0.705f, 0f);      // looks from the middle of the dome
            var r = go.AddComponent<Radar>(); EditorUtility.CopySerialized(radome.prefab.GetComponentInChildren<Radar>(true), r);
            Set(r, so =>
            {
                O(so, "attachedUnit", null); O(so, "scanner", eye); O(so, "part", null); Prop(so, "rotators").arraySize = 0;
                F(so, "RadarParameters.maxRange", 40000f); F(so, "RadarParameters.maxSignal", 4f); F(so, "RadarParameters.minSignal", 0.5f); F(so, "RadarParameters.clutterFactor", 0.12f); F(so, "RadarParameters.dopplerFactor", 0.05f);
                F(so, "radarCone", 180f); F(so, "powerDraw", 3f); F(so, "jamTolerance", 0.8f); F(so, "checkInterval", 3f);
                F(so, "visualRange", 0f); F(so, "magnification", 0f); F(so, "maxSpeed", 0f);                                                        // air search only: ground units are the mast sight's job
            });
        }, m => { m.radar = true; m.info = info; });
    }

    // The ECM pod's own jammer component: same key, same strength, same power use, but it leaves both pylons free.
    static WeaponMount BuildMastJammer()
    {
        var pod = FindPlaceholder<WeaponMount>("ECMPod1");
        return MastHead("Kiowa_MMJ", "mast_jammer", "Mast-Mounted Jammer", "A wideband self-defense jammer mounted atop the rotor. Assists in defeating radar-guided munitions when used in conjunction with terrain masking or notching.", pod.emptyCost, 95f, 0.353f, 0.012f, go =>
        {
            var j = go.AddComponent<RadarJammer>(); EditorUtility.CopySerialized(pod.prefab.GetComponentInChildren<RadarJammer>(true), j); Set(j, so => O(so, "aircraft", null));
        }, m => { m.countermeasure = true; m.ammo = pod.ammo; });
    }

    static AircraftParameters BuildParameters(AircraftParameters chicane, List<(string name, string faction, LiveryData data)> liveries, WeaponMount mms, string path)
    {
        var p = Object.Instantiate(chicane);
        p.name = JsonKey + "_Parameters";
        p = SaveAsset(p, path);
        var factions = new Dictionary<string, Object> { { "Boscali", FindPlaceholder<ScriptableObject>("Boscali") }, { "Primeva", FindPlaceholder<ScriptableObject>("Primeva") } };
        var agm = FindPlaceholder<WeaponMount>("AGM1_double_compact");
        Set(p, so =>
        {
            S(so, "aircraftName", "OH-58G Kiowa Chief");
            I(so, "rankRequired", 0);
            var lv = Prop(so, "liveries");
            lv.arraySize = liveries.Count;
            for (int i = 0; i < liveries.Count; i++)
            {
                var e = lv.GetArrayElementAtIndex(i);
                e.FindPropertyRelative("name").stringValue = liveries[i].name;
                e.FindPropertyRelative("faction").objectReferenceValue = factions[liveries[i].faction];
                e.FindPropertyRelative("assetReference.m_AssetGUID").stringValue = AssetDatabase.AssetPathToGUID(AssetDatabase.GetAssetPath(liveries[i].data));
            }
            var mounts = Prop(so, "DefaultPlayerLoadout._mounts");
            mounts.arraySize = 5;
            mounts.GetArrayElementAtIndex(0).FindPropertyRelative("WeaponMount").objectReferenceValue = agm;
            mounts.GetArrayElementAtIndex(1).FindPropertyRelative("WeaponMount").objectReferenceValue = agm;
            mounts.GetArrayElementAtIndex(2).FindPropertyRelative("WeaponMount").objectReferenceValue = null;              // end pylons are optional
            mounts.GetArrayElementAtIndex(3).FindPropertyRelative("WeaponMount").objectReferenceValue = null;
            mounts.GetArrayElementAtIndex(4).FindPropertyRelative("WeaponMount").objectReferenceValue = mms;
            Prop(so, "StandardLoadouts").arraySize = 0;
            F(so, "DefaultFuelLevel", 0.6f);
            F(so, "maxSpeed", 62.5f);
            F(so, "cornerSpeed", 45f);
            F(so, "approachSpeed", 40f);
            F(so, "landingSpeed", 20f);
            F(so, "shortLandingSpeed", 20f);
            F(so, "turningRadius", 400f);
        });
        return p;
    }

    static AircraftDefinition BuildDefinition(AircraftDefinition chicane, AircraftParameters prms, string path)
    {
        var d = Object.Instantiate(chicane);
        d.name = JsonKey;
        d = SaveAsset(d, path);
        Set(d, so =>
        {
            S(so, "jsonKey", JsonKey);
            S(so, "WorkshopTag", "OH-58G Kiowa Chief");
            S(so, "unitName", "OH-58G Kiowa Chief");
            S(so, "code", "OH-58G");
            S(so, "description", "The OH-58G Kiowa Chief is a single-engine armed scout and light attack helicopter. Built on a century-old Bell 206 airframe that first entered US Army service in 1969, it is packed to the brim with new technology such as an upgraded engine, modular mast attachments and new-age optics. The Kiowa Chief thrives in low-threat environments, where its advanced sensors pick out targets for stronger airframes or artillery to destroy.");
            F(so, "length", 12.85f);
            F(so, "width", 10.67f);
            F(so, "height", 3.93f);
            F(so, "mass", 2000f);
            F(so, "value", 9f);
            F(so, "radarSize", 0.6f);                            // tools/rcs.js: 6 m2 typical, scaled as the Cricket (0.5) and Brawler (0.6) are
            I(so, "manpower", 2);
            V3(so, "spawnOffset", new Vector3(0f, 1.3f, 0f));
            O(so, "aircraftParameters", prms);
            F(so, "aircraftInfo.emptyWeight", 1492f);
            F(so, "aircraftInfo.maxSpeed", 225f);
            F(so, "aircraftInfo.maxWeight", 2495f);
            F(so, "aircraftInfo.maneuverability", 4f);
            O(so, "mapIcon", UiSprite("kiowa_mapicon"));
            F(so, "mapIconSize", 1.15f);                                     // a little smaller than the Chicane and Ibis (1.3), like the aircraft
        });
        return d;
    }

    public static void Diag()
    {
        var sb = new StringBuilder();
        foreach (var f in new[] { "Kiowa.fbx", "Kiowa_Parts.fbx", "Kiowa_LOD.fbx", "Kiowa_Pylons.fbx", "Kiowa_Mast.fbx" })
        {
            var go = AssetDatabase.LoadAssetAtPath<GameObject>(Mod + "/Model/" + f);
            foreach (var t in go.GetComponentsInChildren<Transform>(true))
            {
                var mf = t.GetComponent<MeshFilter>();
                string b = mf != null && mf.sharedMesh != null ? " bounds c" + mf.sharedMesh.bounds.center.ToString("F3") + " s" + mf.sharedMesh.bounds.size.ToString("F3") : "";
                sb.AppendLine(PathOf(t) + " pos" + t.position.ToString("F3") + " lpos" + t.localPosition.ToString("F3") + " rot" + t.rotation.eulerAngles.ToString("F1") + " scl" + t.lossyScale.ToString("F3") + b);
            }
        }
        File.WriteAllText(Path.Combine(Work, "unity_fbx_diag.txt"), sb.ToString());
    }

    // ------------------------------------------------------------------ step 3: package
    public static void Package()
    {
        Directory.CreateDirectory(OutDir);
        Blueprinter.ModBuilder.Build(ModName, "OH-58G Kiowa Chief", Version, OutDir);
        Log("Package done -> " + OutDir);
    }
}
