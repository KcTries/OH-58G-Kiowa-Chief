using NuclearOption.SavedMission; using System; using System.Collections.Generic; using System.IO; using System.Linq; using System.Reflection; using UnityEditor; using UnityEditor.SceneManagement; using UnityEngine; using Object = UnityEngine.Object;
// Play mode with the game's REAL scripts on the Kiowa, following AircraftSelectionMenu.SpawnPreview -> work/unity_play.txt
public static partial class KiowaPlay
{
    static readonly System.Text.StringBuilder sb = new System.Text.StringBuilder(); static readonly Dictionary<string, int> errs = new Dictionary<string, int>();
    static EnterPlayModeOptions oldOpt; static bool oldOn; static int step; static float t0;
    const string Out = @"C:\Users\user\Desktop\KiowaMod\work\unity_play.txt";
    public static void Go()
    {
        oldOn = EditorSettings.enterPlayModeOptionsEnabled; oldOpt = EditorSettings.enterPlayModeOptions; EditorSettings.enterPlayModeOptionsEnabled = true; EditorSettings.enterPlayModeOptions = EnterPlayModeOptions.DisableDomainReload;
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene); var g = GameObject.CreatePrimitive(PrimitiveType.Cube); g.name = "ground"; g.layer = 6; g.transform.localScale = new Vector3(900, 1, 200); g.transform.position = new Vector3(0, 19.5f, 0);
        Application.logMessageReceived += (m, st, ty) => { if (ty == LogType.Exception || ty == LogType.Error) { var k = m.Split('\n')[0] + " @ " + string.Join(" < ", (st ?? "").Split('\n').Where(x => x.Length > 3).Take(3).Select(x => x.Split('(')[0].Trim())); errs.TryGetValue(k, out var n); errs[k] = n + 1; } };
        EditorApplication.update += Tick; EditorApplication.EnterPlaymode();
    }
    static void Call(object o, string name, params object[] a) { try { var m = o.GetType().GetMethods(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic).First(x => (x.Name == name || name.StartsWith("UserCode_") && x.Name.StartsWith(name)) && x.GetParameters().Length == a.Length && x.GetParameters().Zip(a, (p, v) => v == null || p.ParameterType.IsInstanceOfType(v)).All(y => y)); m.Invoke(o, a); } catch (Exception e) { sb.AppendLine("CALL " + name + " failed: " + (e.InnerException ?? e).ToString().Replace("\n", " | ").Substring(0, 400)); } }
    // the game's shared asset list, with silent dummy sounds
    static void Assets()
    {
        var ga = typeof(ScriptableObject).IsAssignableFrom(typeof(GameAssets)) ? (Object)(object)ScriptableObject.CreateInstance(typeof(GameAssets)) : new GameObject("GameAssets").AddComponent(typeof(GameAssets)); var clip = AudioClip.Create("none", 4410, 1, 44100, false);
        foreach (var fi in typeof(GameAssets).GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)) if (fi.FieldType == typeof(AudioClip)) fi.SetValue(ga, clip); else if (fi.FieldType == typeof(PhysicsMaterial)) fi.SetValue(ga, new PhysicsMaterial(fi.Name));
        for (var t = typeof(GameAssets); t != null; t = t.BaseType) foreach (var fi in t.GetFields(BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic)) { var v = fi.GetValue(null); sb.AppendLine("static " + t.Name + "." + fi.Name + " : " + fi.FieldType); if (fi.FieldType == typeof(GameAssets)) fi.SetValue(null, ga); else if (v != null) foreach (var g in v.GetType().GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)) { sb.AppendLine("   ." + g.Name + " : " + g.FieldType); if (g.FieldType == typeof(GameAssets)) g.SetValue(v, ga); } }
    }
    static void Put(Type t, object inst) { for (; t != null; t = t.BaseType) foreach (var fi in t.GetFields(BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly)) { if (fi.FieldType.IsInstanceOfType(inst)) fi.SetValue(null, inst); else { var v = fi.GetValue(null); if (v != null) foreach (var g in v.GetType().GetFields(BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public)) if (g.FieldType == inst.GetType()) g.SetValue(v, inst); } } }
    static void Set(object o, string n, object v) => o.GetType().GetField(n, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic).SetValue(o, v);
    static Material[] packed = new Material[0];
    static object HarmonyField(object o, string n) => o.GetType().GetField(n, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic).GetValue(o);
    static bool keepLayers; static bool Env(string n) => Environment.GetEnvironmentVariable(n) == "1";
    // the level: the game's own collision table, air, wind, water and the job system that applies air forces
    static void Level()
    {
        var table = new Dictionary<int, int[]> { { 0, new[] { 0, 6, 11, 14 } }, { 6, new[] { 0, 10, 11, 14 } }, { 10, new[] { 6, 11 } }, { 11, new[] { 0, 6, 10, 11, 14 } }, { 14, new[] { 0, 6, 11, 14, 20 } }, { 20, new[] { 14 } } };
        for (int a = 0; a < 32; a++) for (int b = a; b < 32; b++) Physics.IgnoreLayerCollision(a, b, !(table.TryGetValue(a, out var l) && l.Contains(b)));
        var enc = ScriptableObject.CreateInstance<Encyclopedia>(); enc.aircraft = new List<AircraftDefinition> { AssetDatabase.LoadAssetAtPath<AircraftDefinition>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.asset") }; Put(typeof(Encyclopedia), enc);
        if (LevelInfo.airDensityChart.IsCreated) LevelInfo.airDensityChart.Dispose(); LevelInfo.airDensityChart = new Unity.Collections.NativeArray<float>(64, Unity.Collections.Allocator.Persistent); for (int i = 0; i < 64; i++) LevelInfo.airDensityChart[i] = 1.225f * Mathf.Exp(-i * .4762f / 8.5f);
        var h = new GameObject("level"); h.SetActive(false); var li = h.AddComponent<LevelInfo>(); Set(li, "windZone", new GameObject("wind").AddComponent<WindZone>()); var w = Environment.GetEnvironmentVariable("KIOWA_WIND"); float ws = string.IsNullOrEmpty(w) ? 5 : float.Parse(w); li.windVelocity = new Vector3(0, 0, -ws); li.windSpeed = ws; li.windTurbulence = .3f; NetworkSceneSingleton<LevelInfo>.i = li; SceneSingleton<CameraStateManager>.i = h.AddComponent<CameraStateManager>();
        new GameObject("water").AddComponent<WaterManager>(); new GameObject("jobs").AddComponent<NuclearOption.Jobs.JobManager>();
    }
    // the real mods' patches, straight from the game folder: KIOWA_MODS = comma separated file names
    static void Mods()
    {
        var names = Environment.GetEnvironmentVariable("KIOWA_MODS"); if (string.IsNullOrEmpty(names)) return; const string bep = @"C:\Program Files (x86)\Steam\steamapps\common\Nuclear Option\BepInEx\";
        AppDomain.CurrentDomain.AssemblyResolve += (o, e) => { var p = bep + "core\\" + new AssemblyName(e.Name).Name + ".dll"; return File.Exists(p) ? Assembly.LoadFrom(p) : null; };
        var ha = Assembly.LoadFrom(bep + "core\\0Harmony.dll"); var HT = ha.GetType("HarmonyLib.Harmony"); var bx = Assembly.LoadFrom(bep + "core\\BepInEx.dll"); var mk = bx.GetType("BepInEx.Logging.Logger").GetMethod("CreateLogSource"); var LS = bx.GetType("BepInEx.Logging.ManualLogSource");
        foreach (var n in names.Split(','))
        {
            var mine = Directory.GetFiles(@"C:\Users\user\Desktop\KiowaMod\plugin\bin\Release\netstandard2.1", "KCT_OH58G_KiowaChief-*.dll").Single(); var a = Assembly.LoadFrom(n == "OH58D_Kiowa" && !Env("KIOWA_INSTALLED") ? mine : bep + "plugins\\" + n + ".dll"); Type[] ty; try { ty = a.GetTypes(); } catch (ReflectionTypeLoadException e) { ty = e.Types.Where(t => t != null).ToArray(); } int ok = 0, bad = 0; string first = ""; var h = Activator.CreateInstance(HT, "kiowatest." + n);
            foreach (var t in ty) foreach (var fi in t.GetFields(BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public)) if (fi.FieldType == LS && !fi.IsInitOnly) try { fi.SetValue(null, mk.Invoke(null, new object[] { n })); } catch { }
            foreach (var t in ty) { try { var p = HT.GetMethod("CreateClassProcessor", new[] { typeof(Type) }).Invoke(h, new object[] { t }); var res = p.GetType().GetMethod("Patch").Invoke(p, null) as System.Collections.ICollection; if (res != null) ok += res.Count; } catch (Exception e) { bad++; if (first == "") first = t.Name + ": " + (e.InnerException ?? e).ToString().Split('\n')[0]; } }
            sb.AppendLine("mod " + n + ": " + ok + " patches, " + bad + " failed " + first);
        }
    }
    // one aircraft in the selection screen
    sealed class Case
    {
        public string name; public Transform[] all; public int slot; public Aircraft ac; public Transform root; public List<Rigidbody> bodies; public Loadout.Mount[] load; public bool swap; public float worst; public string line = "", lost = "";
        public void Arm() { for (int i = 0; i < ac.weaponManager.hardpointSets.Length && i < load.Length; i++) if (load[i].MountType != 0) { var hs = ac.weaponManager.hardpointSets[i]; Call(hs, "SpawnMounts", ac, load[i]); if (load[i].WeaponMount.name.StartsWith("AGM1")) foreach (var hp in hs.hardpoints) { var g = hp.GetSpawnedPrefab(); foreach (float x in new[] { -.12f, .13f }) { var m = new GameObject("agm") { layer = 0 }; m.transform.SetParent(g.transform, false); m.transform.localPosition = new Vector3(x, -.31f, .07f); var cc = m.AddComponent<CapsuleCollider>(); cc.radius = .1f; cc.height = 1.58f; cc.direction = 2; hp.ModifyMass(50); } } } }
        public void Disarm() { foreach (var h in ac.weaponManager.hardpointSets) Call(h, "RemoveMounts"); }
        public Vector3 Balance(out float M) { M = 0; var C = Vector3.zero; foreach (var b in bodies.Where(b => b != null)) { M += b.mass; C += b.mass * b.worldCenterOfMass; } return root.InverseTransformPoint(C / M); }
        public float Nose => root.up.y < 0 ? 180 + Mathf.DeltaAngle(0, root.eulerAngles.x) : -Mathf.DeltaAngle(0, root.eulerAngles.x);
        public void Look() { float n = Nose; if (Mathf.Abs(n) > Mathf.Abs(worst)) worst = n; line += " " + n.ToString("0.0") + "/" + (root.position.y - Base.y).ToString("0.00"); var l = string.Join(" ", ac.partLookup.Where(p => p != null && p.transform != root && p.GetComponent<Joint>() == null).Select(p => p.name)); if (l != lost) { lost = l; line += " <lost " + l + ">"; } }
    }
    static readonly HashSet<string> lostShapes = new HashSet<string>();
    static string gears(Case c) => " gears on " + c.bodies.Where(b => b != null).SelectMany(b => b.GetComponentsInChildren<LandingGear>()).Count(g => g.enabled);
    static readonly List<Case> cases = new List<Case>(); static WeaponMount mast;
    static Vector3 Base = new Vector3(0, 20, 0); static bool shifted, reborn, bailed, looked;
    // the game keeps the camera near the origin by moving every root object in 64 m steps (FloatingOrigin.ShiftRoots)
    static void Shift(Vector3 by) { foreach (var g in UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects()) g.transform.position -= by; Base -= by; Physics.SyncTransforms(); foreach (var c in cases) c.line += " (shift)"; }
    static void Spawn(string name, GameObject pf, bool arms, bool sight, bool swap, float yaw = 0, float fuel = .6f, bool strip = false)
    {
        if (pf == null) { sb.AppendLine(name + ": no prefab"); return; }
        var c = new Case { name = name, swap = swap }; var go = Object.Instantiate(pf, Base + new Vector3(cases.Count * 40 - 200, 1.3f, 0), Quaternion.Euler(0, yaw, 0) * Quaternion.Euler(-.5f, 0, 0)); if (strip) foreach (var mc in go.GetComponentsInChildren<MeshCollider>(true)) if (mc.sharedMesh != null && !mc.sharedMesh.isReadable) { lostShapes.Add(mc.name); Object.DestroyImmediate(mc); } go.GetComponent<Rigidbody>().linearVelocity = Vector3.zero; c.ac = go.GetComponentInChildren<Aircraft>(); c.root = go.transform; var ac = c.ac; ac.networked = false; var ts = go.GetComponentsInChildren<Transform>();
        Call(ac, "SetComplexPhysics"); Call(ac, "SetGear", LandingGear.GearState.LockedExtended); ac.rb.interpolation = RigidbodyInterpolation.Interpolate; foreach (var p in ac.pilots) Call(p, "TogglePilotVisibility", false);
        c.load = ac.GetAircraftParameters().DefaultPlayerLoadout.mounts.ToArray(); int mi = Array.FindIndex(ac.weaponManager.hardpointSets, h => h.name == "Mast"); for (int i = 0; i < c.load.Length; i++) if (i == mi ? !sight : !arms) c.load[i] = Loadout.Mount.Empty;
        c.Arm(); foreach (var ft in go.GetComponentsInChildren<FuelTank>()) Call(ft, "Refuel", fuel); Call(ac.weaponManager, "InitializeWeaponManager");
        c.all = ts; c.slot = cases.Count; if (!keepLayers) foreach (var t in ts) t.gameObject.layer = 15; c.bodies = ts.Select(t => t.GetComponent<Rigidbody>()).Where(b => b != null).ToList(); Call(ac, "OpenCanopies"); Call(ac, "ShowGroundEquipment"); var C = c.Balance(out var M); foreach (var g in c.bodies.SelectMany(b => b.GetComponentsInChildren<LandingGear>())) { var hg = (Transform)g.GetType().GetField("gearHinge", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(g); if (cases.Count == 0) sb.AppendLine("gear " + hg.name + " enabled " + g.enabled + " state " + ac.gearState + " hinge angle x " + hg.localEulerAngles.x.ToString("R") + " parent " + (hg.parent ? hg.parent.name : "none")); } c.line = " mass " + M.ToString("0") + " balance " + C.ToString("F2") + " :"; cases.Add(c);
        if (cases.Count == 1 || name.StartsWith("PACK") || name.StartsWith("NO UN")) foreach (var b in c.bodies) sb.AppendLine("  " + name + " body " + b.name + " " + b.mass + " kg centre " + c.root.InverseTransformPoint(b.worldCenterOfMass).ToString("F2") + " inertia " + b.inertiaTensor.ToString("F0") + " colliders " + b.GetComponentsInChildren<Collider>(true).Length + " joints " + string.Join(",", b.GetComponents<Joint>().Select(j => (j.connectedBody ? j.connectedBody.name : "WORLD") + " " + j.breakForce.ToString("0"))));
    }
    static void Tick()
    {
        try
        {
            if (!EditorApplication.isPlaying) return;
            if (Env("KIOWA_RIFLES")) { RifleTest(); return; } if (Env("KIOWA_CREW")) { CrewTest(); return; } if (Env("KIOWA_AI")) { AITest(); return; } if (Env("KIOWA_TAIL")) { TailTest(); return; } if (Env("KIOWA_DOORS")) { DoorTest(); return; } if (Env("KIOWA_RACKS")) { RackTest(); return; } if (Env("KIOWA_BREAK")) { BreakTest(); return; }
            if (step == 0)
            {
                step = 1; Assets(); Level(); Mods(); { var fr = Environment.GetEnvironmentVariable("KIOWA_FPS"); Application.targetFrameRate = string.IsNullOrEmpty(fr) ? 75 : int.Parse(fr); QualitySettings.vSyncCount = 0; Time.maximumDeltaTime = .1f; } Physics.simulationMode = SimulationMode.FixedUpdate; Physics.gravity = new Vector3(0, -9.81f, 0); Physics.defaultMaxAngularSpeed = Env("KIOWA_W50") ? 50 : 14; if (Env("KIOWA_FAR")) { var far = new Vector3(-28416, -640, 17856); var gr = GameObject.Find("ground"); gr.transform.position += far; Base += far; Physics.SyncTransforms(); } Physics.autoSyncTransforms = false; Time.fixedDeltaTime = 1f / 60;
                var pf = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab"); t0 = Time.time;
                Spawn("standard", pf, true, true, false); Spawn("mast only", pf, false, true, false); Spawn("bare", pf, false, false, false); Spawn("swap mounts", pf, true, true, true);
                var ab = AssetBundle.LoadFromFile(Directory.GetFiles(@"C:\Users\user\Desktop\KiowaMod\build", "*.nobp").First()); var pk = ab.LoadAllAssets<GameObject>().FirstOrDefault(g => g.name == "OH58D_Kiowa" && g.GetComponentInChildren<Aircraft>() != null); packed = ab.LoadAllAssets<Material>(); foreach (var m in packed) if (m.name.Contains("Blur")) { m.shader = Shader.Find("CloudAware/Lit"); sb.AppendLine("as Blueprinter leaves it: " + m.name + " queue " + m.renderQueue); } Spawn("PACKED mast only", pk, false, true, false); Spawn("PACKED", pk, true, true, false);
                foreach (float y in new[] { 45f, 90f, 137f, 180f, 233f, 270f, 320f }) Spawn("yaw " + y, pf, y > 150, true, false, y, y > 200 ? 1 : 0.1f); Base.y += 300; Spawn("bail out in the air", pf, false, true, false); Base.y -= 300; Base.y += .3f; Spawn("touchdown 3 m/s", pf, true, true, false); Base.y -= .3f; foreach (var b in cases.Last().bodies) b.linearVelocity = Vector3.down * 2; Spawn("old build", AssetDatabase.LoadAssetAtPath<GameObject>("Assets/KiowaBuild/OldKiowa_test.prefab"), false, true, false);
            }
            if (Env("KIOWA_FAR") && !shifted && step >= int.Parse(Environment.GetEnvironmentVariable("KIOWA_SHIFTAT") ?? "1")) { shifted = true; Shift(new Vector3(-28416, -640, 17856)); }
            if (!bailed && step == 3) { bailed = true; var c = cases.First(x => x.name.StartsWith("bail")); Call(c.ac, "UserCode_RpcJettisonCanopy"); c.line = "bail out: speed " + c.ac.speed.ToString("0") + " pilots " + string.Join(" ", c.ac.pilots.Select(p => "seat " + p.HasEjectionSeat() + " side " + p.exitDirection)); }
            if (bailed && !looked && step == 7) { looked = true; var c = cases.First(x => x.name.StartsWith("bail")); var gone = c.ac.GetComponentsInChildren<SwashRotor>(true).Length + "/" + c.bodies.Where(b => b != null).SelectMany(b => b.GetComponentsInChildren<SwashRotor>(true)).Count(); sb.AppendLine(c.line + " | blades " + gone + " broken sections " + c.bodies.Where(b => b != null).SelectMany(b => b.GetComponentsInChildren<SwashRotor>(true)).Sum(r => ((Array)r.GetType().GetField("segments", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(r)).Cast<object>().Count(s => (bool)HarmonyField(s, "detached"))) + " loose parts " + c.lost); cases.Remove(c);
                foreach (var m in packed) if (m.name.Contains("Blur")) sb.AppendLine((m.renderQueue == 3000 && m.GetTag("RenderType", false, "-") == "Transparent" && !m.GetShaderPassEnabled("DepthOnly") ? "drawn after the clouds " : "WRONG ORDER ") + m.name + " queue " + m.renderQueue + " smooth " + m.GetFloat("_Smoothness") + " [" + string.Join(" ", m.shaderKeywords) + "]"); }
            // another preview replaces the first in the same frame
            if (!reborn && step == 3) { reborn = true; foreach (var c in cases.ToArray()) if (c.name == "mast only" || c.name == "old build") { var keep = c.root.position; foreach (var t in c.all) if (t != null) Object.Destroy(t.gameObject); cases.Remove(c); var save = Base; int slot = c.slot; Base += new Vector3((slot - cases.Count) * 40, 0, 0); Spawn("respawned " + c.name, c.name == "old build" ? AssetDatabase.LoadAssetAtPath<GameObject>("Assets/KiowaBuild/OldKiowa_test.prefab") : AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab"), false, true, false); Base = save; } }
            // the selection screen holds the brakes on, every frame
            if (!Env("KIOWA_NOBRAKE")) foreach (var c in cases) if (c.ac != null) c.ac.GetInputs().brake = 1f;
            if (step > 0 && Time.time - t0 > step * .5f) { step++; foreach (var c in cases) { if (c.swap && step % 4 == 0) { c.Disarm(); c.Arm(); c.line += " (swap)"; } c.Look(); } }
            if (Time.time - t0 > 12) { foreach (var c in cases) sb.AppendLine((Mathf.Abs(c.worst) > 5 ? "TIPS  " : "stands ") + c.name + c.line + gears(c)); Finish(0); }
        }
        catch (Exception e) { sb.AppendLine("TICK " + e); Finish(1); }
    }
    static void Finish(int code)
    {
        EditorApplication.update -= Tick; foreach (var e in errs.OrderByDescending(e => e.Value)) sb.AppendLine("ERR x" + e.Value + " " + e.Key); EditorSettings.enterPlayModeOptions = oldOpt; EditorSettings.enterPlayModeOptionsEnabled = oldOn; File.WriteAllText(Out, sb.ToString()); EditorApplication.Exit(code);
    }
}
