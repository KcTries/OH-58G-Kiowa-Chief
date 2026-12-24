// Tries leg poses: work/crew_poses.txt lines "name ankleX(from seat centre) ankleY ankleZ shorten toePitch toeOut" (metres, Unity axes) -> work/crew_<name>.obj + local bone values in work/crew_poses_out.txt
using System.IO; using System.Linq; using System.Text; using UnityEditor; using UnityEngine;
public static class KiowaCrewPose
{
    const string W = @"C:\Users\user\Desktop\KiowaMod\work\";
    static void Obj(string file, Vector3[] v, int[] t) { var c = System.Globalization.CultureInfo.InvariantCulture; var s = new StringBuilder(); foreach (var p in v) s.AppendLine(string.Format(c, "v {0:F5} {1:F5} {2:F5}", p.x, p.y, p.z)); for (int i = 0; i < t.Length; i += 3) s.AppendLine("f " + (t[i] + 1) + " " + (t[i + 1] + 1) + " " + (t[i + 2] + 1)); File.WriteAllText(W + file, s.ToString()); }
    static string Q(Quaternion q) => "(" + string.Join(", ", new[] { q.x, q.y, q.z, q.w }.Select(f => f.ToString("F5") + "f")) + ")";
    public static void Run()
    {
        var o = new StringBuilder(); var go = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab")); go.transform.position = Vector3.zero;
        var p = go.GetComponentsInChildren<Pilot>(true).First(x => x.name == "pilot"); var so = new SerializedObject(p); var an = (Animator)so.FindProperty("animator").objectReferenceValue; var sk = (SkinnedMeshRenderer)so.FindProperty("skinnedMeshRenderer").objectReferenceValue;
        var clip = an.runtimeAnimatorController.animationClips.First(c => c.name.StartsWith("seated")); float cx = p.transform.position.x;
        foreach (var line in File.ReadAllLines(W + "crew_poses.txt").Where(l => l.Trim() != ""))
        {
            var a = line.Split(' '); var f = a.Skip(1).Select(x => float.Parse(x, System.Globalization.CultureInfo.InvariantCulture)).ToArray(); clip.SampleAnimation(an.gameObject, 0f);
            foreach (var s in new[] { "R", "L" })
            {
                float sd = s == "R" ? 1 : -1; Transform T(string n) => sk.bones.First(b => b.name == n + "_" + s); var th = T("thigh"); var sh = T("shin"); var ft = T("foot");
                var toe0 = Vector3.ProjectOnPlane(ft.up, Vector3.right); if (a[0] == "p1") o.AppendLine(s + " foot axes up " + ft.up.ToString("F2") + " fwd " + ft.forward.ToString("F2") + " right " + ft.right.ToString("F2"));
                var rel = ft.rotation; ft.localPosition *= 1f - f[3] / Vector3.Distance(sh.position, ft.position);
                Vector3 H = th.position, A = new Vector3(cx + sd*f[0], f[1], f[2]); float la = Vector3.Distance(H, sh.position), lb = Vector3.Distance(sh.position, ft.position), d = Vector3.Distance(H, A), x = (la*la - lb*lb + d*d)/(2*d), h = Mathf.Sqrt(Mathf.Max(0, la*la - x*x)); var u = (A - H)/d;
                var pole = Vector3.ProjectOnPlane(new Vector3(sd*.15f, 1, 0), u).normalized; var K = H + u*x + pole*h;
                th.rotation = Quaternion.FromToRotation(sh.position - th.position, K - H)*th.rotation; sh.rotation = Quaternion.FromToRotation(ft.position - sh.position, A - sh.position)*sh.rotation;
                var toe = Quaternion.AngleAxis(sd*f[5], Vector3.up)*Quaternion.AngleAxis(-f[4], Vector3.right)*Vector3.forward; var side = Vector3.Cross(Vector3.up, toe).normalized;
                ft.rotation = Quaternion.LookRotation(toe, Vector3.Cross(toe, side))*Quaternion.Inverse(Quaternion.LookRotation(Foot(rel, sd, out var up), up))*rel;
                o.AppendLine(a[0] + " " + s + " reach " + d.ToString("F3") + "/" + (la + lb).ToString("F3") + " knee " + K.ToString("F3") + " ankle " + ft.position.ToString("F3") + " thigh " + Q(th.localRotation) + " shin " + Q(sh.localRotation) + " foot " + Q(ft.localRotation) + " footpos " + ft.localPosition.ToString("F6"));
            }
            var m = new Mesh(); sk.BakeMesh(m, true); var v = m.vertices.Select(q => sk.transform.TransformPoint(q)).ToArray(); Obj("crew_" + a[0] + ".obj", v, m.triangles); o.AppendLine(a[0] + " lowest " + v.Min(q => q.y).ToString("F3") + " foremost " + v.Max(q => q.z).ToString("F3"));
        }
        File.WriteAllText(W + "crew_poses_out.txt", o.ToString()); Object.DestroyImmediate(go);
    }
    // where the boot points and its top, in the seated clip: bone Y runs to the toes; the sole's level comes from the axis nearest to up
    static Vector3 Foot(Quaternion r, float sd, out Vector3 up) { var toe = r*Vector3.up; up = Vector3.ProjectOnPlane(new[] { r*Vector3.forward, r*Vector3.back, r*Vector3.right, r*Vector3.left }.OrderByDescending(x => x.y).First(), toe).normalized; return toe; }
}
