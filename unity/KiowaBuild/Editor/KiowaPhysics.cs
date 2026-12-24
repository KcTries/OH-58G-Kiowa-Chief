// Runs the built aircraft the way the game does: every AeroPart becomes a rigid body held by fixed joints, standing on its gear, and reports
// parts that push each other, parts that end up out of place, and anything the rotor blades touch. Batch: KiowaPhysics.Run -> work/unity_physics.txt
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

public static class KiowaPhysics
{
    static readonly StringBuilder sb = new StringBuilder(); static void Rep(string s) => sb.AppendLine(s);
    public static void Run()
    {
        // the game's own layer rules: which layers collide
        var hit = new Dictionary<int, int[]> { [0] = new[] { 0, 6, 11, 14 }, [6] = new[] { 0, 10, 11, 14 }, [10] = new[] { 6, 11 }, [11] = new[] { 0, 6, 10, 11, 14 }, [14] = new[] { 0, 6, 11, 14, 20 }, [20] = new[] { 14 } };
        var was = new bool[32, 32]; for (int a = 0; a < 32; a++) for (int b = a; b < 32; b++) { was[a, b] = Physics.GetIgnoreLayerCollision(a, b); Physics.IgnoreLayerCollision(a, b, !(hit.TryGetValue(a, out var h) && h.Contains(b))); }
        try
        {
            Test("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab"); Spawn("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab");
            foreach (var load in new[] { (0f, 0f), (340f, 0f), (0f, 73f), (0f, 300f), (340f, 400f), (0f, 700f), (340f, 700f) }) { Stand("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab", load.Item1, load.Item2); Stand("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab", load.Item1, load.Item2, .2f, 4); }
            Rep("-- control: skids held to the game's 14 rad/s, must fail"); Stand("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab", 0, 0, 0, 0, false); Stand("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab", 340, 0, .2f, 4, false);
            var ch = AssetDatabase.FindAssets("AttackHelo1_PLACEHOLDER t:Prefab").Select(AssetDatabase.GUIDToAssetPath).FirstOrDefault(p => p.EndsWith("/AttackHelo1_PLACEHOLDER.prefab")); if (ch != null) { Test(ch); Spawn(ch); }
        }
        catch (Exception e) { Rep("PHYSICS TEST FAILED " + e); }
        for (int a = 0; a < 32; a++) for (int b = a; b < 32; b++) Physics.IgnoreLayerCollision(a, b, was[a, b]);
        File.WriteAllText(@"C:\Users\user\Desktop\KiowaMod\work\unity_physics.txt", sb.ToString());
    }
    static string Owner(Collider c, Dictionary<Rigidbody, string> n) => (c.attachedRigidbody != null && n.TryGetValue(c.attachedRigidbody, out var s) ? s : "-") + "/" + c.name;

    // Spawn on the ground and start the engine: parts as in Aircraft.SetComplexPhysics (game settings: 60 steps/s, parts separate at 5 m/s at most), aircraft held on its gear,
    // rotor driven by RotorShaft's own start-up formulas, blades cast every step as in SwashRotor.CheckCollisions. A blade contact takes length*1000 of angular momentum.
    static void Spawn(string path)
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene); Physics.simulationMode = SimulationMode.Script; Physics.defaultMaxAngularSpeed = 14; Physics.gravity = new Vector3(0, -9.81f, 0); var dep = Physics.defaultMaxDepenetrationVelocity; Physics.defaultMaxDepenetrationVelocity = 5;
        var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path)); PrefabUtility.UnpackPrefabInstance(go, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction); Rep("-- spawn and engine start: " + go.name);
        var sh = go.GetComponentInChildren<RotorShaft>(true); var so = new SerializedObject(sh); float F(string n) => so.FindProperty(n).floatValue; var rot = so.FindProperty("hubRotator").objectReferenceValue as Transform; var ra = so.FindProperty("rotors");
        var blades = Enumerable.Range(0, ra.arraySize).Select(i => ((Component)ra.GetArrayElementAtIndex(i).objectReferenceValue).transform).ToList(); int mask = ~((1 << 13) | (1 << 15) | (1 << 20)); float L = F("bladeLength"), nomW = F("nominalRPM") * .10472f, r0 = new Vector2(blades[0].localPosition.x, blades[0].localPosition.z).magnitude, J = .33333f * blades.Count * F("bladeMass") * (L + r0) * (L + r0);
        var parts = go.GetComponentsInChildren<AeroPart>(true).ToList(); var root = go.GetComponent<AeroPart>(); var rb = new Dictionary<AeroPart, Rigidbody>(); var js = new List<(FixedJoint, string)>(); var home = parts.ToDictionary(p => p, p => go.transform.InverseTransformPoint(p.transform.position));
        foreach (var p in parts) { if (p != root) p.transform.SetParent(null, true); var r = p.GetComponent<Rigidbody>(); if (r == null) r = p.gameObject.AddComponent<Rigidbody>(); r.mass = new SerializedObject(p).FindProperty("mass").floatValue; r.linearDamping = r.angularDamping = 0; r.sleepThreshold = 0; r.useGravity = true; r.isKinematic = p == root; r.maxDepenetrationVelocity = 5; rb[p] = r; }
        foreach (var p in parts) { var a = new SerializedObject(p).FindProperty("joints"); for (int i = 0; i < a.arraySize; i++) { var e = a.GetArrayElementAtIndex(i); var o = e.FindPropertyRelative("connectedPart").objectReferenceValue as AeroPart; if (o == null) continue; var j = p.gameObject.AddComponent<FixedJoint>(); j.connectedBody = rb[o]; j.enableCollision = false; j.breakForce = e.FindPropertyRelative("breakForce").floatValue * 10; j.breakTorque = e.FindPropertyRelative("breakTorque").floatValue * 10; int it = e.FindPropertyRelative("solverIterations").intValue; if (it != 6) rb[p].solverIterations = it; js.Add((j, p.name + "->" + o.name)); } }
        float w = 0, cond = 1, prog = 0, eng = 0, started = 0, ang = rot.localEulerAngles.y, lim = F("torqueLimit"), pn = F("nominalPower"), dt = 1f / 60, drag = 3000f / (41.4f * 41.4f) * (pn / 441000f) / Mathf.Pow(nomW / 41.4f, 3); int strikes = 0; float first = -1; var what = new Dictionary<string, int>(); var line = new StringBuilder(); var broke = new Dictionary<string, float>();
        for (int step = 0; step <= 60 * 60; step++)
        {
            float t = step * dt; Physics.Simulate(dt); foreach (var j in js) if (j.Item1 == null && !broke.ContainsKey(j.Item2)) broke[j.Item2] = t;
            eng = Mathf.Lerp(eng, 1, dt / (eng < .267f ? 8 : 4)); started = Mathf.Min(1, started + dt / 15); float avail = eng < .267f ? 0 : eng * started * pn * 1.1f, lm = lim;
            if (prog < 1) { lm *= prog; if (avail > pn * .1f) prog = Mathf.Min(1, prog + (w / (nomW * 1.06f) < .9f ? .03f : .2f) * dt); }
            float need = pn * Mathf.Clamp(1 + (nomW - w) / nomW * 30, 0, 1.1f); w += ((t < 1 ? 0 : Mathf.Min(cond * Mathf.Min(avail, need) / Mathf.Max(w, 1), lm)) - drag * w * w - F("shaftFriction") * Mathf.Clamp(w * 20, -1, 1)) * dt / J; ang += w * dt * Mathf.Rad2Deg; rot.localEulerAngles = new Vector3(0, ang, 0);
            if (t > 1) foreach (var b in blades) if (Physics.Linecast(b.position, b.position + b.forward * L, out var h, mask)) { strikes++; if (first < 0) first = t; var k = h.collider.name; what.TryGetValue(k, out var n); what[k] = n + 1; var was = w; w -= Mathf.Sign(w) * L * 1000 / J; if (Mathf.Sign(was) != Mathf.Sign(w)) w = 0; if (Mathf.Abs(w) >= 4) cond = Mathf.Max(cond - .5f, 0); }
            if (step % 600 == 0) line.Append(t.ToString("0") + "s " + (w / nomW * 100).ToString("0") + "%  ");
        }
        Rep("rotor speed: " + line + " rotor condition " + (cond * 100).ToString("0") + "%"); Rep((strikes == 0 ? "ok   " : "BAD  ") + "blade contacts " + strikes + (first < 0 ? "" : ", first at " + first.ToString("0.0") + " s: " + string.Join(", ", what.Select(k => k.Key + " x" + k.Value))));
        Rep((broke.Count == 0 ? "ok   " : "BAD  ") + "joints broken: " + string.Join(", ", broke.Select(b => b.Key + " at " + b.Value.ToString("0.00") + " s")));
        var off = parts.Select(p => (p.name, d: go.transform.InverseTransformPoint(p.transform.position) - home[p])).Where(x => x.d.magnitude > .02f).ToList(); Rep((off.Count == 0 ? "ok   " : "BAD  ") + "out of place after 60 s: " + string.Join("; ", off.Select(x => x.name + " " + x.d.ToString("F2"))));
        Physics.defaultMaxDepenetrationVelocity = dep;
    }

    // What a material loses when its stand-in shader is swapped for the game's, done the way Blueprinter does it (ResourcesAssetResolver.NormalizeMaterialShader)
    public static void Swap()
    {
        foreach (var n in new[] { "Kiowa_RotorBlur", "Kiowa_RotorBlurLit", "Kiowa_TailBlurLit", "Kiowa_RotorLit", "Kiowa_Skin" })
        {
            var m = new Material(AssetDatabase.LoadAssetAtPath<Material>("Assets/Blueprinter/Mods/OH58D_Kiowa/Materials/" + n + ".mat")); string D(string w) => "  " + w + ": shader " + m.shader.name + " keywords [" + string.Join(" ", m.shaderKeywords) + "] enabled [" + string.Join(" ", m.enabledKeywords.Select(k => k.name)) + "] queue " + m.renderQueue + " raw " + m.rawRenderQueue + " DepthOnly " + m.GetShaderPassEnabled("DepthOnly") + " SHADOWCASTER " + m.GetShaderPassEnabled("SHADOWCASTER") + " RenderType " + m.GetTag("RenderType", false, "-") + " ZWrite " + m.GetFloat("_ZWrite") + " Src " + m.GetFloat("_SrcBlend") + " Dst " + m.GetFloat("_DstBlend") + "/" + m.GetFloat("_DstBlendAlpha") + " Surface " + m.GetFloat("_Surface");
            Rep(n); Rep(D("before")); var kw = m.shaderKeywords; int q = m.rawRenderQueue; m.shader = Shader.Find("Universal Render Pipeline/Lit"); Rep(D("after shader")); m.shaderKeywords = kw; m.renderQueue = q; Rep(D("after all"));
        }
        File.WriteAllText(@"C:\Users\user\Desktop\KiowaMod\work\unity_swap.txt", sb.ToString());
    }

    static Dictionary<AeroPart, Rigidbody> Loose(string path, out GameObject go, out AeroPart root)
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene); Physics.simulationMode = SimulationMode.Script; Physics.defaultMaxAngularSpeed = 14; Physics.gravity = new Vector3(0, -9.81f, 0);
        go = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(path), Vector3.zero, Quaternion.identity); root = go.GetComponent<AeroPart>(); var rb = new Dictionary<AeroPart, Rigidbody>(); var r0 = root; var parts = go.GetComponentsInChildren<AeroPart>(true).ToList();
        foreach (var p in parts) { if (p != r0) p.transform.SetParent(null, true); var b = p.GetComponent<Rigidbody>(); if (b == null) b = p.gameObject.AddComponent<Rigidbody>(); b.mass = new SerializedObject(p).FindProperty("mass").floatValue; b.linearDamping = b.angularDamping = 0; b.sleepThreshold = 0; b.useGravity = true; b.isKinematic = false; b.maxDepenetrationVelocity = 5; b.ResetInertiaTensor(); rb[p] = b; }
        foreach (var p in parts) { var a = new SerializedObject(p).FindProperty("joints"); for (int i = 0; i < a.arraySize; i++) { var e = a.GetArrayElementAtIndex(i); var o = e.FindPropertyRelative("connectedPart").objectReferenceValue as AeroPart; if (o == null) continue; var j = p.gameObject.AddComponent<FixedJoint>(); j.connectedBody = rb[o]; j.breakForce = e.FindPropertyRelative("breakForce").floatValue * 10; j.breakTorque = e.FindPropertyRelative("breakTorque").floatValue * 10; int it = e.FindPropertyRelative("solverIterations").intValue; if (it != 6) rb[p].solverIterations = it; } }
        return rb;
    }

    // Set down on level ground on its four spring contacts (LandingGear's spring and damper, wheels as skids), free to tip, 15 s. fuel on the hull, stores on the pylons.
    static void Stand(string path, float fuel, float stores, float drop = 0, float slope = 0, bool room = true)
    {
        var rb = Loose(path, out var go, out var root); rb[root].mass += fuel; foreach (var p in rb.Keys.Where(p => p.name.StartsWith("pylon_"))) rb[p].mass += stores / 2;
        Physics.SyncTransforms(); foreach (var b in rb.Values) b.ResetCenterOfMass();
        float M = rb.Values.Sum(b => b.mass); var C = rb.Values.Aggregate(Vector3.zero, (a, b) => a + b.worldCenterOfMass * b.mass) / M;
        var gears = Object.FindObjectsByType<LandingGear>(FindObjectsInactive.Include, FindObjectsSortMode.None).Select(g => { var so = new SerializedObject(g); return (at: ((GameObject)so.FindProperty("bumpStop").objectReferenceValue).transform, part: rb[(AeroPart)so.FindProperty("attachedPart").objectReferenceValue], travel: so.FindProperty("suspensionTravel").floatValue, k: so.FindProperty("springRate").floatValue, c: so.FindProperty("dampingRate").floatValue); }).ToList();
        Physics.gravity = Quaternion.Euler(slope, 0, 0) * new Vector3(0, -9.81f, 0); float ground = -1.25f - drop, zmin = gears.Min(g => g.at.position.z), zmax = gears.Max(g => g.at.position.z), dt = 1f / 60; float lowest = 0; if (room) foreach (var g in gears) g.part.maxAngularVelocity = 1000;      // what the plugin does (SkidsCarryWeight)
        for (int s = 0; s < 900; s++)
        {
            foreach (var g in gears) { float d = g.travel - (g.at.position.y - ground); if (d <= 0) continue; var v = g.part.GetPointVelocity(g.at.position); float n = Mathf.Max(0, g.k * d - g.c * v.y); v.y = 0; g.part.AddForceAtPosition(Vector3.up * n - Vector3.ClampMagnitude(v * 4000, .8f * n), g.at.position); }
            Physics.Simulate(dt); lowest = Mathf.Max(lowest, Mathf.Abs(Mathf.DeltaAngle(root.transform.eulerAngles.x, 0)));
        }
        float pitch = -Mathf.DeltaAngle(0, root.transform.eulerAngles.x), roll = Mathf.DeltaAngle(0, root.transform.eulerAngles.z);
        Physics.gravity = new Vector3(0, -9.81f, 0);
        Rep((Mathf.Abs(pitch) < 4 && Mathf.Abs(roll) < 3 && C.z > zmin + .2f && C.z < zmax - .2f ? "ok   " : "BAD  ") + (drop > 0 || slope > 0 ? "drop " + drop + " m, slope " + slope + " deg: " : "") + "stands with fuel " + fuel + " kg, stores " + stores + " kg: " + M.ToString("0") + " kg, balance point " + C.z.ToString("0.00") + " m, contacts " + zmin.ToString("0.00") + ".." + zmax.ToString("0.00") + " m, nose " + pitch.ToString("0.0") + " deg, roll " + roll.ToString("0.0") + " deg, most " + lowest.ToString("0.0"));
    }

    // The aircraft selection screen, step by step as AircraftSelectionMenu.SpawnPreview does it: AeroPart.CreateRB for every part in turn (a part's centre of mass is whatever Unity
    // works out at that moment; only the hull's is worked out again), CreateJoints, everything on layer 15, LandingGear's own ground ray, spring, damper and breaking point.
    static void Preview(string path, bool childFirst, float fuel, float sight, float load, bool verbose)
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene); Physics.simulationMode = SimulationMode.Script; Physics.defaultMaxAngularSpeed = 14; Physics.gravity = new Vector3(0, -9.81f, 0); Physics.defaultMaxDepenetrationVelocity = 5;
        var gnd = GameObject.CreatePrimitive(PrimitiveType.Cube); gnd.transform.localScale = new Vector3(100, 1, 100); gnd.transform.position = new Vector3(0, -.5f, 0);
        var go = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(path), new Vector3(0, 1.3f, 0), Quaternion.Euler(-.5f, 0, 0)); var root = go.GetComponent<AeroPart>(); var unitRb = go.GetComponent<Rigidbody>(); var rb = new Dictionary<AeroPart, Rigidbody>();
        var parts = go.GetComponentsInChildren<AeroPart>(true).ToList(); if (childFirst) parts.Reverse(); var direct = parts.ToDictionary(p => p, p => p.transform.parent != null && p.transform.parent.GetComponent<UnitPart>() != null);
        Physics.SyncTransforms(); unitRb.automaticInertiaTensor = true;
        foreach (var p in parts) { p.transform.SetParent(null, true); float m = new SerializedObject(p).FindProperty("mass").floatValue; var b = unitRb; if (p != root && m > 0 && direct[p]) b = p.gameObject.AddComponent<Rigidbody>(); else if (p != root) Rep("NOTE " + p.name + " gets no body of its own"); b.mass = m; b.linearDamping = b.angularDamping = 0; b.sleepThreshold = 0; b.useGravity = true; b.isKinematic = false; b.ResetInertiaTensor(); rb[p] = b; }
        foreach (var p in parts) { var a = new SerializedObject(p).FindProperty("joints"); for (int i = 0; i < a.arraySize; i++) { var e = a.GetArrayElementAtIndex(i); var o = e.FindPropertyRelative("connectedPart").objectReferenceValue as AeroPart; if (o == null) continue; var j = p.gameObject.AddComponent<FixedJoint>(); j.connectedBody = rb[o]; j.breakForce = e.FindPropertyRelative("breakForce").floatValue * 10; j.breakTorque = e.FindPropertyRelative("breakTorque").floatValue * 10; int it = e.FindPropertyRelative("solverIterations").intValue; if (it != 6) rb[p].solverIterations = it; } }
        unitRb.ResetCenterOfMass(); unitRb.ResetInertiaTensor(); foreach (var t in Object.FindObjectsByType<Transform>(FindObjectsInactive.Include, FindObjectsSortMode.None)) if (t != gnd.transform) t.gameObject.layer = 15;
        var tank = go.GetComponentInChildren<FuelTank>(true); (tank != null && rb.TryGetValue(tank.GetComponent<AeroPart>(), out var tb) ? tb : unitRb).mass += fuel; rb.First(k => k.Key.name == "rotorhub").Value.mass += sight; foreach (var k in rb.Keys.Where(p => p.name.StartsWith("pylon_"))) rb[k].mass += load / 2;
        var was = rb.ToDictionary(k => k.Key, k => k.Value.worldCenterOfMass); float M = rb.Values.Sum(b => b.mass); var C = rb.Values.Aggregate(Vector3.zero, (a, b) => a + b.worldCenterOfMass * b.mass) / M;
        if (verbose) { foreach (var k in rb) { var b = k.Value; var c0 = b.worldCenterOfMass; var t0 = b.inertiaTensor; b.ResetCenterOfMass(); var c1 = b.worldCenterOfMass; b.centerOfMass = b.transform.InverseTransformPoint(c0); if ((c1 - c0).magnitude > .02f) Rep("  " + k.Key.name + " " + b.mass + " kg: centre " + c0.ToString("F2") + " in the game's order, own hull says " + c1.ToString("F2")); b.automaticCenterOfMass = true; } }
        var gears = Object.FindObjectsByType<LandingGear>(FindObjectsInactive.Include, FindObjectsSortMode.None).Select(g => { var so = new SerializedObject(g); var cp = so.FindProperty("castPoint").objectReferenceValue as Transform; return (n: g.transform.parent != null ? g.transform.parent.name : g.name, at: cp != null ? cp : ((GameObject)so.FindProperty("bumpStop").objectReferenceValue).transform, part: rb[(AeroPart)so.FindProperty("attachedPart").objectReferenceValue], travel: so.FindProperty("suspensionTravel").floatValue, k: so.FindProperty("springRate").floatValue, c: so.FindProperty("dampingRate").floatValue, max: so.FindProperty("maxCompression").floatValue); }).ToList();
        int solid = PhysicsLayers.OnlySolid; var gone = new HashSet<int>(); float dt = 1f / 60, most = 0, deepest = 0; string story = "";
        for (int s = 0; s < 900; s++)
        {
            for (int i = 0; i < gears.Count; i++)
            {
                var g = gears[i]; if (gone.Contains(i) || !Physics.Linecast(g.at.position, g.at.position - g.at.up * g.travel, out var h, solid)) continue;
                if (h.collider.gameObject != gnd && !story.Contains(g.n + " meets")) story += " " + g.n + " meets " + h.collider.name + " at " + (s * dt).ToString("0.00") + " s;";
                float d = Mathf.Max(0, g.travel - h.distance); deepest = Mathf.Max(deepest, d); if (d > g.max) { gone.Add(i); story += " " + g.n + " BREAKS at " + (s * dt).ToString("0.00") + " s (" + d.ToString("0.000") + " m);"; continue; }
                var v = g.part.GetPointVelocity(h.point); float n = g.k * d - g.c * Vector3.Dot(h.normal, v); v = Vector3.ProjectOnPlane(v, h.normal); g.part.AddForceAtPosition(h.normal * Mathf.Max(n, 0) - Vector3.ClampMagnitude(v * 4000, .8f * Mathf.Max(n, 0)), g.at.position);
            }
            Physics.Simulate(dt); most = Mathf.Max(most, Mathf.Abs(Mathf.DeltaAngle(root.transform.eulerAngles.x, 0)));
        }
        foreach (var k in rb.Keys) if (k != null && k != root && k.GetComponent<FixedJoint>() == null) story += " " + k.name + " came off;";
        float pitch = -Mathf.DeltaAngle(0, root.transform.eulerAngles.x); if (root.transform.up.y < 0) pitch = 180 - pitch;
        Rep((most < 6 && gone.Count == 0 && story == "" ? "ok   " : "BAD  ") + "selection screen (" + (childFirst ? "children" : "parents") + " first), fuel " + fuel + ", mast " + sight + ", stores " + load + ": " + M.ToString("0") + " kg, balance point " + (C.z - 0).ToString("0.00") + " m, nose " + pitch.ToString("0.0") + " deg, most " + most.ToString("0.0") + ", springs in " + deepest.ToString("0.000") + " m;" + story);
    }
    public static void Previews()
    {
        foreach (var p in new[] { "Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab", "Assets/KiowaBuild/OldKiowa_test.prefab" }) { Rep("== " + p); if (!File.Exists(p)) continue; foreach (var o in new[] { false, true }) foreach (var l in new[] { (0f, 0f, 0f), (340f, 0f, 0f), (340f, 73f, 0f), (340f, 73f, 300f) }) Preview(p, o, l.Item1, l.Item2, l.Item3, l.Item1 == 0); }
        File.WriteAllText(@"C:\Users\user\Desktop\KiowaMod\work\unity_preview.txt", sb.ToString());
    }

    // What each contact's ray meets on its way to the ground
    public static void Rays()
    {
        foreach (var path in new[] { "Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab", "Assets/KiowaBuild/OldKiowa_test.prefab" })
        {
            var rb = Loose(path, out var go, out var root); Physics.SyncTransforms(); Rep("== rays " + path);
            foreach (var g in Object.FindObjectsByType<LandingGear>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                var so = new SerializedObject(g); var c = so.FindProperty("castPoint").objectReferenceValue as Transform; if (c == null) c = ((GameObject)so.FindProperty("bumpStop").objectReferenceValue).transform; float t = so.FindProperty("suspensionTravel").floatValue; var hinge = so.FindProperty("gearHinge").objectReferenceValue; var ht = hinge is GameObject hg ? hg.transform : hinge as Transform;
                Rep(g.transform.parent.name + " cast " + c.position.ToString("F3") + " up " + c.up.ToString("F2") + " travel " + t + " hinge angle " + (ht != null ? ht.localEulerAngles.ToString("F2") : "-") + " | " + string.Join("; ", Physics.RaycastAll(c.position, -c.up, t).OrderBy(h => h.distance).Select(h => h.collider.name + " " + h.collider.GetType().Name + " layer " + h.collider.gameObject.layer + (h.collider.isTrigger ? " trigger" : "") + " at " + h.distance.ToString("0.000"))) + " | gear collider " + string.Join(",", g.GetComponentsInChildren<Collider>(true).Select(k => k.name + " " + k.enabled + " layer " + k.gameObject.layer)));
            }
        }
        File.WriteAllText(@"C:\Users\user\Desktop\KiowaMod\work\unity_rays.txt", sb.ToString());
    }

    // Balance point with every part a rigid body of its own (its centre comes from its hull, as in the game), against the ground contacts
    public static void Balance()
    {
        foreach (var path in new[] { "Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab", "Assets/KiowaBuild/OldKiowa_test.prefab" })
        {
            if (AssetDatabase.LoadAssetAtPath<GameObject>(path) == null) continue; var rb = Loose(path, out var go, out var root); Physics.SyncTransforms(); float M = 0; var C = Vector3.zero; Rep("== balance " + path);
            foreach (var p in rb) { p.Value.ResetCenterOfMass(); var w = p.Value.worldCenterOfMass; M += p.Value.mass; C += w * p.Value.mass; Rep("  " + p.Key.name.PadRight(14) + p.Value.mass.ToString("0").PadLeft(5) + " kg at " + w.ToString("F2")); }
            C /= M; var I = Vector3.zero; foreach (var p in rb.Values) { var d = p.worldCenterOfMass - C; I += p.mass * new Vector3(d.y * d.y + d.z * d.z, d.x * d.x + d.z * d.z, d.x * d.x + d.y * d.y) + p.inertiaTensor; }
            Rep("  TOTAL " + M + " kg, balance point " + C.ToString("F3") + ", turning inertia pitch/yaw/roll " + I.ToString("F0"));
        }
        File.WriteAllText(@"C:\Users\user\Desktop\KiowaMod\work\unity_balance.txt", sb.ToString());
    }

    static void Test(string path)
    {
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene); Physics.simulationMode = SimulationMode.Script; Physics.defaultMaxAngularSpeed = 14; Physics.gravity = new Vector3(0, -9.81f, 0);
        var go = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(path)); PrefabUtility.UnpackPrefabInstance(go, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
        Rep("== " + go.name);
        Physics.SyncTransforms();
        // ---- what the blades touch, exactly as SwashRotor.CheckCollisions casts it
        var hub = go.GetComponentsInChildren<Transform>(true).First(t => t.name.StartsWith("rotorhub") && t.GetComponent<RotorShaft>() != null || t.GetComponent<RotorShaft>() != null);
        var shaft = new SerializedObject(hub.GetComponent<RotorShaft>()); var rot = shaft.FindProperty("hubRotator").objectReferenceValue as Transform; float L = shaft.FindProperty("bladeLength").floatValue; var ra = shaft.FindProperty("rotors");
        var blades = Enumerable.Range(0, ra.arraySize).Select(i => ((Component)ra.GetArrayElementAtIndex(i).objectReferenceValue).transform).ToList(); int mask = ~((1 << 13) | (1 << 15) | (1 << 20));
        // turning the head re-computes the centre of mass on every sync, which makes the body (and its hulls) creep: hold it for the sweep
        var held = go.GetComponentsInChildren<Rigidbody>(true); foreach (var b in held) { b.automaticCenterOfMass = false; b.automaticInertiaTensor = false; } var probe = go.GetComponentsInChildren<MeshCollider>(true).First(c => c.name == go.name || c.gameObject == go || c.gameObject.layer == 14); Physics.SyncTransforms(); var at0 = probe.bounds.center;
        var pose = blades.ToDictionary(x => x, x => x.localEulerAngles);
        var mount = go.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "mmsMount");
        foreach (var mast in mount == null ? new[] { "" } : new[] { "", "Kiowa_MMS", "Kiowa_MMR", "Kiowa_MMJ" })
        {
        GameObject fitted = null;
        if (mast != "") { fitted = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/" + mast + ".prefab"), mount, false); fitted.transform.localPosition = Vector3.zero; fitted.transform.localRotation = Quaternion.identity; Physics.SyncTransforms();
            foreach (var c in fitted.GetComponentsInChildren<Collider>(true)) Rep("  " + mast + " collider " + c.name + " " + c.GetType().Name + " layer " + c.gameObject.layer + (c.isTrigger ? " trigger" : "") + " rel. to hub " + (c.bounds.min - hub.position).ToString("F2") + ".." + (c.bounds.max - hub.position).ToString("F2")); }
        foreach (var flap in new[] { -4f, 0f, 1.5f, 4f, 8f })
        {
            var hits = new Dictionary<string, int>(); var e0 = rot.localEulerAngles;
            for (float a = 0; a < 90; a += .25f)
            {
                rot.localEulerAngles = new Vector3(0, a, 0); foreach (var b in blades) { var e = pose[b]; e.x = flap; b.localEulerAngles = e; } Physics.SyncTransforms();
                foreach (var b in blades) if (Physics.Linecast(b.position, b.position + b.forward * L, out var h, mask)) { var k = h.collider.name + " (" + h.collider.GetType().Name + (h.collider.isTrigger ? ", trigger" : "") + ") at " + h.distance.ToString("0.0") + " m"; hits.TryGetValue(k, out var n); hits[k] = n + 1; if (hits.Count == 1 && n == 0) Rep("   first: " + b.name + " at turn " + a + ", root " + (b.position - hub.position).ToString("F2") + " forward " + b.forward.ToString("F3") + " hit " + (h.point - hub.position).ToString("F2") + ", rotor head rotation " + rot.localEulerAngles.ToString("F1") + ", hub " + hub.position.ToString("F2") + " tilt " + hub.eulerAngles.ToString("F1")); }
            }
            rot.localEulerAngles = e0; foreach (var b in blades) b.localEulerAngles = pose[b];
            Rep((hits.Count == 0 ? "ok   " : "BAD  ") + (mast == "" ? "no mast" : mast) + ", blades drooping " + flap + " deg touch: " + (hits.Count == 0 ? "nothing" : string.Join("; ", hits.OrderByDescending(h => h.Value).Take(8).Select(h => h.Key + " x" + h.Value))));
        }
        if (fitted != null) Object.DestroyImmediate(fitted);
        }
        Rep("blade roots " + string.Join(" ", blades.Select(x => (x.position - hub.position).ToString("F2"))) + " length " + L);
        foreach (var c in go.GetComponentsInChildren<MeshCollider>(true)) if (c.gameObject.layer == 14 && c.enabled) { var b = c.bounds; Rep("hull " + c.name.PadRight(14) + " x " + b.min.x.ToString("0.00") + ".." + b.max.x.ToString("0.00") + "  up " + b.min.y.ToString("0.00") + ".." + b.max.y.ToString("0.00") + "  fwd " + b.min.z.ToString("0.00") + ".." + b.max.z.ToString("0.00") + "  verts " + c.sharedMesh.vertexCount); }
        Rep(((probe.bounds.center - at0).magnitude < 0.005f ? "ok   " : "BAD  ") + "hulls stayed put during the sweep (" + (probe.bounds.center - at0).ToString("F3") + ")"); foreach (var b in held) { b.automaticCenterOfMass = true; b.automaticInertiaTensor = true; }
        // ---- detailed physics
        var parts = go.GetComponentsInChildren<AeroPart>(true).ToList(); var home = parts.ToDictionary(p => p, p => (go.transform.InverseTransformPoint(p.transform.position), p.transform.rotation));
        var rb = new Dictionary<AeroPart, Rigidbody>(); var names = new Dictionary<Rigidbody, string>(); var root = go.GetComponent<AeroPart>();
        foreach (var c in go.GetComponentsInChildren<Collider>(true)) if (c.gameObject.activeInHierarchy && c.enabled && !c.isTrigger && c is MeshCollider mc && !mc.convex) Rep("BAD  not convex: " + c.name);
        foreach (var p in parts) { if (p != root) p.transform.SetParent(null, true); var r = p.GetComponent<Rigidbody>(); if (r == null) r = p.gameObject.AddComponent<Rigidbody>(); r.mass = new SerializedObject(p).FindProperty("mass").floatValue; r.linearDamping = r.angularDamping = 0; r.sleepThreshold = 0; r.useGravity = false; r.isKinematic = false; r.ResetInertiaTensor(); rb[p] = r; names[r] = p.name; }
        var linked = new HashSet<(Rigidbody, Rigidbody)>(); var js = new List<(FixedJoint, string)>();
        foreach (var p in parts)
        {
            var a = new SerializedObject(p).FindProperty("joints");
            for (int i = 0; i < a.arraySize; i++)
            {
                var e = a.GetArrayElementAtIndex(i); var o = e.FindPropertyRelative("connectedPart").objectReferenceValue as AeroPart; if (o == null) { Rep("joint of " + p.name + " has no partner"); continue; }
                var j = p.gameObject.AddComponent<FixedJoint>(); j.connectedBody = rb[o]; j.enableCollision = false; j.breakForce = e.FindPropertyRelative("breakForce").floatValue * 10; j.breakTorque = e.FindPropertyRelative("breakTorque").floatValue * 10; rb[p].solverIterations = Mathf.Max(6, e.FindPropertyRelative("solverIterations").intValue);
                linked.Add((rb[p], rb[o])); linked.Add((rb[o], rb[p])); js.Add((j, p.name + "->" + o.name));
            }
        }
        Physics.SyncTransforms(); var cols = Object.FindObjectsByType<Collider>(FindObjectsInactive.Exclude, FindObjectsSortMode.None).Where(c => c.enabled && !c.isTrigger && c.attachedRigidbody != null).ToList(); int bad = 0;
        for (int i = 0; i < cols.Count; i++) for (int k = i + 1; k < cols.Count; k++)
        {
            var A = cols[i]; var B = cols[k]; if (A.attachedRigidbody == B.attachedRigidbody || linked.Contains((A.attachedRigidbody, B.attachedRigidbody)) || Physics.GetIgnoreLayerCollision(A.gameObject.layer, B.gameObject.layer)) continue;
            if (Physics.ComputePenetration(A, A.transform.position, A.transform.rotation, B, B.transform.position, B.transform.rotation, out _, out var dist)) { bad++; Rep("PUSH " + Owner(A, names) + " <-> " + Owner(B, names) + " overlap " + (dist * 100).ToString("0.0") + " cm"); }
        }
        Rep((bad == 0 ? "ok   " : "BAD  ") + bad + " overlapping pairs that are not joined");
        var peak = js.ToDictionary(j => j.Item2, j => 0f);
        for (int step = 1; step <= 300; step++)
        {
            Physics.Simulate(1f / 60); foreach (var j in js) if (j.Item1 != null) peak[j.Item2] = Mathf.Max(peak[j.Item2], j.Item1.currentForce.magnitude);
            if (step == 5 || step == 60 || step == 300)
            {
                var off = parts.Select(p => (p.name, d: root.transform.InverseTransformPoint(p.transform.position) - home[p].Item1, an: Quaternion.Angle(Quaternion.Inverse(root.transform.rotation) * p.transform.rotation, home[p].Item2))).Where(x => x.d.magnitude > .02f || x.an > 2).ToList();
                Rep("after " + (step / 60f).ToString("0.0") + " s out of place: " + (off.Count == 0 ? "nothing" : string.Join("; ", off.Select(x => x.name + " " + x.d.ToString("F2") + " " + x.an.ToString("0") + "deg"))) + " | broken joints: " + string.Join(", ", js.Where(j => j.Item1 == null).Select(j => j.Item2)));
            }
        }
        Rep("joint loads, N: " + string.Join(", ", peak.OrderByDescending(p => p.Value).Take(10).Select(p => p.Key + " " + p.Value.ToString("0"))));
        foreach (var c in cols.Where(c => names[c.attachedRigidbody] == "fin" || names[c.attachedRigidbody] == "tailrotor" || names[c.attachedRigidbody] == "tail_R")) Rep("collider " + Owner(c, names) + " layer " + c.gameObject.layer + " " + c.bounds.min.ToString("F2") + ".." + c.bounds.max.ToString("F2"));
    }
}
