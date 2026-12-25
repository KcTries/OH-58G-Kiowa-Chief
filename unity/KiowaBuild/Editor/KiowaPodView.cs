using System.Collections.Generic; using System.IO; using System.Linq; using System.Text; using UnityEditor; using UnityEngine; using Object = UnityEngine.Object;
// Stores on the pylons as the pilot sees them: the game's two cameras (left) next to one camera that gets the depth right (right). Counts pixels of the store that the second camera paints over. -> work/podview, work/unity_podview.txt
public static class KiowaPodView
{
    const string Work = @"C:\Users\user\Desktop\KiowaMod\work";
    public static void Run()
    {
        var sb = new StringBuilder(); Directory.CreateDirectory(Path.Combine(Work, "podview")); int bad = 0;
        try
        {
            UnityEditor.SceneManagement.EditorSceneManager.NewScene(UnityEditor.SceneManagement.NewSceneSetup.EmptyScene);
            var go = Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Blueprinter/Mods/OH58D_Kiowa/OH58D_Kiowa.prefab")); var ac = go.GetComponent<Aircraft>(); var so = new SerializedObject(ac);
            List<Renderer> L(string p) { var a = so.FindProperty(p); return Enumerable.Range(0, a.arraySize).Select(i => a.GetArrayElementAtIndex(i).objectReferenceValue as Renderer).Where(r => r != null).ToList(); }
            foreach (var r in L("cockpitRenderers")) r.enabled = true; foreach (var r in L("exteriorRenderers")) r.enabled = false; foreach (var r in go.GetComponentsInChildren<SkinnedMeshRenderer>(true)) r.enabled = false;
            foreach (var g in go.GetComponentsInChildren<LODGroup>(true)) g.ForceLOD(0); foreach (var r in go.GetComponentsInChildren<Renderer>(true)) if (r.name.Contains("glass") || r.name.Contains("vent")) r.enabled = false;      // the editor's stand-in glass is opaque
            var sun = new GameObject("sun").AddComponent<Light>(); sun.type = LightType.Directional; sun.intensity = 1.3f; sun.transform.eulerAngles = new Vector3(45, 230, 0); RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat; RenderSettings.ambientLight = new Color(.5f, .53f, .57f);
            var cam = new GameObject("cam").AddComponent<Camera>(); cam.backgroundColor = new Color(.55f, .63f, .72f); cam.farClipPlane = 500; int W = 256, H = 144; var big = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32); int all = ~((1 << 7) | (1 << 8) | (1 << 16) | (1 << 18));
            var small = new RenderTexture(W, H, 24, RenderTextureFormat.ARGB32); var rt = small; cam.targetTexture = rt; void Size(bool b) { rt = b ? big : small; W = rt.width; H = rt.height; cam.targetTexture = rt; cam.aspect = W / (float)H; }
            // GameWorld: the cockpit camera is laid over the first picture with depth wiped, layers 3 and 14, near .01, far 5. Done here by hand: whatever it draws (not magenta) replaces the first picture.
            Color32[] Snap(int mask, float near, float far, Color back) { cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = back; cam.cullingMask = mask; cam.nearClipPlane = near; cam.farClipPlane = far; cam.Render(); RenderTexture.active = rt; var t = new Texture2D(W, H, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, W, H), 0, 0); t.Apply(); var p = t.GetPixels32(); Object.DestroyImmediate(t); return p; }
            var sky = new Color(.55f, .63f, .72f); float near = .2f; Color32[] Read(bool two) { if (!two) return Snap(all, .01f, 500, sky); var p = Snap(all & ~(1 << 3), near, 500, sky); var q = Snap((1 << 3) | (1 << 14), .01f, 5, Color.magenta); for (int i = 0; i < p.Length; i++) if (!(q[i].r > 250 && q[i].g < 5 && q[i].b > 250)) p[i] = q[i]; return p; }
            var eye = (Transform)so.FindProperty("cockpitViewPoint").objectReferenceValue; sb.AppendLine("eye " + go.transform.InverseTransformPoint(eye.position).ToString("F3"));
            var sets = ac.weaponManager.hardpointSets; var hidden = go.GetComponentsInChildren<Renderer>(true);
            foreach (int side in new[] { 1, 0 }) foreach (var m in sets[side].weaponOptions.Where(x => x != null).Concat(sets[2 + side].weaponOptions.Where(x => x != null)))
            {
                int bs = sets[side].weaponOptions.Contains(m) ? side : 2 + side; var hp = sets[bs].hardpoints[0]; var s = Object.Instantiate(m.prefab, hp.transform); var seat = hp.transform.Find("seat_" + m.jsonKey); if (seat != null) s.transform.localPosition = seat.localPosition;
                var po = so.targetObject is Aircraft ? new SerializedObject(ac.weaponManager).FindProperty("hardpointSets.Array.data[" + bs + "].hardpoints.Array.data[0].pylonOptions") : null; Renderer ad = null; for (int i = 0; i < po.arraySize; i++) if (po.GetArrayElementAtIndex(i).FindPropertyRelative("mount").objectReferenceValue == m) ad = (Renderer)po.GetArrayElementAtIndex(i).FindPropertyRelative("renderer").objectReferenceValue; if (ad != null) ad.enabled = true;
                var rs = s.GetComponentsInChildren<Renderer>().Where(r => r.enabled).ToList(); if (side == 1) sb.AppendLine(m.name + " layers " + string.Join(",", rs.GroupBy(r => r.gameObject.layer).Select(g => g.Key + "x" + g.Count() + "(" + g.First().name + ")")) + " with a hull on them: " + rs.Count(r => r.GetComponent<Collider>() != null) + " adapter layer " + (ad ? ad.gameObject.layer : -1));
                int worst = 0, most = 0; float share = 0; string wv = ""; Vector3 bp = default; Quaternion bq = default; float bf = 0; float sg = side == 1 ? 1 : -1; var rot = go.transform.rotation; cam.transform.SetParent(null);
                foreach (float yaw in new[] { 25f, 50f, 75f, 100f, 130f }) foreach (float pitch in new[] { 5f, 25f, 45f, 62f }) foreach (float lean in new[] { 0f, 1f }) foreach (float fov in new[] { 50f, 90f })
                {
                    float shift = Mathf.Lerp(0, .2f, Mathf.Abs(yaw * .015f) - .5f) * sg; cam.transform.position = eye.position + rot * (new Vector3(shift, .15f * lean, .075f * lean)); cam.transform.rotation = rot * Quaternion.Euler(pitch, yaw * sg, 0); cam.fieldOfView = fov;
                    var b = Read(false); foreach (var r in rs) r.enabled = false; var none = Read(false); foreach (var r in rs) r.enabled = true; int D(Color32 x, Color32 y) => Mathf.Abs(x.r - y.r) + Mathf.Abs(x.g - y.g) + Mathf.Abs(x.b - y.b);
                    int seen = 0, lost = 0; for (int i = 0; i < b.Length; i++) if (D(b[i], none[i]) > 24) seen++; if (seen < 5) continue; most = Mathf.Max(most, seen); var a = Read(true); for (int i = 0; i < b.Length; i++) if (D(b[i], none[i]) > 24 && D(a[i], b[i]) > 24) lost++;
                    if (lost > worst || bf == 0) { worst = lost; wv = "yaw " + yaw + " pitch " + pitch + " lean " + lean + " fov " + fov + ": " + lost + " of " + seen + " px"; bp = cam.transform.position; bq = cam.transform.rotation; bf = fov; }
                }
                Color32[] wa = null, wb = null; if (bf > 0 && (worst > 20 || m.name.Contains("20mm"))) { Size(true); cam.transform.SetPositionAndRotation(bp, bq); cam.fieldOfView = bf; wa = Read(true); wb = Read(false); }
                if (worst > 20) bad++; sb.AppendLine((worst > 20 ? "BAD  " : "ok   ") + (side == 1 ? "right " : "left  ") + m.name + ": " + (wv == "" ? "not in view" : wv + " painted over, largest view " + most));
                if (wa != null && (worst > 20 || m.name.Contains("20mm"))) { var t = new Texture2D(W * 2, H, TextureFormat.RGB24, false); t.SetPixels32(0, 0, W, H, wa); t.SetPixels32(W, 0, W, H, wb); t.Apply(); File.WriteAllBytes(Path.Combine(Work, "podview", (side == 1 ? "R_" : "L_") + m.name.Replace("_PLACEHOLDER", "") + ".png"), t.EncodeToPNG()); } Size(false);
                if (ad != null) ad.enabled = false; Object.DestroyImmediate(s);
            }
            foreach (var key in new[] { "gun_20mm_pod", "Kiowa_AAM3_double" })
            {
                var m = sets[1].weaponOptions.First(x => x != null && x.name.StartsWith(key)); var hp = sets[1].hardpoints[0]; var s = Object.Instantiate(m.prefab, hp.transform); s.transform.localPosition = hp.transform.Find("seat_" + m.jsonKey).localPosition; Size(true); cam.transform.position = eye.position + go.transform.rotation * new Vector3(.12f, .1f, .05f); cam.transform.rotation = go.transform.rotation * Quaternion.Euler(38, 62, 0); cam.fieldOfView = 70;
                near = 1; var a = Read(true); near = .2f; var b = Read(true); int cut = 0; for (int i = 0; i < a.Length; i++) if (Mathf.Abs(a[i].r - b[i].r) + Mathf.Abs(a[i].g - b[i].g) + Mathf.Abs(a[i].b - b[i].b) > 24) cut++; sb.AppendLine("NEAR " + key + ": 1 m against 0.2 m changes " + cut + " of " + a.Length + " px");
                var t = new Texture2D(W * 2, H, TextureFormat.RGB24, false); t.SetPixels32(0, 0, W, H, a); t.SetPixels32(W, 0, W, H, b); t.Apply(); File.WriteAllBytes(Path.Combine(Work, "podview", "near_" + key + ".png"), t.EncodeToPNG()); Object.DestroyImmediate(s); Size(false);
            }
        foreach (var g in hidden.Where(r => r.enabled && r.gameObject.activeInHierarchy).GroupBy(r => r.gameObject.layer)) sb.AppendLine("aircraft layer " + g.Key + ": " + string.Join(" ", g.Select(r => r.name).Distinct()));
        }
        catch (System.Exception e) { sb.AppendLine("FAILED " + e); bad++; }
        sb.AppendLine(bad + " stores painted over"); File.WriteAllText(Path.Combine(Work, "unity_podview.txt"), sb.ToString());
    }
}
