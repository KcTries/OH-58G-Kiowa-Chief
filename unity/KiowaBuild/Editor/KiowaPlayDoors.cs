using System.Linq; using UnityEditor; using Object = UnityEngine.Object; using Joint = UnityEngine.Joint; using UnityEngine;
// KIOWA_DOORS=1 : bail-out in a hover: where do the let-go doors go? With the sideways push of the tail rotor (newton, + = to the right), and with a push outward on the doors (m/s).
public static partial class KiowaPlay
{
    static void DoorTest()
    {
        Assets(); Level(); Mods(); Physics.gravity = new Vector3(0, -9.81f, 0); Physics.defaultMaxAngularSpeed = 14; Physics.simulationMode = SimulationMode.Script; Base.y += 300; var pf = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab");
        foreach (var (side, kick) in new[] { (0f, 0f), (900f, 0f), (900f, 2f), (900f, 3f), (900f, 4f), (3000f, 4f) })
        {
            int n = cases.Count; Spawn("doors", pf, false, true, false); var c = cases[n]; foreach (var m in c.root.GetComponentsInChildren<MonoBehaviour>(true)) m.enabled = false; var R = c.ac.rb; var hub = c.ac.partLookup.First(p => p != null && p.name == "rotorhub").rb; foreach (var b in c.bodies) if (b != null) { b.isKinematic = false; b.linearVelocity = b.angularVelocity = Vector3.zero; }
            var doors = c.ac.partLookup.Where(p => p != null && p.name.StartsWith("door_part")).Cast<AeroPart>().ToArray(); foreach (var d in doors) { d.BreakAllJoints(); d.rb.linearVelocity = R.linearVelocity + R.transform.right * (d.name.EndsWith("R") ? kick : -kick); } Physics.SyncTransforms(); float M = c.bodies.Where(b => b != null && !doors.Any(d => d.rb == b)).Sum(b => b.mass); string line = "";
            for (int i = 0; i <= 240; i++) { if (i % 30 == 0) line += " " + (i / 60f).ToString("0.0") + "s " + string.Join(" ", doors.Select(d => d.name.Last() + R.transform.InverseTransformPoint(d.rb.worldCenterOfMass).ToString("F1"))); hub.AddForce(M * 9.81f * Vector3.up); hub.AddForce(R.transform.right * side); hub.AddTorque(30000 * Vector3.Cross(R.transform.up, Vector3.up) - 12000 * R.angularVelocity); Physics.Simulate(1f / 60); if (i == 0) foreach (var d in doors) foreach (var j in d.GetComponents<Joint>()) Object.DestroyImmediate(j); }
            sb.AppendLine("DOORS side push " + side + " N, kick " + kick + " m/s:" + line); foreach (var t in c.all) if (t != null) Object.DestroyImmediate(t.gameObject); cases.Remove(c);
        }
        Finish(0);
    }
}
