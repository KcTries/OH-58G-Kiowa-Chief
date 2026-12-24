using System.IO; using System.Linq; using UnityEditor; using UnityEngine; using Object = UnityEngine.Object;
// KIOWA_CREW=1 (with KIOWA_MODS=OH58D_Kiowa): the crew's legs under the game's animator and the plugin, alive and dead, and the tail rotor below and above its blur speed. Pictures work/play_*.png
public static partial class KiowaPlay
{
    static int cf, lastFrame = -1; static Camera eye;
    static void CrewLook(string when, Case c)
    {
        foreach (var p in c.ac.pilots)
        {
            var sk = (SkinnedMeshRenderer)HarmonyField(p, "skinnedMeshRenderer"); var m = new Mesh(); sk.BakeMesh(m, true); var v = m.vertices.Select(q => c.root.InverseTransformPoint(sk.transform.TransformPoint(q))).ToArray(); float low = v.Min(q => q.y);
            sb.AppendLine((low > -.63f ? "ok   " : "BAD  ") + when + " " + p.name + ": lowest point " + low.ToString("F3") + " (floor -0.630, belly about -0.76), foremost " + v.Max(q => q.z).ToString("F2") + ", highest " + v.Max(q => q.y).ToString("F2") + ", animator " + string.Join("/", ((Animator)HarmonyField(p, "animator")).GetCurrentAnimatorClipInfo(0).Select(i => i.clip.name)) + " t " + ((Animator)HarmonyField(p, "animator")).GetCurrentAnimatorStateInfo(0).normalizedTime.ToString("F1") + " state " + ((Animator)HarmonyField(p, "animator")).GetInteger("PilotState") + " on " + ((Animator)HarmonyField(p, "animator")).isActiveAndEnabled + " frame " + Time.frameCount + " time " + Time.time.ToString("F2") + ", plugin part " + (p.GetComponents<MonoBehaviour>().Any(b => b.GetType().Name == "CrewLegs" && b.enabled) ? "on" : "OFF"));
        }
    }
    static void Snap(string name, Case c, Vector3 from, Vector3 to, float fov)
    {
        if (eye == null) { eye = new GameObject("eye").AddComponent<Camera>(); eye.enabled = false; eye.clearFlags = CameraClearFlags.SolidColor; eye.backgroundColor = new Color(.55f, .63f, .72f); eye.nearClipPlane = .1f; eye.farClipPlane = 60; var s = new GameObject("sun").AddComponent<Light>(); s.type = LightType.Directional; s.intensity = 1.3f; s.transform.eulerAngles = new Vector3(35, 150, 0); RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(.5f, .53f, .57f); }
        eye.fieldOfView = fov; eye.transform.position = c.root.TransformPoint(from); eye.transform.LookAt(c.root.TransformPoint(to)); var rt = new RenderTexture(1100, 750, 24, RenderTextureFormat.ARGB32); eye.targetTexture = rt; eye.Render(); RenderTexture.active = rt; var t = new Texture2D(1100, 750, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 1100, 750), 0, 0); t.Apply(); File.WriteAllBytes(@"C:\Users\user\Desktop\KiowaMod\work\play_" + name + ".png", t.EncodeToPNG()); RenderTexture.active = null; eye.targetTexture = null;
    }
    static void TailLook(string when, Case c)
    {
        var f = c.all.Where(t => t != null).Select(t => t.GetComponent<DuctedFan>()).First(x => x != null); var mf = (MeshFilter)HarmonyField(f, "meshFilter"); var hub = c.all.First(t => t != null && t.name == "tailRotorHub").GetComponent<MeshRenderer>(); bool blur = mf.sharedMesh.name.StartsWith("tailRotorBlades_blur"); bool seen = hub.enabled && hub.gameObject.activeInHierarchy && hub.GetComponent<MeshFilter>().sharedMesh != null;
        sb.AppendLine((seen && blur == when.Contains("fast") ? "ok   " : "BAD  ") + "tail rotor " + when + " " + f.GetRPM().ToString("0") + " rpm: draws " + mf.sharedMesh.name + " with " + mf.GetComponent<MeshRenderer>().sharedMaterial.name + "; hub " + (seen ? "shown" : "GONE") + ", " + hub.GetComponent<MeshFilter>().sharedMesh.triangles.Length / 3 + " tris, " + hub.sharedMaterial.name + ", centre " + c.root.InverseTransformPoint(hub.bounds.center).ToString("F2"));
    }
    static void CrewTest()
    {
        if (cf == 0) { Assets(); Level(); Mods(); Application.targetFrameRate = 60; Physics.gravity = Vector3.zero; Spawn("crew", AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab"), false, true, false); }
        if (Time.frameCount == lastFrame) return; lastFrame = Time.frameCount; cf++; var c = cases[0]; foreach (var b in c.bodies) if (b != null) b.isKinematic = true; var fan = c.all.Where(t => t != null).Select(t => t.GetComponent<DuctedFan>()).First(x => x != null); c.ac.displayDetail = 3f; Set(fan, "rpm", cf < 60 ? 300f : 2400f);
        foreach (var p in c.ac.pilots) { ((SkinnedMeshRenderer)HarmonyField(p, "skinnedMeshRenderer")).enabled = true; ((Animator)HarmonyField(p, "animator")).cullingMode = AnimatorCullingMode.AlwaysAnimate; }
        if (cf == 40) { CrewLook("alive", c); TailLook("slow", c); Snap("belly", c, new Vector3(2.4f, -1.5f, 4.6f), new Vector3(.1f, -.45f, 1.9f), 40); Snap("tail_slow", c, new Vector3(-2.2f, 1.2f, -8.2f), new Vector3(-.2f, .72f, -6.45f), 38); Snap("cabin", c, new Vector3(3.4f, .15f, 3.2f), new Vector3(.2f, -.2f, 1.7f), 38); }
        if (cf == 90) { Call(fan, "Animate"); TailLook("fast", c); Snap("tail_fast", c, new Vector3(-2.2f, 1.2f, -8.2f), new Vector3(-.2f, .72f, -6.45f), 38); foreach (var p in c.ac.pilots) { var a = (Animator)HarmonyField(p, "animator"); a.SetLayerWeight(1, 0f); a.SetInteger("PilotState", 6); } }
        if (cf == 190) { CrewLook("dead", c); foreach (var l in c.ac.pilots.SelectMany(p => p.GetComponents<MonoBehaviour>().Where(b => b.GetType().Name == "CrewLegs"))) l.enabled = false; }
        if (cf == 200) { CrewLook("plugin off (must be BAD)", c); Finish(0); }
    }
}
