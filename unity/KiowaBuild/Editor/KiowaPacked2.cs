using System.IO; using System.Linq; using UnityEditor; using UnityEngine;
// Swaps the shader on the packed blur materials exactly the way Blueprinter does in the game -> work/unity_packed2.txt
public static class KiowaPacked2
{
    public static void Run()
    {
        var sb = new System.Text.StringBuilder(); var b = AssetBundle.LoadFromFile(Directory.GetFiles(@"C:\Users\user\Desktop\KiowaMod\build", "*.nobp").First());
        string S(Material m) => m.shader.name + " raw queue " + m.rawRenderQueue + " queue " + m.renderQueue + " RenderType " + m.GetTag("RenderType", false, "-") + " passes off: " + string.Join(",", new[] { "DepthOnly", "DepthNormals", "SHADOWCASTER", "ShadowCaster", "MOTIONVECTORS", "MotionVectors" }.Where(p => !m.GetShaderPassEnabled(p))) + " [" + string.Join(" ", m.shaderKeywords) + "] on [" + string.Join(" ", m.enabledKeywords.Select(k => k.name)) + "] Surface " + (m.HasProperty("_Surface") ? m.GetFloat("_Surface") + " ZWrite " + m.GetFloat("_ZWrite") + " Src " + m.GetFloat("_SrcBlend") + " Dst " + m.GetFloat("_DstBlend") + " smooth " + m.GetFloat("_Smoothness") : "none") + " map " + (m.HasProperty("_BaseMap") && m.GetTexture("_BaseMap") != null ? m.GetTexture("_BaseMap").name : "NONE");
        foreach (var target in new[] { "Universal Render Pipeline/Lit", "CloudAware/Lit" }) foreach (var n in b.GetAllAssetNames().Where(x => x.Contains("blur") && x.EndsWith(".mat") || x.Contains("glassinterior.mat")))
        {
            var m = Object.Instantiate(b.LoadAsset<Material>(n)); sb.AppendLine(n.Split('/').Last() + "\n  packed: " + S(m)); m.shader = Shader.Find(target); sb.AppendLine("  after:  " + S(m));
        }
        b.Unload(true); File.WriteAllText(@"C:\Users\user\Desktop\KiowaMod\work\unity_packed2.txt", sb.ToString());
    }
}
