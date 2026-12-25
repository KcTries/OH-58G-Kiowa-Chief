using System.Collections.Generic; using System.IO; using System.Linq; using System.Text; using UnityEditor; using UnityEngine; using Object = UnityEngine.Object;
// The whole circle round the pilot at near .2 (new) and 1 m (what the selection screen leaves), against .01 (nothing cut): the game's two cameras (left) next to one camera that gets the depth right (right). Counts pixels of the store that the second camera paints over. -> work/podview, work/unity_podview.txt
public static class KiowaAround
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
            Size(false); int views = 0;
            foreach (var key in new[] { "", "gun_20mm_pod", "Kiowa_AAM3_double", "Kiowa_ATGM1_octo" })
            {
                var made = new List<GameObject>(); if (key != "") foreach (int side in new[] { 0, 1 }) { var m = sets[side].weaponOptions.First(x => x != null && x.name.StartsWith(key)); var hp = sets[side].hardpoints[0]; var o = Object.Instantiate(m.prefab, hp.transform); o.transform.localPosition = hp.transform.Find("seat_" + m.jsonKey).localPosition; made.Add(o); }
                int[] cutViews = new int[4], most = new int[4]; string at = ""; Vector3 bp = default; Quaternion bq = default; float bf = 0; int n = 0;
                for (int yaw = -160; yaw <= 160; yaw += 20) foreach (int pitch in new[] { -45, -20, 5, 30, 60 }) foreach (float lean in new[] { 0f, 1f }) foreach (float fov in new[] { 50f, 90f })
                {
                    float shift = Mathf.Lerp(0, .2f, Mathf.Abs(yaw * .015f) - .5f) * Mathf.Sign(yaw); var rot = go.transform.rotation; cam.transform.position = eye.position + rot * new Vector3(shift, .15f * lean, .075f * lean); cam.transform.rotation = rot * Quaternion.Euler(pitch, yaw, 0); cam.fieldOfView = fov;
                    near = .01f; var whole = Read(true); n++; views++;
                    foreach (int k in new[] { 0, 1 }) { near = k == 0 ? .2f : 1f; var p = Read(true); int cut = 0; for (int i = 0; i < p.Length; i++) if (Mathf.Abs(p[i].r - whole[i].r) + Mathf.Abs(p[i].g - whole[i].g) + Mathf.Abs(p[i].b - whole[i].b) > 24) cut++; int q = k * 2 + (yaw < 0 ? 0 : 1); if (cut > 8) cutViews[q]++; if (cut > most[q]) { most[q] = cut; if (k == 0) { at = "yaw " + yaw + " pitch " + pitch + " lean " + lean + " fov " + fov; bp = cam.transform.position; bq = cam.transform.rotation; bf = fov; } } }
                }
                sb.AppendLine((key == "" ? "empty pylons" : key + " both sides") + ": " + n + " views | at 0.2 m cut looking left " + cutViews[0] + " (most " + most[0] + " px), right " + cutViews[1] + " (most " + most[1] + ") " + at + " | at 1 m left " + cutViews[2] + " (" + most[2] + "), right " + cutViews[3] + " (" + most[3] + ")");
                if (bf > 0) { Size(true); cam.transform.SetPositionAndRotation(bp, bq); cam.fieldOfView = bf; near = .2f; var x = Read(true); near = .01f; var y = Read(true); var t = new Texture2D(W * 2, H, TextureFormat.RGB24, false); t.SetPixels32(0, 0, W, H, x); t.SetPixels32(W, 0, W, H, y); t.Apply(); File.WriteAllBytes(Path.Combine(Work, "podview", "around_" + key + ".png"), t.EncodeToPNG()); Size(false); }
                foreach (var o in made) Object.DestroyImmediate(o);
            }
            foreach (var g in hidden.Where(r => r.enabled && r.gameObject.activeInHierarchy).GroupBy(r => r.gameObject.layer)) sb.AppendLine("aircraft layer " + g.Key + ": " + string.Join(" ", g.Select(r => r.name).Distinct()));
        }
        catch (System.Exception e) { sb.AppendLine("FAILED " + e); bad++; }
        sb.AppendLine(bad + " stores painted over"); File.WriteAllText(Path.Combine(Work, "unity_around.txt"), sb.ToString());
    }
}
