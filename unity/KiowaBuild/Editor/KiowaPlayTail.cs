using System; using System.Collections.Generic; using System.Linq; using System.Reflection; using UnityEditor; using UnityEngine; using Object = UnityEngine.Object;
// KIOWA_TAIL=1 : hard pedal, full one way, full the other way, centred, in a hover. Joints made by the game's own SetComplexPhysics; the tail rotor's push follows DuctedFan, the pedals HeloControlsFilter.
public static partial class KiowaPlay
{
    static AeroPart Ap(GameObject pf, string n) => pf.GetComponentsInChildren<AeroPart>(true).First(p => p.name == n);
    static Array Joints(AeroPart p) => (Array)HarmonyField(p, "joints");
    static void TailTest()
    {
        Assets(); Level(); Mods(); Physics.gravity = new Vector3(0, -9.81f, 0); Physics.defaultMaxAngularSpeed = 14; Physics.simulationMode = SimulationMode.Script; Base.y += 300;
        var pf = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab"); var names = new[] { "tail_F", "tail_R", "tailrotor", "fin" }; string root = pf.name, aft = Ap(pf, "tail_F").transform.parent.name;
        var keep = names.ToDictionary(n => n, n => Joints(Ap(pf, n)));
        void Run(string name, Action change, float room, float push = 1, string shoot = null)
        {
            foreach (var n in names) { var a = keep[n]; var c = Array.CreateInstance(a.GetType().GetElementType(), a.Length); for (int i = 0; i < a.Length; i++) c.SetValue(typeof(object).GetMethod("MemberwiseClone", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(a.GetValue(i), null), i); Set(Ap(pf, n), "joints", c); }
            change?.Invoke(); int before = cases.Count; Spawn(name, pf, true, true, false); if (cases.Count == before) return; var cs = cases[before]; foreach (var m in cs.root.GetComponentsInChildren<MonoBehaviour>(true)) m.enabled = false;
            var P = cs.ac.partLookup.Where(p => p != null).GroupBy(p => p.name).ToDictionary(g => g.Key, g => (AeroPart)g.First()); var R = cs.ac.rb; var hub = P["rotorhub"].rb; var tr = P["tailrotor"].rb; var tv = (Transform)HarmonyField(cs.ac.GetComponentInChildren<DuctedFan>(true) ?? tr.GetComponentInChildren<DuctedFan>(true), "thrustVector");
            foreach (var b in cs.bodies) if (b != null) { b.isKinematic = false; b.linearDamping = 0; b.linearVelocity = Vector3.zero; b.angularVelocity = Vector3.zero; } if (room > 0) foreach (var n in names) P[n].rb.maxAngularVelocity = room; float M = cs.bodies.Where(b => b != null).Sum(b => b.mass);
            var pairs = new[] { ("tail_F", aft), ("tail_R", "tail_F"), ("tailrotor", "tail_R"), ("fin", "tail_R"), ("tailrotor", root) }; var r0 = pairs.Select(q => Quaternion.Inverse(P[q.Item2].transform.rotation) * P[q.Item1].transform.rotation).ToArray(); var p0 = pairs.Select(q => P[q.Item2].transform.InverseTransformPoint(P[q.Item1].transform.position)).ToArray();
            var ang = new float[5]; var off = new float[5]; var rest = new float[5]; float prev = 0, comp = 0, dt = 1f / 60, spin = 0, topF = 0, spinTail = 0; Vector3 at = R.position; const float Q = 5500, coef = -4000, arm = 6.5f; float maxT = Mathf.Pow(2.4f * 2.14f * 4e10f, .33333f); var jf = new Dictionary<string, float>();
            for (int i = 0; i < 60 * 8; i++)
            {
                float t = i * dt, raw = t < 2 ? 0 : t < 4 ? 1 : t < 6 ? -1 : 0; var w = R.transform.InverseTransformDirection(R.angularVelocity); float e = w.y - raw, a = (e - prev) / dt; prev = e; comp = Mathf.Clamp(comp - (e * 2 + a * .6f) * dt, -1, 1); float yaw = Mathf.Clamp(-e * .7f + comp, -1, 1);
                float T = Q / arm + yaw * coef; T = Mathf.Sign(T) * Mathf.Min(Mathf.Abs(T), maxT) * push; tr.AddForceAtPosition(tv.forward * T, tv.position); topF = Mathf.Max(topF, Mathf.Abs(T));
                // the engine's twist that the tail rotor balances, the main rotor's lift, and a stick that keeps her level and in place
                float s = Mathf.Sign(Vector3.Dot(Vector3.Cross(tv.position - R.position, tv.forward), R.transform.up)); hub.AddTorque(-s * Q * R.transform.up); var up = R.transform.up; hub.AddForce(M * 9.81f * Vector3.up - M * 2 * R.linearVelocity - tv.forward * T * 0); var tilt = Vector3.Cross(up, Vector3.up); hub.AddTorque(30000 * tilt - 12000 * (R.angularVelocity - Vector3.Project(R.angularVelocity, up)));
                Physics.Simulate(dt); spin = Mathf.Max(spin, Mathf.Abs(w.y)); spinTail = Mathf.Max(spinTail, P["tail_R"].rb.angularVelocity.magnitude);
                foreach (var n in names) foreach (var j in P[n].GetComponents<UnityEngine.Joint>()) if (j.connectedBody != null) { var k = n + ">" + j.connectedBody.name; jf.TryGetValue(k, out var m); jf[k] = Mathf.Max(m, j.currentTorque.magnitude / j.breakTorque, j.currentForce.magnitude / j.breakForce); }
                for (int k = 0; k < 5; k++) { var A = P[pairs[k].Item2].transform; var B = P[pairs[k].Item1].transform; float g = Quaternion.Angle(r0[k], Quaternion.Inverse(A.rotation) * B.rotation), o = (A.InverseTransformPoint(B.position) - p0[k]).magnitude * 1000; if (t > 1 && t < 2) rest[k] = Mathf.Max(rest[k], g); if (t >= 2) { ang[k] = Mathf.Max(ang[k], g); off[k] = Mathf.Max(off[k], o); } }
            }
            sb.AppendLine("TAIL " + name.PadRight(34) + string.Join(" | ", pairs.Select((q, k) => (k == 4 ? "tip vs cabin " : q.Item1 + "/" + q.Item2 + " ") + ang[k].ToString("0.0") + "deg " + off[k].ToString("0") + "mm")) + " | hover " + rest[4].ToString("0.0") + "deg | yaw rate " + (spin * 57.3f).ToString("0") + " deg/s push " + topF.ToString("0") + " N | joint load " + string.Join(" ", jf.Select(x => x.Key + " " + (x.Value * 100).ToString("0") + "%")) + " lost " + names.Count(n => P[n].GetComponent<UnityEngine.Joint>() == null));
            // shoot a section off: everything behind it must leave with it, everything in front must stay
            if (shoot != null)
            {
                foreach (var b in cs.bodies) if (b != null) { b.linearVelocity = Vector3.zero; b.angularVelocity = Vector3.zero; } foreach (var j in Joints(P[shoot])) { var u = (UnityEngine.Joint)HarmonyField(j, "joint"); if (u != null) { u.breakForce = 0; u.breakTorque = 0; } }
                for (int i = 0; i < 30; i++) { hub.AddForce(M * 9.81f * Vector3.up); P[shoot].rb.AddForce(Vector3.down * 2000); Physics.Simulate(dt); }
                var on = new HashSet<Rigidbody> { R }; for (int i = 0; i < 30; i++) foreach (var b in cs.bodies) if (b != null) foreach (var j in b.GetComponents<UnityEngine.Joint>()) if (j.connectedBody != null && (on.Contains(b) || on.Contains(j.connectedBody))) { on.Add(b); on.Add(j.connectedBody); }
                sb.AppendLine("SHOT " + shoot + ": gone " + string.Join(" ", cs.bodies.Where(b => b != null && !on.Contains(b)).Select(b => b.name)) + " | still on " + string.Join(" ", cs.bodies.Where(b => b != null && on.Contains(b)).Select(b => b.name)));
            }
            foreach (var t in cs.all) if (t != null) Object.DestroyImmediate(t.gameObject); cases.Remove(cs);
        }
        try
        {
            Action one = () => { foreach (var n in names) { var a = Joints(Ap(pf, n)); var c = Array.CreateInstance(a.GetType().GetElementType(), 1); c.SetValue(a.GetValue(0), 0); Set(Ap(pf, n), "joints", c); } };
            Run("one joint each (was)", one, 0); Run("now", null, 0); Run("now, double push", null, 0, 2); foreach (var n in new[] { "fuselage_aft", "tail_F", "tail_R", "tailrotor", "fin" }) Run("now", null, 0, 1, n);
        }
        catch (Exception e) { sb.AppendLine("TAIL TEST " + e); }
        foreach (var n in names) Set(Ap(pf, n), "joints", keep[n]); Finish(0);
    }
}
