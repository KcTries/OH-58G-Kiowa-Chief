using NuclearOption.SavedMission; using System; using System.Collections.Generic; using System.IO; using System.Linq; using System.Reflection; using UnityEditor; using UnityEngine; using Object = UnityEngine.Object;
// KIOWA_AI=1 (with KIOWA_MODS=OH58D_Kiowa): the game's own AI takeoff state and helicopter autopilot flying the Kiowa, the Chicane next to it as the control. -> work/unity_play.txt
public static partial class KiowaPlay
{
    static FieldInfo Fi(object o, string n) { for (var t = o.GetType(); t != null; t = t.BaseType) { var f = t.GetField(n, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly); if (f != null) return f; } return null; }
    static void SetAny(object o, string n, object v) { var f = Fi(o, n); if (f == null) sb.AppendLine("no field " + n); else f.SetValue(o, v); }
    // stands in for the combat state: fly to a point the way AIHeloCombatState does, with turns on the way
    sealed class FlyState : PilotBaseState
    {
        public AIHeloTakeoffState take; public bool ground, complex, nobody, moved; int fx; public float t; float next; public string log = ""; public bool flying, dead; public float maxYaw, spinTime, minRpm = 9, maxTilt, flyT; float turned; Vector3 lastFwd;
        public override void EnterState(Pilot p) { pilot = p; aircraft = p.aircraft; controlInputs = aircraft.GetInputs(); if (nobody) { flying = true; p.parkedState.EnterState(p); } else if (ground) take.EnterState(p); else Begin(); }
        void Begin() { flying = true; flyT = t; aircraft.GetControlsFilter().SetAutoHover(false); aircraft.SetFlightAssistToDefault(); aircraft.SetGear(deployed: false); lastFwd = aircraft.transform.forward; }
        public override void UpdateState(Pilot p) { } public override void LeaveState() { }
        public override void FixedUpdateState(Pilot p)
        {
            if (dead) return; if (complex && ++fx == 12) { aircraft.SetComplexPhysics(); log += "\n   parts split up, lift at " + aircraft.rb.transform.position.y.ToString("0.00"); } if (Env("KIOWA_AISPLIT") && complex && fx > 12 && (fx < 20 || fx % 10 == 0) && fx < 90) { var bs = aircraft.partLookup.Where(q => q != null && q.rb != null).GroupBy(q => q.rb).Select(g => (g.First().name, g.Key)).OrderByDescending(b => b.Key.angularVelocity.magnitude).ToArray(); log += "\n     step " + (fx - 12) + ": " + bs.Length + " bodies, " + string.Join(" ", bs.Take(5).Select(b => b.name + " w" + b.Key.angularVelocity.magnitude.ToString("0.0") + " v" + b.Key.linearVelocity.magnitude.ToString("0.0") + " I" + b.Key.inertiaTensor.ToString("0.0"))); } t += Time.fixedDeltaTime; if (Mathf.FloorToInt(t * 5) != Mathf.FloorToInt((t - Time.fixedDeltaTime) * 5)) aircraft.CheckRadarAlt(); var rs = ((HeloControlsFilter)aircraft.GetControlsFilter()).GetRotorShaft(); var ap = (AutopilotHelo)aircraft.autopilot;
            if (!flying) { if (aircraft.radarAlt > 20) { log += "\n   airborne after " + t.ToString("0.0") + " s"; Begin(); } else if (t > 30 && aircraft.speed < 1) { log += "\n   GAVE UP: the game bails the crew out at 30 s"; dead = true; } else { take.FixedUpdateState(p); if (!moved && aircraft.speed > 1) { moved = true; log += "\n   lifting off (speed over 1) at " + t.ToString("0.0") + " s, bail-out limit 30 s"; } } }
            else
            {
                float f = t - flyT; float a = f < 25 ? 0 : f < 50 ? 120 : f < 75 ? 250 : 30; var d = Quaternion.Euler(0, a, 0) * Vector3.forward; var dest = aircraft.GlobalPosition() + d * 6000; dest.y = 0;
                if (!nobody) aircraft.autopilot.AutoAim(dest, 20 + (f < 50 ? 40 : 0), Vector3.zero, Vector3.zero, true);
                minRpm = Mathf.Min(minRpm, rs.GetRPMRatio()); var w = aircraft.rb.transform.InverseTransformDirection(aircraft.rb.angularVelocity); maxYaw = Mathf.Max(maxYaw, Mathf.Abs(w.y)); if (Mathf.Abs(w.y) > 1.2f) spinTime += Time.fixedDeltaTime; maxTilt = Mathf.Max(maxTilt, Vector3.Angle(aircraft.transform.up, Vector3.up));
                if (!(nobody && ground) && aircraft.radarAlt < .3f || Vector3.Angle(aircraft.transform.up, Vector3.up) > 100) { log += "\n   CRASHED at " + t.ToString("0.0") + " s"; dead = true; }
            }
            if (t >= next || dead) { next += t - flyT < 6 || !flying ? 1 : 3; var w = aircraft.rb.transform.InverseTransformDirection(aircraft.rb.angularVelocity) * 57.3f; var fan = ap.tailRotor; var c = controlInputs;
                log += "\n   " + t.ToString("0.0").PadLeft(5) + "s alt " + aircraft.radarAlt.ToString("0.0").PadLeft(5) + " v " + aircraft.speed.ToString("0").PadLeft(3) + " vy " + aircraft.rb.linearVelocity.y.ToString("0.0").PadLeft(5) + " hdg " + aircraft.transform.eulerAngles.y.ToString("0").PadLeft(3) + " tilt " + Vector3.Angle(aircraft.transform.up, Vector3.up).ToString("0").PadLeft(3) + " w " + w.ToString("0") + " | col " + c.throttle.ToString("0.00") + " p " + c.pitch.ToString("0.00") + " r " + c.roll.ToString("0.00") + " y " + c.yaw.ToString("0.00") + " | rpm " + rs.GetRPMRatio().ToString("0.00") + " lift " + rs.GetThrust().ToString("0") + " Q " + rs.GetTorque().ToString("0") + " P " + rs.GetPower().ToString("0") + " tail " + fan.GetThrust().ToString("0") + "/" + fan.GetMaxThrust().ToString("0") + " rpm " + fan.GetRPM().ToString("0"); }
        }
    }
    static readonly List<(string name, FlyState s, Aircraft ac)> ai = new List<(string, FlyState, Aircraft)>(); static bool aiUp, realLayers = true; static float fuel = .8f; static float aiT0;
    // The game does this for every weapon at start-up (Encyclopedia.AfterLoad). Without it missiles weigh nothing on the pylon.
    static readonly HashSet<WeaponMount> weighed = new HashSet<WeaponMount>();
    static void Weigh(Aircraft ac)
    {
        foreach (var m in ac.weaponManager.hardpointSets.SelectMany(q => q.weaponOptions).Where(m => m != null && weighed.Add(m)))
        {
            var mi = m.info != null && m.info.weaponPrefab != null ? m.info.weaponPrefab.GetComponent<Missile>() : null; if (mi != null) mi.definition.CacheMass();
            float was = m.mass; m.Initialize(); sb.AppendLine("WEIGH " + m.name.Replace("_PLACEHOLDER", "") + " \"" + m.mountName + "\" listed " + was + " kg, in game " + m.mass + " kg, per round " + (m.info != null ? m.info.massPerRound : 0) + ", empty " + m.emptyMass + ", ammo " + m.ammo);
        }
    }
    static void SpawnAI(string name, GameObject pf, bool ground, bool complex, float speed = 0, bool arms = true, Action<GameObject> tweak = null, string[] load = null, bool nobody = false)
    {
        if (pf == null) { sb.AppendLine(name + ": no prefab"); return; }
        var off = new GameObject("off"); off.SetActive(false); var go = Object.Instantiate(pf, off.transform); if (!name.StartsWith("Kiowa") && !name.StartsWith("real") && !name.StartsWith("L15")) foreach (var mc in go.GetComponentsInChildren<MeshCollider>(true)) if (mc.sharedMesh != null && !mc.sharedMesh.isReadable) Object.DestroyImmediate(mc); tweak?.Invoke(go);
        var ac = go.GetComponentInChildren<Aircraft>(true); float h = ((UnitDefinition)ac.definition).spawnOffset.y; go.transform.position = Base + new Vector3((ai.Count - 3) * 600, ground ? h : 60, 0); go.transform.rotation = Quaternion.identity; ac.networked = false; go.transform.SetParent(null, true); Object.Destroy(off);
        if (!realLayers) foreach (var t in go.GetComponentsInChildren<Transform>(true)) if (t.gameObject.layer != 13) t.gameObject.layer = 15;
        SetAny(ac, "partDamageTracker", new PartDamageTracker(ac)); SetAny(ac, "partChecker", Activator.CreateInstance(Fi(ac, "partChecker").FieldType, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic, null, new object[] { ac }, null)); ac.Ignition = true; ac.rb.linearVelocity = Vector3.forward * speed; Call(ac, "SetLocalSim", true); ac.SetFlightAssist(true);
        Weigh(ac);
        if (load != null) { for (int i = 0; i < load.Length; i++) { if (load[i] == "") continue; var wm = ac.weaponManager.hardpointSets[i].weaponOptions.FirstOrDefault(w => w != null && w.name.Replace("_PLACEHOLDER", "") == load[i]); if (wm == null) { sb.AppendLine("  no " + load[i] + " on " + ac.weaponManager.hardpointSets[i].name + ", has " + string.Join(" ", ac.weaponManager.hardpointSets[i].weaponOptions.Where(w => w != null).Select(w => w.name))); continue; } Call(ac.weaponManager.hardpointSets[i], "SpawnMounts", ac, new Loadout.Mount(wm)); } }
        else if (arms) { var L = ac.GetAircraftParameters().DefaultPlayerLoadout.mounts; for (int i = 0; i < ac.weaponManager.hardpointSets.Length && i < L.Count; i++) if (L[i].MountType != 0) Call(ac.weaponManager.hardpointSets[i], "SpawnMounts", ac, L[i]); }
        foreach (var ft in go.GetComponentsInChildren<FuelTank>()) Call(ft, "Refuel", fuel); Call(ac, "SpawnedInPosition"); if (!ground) ac.GetInputs().throttle = .6f; Call(ac, "SetGear", ground); Call(ac, "InitializeUnit"); ac.RecalcInertiaTensor(); foreach (var b in go.GetComponentsInChildren<Rigidbody>()) b.linearVelocity = Vector3.forward * speed;
        foreach (var q in ac.weaponManager.hardpointSets) foreach (var z in q.hardpoints) if (z.mount.WeaponMount != null) sb.AppendLine("  " + q.name + " " + z.mount.WeaponMount.mountName + " " + z.mount.WeaponMount.mass + " kg");
        var s = new FlyState { ground = ground, complex = complex, nobody = nobody, take = new AIHeloTakeoffState() }; ac.pilots[0].SwitchState(s); ai.Add((name, s, ac)); sb.AppendLine(name + ": mass " + ac.partLookup.Where(p => p != null).Sum(p => p.mass).ToString("0") + " inertia " + ac.rb.inertiaTensor.ToString("0") + " maxRPM " + ((HeloControlsFilter)ac.GetControlsFilter()).GetRotorShaft().GetMaxRPM().ToString("0"));
    }
    // blade tip lights of both rotors: right colour for each side, dark with the nav lights off
    static Aircraft lampAc; static int lampStep = -1, lampFrame; static readonly (bool on, string side)[] lampSteps = { (false, null), (true, null), (true, "Primeva"), (true, "Boscali"), (true, "Primeva"), (false, "Primeva"), (true, "Primeva"), (true, null) };
    static bool Lamps()
    {
        if (Time.frameCount < lampFrame) return false;
        if (lampStep >= 0)
        {
            var (on, side) = lampSteps[lampStep]; var got = new List<string>(); bool ok = true; var bl = new List<Material>();
            foreach (var b in lampAc.GetComponentsInChildren<SwashRotor>(true)) { var sg = (Array)Fi(b, "segments").GetValue(b); var s = sg.GetValue(sg.Length - 1); bl.Add((Material)Fi(s, "slowMaterial").GetValue(s)); bl.Add((Material)Fi(s, "fastMaterial").GetValue(s)); bl.Add(((Renderer)Fi(s, "meshRenderer").GetValue(s)).sharedMaterial); }
            foreach (var f in lampAc.GetComponentsInChildren<DuctedFan>(true)) if (Fi(f, "meshRenderer").GetValue(f) as Renderer is Renderer r && r != null) { bl.Add((Material)Fi(f, "slowMaterial").GetValue(f)); bl.Add((Material)Fi(f, "fastMaterial").GetValue(f)); bl.Add(r.sharedMaterial); }
            foreach (var m in bl.Distinct()) { bool lit = m.name.Contains("Lit"); var c = lit ? m.GetColor("_EmissionColor") : Color.black; string col = !lit ? "dark" : c.r > c.g * 50 ? "red" : c.g > c.r * 50 ? "green" : "odd"; if (col != (!on ? "dark" : side == "Primeva" ? "red" : "green")) ok = false; if (lit && m.name.Contains("Blur") && m.renderQueue != 3000) ok = false; got.Add(m.name + " " + col + " q" + m.renderQueue); }
            sb.AppendLine((ok && bl.Count >= 9 ? "ok   " : "BAD  ") + "tip lights " + (on ? "on" : "off") + ", side " + (side ?? "none") + ", " + bl.Count + " places: " + string.Join(", ", got));
        }
        if (++lampStep >= lampSteps.Length) { Object.Destroy(lampAc.gameObject); lampAc = null; return true; }
        var (o, n) = lampSteps[lampStep]; var nl = lampAc.GetComponentInChildren<NavLights>(true); foreach (var l in (Array)Fi(nl, "navLights").GetValue(nl)) foreach (var g in (GameObject[])Fi(l, "objects").GetValue(l)) if (g != null) g.SetActive(o);
        FactionHQ hq = null; if (n != null) { var h = new GameObject("hq"); h.SetActive(false); hq = h.AddComponent<FactionHQ>(); hq.faction = ScriptableObject.CreateInstance<Faction>(); hq.faction.factionName = n; } try { lampAc.NetworkHQ = hq; } catch (Exception e) { sb.AppendLine("setting the side: " + e.GetType().Name + " " + e.Message); } lampFrame = Time.frameCount + 4; return false;
    }
    static void AITest()
    {
        if (!aiUp)
        {
            aiUp = true; Assets(); Level(); Mods(); Application.targetFrameRate = -1; QualitySettings.vSyncCount = 0; Physics.simulationMode = SimulationMode.FixedUpdate; Physics.gravity = new Vector3(0, -9.81f, 0); Physics.defaultMaxAngularSpeed = 14; Time.fixedDeltaTime = 1f / 60; Time.maximumDeltaTime = .1f; Time.timeScale = 4;
            var gr = GameObject.Find("ground"); gr.transform.localScale = new Vector3(20000, 1, 20000); var o = new GameObject("datum"); Datum.SetOrigin(o.transform); Physics.SyncTransforms();
            if (Env("KIOWA_AISPLIT")) { var kk = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab"); realLayers = false; SpawnAI("L15 bare", kk, true, true, 0, false); SpawnAI("L15 arms", kk, true, true); realLayers = true; SpawnAI("real bare", kk, true, true, 0, false); SpawnAI("real arms", kk, true, true); aiT0 = Time.time - 94; return; }
            const string N = "Assets/Blueprinter/_donotship/GameObject/"; var k = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab"); var h = AssetDatabase.LoadAssetAtPath<GameObject>(N + "AttackHelo1_PLACEHOLDER.prefab");
            if (Env("KIOWA_AILOADS"))
            {
                // the plugin fills the list when the game asks for a loadout, exactly as in the game; every one of them then takes off and flies
                var pr = k.GetComponent<Aircraft>().GetAircraftParameters(); var df = (AircraftDefinition)k.GetComponent<Aircraft>().definition; sb.AppendLine("loadouts before: " + pr.StandardLoadouts.Length); try { pr.GetRandomStandardLoadout(df, null); } catch (Exception e) { sb.AppendLine("asking for one without a side: " + e.GetType().Name); } sb.AppendLine("loadouts after: " + pr.StandardLoadouts.Length + ", default: " + string.Join(" / ", pr.DefaultPlayerLoadout.mounts.Select(m => m.WeaponMount == null ? "-" : m.WeaponMount.mountName)));
                foreach (var l in pr.StandardLoadouts) { fuel = l.FuelRatio; SpawnAI("Kiowa " + l.Name, k, true, true, 0, true, null, l.loadout.mounts.Select(m => m.WeaponMount == null ? "" : m.WeaponMount.name.Replace("_PLACEHOLDER", "")).ToArray()); }
                lampAc = Object.Instantiate(k, Base + new Vector3(0, 300, -900), Quaternion.identity).GetComponent<Aircraft>(); lampAc.networked = false; lampAc.enabled = false; foreach (var b in lampAc.GetComponentsInChildren<Rigidbody>()) b.isKinematic = true; aiT0 = Time.time - 20; return;
            }
            if (Env("KIOWA_AILOP")) { fuel = 1; foreach (var m in new[] { "Rocket2_4Pod", "AGM_heavy_single", "Kiowa_RocketPod1_double" }) for (int side = 0; side < 2; side++) for (int gd = 0; gd < 2; gd++) SpawnAI("Kiowa " + m + " + AGM-48 tip on one side only (" + side + "), " + (gd == 1 ? "ground" : "air"), k, gd == 1, true, gd == 1 ? 0 : 30, true, null, side == 0 ? new[] { m, "", "AGM1_single", "", "" } : new[] { "", m, "", "AGM1_single", "" });
                SpawnAI("Kiowa heaviest, ground", k, true, true, 0, true, null, new[] { "Rocket2_4Pod", "Rocket2_4Pod", "AGM1_single", "AGM1_single", "Kiowa_MMR" }); return; }
            if (Env("KIOWA_AINEW")) { fuel = 1; foreach (var m in new[] { "AGM1_quad", "AGM_heavy_single", "Kiowa_ATGM1_octo", "Kiowa_RocketPod1_double", "Kiowa_AAM3_double", "IRMS1_triple", "AAM1_single" }) SpawnAI("Kiowa " + m + " both, ground", k, true, true, 0, true, null, new[] { m, m, "AGM1_single", "AGM1_single", "Kiowa_MMS" });
                SpawnAI("Kiowa AT-145 x8 left side only, ground", k, true, true, 0, true, null, new[] { "Kiowa_ATGM1_octo", "", "AGM1_single", "", "" }); SpawnAI("Kiowa AT-145 x8 left side only, air", k, false, true, 30, true, null, new[] { "Kiowa_ATGM1_octo", "", "AGM1_single", "", "" }); return; }
            if (Env("KIOWA_AIHEAVY")) { fuel = 1; foreach (var m in new[] { "Kiowa_AGM_scanner1_quad", "gun_20mm_pod", "ATGM1_quad", "Rocket2_4Pod" }) { var hl = new[] { m, m, "AGM1_single", "AGM1_single", "Kiowa_MMS" }; SpawnAI("Kiowa heavy " + m + " ground", k, true, true, 0, true, null, hl); if (m[0] == 'K') SpawnAI("Kiowa heavy " + m + " air", k, false, true, 30, true, null, hl); } SpawnAI("Kiowa AGM-48 on one end only, air", k, false, true, 30, true, null, new[] { "gun_12.7mm_pod", "Kiowa_AGM_scanner1_quad", "", "AGM1_single", "Kiowa_MMS" }); return; }
            if (Env("KIOWA_AINOBODY")) { var ml = new[] { "Kiowa_AGM_scanner1_quad", "ECMPod1", "IRMS1_single", "IRMS1_single", "Kiowa_MMS" }; SpawnAI("Kiowa NO FACTION ground", k, true, true, 0, true, null, ml, true); SpawnAI("Kiowa NO FACTION air", k, false, true, 0, true, null, ml, true); SpawnAI("Chicane NO FACTION ground", h, true, false, 0, false, null, null, true); SpawnAI("Chicane NO FACTION air", h, false, false, 0, false, null, null, true); SpawnAI("Kiowa mission load, with a pilot, ground", k, true, true, 0, true, null, ml); SpawnAI("Kiowa mission load, with a pilot, air", k, false, true, 0, true, null, ml); aiT0 = Time.time - 30; return; }
            SpawnAI("Kiowa air simple", k, false, false, 30); SpawnAI("Kiowa air", k, false, true, 30); SpawnAI("Kiowa ground", k, true, true); SpawnAI("Kiowa ground simple", k, true, false);
            SpawnAI("Chicane air", h, false, true, 30, false); SpawnAI("Chicane air simple", h, false, false, 30, false); SpawnAI("Chicane ground", h, true, true, 0, false);
            aiT0 = Time.time; return;
        }
        if (lampAc != null && !Lamps()) return;
        if (Time.time - aiT0 < 100 && ai.Any(a => !a.s.dead)) return;
        foreach (var a in ai) sb.AppendLine("\nAI " + (a.s.dead ? "FAILED " : "flew   ") + a.name + ": lowest rotor speed " + a.s.minRpm.ToString("0.00") + ", fastest yaw " + (a.s.maxYaw * 57.3f).ToString("0") + " deg/s, spinning " + a.s.spinTime.ToString("0.0") + " s, most tilt " + a.s.maxTilt.ToString("0") + a.s.log); Finish(0);
    }
}
