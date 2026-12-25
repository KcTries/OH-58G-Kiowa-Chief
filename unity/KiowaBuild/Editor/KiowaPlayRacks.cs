using NuclearOption.SavedMission; using System; using System.Collections.Generic; using System.Linq; using UnityEditor; using UnityEngine; using Object = UnityEngine.Object;
// KIOWA_RACKS=1 : every store of the main pylons put on, taken off and put on again, with the weapon data handed out the way Blueprinter does it:
// all emptied first, then filled by name path (transform.Find, so only the first of two parts with the same name). The old AT-145 x8 is the control and must fail.
public static partial class KiowaPlay
{
    static WeaponMount AsBlueprinter(WeaponMount m, GameObject from, out int empty)
    {
        var off = new GameObject("templates"); off.SetActive(false); var go = Object.Instantiate(from, off.transform); go.name = from.name; var ws = go.GetComponentsInChildren<Weapon>(true); var paths = new List<(string, WeaponInfo)>();
        foreach (var w in ws) { string p = ""; for (var t = w.transform; t != go.transform; t = t.parent) p = p == "" ? t.name : t.name + "/" + p; paths.Add((p, w.info)); }
        foreach (var w in ws) w.info = null; foreach (var (p, info) in paths) (p == "" ? go.transform : go.transform.Find(p)).GetComponent<Weapon>().info = info;
        empty = ws.Count(w => w.info == null); var c = Object.Instantiate(m); c.name = m.name; c.prefab = go; return c;
    }
    static void RackTest()
    {
        Assets(); Level(); Mods(); Physics.simulationMode = SimulationMode.Script; var pf = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab"); Spawn("racks", pf, false, false, false); var ac = cases.Last().ac; Weigh(ac);
        var set = ac.weaponManager.hardpointSets[0]; var all = set.weaponOptions.Where(m => m != null && m.prefab != null).Select(m => (m.name.Replace("_PLACEHOLDER", ""), m, m.prefab, false)).ToList();
        var octo = all.First(a => a.Item1 == "Kiowa_ATGM1_octo").m; var quad = all.First(a => a.Item1 == "ATGM1_quad").m; var old = new GameObject("old"); foreach (var s in new[] { "launcher_L", "launcher_R" }) Object.Instantiate(quad.prefab, old.transform).name = s; all.Add(("CONTROL old AT-145 x8", octo, old, true));
        var tints = (List<Renderer>)Fi(ac.weaponManager, "colorables").GetValue(ac.weaponManager);
        foreach (var (name, m, prefab, control) in all)
        {
            string err = ""; int on = 0, off = 0, tint = 0; var own = control || name.StartsWith("Kiowa_"); int empty = 0; var use = own ? AsBlueprinter(m, prefab, out empty) : m;      // the game's own racks don't go through Blueprinter
            for (int round = 0; round < 2 && err == ""; round++) try { int was = tints.Count; set.SpawnMounts(ac, new Loadout.Mount(use)); on = ac.weaponStations.Sum(s => s.Weapons.Count); tint = tints.Count - was; set.RemoveMounts(); ac.weaponStations.Clear(); off++; } catch (Exception e) { err = e.GetType().Name + " " + (e.StackTrace ?? "").Split('\n')[0].Trim(); }
            bool good = err == "" && empty == 0; sb.AppendLine((good != control ? "ok  " : "BAD ") + "RACK " + name + ": weapons " + on + ", without data " + empty + ", tinted parts " + tint + ", swapped " + off + "x" + (err == "" ? "" : ", " + err));
            if (err != "") { try { set.RemoveMounts(); } catch (Exception) { } ac.weaponStations.Clear(); }
        }
        Finish(0);
    }
}
