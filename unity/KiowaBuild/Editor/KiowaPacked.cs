using System.IO; using System.Linq; using UnityEditor; using UnityEngine;
// What the materials in the finished package (build/*.nobp) really carry, before and after Blueprinter's shader swap -> work/unity_packed.txt
public static class KiowaPacked
{
    public static void Run()
    {
        var sb = new System.Text.StringBuilder(); var b = AssetBundle.LoadFromFile(Directory.GetFiles(@"C:\Users\user\Desktop\KiowaMod\build", "*.nobp").First());
        var mats = b.LoadAllAssets<GameObject>().SelectMany(g => g.GetComponentsInChildren<Renderer>(true)).SelectMany(r => r.sharedMaterials).Where(m => m != null).Distinct().OrderBy(m => m.name).ToList();
        foreach (var m in mats)
        {
            string K() => "all [" + string.Join(" ", m.shaderKeywords) + "] working [" + string.Join(" ", m.enabledKeywords.Select(k => k.name)) + "]"; bool see = m.HasProperty("_Surface") && m.GetFloat("_Surface") > .5f; var before = K(); var name = m.shader != null ? m.shader.name : "none"; var disk = AssetDatabase.LoadAssetAtPath<Material>("Assets/Blueprinter/Mods/OH58D_Kiowa/Materials/" + m.name + ".mat");
            string want = disk != null ? string.Join(" ", disk.shaderKeywords.OrderBy(x => x)) : null, have = string.Join(" ", m.shaderKeywords.OrderBy(x => x));
            sb.AppendLine((see && !m.shaderKeywords.Contains("_SURFACE_TYPE_TRANSPARENT") || want != null && want != have ? "BAD  " : "ok   ") + m.name + " <" + name + "> queue " + m.renderQueue + (see ? " see-through " : " ") + before + (want != null && want != have ? "  LOST: " + string.Join(" ", disk.shaderKeywords.Except(m.shaderKeywords)) : ""));
        }
        b.Unload(true); File.WriteAllText(@"C:\Users\user\Desktop\KiowaMod\work\unity_packed.txt", sb.ToString());
    }
}
