using System.IO; using System.Linq; using UnityEditor; using UnityEngine; using UnityEngine.Video;
// Packs -> LZ4 copy (as Blueprinter's cache does) -> loads it -> plays the start-up film the cockpit screen points to and saves pictures. Run in batch mode WITHOUT -quit.
public static class KiowaFilm
{
    const string W = @"C:\Users\user\Desktop\KiowaMod\work\";
    static string log = ""; static VideoPlayer vp; static double t0; static int shot; static readonly long[] want = { 60, 118, 196, 236 };
    static void L(string s) { log += s + "\n"; File.WriteAllText(W + "unity_film.txt", log); Debug.Log("[Film] " + s); }
    static void End(int code) { EditorApplication.update -= Tick; EditorApplication.Exit(code); }
    public static void Run()
    {
        var src = Directory.GetFiles(@"C:\Users\user\Desktop\KiowaMod\build", "*.nobp").First(); var lz4 = W + "boot/film_test.lz4";
        var op = AssetBundle.RecompressAssetBundleAsync(src, lz4, BuildCompression.LZ4Runtime);
        t0 = EditorApplication.timeSinceStartup;
        EditorApplication.CallbackFunction wait = null; wait = () =>
        {
            if (!op.isDone && EditorApplication.timeSinceStartup - t0 < 60) return; EditorApplication.update -= wait; L("recompress " + op.result + " " + op.humanReadableResult);
            var b = AssetBundle.LoadFromFile(lz4); if (b == null) { L("BAD  bundle did not load"); End(1); return; }
            var page = b.LoadAllAssets<GameObject>().SelectMany(g => g.GetComponentsInChildren<Cockpit>(true)).Select(c => new SerializedObject(c).FindProperty("tacScreenUIPrefab").objectReferenceValue as GameObject).FirstOrDefault(g => g != null);
            var from = page != null ? page.GetComponentInChildren<VideoPlayer>(true) : null; var clip = from != null ? from.clip : null;
            if (clip == null) { L("BAD  no film on the packed cockpit screen"); End(1); return; }
            L((clip.frameCount == 240 && clip.width == 1024 && clip.height == 512 ? "ok   " : "BAD  ") + "film " + clip.name + " " + clip.width + "x" + clip.height + " " + clip.frameCount + " frames " + clip.length + " s");
            vp = new GameObject("film").AddComponent<VideoPlayer>(); vp.playOnAwake = false; vp.source = VideoSource.VideoClip; vp.clip = clip; vp.renderMode = VideoRenderMode.RenderTexture; vp.targetTexture = new RenderTexture(1024, 512, 0); vp.audioOutputMode = VideoAudioOutputMode.None; vp.skipOnDrop = false;
            vp.errorReceived += (p, m) => { L("BAD  " + m); End(1); }; vp.Prepare(); t0 = EditorApplication.timeSinceStartup; EditorApplication.update += Tick;
        };
        EditorApplication.update += wait;
    }
    static void Tick()
    {
        EditorApplication.QueuePlayerLoopUpdate();
        if (EditorApplication.timeSinceStartup - t0 > 40) { L("BAD  film did not play: prepared " + vp.isPrepared + " frame " + vp.frame); End(1); return; }
        if (!vp.isPrepared) return; if (!vp.isPlaying && shot == 0 && vp.frame <= 0) vp.Play();
        if (shot < want.Length && vp.frame >= want[shot])
        {
            var rt = RenderTexture.active; RenderTexture.active = vp.targetTexture; var t = new Texture2D(1024, 512, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, 1024, 512), 0, 0); RenderTexture.active = rt;
            var px = t.GetPixels32(); L((px.Count(p => p.r > 200) > 1500 ? "ok   " : "BAD  ") + "frame " + vp.frame + ": " + px.Count(p => p.r > 200) + " white, " + px.Count(p => p.r > 60 && p.r < 120) + " grey points"); File.WriteAllBytes(W + "boot/film_" + shot + ".png", t.EncodeToPNG()); shot++;
        }
        if (shot == want.Length) { L("ok   film plays from the packed mod"); End(0); }
    }
}
