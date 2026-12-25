using System.Collections.Generic; using System.IO; using System.Linq; using System.Text; using UnityEditor; using UnityEngine;
// The colours stored in the distance models, vanilla against ours -> work/unity_lodlook.txt
public static class KiowaLodLook
{
    // the same check on the finished package, as the game will load it -> work/unity_lodpacked.txt
    public static void Packed()
    {
        var sb = new StringBuilder(); int ok = 0, bad = 0; var b = AssetBundle.LoadFromFile(Directory.GetFiles(@"C:\Users\user\Desktop\KiowaMod\build", "*.nobp").Single());
        foreach (var g in b.LoadAllAssets<GameObject>()) foreach (var lg in g.GetComponentsInChildren<LODGroup>(true)) { var l = lg.GetLODs(); for (int k = 1; k < l.Length; k++) foreach (var r in l[k].renderers) { if (r == null || r.name.StartsWith("canopy")) continue; var c = r.GetComponent<MeshFilter>().sharedMesh.colors32; if (c.Length > 0 && c.All(x => x.r < 64 && x.g < 64 && x.b < 64)) ok++; else { bad++; sb.AppendLine("BAD  " + g.name + "/" + r.name + " colours " + c.Length); } } }
        sb.AppendLine((bad == 0 && ok > 0 ? "ok   " : "BAD  ") + "packed distance shells with a dark colour " + ok + ", without " + bad); b.Unload(true); File.WriteAllText(@"C:\Users\user\Desktop\KiowaMod\work\unity_lodpacked.txt", sb.ToString());
    }
    public static void Run()
    {
        var sb = new StringBuilder(); var done = new HashSet<Mesh>();
        void Say(string who, GameObject g)
        {
            foreach (var lg in g.GetComponentsInChildren<LODGroup>(true)) { var l = lg.GetLODs(); for (int k = 1; k < l.Length; k++) foreach (var r in l[k].renderers) { if (r == null) continue; var m = r.GetComponent<MeshFilter>()?.sharedMesh; if (m == null || !done.Add(m)) continue; var c = m.colors32; var top = c.GroupBy(x => (x.r, x.g, x.b, x.a)).OrderByDescending(x => x.Count()).Take(4).Select(x => x.Key + "x" + x.Count()); sb.AppendLine(who.PadRight(16) + r.name.PadRight(22) + " mat " + (r.sharedMaterial ? r.sharedMaterial.name : "-").PadRight(8) + " verts " + m.vertexCount + " colours " + c.Length + " " + string.Join(" ", top) + " uv " + m.uv.Length + (m.uv.Length > 0 ? " " + m.uv[0].ToString("F3") : "") + " uv2 " + m.uv2.Length + " readable " + m.isReadable); } }
        }
        foreach (var n in new[] { "AttackHelo1", "UtilityHelo1", "COIN", "trainer", "Fighter1", "Multirole1", "QuadVTOL1" }) foreach (var id in AssetDatabase.FindAssets(n + "_PLACEHOLDER t:Prefab")) { var p = AssetDatabase.GUIDToAssetPath(id); if (Path.GetFileNameWithoutExtension(p) == n + "_PLACEHOLDER") Say(n, AssetDatabase.LoadAssetAtPath<GameObject>(p)); }
        Say("KIOWA", AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab")); foreach (var h in new[] { "MMS", "MMR", "MMJ" }) Say("KIOWA " + h, AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/Kiowa_" + h + ".prefab"));
        // every shell in the game's LOD material needs its colour
        int bare = 0, painted = 0; foreach (var n in new[] { "OH58D_Kiowa", "Kiowa_MMS", "Kiowa_MMR", "Kiowa_MMJ" }) foreach (var r in AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/" + n + ".prefab").GetComponentsInChildren<MeshRenderer>(true)) if (r.sharedMaterial != null && r.sharedMaterial.name.StartsWith("LOD")) { var c = r.GetComponent<MeshFilter>().sharedMesh.colors32; if (c.Length > 0 && c.All(x => x.r < 64 && x.g < 64 && x.b < 64)) painted++; else { bare++; sb.AppendLine("BAD  no dark colour on " + n + "/" + r.name); } }
        sb.AppendLine((bare == 0 && painted > 0 ? "ok   " : "BAD  ") + "distance shells with a colour " + painted + ", without " + bare);
        Picture();
        File.WriteAllText(@"C:\Users\user\Desktop\KiowaMod\work\unity_lodlook.txt", sb.ToString());
    }
    // full detail, distance shells as they were (white) and as they are now, side by side. The game's own shader is not in the editor: a plain lit one takes the stored colour.
    static void Picture()
    {
        UnityEditor.SceneManagement.EditorSceneManager.NewScene(UnityEditor.SceneManagement.NewSceneSetup.EmptyScene); var sun = new GameObject("sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 1.2f; sun.transform.eulerAngles = new Vector3(42, 215, 0); RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(.42f, .46f, .5f);
        var lit = Shader.Find("Universal Render Pipeline/Lit"); if (lit == null) lit = Shader.Find("Standard"); var mod = "Assets/Blueprinter/Mods/OH58D_Kiowa/";
        for (int k = 0; k < 3; k++)
        {
            var go = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(mod + "OH58D_Kiowa.prefab"), new Vector3((k - 1) * 15, 0, 0), Quaternion.Euler(0, 65, 0)); foreach (var g in go.GetComponentsInChildren<LODGroup>(true)) { var l = g.GetLODs(); g.enabled = false; foreach (var r in l[0].renderers) if (r != null && k > 0) r.enabled = false; foreach (var r in l[1].renderers) if (r != null) { r.enabled = k > 0; if (k > 0 && r.sharedMaterial.name.StartsWith("LOD")) { var c = k == 1 ? Color.white : ((Color)r.GetComponent<MeshFilter>().sharedMesh.colors32[0]).gamma; var m = new Material(lit); m.SetColor("_BaseColor", c); m.SetColor("_Color", c); m.SetFloat("_Smoothness", 0); r.sharedMaterial = m; } } }
        }
        var cam = new GameObject("cam").AddComponent<Camera>(); cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.36f, .42f, .33f); cam.transform.position = new Vector3(0, 12, 95); cam.transform.LookAt(new Vector3(0, 0, 0)); cam.fieldOfView = 9; cam.farClipPlane = 500;
        var rt = new RenderTexture(1500, 500, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 }; cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt; var t = new Texture2D(1500, 500, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 1500, 500), 0, 0); t.Apply(); File.WriteAllBytes(@"C:\Users\user\Desktop\KiowaMod\work\lodlook.png", t.EncodeToPNG());
    }
}
