using System.Linq; using UnityEditor; using UnityEngine;
// The model file still holds the rifles as they were placed in Blender, copied from the game. The whole file goes into the package, so they are taken out as it is
// read in: the mod must not carry the game's own models. In the game the plugin (RackRifles) takes them from the game itself.
public sealed class KiowaImport : AssetPostprocessor
{
    public override uint GetVersion() => 1;
    void OnPostprocessModel(GameObject g)
    {
        if (!assetPath.StartsWith("Assets/Blueprinter/Mods/OH58D_Kiowa/")) return;
        foreach (var t in g.GetComponentsInChildren<Transform>(true).Where(t => t != null && t.name == "rack_rifles").ToList()) { var m = t.GetComponent<MeshFilter>(); if (m != null && m.sharedMesh != null) Object.DestroyImmediate(m.sharedMesh, true); Object.DestroyImmediate(t.gameObject, true); Debug.Log("[Kiowa] left the game's rifles out of " + assetPath); }
    }
}
