using System; using System.Collections.Generic; using System.Linq; using System.Reflection; using UnityEditor; using UnityEngine; using Object = UnityEngine.Object;
// KIOWA_BREAK=1 : how the parts come off. A table of strengths next to the vanilla helicopters, then parts shot loose in flight and a crash; where each loose part goes, seen from the cabin.
public static partial class KiowaPlay
{
    static object Hf(object o, string n) { for (var t = o.GetType(); t != null; t = t.BaseType) { var f = t.GetField(n, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly); if (f != null) return f.GetValue(o); } return null; }
    static GameObject Vanilla(string n) => (GameObject)typeof(KiowaBuild).GetMethod("FindPlaceholder", BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public).MakeGenericMethod(typeof(GameObject)).Invoke(null, new object[] { n });
    static void Strengths(GameObject pf)
    {
        if (pf == null) { sb.AppendLine("no prefab"); return; } sb.AppendLine("PARTS of " + pf.name);
        foreach (var p in pf.GetComponentsInChildren<AeroPart>(true))
        {
            var ar = Hf(p, "armorProperties"); string A(object o) => o == null ? "-" : string.Join(" ", o.GetType().GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic).Select(f => f.Name + "=" + f.GetValue(o))); var mc = p.GetComponent<MeshCollider>();
            sb.AppendLine("  " + p.name.PadRight(16) + " in " + (p.transform.parent ? p.transform.parent.name : "-").PadRight(16) + " " + p.mass.ToString("0").PadLeft(5) + " kg drag " + p.dragArea.ToString("0.000") + " struct " + Hf(p, "structuralThreshold") + " integ " + Hf(p, "integrityThreshold") + " streaml " + Hf(p, "streamlining") + " crit " + Hf(p, "criticalPart") + " | " + string.Join(", ", Joints(p).Cast<PartJoint>().Select(j => (j.connectedPart ? j.connectedPart.name : "parent") + " " + j.breakForce.ToString("0") + "/" + j.breakTorque.ToString("0") + (j.tensor ? " tensor " + j.tensor.name : "") + " it" + j.solverIterations)) + " | " + A(ar) + " | impact " + A(Hf(p, "impactDamage")) + " | falls apart " + ((Array)Hf(p, "disintegrateObjects"))?.Length + " fx " + ((Array)Hf(p, "disintegrationEffects"))?.Length + " hull " + (mc && mc.sharedMesh ? mc.sharedMesh.bounds.size.ToString("F2") : "-"));
        }
    }
    static void BreakTest()
    {
        Assets(); Level(); Mods(); Physics.gravity = new Vector3(0, -9.81f, 0); Physics.defaultMaxAngularSpeed = 14; Physics.simulationMode = SimulationMode.Script; const float dt = 1f / 60;
        var pf = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab"); foreach (var g in new[] { pf, Vanilla("AttackHelo1"), Vanilla("UtilityHelo1") }) try { Strengths(g); } catch (Exception e) { sb.AppendLine("strengths " + e); }
        void Run(string name, GameObject what, Vector3 speed, float height, string[] shoot, float secs, bool lift, bool pushed = false)
        {
            if (what == null) return; float by = Base.y; Base.y += height; int before = cases.Count; keepLayers = true; try { Spawn(name, what, false, false, false); } catch (Exception e) { sb.AppendLine(name + " spawn " + e.Message); } Base.y = by; if (cases.Count == before) return; var cs = cases[before];
            foreach (var m in cs.root.GetComponentsInChildren<MonoBehaviour>(true)) m.enabled = false; var P = cs.ac.partLookup.Where(p => p != null).ToList(); var R = cs.ac.rb; foreach (var b in cs.bodies) if (b != null) { b.isKinematic = false; b.linearVelocity = speed; b.angularVelocity = Vector3.zero; }
            foreach (var p in P) foreach (var m in p.GetComponentsInChildren<MonoBehaviour>(true)) m.enabled = false;
            var pos0 = P.ToDictionary(p => p, p => R.transform.InverseTransformPoint(p.transform.position)); var rot0 = P.ToDictionary(p => p, p => Quaternion.Inverse(R.transform.rotation) * p.transform.rotation); float M = cs.bodies.Where(b => b != null).Sum(b => b.mass); float hit = -1; var freed = new Dictionary<UnitPart, int>();
            if (shoot != null) foreach (var s in shoot) foreach (var j in Joints((AeroPart)P.First(p => p.name == s))) { var u = (Joint)HarmonyField(j, "joint"); if (u != null) { u.breakForce = 0; u.breakTorque = 0; } }
            sb.AppendLine("== " + name);
            for (int i = 0; i <= secs / dt; i++)
            {
                foreach (var p in P) if (p != null && p.rb != null) { var v = p.rb.linearVelocity; p.rb.AddForce(-.5f * 1.225f * ((AeroPart)p).dragArea * v.magnitude * v); }
                if (lift) { R.AddForce(M * 9.81f * Vector3.up); foreach (var b in cs.bodies) if (b != null) { } var t = Vector3.Cross(R.transform.up, Vector3.up); R.AddTorque(30000 * t - 12000 * R.angularVelocity); }
                Physics.Simulate(dt);
                foreach (var p in P) if (p != null && p.GetComponent("LooseCowling") is Component lc) { freed.TryGetValue(p, out var at); if (at == 0) freed[p] = at = i; if (i - at >= 21 && (i - at - 21) % 6 == 0) Call(lc, "Restore"); }      // the clock stands still while the test runs, so its timer is worked by hand
                if (hit < 0 && !lift && (R.linearVelocity - speed).magnitude > 15) hit = i * dt;
                if (i == 6 || i == 15 || i == 30 || i == 60 || i == 120 || i == (int)(secs / dt))
                {
                    var on = new HashSet<Rigidbody> { R }; for (int k = 0; k < 30; k++) foreach (var p in P) if (p != null && p.rb) foreach (var j in p.GetComponents<Joint>()) if (j.connectedBody != null && (on.Contains(p.rb) || on.Contains(j.connectedBody))) { on.Add(p.rb); on.Add(j.connectedBody); }
                    var gone = P.Where(p => p != null && p.rb && !on.Contains(p.rb)).ToList(); var cols = P.Where(p => p != null).Select(p => p.GetComponent<Collider>()).Where(c => c != null && c.enabled).ToList();
                    string Touch(UnitPart p) { var c = p.GetComponent<Collider>(); if (c == null) return ""; Physics.SyncTransforms(); var l = new List<string>(); foreach (var o in cols) if (o != c && Physics.ComputePenetration(c, c.transform.position, c.transform.rotation, o, o.transform.position, o.transform.rotation, out _, out var d) && d > .005f) l.Add(o.name + " " + (d * 100).ToString("0") + "cm"); return l.Count > 0 ? " INSIDE " + string.Join("+", l) : ""; }
                    sb.AppendLine("  " + (i * dt).ToString("0.00") + "s loose: " + string.Join(", ", gone.Select(p => p.name + " moved " + (R.transform.InverseTransformPoint(p.transform.position) - pos0[p]).magnitude.ToString("0.00") + "m turned " + Quaternion.Angle(rot0[p], Quaternion.Inverse(R.transform.rotation) * p.transform.rotation).ToString("0") + "deg" + Touch(p))));
                }
            }
            foreach (var p in P) if (p != null && p.GetComponent("LooseCowling") is Component lc) { int n = ((System.Collections.IList)HarmonyField(lc, "passing")).Count; sb.AppendLine("  " + p.name + " thrown" + (n == 0 ? ", solid again to all" : ", STILL PASSES " + n + " hulls")); }
            sb.AppendLine("  still joined: " + string.Join(" ", P.Where(p => p != null && p.rb && p.GetComponent<Joint>() != null).Select(p => p.name + ">" + string.Join("+", p.GetComponents<Joint>().Select(j => j.connectedBody ? j.connectedBody.name : "-")))));
            foreach (var t in cs.all) if (t != null) Object.DestroyImmediate(t.gameObject); cases.Remove(cs);
        }
        try
        {
            var fwd = new Vector3(0, 0, 45); foreach (var s in new[] { "cowl_F", "cowl_A", "engine", "fuselage_aft" }) Run("shot loose in level flight: " + s, pf, fwd, 300, new[] { s }, 2, true);
            Run("shot loose hovering: cowl_F + cowl_A", pf, Vector3.zero, 300, new[] { "cowl_F", "cowl_A" }, 2, true); Run("shot loose falling: cowl_F + cowl_A", pf, new Vector3(0, -20, 20), 300, new[] { "cowl_F", "cowl_A" }, 2, false);
            foreach (var g in new[] { pf, Vanilla("AttackHelo1"), Vanilla("UtilityHelo1") }) foreach (var v in g == pf ? new[] { new Vector3(0, -4, 5), new Vector3(0, -8, 5), new Vector3(0, -12, 5), new Vector3(0, -20, 5), new Vector3(3, -20, 5), new Vector3(-6, -22, 12), new Vector3(0, -15, 50), new Vector3(8, -25, 40), new Vector3(0, -45, 30) } : new[] { new Vector3(0, -20, 5), new Vector3(0, -15, 50), new Vector3(0, -45, 30) }) Run("crash " + (g ? g.name : "?") + " " + v, g, v, 8, null, 4, false);
        }
        catch (Exception e) { sb.AppendLine("BREAK TEST " + e); }
        Finish(0);
    }
}
