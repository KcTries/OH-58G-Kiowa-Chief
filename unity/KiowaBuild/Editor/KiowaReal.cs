using System.IO; using System.Linq; using System.Reflection; using UnityEditor; using UnityEngine;
public static class KiowaReal
{
    public static void Bodies()
    {
        var sb = new System.Text.StringBuilder(); var bf = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public | BindingFlags.DeclaredOnly;
        foreach (var t in new[] { typeof(LandingGear), typeof(SwashRotor), typeof(RotorShaft), typeof(AeroPart), typeof(Aircraft), typeof(DuctedFan), typeof(Canopy) }) sb.AppendLine(t.Name + " " + t.Assembly.Location + " :: " + string.Join(" ", t.GetMethods(bf).Where(m => m.GetMethodBody() != null).OrderByDescending(m => m.GetMethodBody().GetILAsByteArray().Length).Take(8).Select(m => m.Name + ":" + m.GetMethodBody().GetILAsByteArray().Length)));
        var k = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab"); foreach (var c in k.GetComponentsInChildren<MonoBehaviour>(true).Where(c => c is RotorShaft || c is DuctedFan)) { var p = new SerializedObject(c).GetIterator(); sb.AppendLine("== " + c.GetType().Name + " on " + c.name); while (p.NextVisible(true)) if (p.propertyType == SerializedPropertyType.Float || p.propertyType == SerializedPropertyType.Integer || p.propertyType == SerializedPropertyType.Enum) sb.Append(p.name + "=" + (p.propertyType == SerializedPropertyType.Float ? p.floatValue : p.intValue) + " "); sb.AppendLine(); }
        foreach (var g in k.GetComponentsInChildren<MonoBehaviour>(true).Where(c => c != null).GroupBy(c => c.GetType().Name)) sb.Append(g.Key + " x" + g.Count() + ", "); File.WriteAllText(@"C:\Users\user\Desktop\KiowaMod\work\unity_real.txt", sb.ToString());
    }
}
