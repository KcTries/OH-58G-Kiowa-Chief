using System.Collections.Generic; using System.IO; using System.Linq; using System.Text; using UnityEditor; using UnityEngine; using Object = UnityEngine.Object;
// Does a store, or anything else outside, come closer than the main camera's near plane (0.2 m) anywhere the pilot's head can go? -> work/unity_podnear.txt
public static class KiowaPodNear
{
    public static void Run()
    {
        var sb = new StringBuilder(); var rnd = new System.Random(3);
        try
        {
            var go = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab")); var ac = go.GetComponent<Aircraft>(); var eye = (Transform)new SerializedObject(ac).FindProperty("cockpitViewPoint").objectReferenceValue; var sets = ac.weaponManager.hardpointSets;
            List<Vector3> Points(IEnumerable<Renderer> rs) { var l = new List<Vector3>(); foreach (var r in rs) { var mf = r.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null) continue; var v = mf.sharedMesh.vertices.Select(q => go.transform.InverseTransformPoint(r.transform.TransformPoint(q))).ToArray(); var t = mf.sharedMesh.triangles; for (int i = 0; i < t.Length; i += 3) { var a = v[t[i]]; var b = v[t[i + 1]]; var c = v[t[i + 2]]; int n = Mathf.Clamp(Mathf.CeilToInt(Mathf.Max((a - b).magnitude, (b - c).magnitude, (c - a).magnitude) / .06f), 1, 20); for (int x = 0; x <= n; x++) for (int y = 0; y <= n - x; y++) l.Add(a + (b - a) * x / n + (c - a) * y / n); } } return l; }
            void Say(string name, List<Vector3> pts)
            {
                var e0 = go.transform.InverseTransformPoint(eye.position); float d0 = pts.Min(p => (p - e0).magnitude); string o = "";
                foreach (var (who, fov) in new[] { ("mouse, normal view", 0f), ("mouse, widest", 1f), ("head tracker, normal", 2f), ("head tracker, widest", 3f) })
                {
                    float f = fov % 2 == 0 ? 70 : 100; bool ir = fov >= 2; int hits = 0, total = 0; float deepest = 0; string where = "";
                    for (int k = 0; k < 1500; k++)
                    {
                        float R(float a, float b) => a + (b - a) * (float)rnd.NextDouble(); float yaw = R(-165, 165), pitch = R(-10, 65), sh = Mathf.Lerp(0, .2f, Mathf.Abs(yaw * .015f) - .5f) * Mathf.Sign(yaw), up = R(0, .15f); var off = ir ? new Vector3(Mathf.Clamp(R(-.15f, .15f) + sh, -.25f, .25f), R(-.15f, .15f), R(-.1f, .45f)) : new Vector3(sh, up, up * .5f); off += new Vector3(R(-1, 1), R(-1, 1), R(-1, 1)).normalized * R(0, .075f);
                        var pos = e0 + off; var inv = Quaternion.Inverse(Quaternion.Euler(pitch, yaw, 0)); float ty = Mathf.Tan(f * .5f * Mathf.Deg2Rad), tx = ty * 16 / 9; int cut = 0;
                        foreach (var p in pts) { var d = p - pos; if (d.sqrMagnitude > .4f) continue; var q = inv * d; if (q.z > .01f && q.z < .2f && Mathf.Abs(q.x) < q.z * tx && Mathf.Abs(q.y) < q.z * ty) { cut++; if (.2f - q.z > deepest) { deepest = .2f - q.z; where = "yaw " + yaw.ToString("0") + " pitch " + pitch.ToString("0") + " head " + pos.ToString("F2") + " point " + p.ToString("F2"); } } }
                        total++; if (cut > 0) hits++;
                    }
                    if (hits > 0) o += " | " + who + ": cut in " + (100f * hits / total).ToString("0.0") + "% of poses, " + where;
                }
                sb.AppendLine((o == "" ? "ok   " : "BAD  ") + name.PadRight(34) + " closest to the eye " + d0.ToString("0.00") + " m" + o);
            }
            foreach (int bs in new[] { 1, 0, 3, 2 }) foreach (var m in sets[bs].weaponOptions.Where(x => x != null)) { var hp = sets[bs].hardpoints[0]; var s = Object.Instantiate(m.prefab, hp.transform); var seat = hp.transform.Find("seat_" + m.jsonKey); if (seat != null) s.transform.localPosition = seat.localPosition; Say((bs % 2 == 1 ? "right " : "left ") + m.name.Replace("_PLACEHOLDER", ""), Points(s.GetComponentsInChildren<Renderer>().Where(r => r is MeshRenderer && r.gameObject.layer != 14 && r.gameObject.layer != 3))); if (m.name.Contains("20mm")) { var P = Points(s.GetComponentsInChildren<MeshRenderer>()); var b = new Bounds(P[0], Vector3.zero); foreach (var p in P) b.Encapsulate(p); sb.AppendLine("     box " + b.min.ToString("F2") + " .. " + b.max.ToString("F2")); } Object.DestroyImmediate(s); }
            foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true).Where(r => r.gameObject.layer != 3 && r.gameObject.layer != 14)) { var p = Points(new[] { r }); if (p.Count > 0 && p.Min(x => (x - go.transform.InverseTransformPoint(eye.position)).magnitude) < 1.2f) Say("airframe " + r.name + " layer " + r.gameObject.layer, p); }
        }
        catch (System.Exception e) { sb.AppendLine("FAILED " + e); }
        File.WriteAllText(@"C:\Users\user\Desktop\KiowaMod\work\unity_podnear.txt", sb.ToString());
    }
}
