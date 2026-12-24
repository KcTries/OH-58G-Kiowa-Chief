// The crew in the game's own seated pose, measured against the airframe: work/crew.txt + work/crew_*.obj (root frame, Unity axes)
using System.Collections.Generic; using System.IO; using System.Linq; using System.Text; using UnityEditor; using UnityEngine;
public static class KiowaCrew
{
    const string W = @"C:\Users\user\Desktop\KiowaMod\work\";
    static void Obj(string file, Mesh m, Matrix4x4 M) { var c = System.Globalization.CultureInfo.InvariantCulture; var s = new StringBuilder(); foreach (var v in m.vertices) { var p = M.MultiplyPoint3x4(v); s.AppendLine(string.Format(c, "v {0:F5} {1:F5} {2:F5}", p.x, p.y, p.z)); } var t = m.triangles; for (int i = 0; i < t.Length; i += 3) s.AppendLine("f " + (t[i] + 1) + " " + (t[i + 1] + 1) + " " + (t[i + 2] + 1)); File.WriteAllText(W + file, s.ToString()); }
    public static void Run()
    {
        var o = new StringBuilder(); var prefab = AssetDatabase.FindAssets("t:Prefab", new[] { "Assets/Blueprinter/Mods/OH58D_Kiowa" }).Select(AssetDatabase.GUIDToAssetPath).Select(p => AssetDatabase.LoadAssetAtPath<GameObject>(p)).First(g => g.GetComponent<Aircraft>() != null);
        var go = Object.Instantiate(prefab); var root = go.transform; root.position = Vector3.zero; root.rotation = Quaternion.identity; o.AppendLine(prefab.name);
        foreach (var p in go.GetComponentsInChildren<Pilot>(true))
        {
            var so = new SerializedObject(p); var an = (Animator)so.FindProperty("animator").objectReferenceValue; var sk = (SkinnedMeshRenderer)so.FindProperty("skinnedMeshRenderer").objectReferenceValue;
            o.AppendLine("PILOT " + p.name + " at " + p.transform.position.ToString("F3") + " animator " + (an ? an.name + " ctl " + (an.runtimeAnimatorController ? an.runtimeAnimatorController.name : "none") + " avatar " + (an.avatar ? an.avatar.name + " human " + an.avatar.isHuman : "none") + " cull " + an.cullingMode + " mode " + an.updateMode : "none") + " mesh " + (sk.sharedMesh ? sk.sharedMesh.name + " v" + sk.sharedMesh.vertexCount : "none") + " offscreen " + sk.updateWhenOffscreen + " layer " + sk.gameObject.layer);
            var clip = an.runtimeAnimatorController.animationClips.First(c => c.name.StartsWith("seated")); o.AppendLine("clip " + clip.name + " len " + clip.length + " loop " + clip.isLooping + " legacy " + clip.legacy);
            foreach (var t in new[] { 0f, clip.length*.5f, clip.length })
            {
                clip.SampleAnimation(an.gameObject, t); var m = new Mesh(); sk.BakeMesh(m, true); var M = sk.transform.localToWorldMatrix; var v = m.vertices.Select(x => M.MultiplyPoint3x4(x)).ToArray();
                o.AppendLine("t " + t.ToString("F2") + " min " + new Vector3(v.Min(x => x.x), v.Min(x => x.y), v.Min(x => x.z)).ToString("F3") + " max " + new Vector3(v.Max(x => x.x), v.Max(x => x.y), v.Max(x => x.z)).ToString("F3") + " below floor(-0.63) " + v.Count(x => x.y < -.63f));
                if (t == 0f) Obj("crew_" + p.name + ".obj", m, M);
            }
            clip.SampleAnimation(an.gameObject, 0f);
            foreach (var b in sk.bones) o.AppendLine("  " + AnimationUtility.CalculateTransformPath(b, an.transform) + " pos " + b.position.ToString("F3") + " lrot " + b.localEulerAngles.ToString("F1") + " lpos " + b.localPosition.ToString("F3") + " lscl " + b.localScale.ToString("F2"));
        }
        File.WriteAllText(W + "crew.txt", o.ToString()); Object.DestroyImmediate(go);
    }
}
