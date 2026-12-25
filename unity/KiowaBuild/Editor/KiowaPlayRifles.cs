using System.IO; using System.Linq; using UnityEditor; using UnityEngine;
// KIOWA_RIFLES : the plugin cuts the rack rifles out of the game's troop mesh; their size and place against the rack, a picture, and every mesh the package carries
public static partial class KiowaPlay
{
    static bool rifled;
    static void RifleTest()
    {
        if (rifled) return; rifled = true; Assets(); Level(); Mods(); keepLayers = true;
        Spawn("rifles", AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab"), false, true, false); var root = cases[0].root; var all = cases[0].all.Where(t => t != null).SelectMany(t => t.GetComponents<Renderer>()).ToArray();
        Bounds Local(Renderer r) { var m = r.GetComponent<MeshFilter>().sharedMesh.bounds; var b = new Bounds(root.InverseTransformPoint(r.transform.TransformPoint(m.min)), Vector3.zero); b.Encapsulate(root.InverseTransformPoint(r.transform.TransformPoint(m.max))); return b; }
        var rack = Local(all.First(r => r.name == "rack_frame")); sb.AppendLine("rack " + rack.min.ToString("F3") + " .. " + rack.max.ToString("F3"));
        foreach (var r in all.Where(r => r.name.StartsWith("rack_rifle_")))
        {
            var m = r.GetComponent<MeshFilter>().sharedMesh; var b = Local(r); bool ok = r.enabled && m.name == "Kiowa_RackRifle" && m.vertexCount == 663 && m.GetIndexCount(0) == 1701 && Mathf.Abs(b.min.y - (.788f - 1.25f)) < .003f && Mathf.Abs(b.max.z - 1.205f - (b.size.z - 0)) < .003f;
            sb.AppendLine((ok ? "ok   " : "BAD  ") + r.name + " " + m.name + " " + m.vertexCount + " verts " + m.GetIndexCount(0) / 3 + " tris shown " + r.enabled + " " + b.min.ToString("F3") + " .. " + b.max.ToString("F3") + " material " + r.sharedMaterial.name);
        }
        var cam = new GameObject("cam").AddComponent<Camera>(); cam.nearClipPlane = .05f; cam.fieldOfView = 45; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = new Color(.6f, .7f, .8f);
        foreach (var r in all) if (!r.name.StartsWith("rack_")) r.enabled = false;
        var sun = new GameObject("sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 1.5f; sun.transform.rotation = root.rotation * Quaternion.Euler(35, 200, 0);
        cam.transform.position = root.TransformPoint(.75f, .25f, 2.3f); cam.transform.LookAt(root.TransformPoint(0, -.08f, 1.3f), root.up);
        var rt = new RenderTexture(900, 900, 24) { antiAliasing = 4 }; cam.targetTexture = rt; cam.Render(); cam.Render(); RenderTexture.active = rt; var t = new Texture2D(900, 900, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 900, 900), 0, 0); File.WriteAllBytes(@"C:\Users\user\Desktop\KiowaMod\work\rack_rifles.png", t.EncodeToPNG());
        var ab = AssetBundle.LoadFromFile(Directory.GetFiles(@"C:\Users\user\Desktop\KiowaMod\build", "*.nobp").Single()); var meshes = ab.GetAllAssetNames().SelectMany(n => ab.LoadAssetWithSubAssets<Mesh>(n)).Where(m => m != null).Distinct().ToList();
        sb.AppendLine("packed files: " + string.Join(" ", ab.GetAllAssetNames().Select(Path.GetFileName))); sb.AppendLine((meshes.Count < 100 || meshes.Any(m => m.name.Contains("rifle") || m.name.Contains("troops") || m.vertexCount == 663 || m.vertexCount == 1326) ? "BAD  " : "ok   ") + "packed meshes " + meshes.Count + ": " + string.Join(" ", meshes.Select(m => m.name + "(" + m.vertexCount + ")").OrderBy(n => n)));
        Finish(0);
    }
}
