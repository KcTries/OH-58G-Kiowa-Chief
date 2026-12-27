using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;
using BepInEx;
using BepInEx.Logging;
using HarmonyLib;
using UnityEngine;
using UnityEngine.UI;
using NuclearOption.SavedMission;
using NuclearOption.UIStyleSystem;
using TMPro;
using NuclearOption.PhysicalHUD;

namespace KiowaMod
{
    // OH-58G Kiowa Chief. The embedded .nobp carries the aircraft (prefab, definition, liveries, mast sight);
    // this DLL carries the behaviours Blueprinter data can't express.
    [BepInPlugin(Guid, "OH-58G Kiowa Chief", Version)]
    [BepInDependency("com.nikkorap.blueprinter")]
    public sealed class Plugin : BaseUnityPlugin
    {
        public const string Guid = "kiowa.oh58d";
        public const string Version = "1.0.2";
        public const string JsonKey = "OH58D_Kiowa";
        internal static ManualLogSource Log;

        private void Awake()
        {
            Log = Logger;
            new Harmony(Guid).PatchAll();
        }

        internal static bool IsKiowa(Aircraft a) => a != null && a.definition != null && a.definition.jsonKey == JsonKey;
    }

    // The skids never move, but the game's "gear" is more than wheels: gear down is its landing mode (nav lights on, weapons locked, target
    // markers hidden) and gear up its combat mode. So the Gear key works on the Kiowa as on any other aircraft, and only the skids themselves
    // ignore it: whatever the aircraft is told, they are down, solid and holding it up.
    [HarmonyPatch(typeof(LandingGear), "LandingGear_OnSetGear")]
    internal static class SkidsStayDown
    {
        private static readonly AccessTools.FieldRef<LandingGear, Aircraft> aircraftRef = AccessTools.FieldRefAccess<LandingGear, Aircraft>("aircraft");
        private static void Prefix(LandingGear __instance, ref Aircraft.OnSetGear e) { if (Plugin.IsKiowa(aircraftRef(__instance))) e.gearState = LandingGear.GearState.LockedExtended; }
    }

    // What holds her up is a spring at each end of each skid, and a skid is a light part of its own. The game lets no part spin faster than 14 rad/s
    // and throws the excess away; for an instant, before the skid passes the push on to the airframe, it is faster than that. So most of the rear
    // support got lost and she sat back on her tail. The skids get room for it.
    [HarmonyPatch(typeof(Aircraft), "SetComplexPhysics")]
    internal static class SkidsCarryWeight
    {
        private const float Room = 1000f;                                      // rad/s
        private static readonly AccessTools.FieldRef<LandingGear, AeroPart> partRef = AccessTools.FieldRefAccess<LandingGear, AeroPart>("attachedPart");
        private static void Postfix(Aircraft __instance)
        {
            if (!Plugin.IsKiowa(__instance)) return;
            foreach (var part in __instance.partLookup)
            {
                if (part == null || part.IsDetached()) continue;
                foreach (var gear in part.GetComponentsInChildren<LandingGear>(true)) { var p = partRef(gear); if (p != null && p.rb != null) p.rb.maxAngularVelocity = Room; }
            }
        }
    }

    // The doghouse covers sit boxed in on top of the airframe: once their mounts let go they stayed exactly where they were. A cover that comes loose is
    // thrown off to one side, tumbling, low enough to stay under the blades, and passes its neighbours until it is clear of them.
    [HarmonyPatch(typeof(UnitPart), "OnJointBreak")]
    internal static class CowlingMountBreaks { private static void Postfix(UnitPart __instance) => LooseCowling.Release(__instance); }

    [HarmonyPatch(typeof(AeroPart), nameof(AeroPart.Break))]
    internal static class CowlingBreaksOff { private static void Postfix(AeroPart __instance) => LooseCowling.Release(__instance); }      // other players' and distant aircraft: no joints there

    internal sealed class LooseCowling : MonoBehaviour
    {
        private const float Side = 4.5f, Up = 1.5f, Back = 1f, Roll = 3f, Clear = 0.35f, Step = 0.1f; private const int Tries = 30;      // m/s, rad/s, s
        private readonly List<(Collider, Collider)> passing = new List<(Collider, Collider)>();

        // what boxes a cover in from the sides. The airframe below stays solid: in a hard landing the cover would otherwise fall through it.
        private static readonly string[] Beside = { "cowl_F", "cowl_A", "engine", "exhaust", "rotorhub", "jammer" };

        public static void Release(UnitPart part)
        {
            if (part.name != "cowl_F" && part.name != "cowl_A" || !(part.parentUnit is Aircraft ac) || !Plugin.IsKiowa(ac) || part.rb == null || part.rb == ac.rb || part.GetComponent<LooseCowling>() != null) return;
            part.gameObject.AddComponent<LooseCowling>().Throw(part, ac);
        }

        private void Throw(UnitPart part, Aircraft ac)
        {
            var mine = GetComponentsInChildren<Collider>(true);
            foreach (var other in ac.partLookup)
            {
                if (other == null || other == part || Array.IndexOf(Beside, other.name) < 0) continue;
                foreach (var c in other.GetComponents<Collider>()) foreach (var m in mine) if (c != m && !c.isTrigger && !m.isTrigger) { Physics.IgnoreCollision(m, c, true); passing.Add((m, c)); }
            }
            InvokeRepeating(nameof(Restore), Clear, Step);
            var body = ac.transform; var carried = ac.rb.GetPointVelocity(transform.position);
            var own = part.rb.linearVelocity - carried;
            if (Vector3.Dot(own, body.up) > -1f && (Vector3.Dot(own, body.up) > 3f || Mathf.Abs(Vector3.Dot(own, body.right)) > 3f)) return;      // already on its way out: thrown by the owner's game, or by a blast
            Push(part, ac);
        }

        private void Push(UnitPart part, Aircraft ac)
        {
            var body = ac.transform; float side = UnityEngine.Random.value < .5f ? -1f : 1f;
            part.rb.linearVelocity = ac.rb.GetPointVelocity(transform.position) + body.right * (side * Side) + body.up * Up - body.forward * Back;
            part.rb.angularVelocity = ac.rb.angularVelocity - body.forward * (side * Roll) + body.up * UnityEngine.Random.Range(-1f, 1f);
        }

        // solid again towards each hull as soon as the cover is out of it, so a cover torn off in a crash lands on the wreck and not in it
        private int tries;
        private void Restore()
        {
            bool last = ++tries >= Tries;
            for (int i = passing.Count - 1; i >= 0; i--)
            {
                var (a, b) = passing[i];
                if (a != null && b != null)
                {
                    if (!last && Physics.ComputePenetration(a, a.transform.position, a.transform.rotation, b, b.transform.position, b.transform.rotation, out _, out _)) continue;
                    Physics.IgnoreCollision(a, b, false);
                }
                passing.RemoveAt(i);
            }
            if (passing.Count == 0) { CancelInvoke(nameof(Restore)); return; }
            // a hard landing can press the cover straight back into its place: push again while it lies there
            var part = GetComponent<UnitPart>(); var ac = part != null ? part.parentUnit as Aircraft : null;
            if (ac != null && ac.rb != null && part.rb != null && (part.rb.linearVelocity - ac.rb.GetPointVelocity(transform.position)).sqrMagnitude < 4f) Push(part, ac);
        }
    }

    // When the aircraft selection screen closes it sets the camera to cut away everything nearer than 1 m, after the cockpit view has asked for 0.2 m.
    // Stores on the right pylon hang about 1 m from the pilot's eye, so they lost their near side until the view was changed once.
    [HarmonyPatch(typeof(CameraCockpitState), nameof(CameraCockpitState.UpdateState))]
    internal static class NearStoresStayWhole
    {
        private const float Near = 0.2f;                                       // the game's own cockpit value
        private static void Prefix(CameraStateManager cam) { if (cam.mainCamera.nearClipPlane > Near && Plugin.IsKiowa(cam.followingUnit as Aircraft)) cam.mainCamera.nearClipPlane = Near; }
    }

    // The game's seated crew fit a deeper cabin: in the Kiowa their boots went through the floor and out of the belly. Their legs are held in a pose of
    // our own, knees up a little and feet forward on the pedals. The animation writes its pose first each frame, then this turns the six leg bones.
    [HarmonyPatch(typeof(Pilot), nameof(Pilot.Awake))]
    internal static class CrewFitsCabin
    {
        private static void Postfix(Pilot __instance) { if (Plugin.IsKiowa(__instance.aircraft) && __instance.GetComponent<CrewLegs>() == null) __instance.gameObject.AddComponent<CrewLegs>(); }
    }

    internal sealed class CrewLegs : MonoBehaviour
    {
        private static readonly (string bone, Quaternion turn)[] pose =        // measured in the cabin by KiowaCrewPose (editor)
        {
            ("thigh_R", new Quaternion(0.00843f, -0.11126f, -0.99164f, 0.06486f)), ("shin_R", new Quaternion(-0.40337f, 0.00986f, -0.06724f, 0.91251f)), ("foot_R", new Quaternion(0.67414f, 0.00809f, 0.04544f, 0.73716f)),
            ("thigh_L", new Quaternion(0.00877f, 0.10697f, 0.99214f, 0.06433f)), ("shin_L", new Quaternion(-0.39515f, -0.03562f, 0.07779f, 0.91463f)), ("foot_L", new Quaternion(0.67079f, 0.01326f, -0.06432f, 0.73873f)),
        };
        private readonly Transform[] bones = new Transform[6];

        private void Awake()
        {
            foreach (var t in GetComponentsInChildren<Transform>(true)) { int i = Array.FindIndex(pose, p => p.bone == t.name); if (i >= 0 && bones[i] == null) bones[i] = t; }
            if (Array.Exists(bones, b => b == null)) { Plugin.Log?.LogWarning("Crew leg bones not found: their boots may show under the floor."); enabled = false; }
        }

        private void LateUpdate() { for (int i = 0; i < bones.Length; i++) bones[i].localRotation = pose[i].turn; }
    }

    // See-through paint must be drawn after the clouds. Blueprinter hands every material the game's own shader when it loads the aircraft, and Unity
    // then forgets where in the drawing order the material belongs: the rotor blur went in with the solid things and cut its outline out of the clouds.
    // This puts it back, for the blur, its lit twins and the inside of the glass.
    internal static class SeeThrough
    {
        private static readonly Dictionary<string, int> places = new Dictionary<string, int> { { "Kiowa_RotorBlur", 3000 }, { "Kiowa_RotorBlurLit", 3000 }, { "Kiowa_TailBlurLit", 3000 }, { "Kiowa_GlassInterior", 3050 } };
        internal static void Restore(Aircraft a)
        {
            var seen = new HashSet<Material>();
            foreach (var r in a.GetComponentsInChildren<Renderer>(true)) foreach (var m in r.sharedMaterials) Fix(m, seen);
            foreach (var blade in a.GetComponentsInChildren<SwashRotor>(true)) foreach (var m in TipLights.MaterialsOf(blade)) Fix(m, seen);
            foreach (var fan in a.GetComponentsInChildren<DuctedFan>(true)) foreach (var m in TipLights.MaterialsOf(fan)) Fix(m, seen);
        }
        // a red copy of a lit rotor material, drawn in the same place
        internal static Material Red(Material m) { var c = new Material(m) { name = m.name }; Fix(c, new HashSet<Material>()); c.renderQueue = m.renderQueue; c.name = m.name + "_red"; var was = m.GetColor("_EmissionColor"); c.SetColor("_EmissionColor", new Color(8f, .02f, .01f) * (was.g / 11.984f)); return c; }
        private static void Fix(Material m, HashSet<Material> seen)
        {
            if (m == null || !seen.Add(m) || !places.TryGetValue(m.name.Replace(" (Instance)", ""), out int place) || m.renderQueue == place) return;
            m.renderQueue = place;
            if (!m.name.Contains("Blur")) return;                              // the glass has a see-through shader of its own
            m.SetOverrideTag("RenderType", "Transparent");
            foreach (var pass in new[] { "DepthOnly", "DepthNormals", "ShadowCaster" }) m.SetShaderPassEnabled(pass, false);
        }
    }

    // The two rifles between the seats are the game's own: the Ibis troops carry them. The mod ships no copy; Blueprinter puts the troops' mesh in the rack
    // when the game loads, switched off, and this copies one rifle out of it. All eight soldiers and their gear are a single mesh, so the rifle is known
    // by its place in the triangle list. If a game update changes that mesh, the rack stays empty.
    internal static class RackRifles
    {
        private const int Vertices = 53874, Indices = 180276;
        private static readonly (int first, int count)[] rifle = { (10212, 6), (27525, 195), (27762, 72), (27852, 840), (28710, 474), (177246, 114) };
        private static Mesh cut; private static bool tried;

        internal static void Fit(Aircraft a)
        {
            foreach (var mf in a.GetComponentsInChildren<MeshFilter>(true))
            {
                if (!mf.name.StartsWith("rack_rifle_") || mf.sharedMesh == null) continue;
                if (!tried) { tried = true; try { cut = Cut(mf.sharedMesh); } catch (Exception e) { Plugin.Log?.LogWarning("Rack rifles left out: " + e.Message); } }
                if (cut == null) continue;
                mf.sharedMesh = cut; mf.GetComponent<MeshRenderer>().enabled = true;
            }
        }

        // the game keeps this mesh on the graphics card only, so it is read back from there, once
        private static Mesh Cut(Mesh troops)
        {
            if (SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null) return null;      // dedicated server: nobody looks
            long indices = 0; if (troops != null) for (int i = 0; i < troops.subMeshCount; i++) indices += troops.GetIndexCount(i);
            if (troops == null || troops.vertexCount != Vertices || indices != Indices || troops.vertexBufferCount != 1 || troops.indexFormat != UnityEngine.Rendering.IndexFormat.UInt16) throw new InvalidOperationException("the game's troop model has changed");
            int size = troops.GetVertexBufferStride(0); var from = new byte[Vertices * size]; var list = new ushort[Indices];
            using (var b = troops.GetVertexBuffer(0)) b.GetData(from);
            using (var b = troops.GetIndexBuffer()) b.GetData(list);
            var place = new Dictionary<int, ushort>(); var points = new List<byte>(); var corners = new List<ushort>();
            foreach (var (first, count) in rifle) for (int i = first; i < first + count; i++)
            {
                int v = list[i];
                if (!place.TryGetValue(v, out ushort k)) { place[v] = k = (ushort)place.Count; for (int c = 0; c < size; c++) points.Add(from[v * size + c]); }
                corners.Add(k);
            }
            var m = new Mesh { name = "Kiowa_RackRifle" };
            m.SetVertexBufferParams(place.Count, troops.GetVertexAttributes()); m.SetVertexBufferData(points, 0, 0, points.Count);
            m.SetTriangles(corners, 0); m.RecalculateBounds(); m.UploadMeshData(true); return m;
        }
    }

    // The HUD pieces come from the Chicane, once for the flat HUD and once for the 3D one. What follows gives both the Kiowa's own numbers.
    // Skids have no gear to show, but the Gear key is the Kiowa's master arm: "gear down" locks the weapons, "gear up" frees them. So the wheel
    // icon becomes a Master Arm symbol: a solid missile over ARM when the trigger is live, a struck-out one over SAFE when it is not (blinking
    // while it changes over). Taking the game's own drawing step out also silences its raise / lower gear calls.
    internal static class MasterArm
    {
        internal static readonly int BaseMap = Shader.PropertyToID("_BaseMap");
        private static readonly Texture2D[] pictures = new Texture2D[2];
        private static readonly Sprite[] sprites = new Sprite[2];

        // The same question the game asks before it lets a weapon fire: gear up, and not standing on the ground with a weapon that is locked there.
        internal static bool Armed(Aircraft a)
        {
            if (a.gearState != LandingGear.GearState.LockedRetracted) return false;
            var station = a.weaponManager != null ? a.weaponManager.currentWeaponStation : null;
            return station == null || !station.SafetyIsOn(a);
        }
        internal static bool Lit(Aircraft a) => (a.gearState != LandingGear.GearState.Extending && a.gearState != LandingGear.GearState.Retracting) || Mathf.Sin(Time.timeSinceLevelLoad * 16f) > 0f;
        internal static Color Tint(bool armed) => armed ? ThemeManager.Active?.ColorTheme?.AllClear ?? Color.green : Color.gray;     // grey: what the game does to the name of a locked weapon

        internal static Texture2D Picture(bool armed)
        {
            int i = armed ? 1 : 0;
            if (pictures[i] != null) return pictures[i];
            using (var file = typeof(Plugin).Assembly.GetManifestResourceStream(armed ? "master_arm.png" : "master_safe.png"))
            {
                var bytes = new byte[file.Length]; int n = 0, got;
                while (n < bytes.Length && (got = file.Read(bytes, n, bytes.Length - n)) > 0) n += got;
                var t = new Texture2D(2, 2, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Trilinear, hideFlags = HideFlags.HideAndDontSave };
                ImageConversion.LoadImage(t, bytes);
                return pictures[i] = t;
            }
        }
        internal static Sprite Icon(bool armed)
        {
            int i = armed ? 1 : 0;
            if (sprites[i] == null) { var t = Picture(armed); sprites[i] = Sprite.Create(t, new Rect(0f, 0f, t.width, t.height), new Vector2(.5f, .5f)); sprites[i].hideFlags = HideFlags.HideAndDontSave; }
            return sprites[i];
        }
    }

    [HarmonyPatch(typeof(GearIndicator), nameof(GearIndicator.Refresh))]
    internal static class MasterArmFlat
    {
        private static readonly AccessTools.FieldRef<GearIndicator, Image> gearRef = AccessTools.FieldRefAccess<GearIndicator, Image>("gearIcon"), brakeRef = AccessTools.FieldRefAccess<GearIndicator, Image>("brakeIcon");
        private static readonly AccessTools.FieldRef<GearIndicator, Aircraft> aircraftRef = AccessTools.FieldRefAccess<GearIndicator, Aircraft>("aircraft");
        private static bool Prefix(GearIndicator __instance)
        {
            var a = aircraftRef(__instance); if (!Plugin.IsKiowa(a)) return true;
            var icon = gearRef(__instance); bool armed = MasterArm.Armed(a);
            brakeRef(__instance).enabled = false;
            icon.sprite = MasterArm.Icon(armed); icon.color = MasterArm.Tint(armed); icon.enabled = MasterArm.Lit(a);
            return false;
        }
    }

    [HarmonyPatch(typeof(PhysicalGearIndicator), nameof(PhysicalGearIndicator.Refresh))]
    internal static class MasterArm3D
    {
        private static readonly AccessTools.FieldRef<PhysicalGearIndicator, MeshRenderer> gearRef = AccessTools.FieldRefAccess<PhysicalGearIndicator, MeshRenderer>("gearIconRenderer"), brakeRef = AccessTools.FieldRefAccess<PhysicalGearIndicator, MeshRenderer>("brakeIconRenderer");
        private static readonly AccessTools.FieldRef<PhysicalHUDApp, Aircraft> aircraftRef = AccessTools.FieldRefAccess<PhysicalHUDApp, Aircraft>("aircraft");
        private static bool Prefix(PhysicalGearIndicator __instance)
        {
            var a = aircraftRef(__instance); if (!Plugin.IsKiowa(a)) return true;
            if (a.disabled) return false;
            var icon = gearRef(__instance); bool armed = MasterArm.Armed(a);
            brakeRef(__instance).enabled = false;
            icon.SetTexture(MasterArm.BaseMap, MasterArm.Picture(armed)); icon.SetColor(MasterArm.Tint(armed)); icon.enabled = MasterArm.Lit(a);
            return false;
        }
    }

    // Rotor speed: 395 RPM is normal here (280 on the Chicane), so the low-RPM warning and the colours move up in proportion.
    internal static class RotorNumbers { public const float Warn = 260f / 280f * 395f, Max = 285f / 280f * 395f; }

    [HarmonyPatch(typeof(RPMGauge), nameof(RPMGauge.Initialize))]
    internal static class RotorSpeedFlat
    {
        private static readonly AccessTools.FieldRef<RPMGauge, float> warnRef = AccessTools.FieldRefAccess<RPMGauge, float>("warningThreshold"), maxRef = AccessTools.FieldRefAccess<RPMGauge, float>("maxRPM");
        private static void Prefix(RPMGauge __instance, Aircraft aircraft) { if (Plugin.IsKiowa(aircraft)) { warnRef(__instance) = RotorNumbers.Warn; maxRef(__instance) = RotorNumbers.Max; } }
    }

    [HarmonyPatch(typeof(PhysicalRPMGauge), nameof(PhysicalRPMGauge.Initialize))]
    internal static class RotorSpeed3D
    {
        private static readonly AccessTools.FieldRef<PhysicalRPMGauge, float> warnRef = AccessTools.FieldRefAccess<PhysicalRPMGauge, float>("rpmWarningThreshold"), maxRef = AccessTools.FieldRefAccess<PhysicalRPMGauge, float>("maxRpm");
        private static void Prefix(PhysicalRPMGauge __instance, Aircraft aircraft) { if (Plugin.IsKiowa(aircraft)) { warnRef(__instance) = RotorNumbers.Warn; maxRef(__instance) = RotorNumbers.Max; } }
    }

    // Overspeed: 245 km/h, just past the Kiowa's top level speed of 225.
    [HarmonyPatch(typeof(SpeedGauge), nameof(SpeedGauge.Initialize))]
    internal static class OverspeedFlat
    {
        internal const float Limit = 245f / 3.6f;
        private static readonly AccessTools.FieldRef<SpeedGauge, float> limitRef = AccessTools.FieldRefAccess<SpeedGauge, float>("overspeedThreshold");
        private static void Prefix(SpeedGauge __instance, Aircraft aircraft) { if (Plugin.IsKiowa(aircraft)) limitRef(__instance) = Limit; }
    }

    [HarmonyPatch(typeof(PhysicalSpeedGauge), nameof(PhysicalSpeedGauge.Initialize))]
    internal static class Overspeed3D { private static void Prefix(PhysicalSpeedGauge __instance, Aircraft aircraft) { if (Plugin.IsKiowa(aircraft)) __instance.OverspeedThreshold = OverspeedFlat.Limit; } }

    // The flat HUD already says COLLECTIVE on helicopters; the 3D one says THROTTLE.
    [HarmonyPatch(typeof(PhysicalThrottleGauge), nameof(PhysicalThrottleGauge.Initialize))]
    internal static class CollectiveLabel
    {
        private static readonly AccessTools.FieldRef<PhysicalThrottleGauge, TextMeshPro> labelRef = AccessTools.FieldRefAccess<PhysicalThrottleGauge, TextMeshPro>("throttleLabel");
        private static void Postfix(PhysicalThrottleGauge __instance, Aircraft aircraft)
        {
            if (!Plugin.IsKiowa(aircraft)) return;
            var t = labelRef(__instance); t.textWrappingMode = TextWrappingModes.NoWrap; t.text = "COLLECTIVE";
        }
    }

    // The game checks the main rotor's blades against everything they sweep, but a tail rotor only takes damage from the jolt in the first instant of a collision,
    // which is often next to nothing. On the Kiowa a turning tail rotor that touches anything solid breaks: the first touch stops it (tail rotor failure), more tear it off.
    [HarmonyPatch(typeof(DuctedFan), "OnEnable")]
    internal static class FitTailStrike
    {
        private static readonly AccessTools.FieldRef<DuctedFan, UnitPart> partRef = AccessTools.FieldRefAccess<DuctedFan, UnitPart>("unitPart");
        private static void Postfix(DuctedFan __instance)
        {
            var part = partRef(__instance);
            if (part == null || !Plugin.IsKiowa(part.parentUnit as Aircraft) || part.GetComponent<TailStrike>() != null) return;
            part.gameObject.AddComponent<TailStrike>().Fit(__instance, part);
        }
    }

    internal sealed class TailStrike : MonoBehaviour
    {
        private const float MinSpeed = 0.15f, Damage = 60f, Pause = 0.4f;      // share of full rotor speed; hit points per touch (it fails below 50 of 100); seconds between touches
        private DuctedFan fan; private UnitPart part; private float next;
        internal void Fit(DuctedFan f, UnitPart p) { fan = f; part = p; }

        private void OnCollisionEnter(Collision c) => Touch(c);
        private void OnCollisionStay(Collision c) => Touch(c);

        private void Touch(Collision c)
        {
            if (fan == null || part == null || Time.time < next || fan.GetRPMRatio() < MinSpeed) return;
            var unit = part.parentUnit;
            if (unit == null || !unit.LocalSim) return;                        // only the machine that flies this aircraft decides
            var other = c.collider != null ? c.collider.GetComponentInParent<UnitPart>() : null;
            if (other != null && other.parentUnit == unit) return;             // a loose piece of our own
            next = Time.time + Pause;
            if (unit.IsServer) part.TakeDamage(0f, 0f, 1f, 0f, Damage, PersistentID.None);
            else unit.Damage(part.id, new DamageInfo(0f, 0f, 0f, Damage));
        }
    }

    // What AI-flown Kiowas carry: the user's seven loads (2026-12-27), one picked at random by the game. They are put together here, out of the pylon lists of the aircraft
    // itself, because Blueprinter cannot carry a loadout: a slot is a value, it would write the weapon into a copy. The default load has the same problem and is mended too.
    [HarmonyPatch(typeof(AircraftParameters), nameof(AircraftParameters.GetRandomStandardLoadout))]
    internal static class AiLoadouts
    {
        private const float Fuel = .4f; private const string Sight = "Kiowa_MMS", Radar = "Kiowa_MMR"; private static bool tried;
        private static readonly string[] places = { "Left Pylon", "Right Pylon", "Left End Pylon", "Right End Pylon", "Mast" };
        private static readonly string[] usual = { "AGM1_double_compact", "AGM1_double_compact", null, null, Sight };
        private static readonly (string name, string[] load)[] loads =
        {
            ("Scout", new[] { "AGM_scanner1_double_compact", "AGM1_double_compact", "IRMS1_single", "IRMS1_single", Sight }),
            ("Tank Hunter", new[] { "Kiowa_ATGM1_octo", "Kiowa_ATGM1_octo", "AGM1_single", "AGM1_single", Sight }),
            ("Missile Strike", new[] { "AGM1_quad", "AGM1_quad", "IRMS1_single", "IRMS1_single", Sight }),
            ("Rocket Attack", new[] { "Kiowa_RocketPod1_double", "Kiowa_RocketPod1_double", "IRMS1_single", "IRMS1_single", Sight }),
            ("Close Support", new[] { "gunpod_20mm", "RocketPod1_single", "IRMS1_single", "IRMS1_single", Sight }),
            ("Heavy Strike", new[] { "AGM_heavy_single", "AGM_heavy_single", "AGM1_single", "AGM1_single", Sight }),
            ("Air Patrol", new[] { "Kiowa_AAM3_double", "Kiowa_AAM3_double", "IRMS1_single", "IRMS1_single", Radar }),
        };

        private static void Prefix(AircraftParameters __instance, AircraftDefinition definition) { if (!tried && definition != null && definition.jsonKey == Plugin.JsonKey) Fill(__instance, definition.unitPrefab.GetComponent<Aircraft>().weaponManager.hardpointSets); }
        internal static void Fit(Aircraft a) { if (!tried) Fill(a.definition.aircraftParameters, a.weaponManager.hardpointSets); }

        private static void Fill(AircraftParameters p, HardpointSet[] sets)
        {
            tried = true; var done = new List<StandardLoadout>();
            foreach (var (name, load) in loads) try { done.Add(new StandardLoadout { Name = name, FuelRatio = Fuel, loadout = Make(sets, load) }); } catch (Exception e) { Plugin.Log?.LogWarning("AI loadout " + name + " left out: " + e.Message); }
            p.StandardLoadouts = done.ToArray();
            try { p.DefaultPlayerLoadout = Make(sets, usual); } catch (Exception e) { Plugin.Log?.LogWarning("Default loadout left as it is: " + e.Message); }
            Plugin.Log?.LogInfo(done.Count + " AI loadouts ready");
        }

        private static Loadout Make(HardpointSet[] sets, string[] load)
        {
            var mounts = new List<Loadout.Mount>();
            for (int i = 0; i < sets.Length; i++)
            {
                if (i >= places.Length || sets[i].name != places[i]) throw new InvalidOperationException("no weapon place for " + sets[i].name);
                var w = load[i] == null ? null : sets[i].weaponOptions.Find(o => o != null && o.jsonKey == load[i]);
                if (load[i] != null && w == null) throw new InvalidOperationException(load[i] + " is not offered at " + places[i]);
                mounts.Add(new Loadout.Mount(w));
            }
            if (mounts.Count != load.Length) throw new InvalidOperationException("a weapon place is missing");
            return new Loadout(mounts);
        }
    }

    // Lights in the blade tips of both rotors, lit only while the nav lights are: green, or red when she flies for PALA. The game draws a rotor with one of two materials (blades
    // standing still or turning slowly, and the blur); this hands it glowing twins of both, which the prefab carries on the hidden "tipLights"
    // object, and takes them back when the lights go out. A blade section that has been shot off goes dark.
    [HarmonyPatch(typeof(NavLights), "Awake")]
    internal static class FitTipLights
    {
        private static readonly AccessTools.FieldRef<NavLights, Aircraft> aircraftRef = AccessTools.FieldRefAccess<NavLights, Aircraft>("aircraft");
        private static void Postfix(NavLights __instance) { var a = aircraftRef(__instance); if (!Plugin.IsKiowa(a)) return; SeeThrough.Restore(a); RackRifles.Fit(a); AiLoadouts.Fit(a); __instance.gameObject.AddComponent<TipLights>().Fit(a, __instance); }
    }

    internal sealed class TipLights : MonoBehaviour
    {
        private static readonly Type segmentType = AccessTools.Inner(typeof(SwashRotor), "RotorSegment");
        private static readonly System.Reflection.FieldInfo segmentsF = AccessTools.Field(typeof(SwashRotor), "segments"), slowF = AccessTools.Field(segmentType, "slowMaterial"), fastF = AccessTools.Field(segmentType, "fastMaterial"),
            rendererF = AccessTools.Field(segmentType, "meshRenderer"), blurredF = AccessTools.Field(segmentType, "blurred"), detachedF = AccessTools.Field(segmentType, "detached"),
            lampsF = AccessTools.Field(typeof(NavLights), "navLights"), glowF = AccessTools.Field(AccessTools.Inner(typeof(NavLights), "NavLight"), "objects");
        private static readonly AccessTools.FieldRef<DuctedFan, MeshRenderer> fanRendererRef = AccessTools.FieldRefAccess<DuctedFan, MeshRenderer>("meshRenderer");
        private static readonly AccessTools.FieldRef<DuctedFan, MeshFilter> fanFilterRef = AccessTools.FieldRefAccess<DuctedFan, MeshFilter>("meshFilter");
        private static readonly AccessTools.FieldRef<DuctedFan, Mesh> fanFastMeshRef = AccessTools.FieldRefAccess<DuctedFan, Mesh>("fastMesh");
        private static readonly AccessTools.FieldRef<DuctedFan, Material> fanSlowRef = AccessTools.FieldRefAccess<DuctedFan, Material>("slowMaterial"), fanFastRef = AccessTools.FieldRefAccess<DuctedFan, Material>("fastMaterial");

        // every material the game may put on a main blade or on the tail rotor
        internal static IEnumerable<Material> MaterialsOf(SwashRotor blade) { var all = (Array)segmentsF.GetValue(blade); if (all != null) foreach (var s in all) { yield return (Material)slowF.GetValue(s); yield return (Material)fastF.GetValue(s); } }
        internal static IEnumerable<Material> MaterialsOf(DuctedFan fan) { yield return fanSlowRef(fan); yield return fanFastRef(fan); }

        private sealed class Tip { public object segment; public MeshRenderer renderer; public Material slow, fast; public bool dark; }

        private readonly List<Tip> tips = new List<Tip>();
        private readonly List<GameObject> glows = new List<GameObject>();
        private DuctedFan tail;
        private Material tailSlow, tailFast;
        private Material[] lit;                                        // main slow, main fast, tail slow, tail fast: the set in use
        private Material[] green; private static Material[] red;       // the red set is shared by all Kiowas
        private Aircraft aircraft; private bool on, pala;

        internal void Fit(Aircraft aircraft, NavLights lights)
        {
            this.aircraft = aircraft;
            var carrier = aircraft.transform.Find("tipLights");
            lit = carrier != null ? carrier.GetComponent<MeshRenderer>().sharedMaterials : null;
            if (lit == null || lit.Length != 4 || Array.Exists(lit, m => m == null)) { Plugin.Log.LogWarning("Rotor-tip light materials not found: blade tips stay dark."); enabled = false; return; }
            green = lit;
            foreach (var lamp in (Array)lampsF.GetValue(lights)) foreach (var g in (GameObject[])glowF.GetValue(lamp)) if (g != null) glows.Add(g);
            foreach (var blade in aircraft.GetComponentsInChildren<SwashRotor>(true))
            {
                var all = (Array)segmentsF.GetValue(blade);
                if (all == null || all.Length == 0) continue;
                var s = all.GetValue(all.Length - 1);                  // outermost section
                tips.Add(new Tip { segment = s, renderer = (MeshRenderer)rendererF.GetValue(s), slow = (Material)slowF.GetValue(s), fast = (Material)fastF.GetValue(s) });
            }
            foreach (var fan in aircraft.GetComponentsInChildren<DuctedFan>(true)) if (fanRendererRef(fan) != null) { tail = fan; tailSlow = fanSlowRef(fan); tailFast = fanFastRef(fan); break; }
        }

        private void Update()
        {
            bool want = false;
            foreach (var g in glows) if (g != null && g.activeSelf) { want = true; break; }
            bool painted = Side();                                     // the game sets the side a moment after she appears
            if (want != on || painted) { on = want; foreach (var t in tips) Show(t, on); ShowTail(on); }
            if (on) foreach (var t in tips) if (!t.dark && (bool)detachedF.GetValue(t.segment)) { Show(t, false); t.dark = true; }
        }

        private bool Side()
        {
            var hq = aircraft != null ? aircraft.NetworkHQ : null; bool p = hq != null && hq.faction != null && hq.faction.factionName == "Primeva";      // the game's name for PALA
            if (p == pala) return false;
            if (p && (red == null || Array.Exists(red, m => m == null))) red = Array.ConvertAll(green, SeeThrough.Red);
            pala = p; lit = p ? red : green; return true;
        }

        private void Show(Tip t, bool light)
        {
            if (t.dark || t.renderer == null) return;
            slowF.SetValue(t.segment, light ? lit[0] : t.slow); fastF.SetValue(t.segment, light ? lit[1] : t.fast);
            bool blur = (bool)blurredF.GetValue(t.segment) && !(bool)detachedF.GetValue(t.segment);
            t.renderer.sharedMaterial = (Material)(blur ? fastF : slowF).GetValue(t.segment);
        }

        private void ShowTail(bool light)
        {
            if (tail == null || fanRendererRef(tail) == null) return;
            fanSlowRef(tail) = light ? lit[2] : tailSlow; fanFastRef(tail) = light ? lit[3] : tailFast;
            fanRendererRef(tail).sharedMaterial = fanFilterRef(tail).sharedMesh == fanFastMeshRef(tail) ? fanFastRef(tail) : fanSlowRef(tail);
        }
    }

    // Every hangar that offers the SAH-46 Chicane (ships, helipads, airbases, both factions) also offers the Kiowa.
    [HarmonyPatch(typeof(Airbase), "AddHangar")]
    internal static class HangarAvailability
    {
        private static AircraftDefinition kiowa;
        private static readonly AccessTools.FieldRef<Hangar, AircraftDefinition[]> avail = AccessTools.FieldRefAccess<Hangar, AircraftDefinition[]>("availableAircraft");

        private static void Prefix(Hangar hangar)
        {
            if (hangar == null || avail(hangar) == null) return;
            if (kiowa == null)
            {
                if (Encyclopedia.Lookup == null || !Encyclopedia.Lookup.TryGetValue(Plugin.JsonKey, out var d)) return;
                kiowa = d as AircraftDefinition;
                if (kiowa == null) return;
            }
            bool hasChicane = false;
            foreach (var a in avail(hangar))
            {
                if (a == kiowa) return;
                if (a != null && a.jsonKey == "AttackHelo1") hasChicane = true;
            }
            if (hasChicane) avail(hangar) = avail(hangar).AddToArray(kiowa);
        }
    }

    // Turns the mast sight's ball. Whoever flies the aircraft sees it point exactly where their target camera looks (the
    // Chicane's nose ball IS its camera mount, so it does the same). Other players' and AI Kiowas aim at their first
    // target, which the game shares with everyone. Tilt stops at the real sight's +-30 deg (the neck is in the way
    // beyond that; the camera picture itself keeps tracking). Turning is unlimited, so it never has to unwind mid-orbit.
    internal sealed class MastSight : MonoBehaviour
    {
        private const float PitchLimit = 30f, YawRate = 240f, PitchRate = 120f, StowRate = 45f, HoldTime = 4f;
        private static readonly ConditionalWeakTable<Aircraft, MastSight> fitted = new ConditionalWeakTable<Aircraft, MastSight>();
        private static readonly AccessTools.FieldRef<TargetCam, Camera> camRef = AccessTools.FieldRefAccess<TargetCam, Camera>("cam");
        private static readonly AccessTools.FieldRef<TargetCam, TargetCam.CamMode> modeRef = AccessTools.FieldRefAccess<TargetCam, TargetCam.CamMode>("currentMode");

        private Aircraft aircraft;
        private UnitPart hub;
        private Transform yaw, pitch;
        private float yawAngle, pitchAngle, lastAim = float.NegativeInfinity;
        internal Transform SightPoint { get; private set; }

        // The hub stops being a child of the aircraft in full flight physics, so the sight is remembered when it is fitted.
        internal static MastSight Of(Aircraft a) => a != null && fitted.TryGetValue(a, out var m) && m != null ? m : null;
        internal bool Working => aircraft != null && !aircraft.disabled && hub != null && !hub.IsDetached();

        internal static void Fit(GameObject mount, Aircraft aircraft, UnitPart hub)
        {
            var yaw = mount.transform.Find("mms_yaw");
            if (yaw == null) return;
            var m = mount.AddComponent<MastSight>();
            m.aircraft = aircraft; m.hub = hub; m.yaw = yaw;
            m.pitch = yaw.Find("mms_pitch"); m.SightPoint = mount.transform.Find("sightPoint");
            fitted.Remove(aircraft); fitted.Add(aircraft, m);
            MastOptics.Boost(aircraft, m.SightPoint);
        }

        private void OnDestroy() { if (aircraft != null && fitted.TryGetValue(aircraft, out var m) && ReferenceEquals(m, this)) MastOptics.Restore(aircraft); }      // rearmed without it; a newly fitted sight keeps its own boost

        private bool AimDirection(out Vector3 dir)
        {
            dir = default;
            var tc = aircraft.targetCam;
            if (tc != null && aircraft.Player != null && aircraft.Player.IsLocalPlayer)      // our own aircraft (the host also has an unused camera on AI ones)
            {
                var cam = camRef(tc); var mount = tc.GetCamMount();
                if (cam == null || !cam.enabled || modeRef(tc) == TargetCam.CamMode.landingMode || mount == null) return false;
                dir = mount.forward;
                return true;
            }
            var targets = aircraft.weaponManager != null ? aircraft.weaponManager.GetTargetList() : null;
            if (targets == null || targets.Count == 0 || targets[0] == null) return false;
            dir = targets[0].transform.position - SightPoint.position;
            return dir.sqrMagnitude > 1f;
        }

        private void LateUpdate()
        {
            if (!Working) { MastOptics.Restore(aircraft); enabled = false; return; }                 // shot off or dead: stays as it was
            float dt = Time.deltaTime, wantYaw = yawAngle, wantPitch = pitchAngle, yawRate = YawRate, pitchRate = PitchRate;
            if (AimDirection(out var dir))
            {
                lastAim = Time.time;
                var d = transform.InverseTransformDirection(dir.normalized);
                float flat = Mathf.Sqrt(d.x * d.x + d.z * d.z);
                if (flat > 0.05f) wantYaw = yawAngle + Mathf.DeltaAngle(yawAngle, Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg);
                wantPitch = Mathf.Clamp(-Mathf.Atan2(d.y, flat) * Mathf.Rad2Deg, -PitchLimit, PitchLimit);
            }
            else if (Time.time - lastAim > HoldTime) { wantYaw = yawAngle + Mathf.DeltaAngle(yawAngle, 0f); wantPitch = 0f; yawRate = pitchRate = StowRate; }   // no target: back to straight ahead
            if (wantYaw == yawAngle && wantPitch == pitchAngle) return;
            yawAngle = Mathf.Repeat(Mathf.MoveTowards(yawAngle, wantYaw, yawRate * dt) + 180f, 360f) - 180f;
            pitchAngle = Mathf.MoveTowards(pitchAngle, wantPitch, pitchRate * dt);
            yaw.localEulerAngles = new Vector3(0f, yawAngle, 0f);
            pitch.localEulerAngles = new Vector3(pitchAngle, 0f, 0f);
        }
    }

    [HarmonyPatch(typeof(Hardpoint), nameof(Hardpoint.SpawnMount))]
    internal static class FitMount
    {
        private static void Postfix(Hardpoint __instance, Aircraft aircraft, GameObject __result)
        {
            if (__result == null || !Plugin.IsKiowa(aircraft)) return;
            MastSight.Fit(__result, aircraft, __instance.part);
            MastRadar.Fit(__result, aircraft, __instance.part);
            var seat = __instance.transform.Find("seat_" + (__instance.mount.WeaponMount != null ? __instance.mount.WeaponMount.jsonKey : ""));      // hang the weapon from its adapter instead of straight on the rack
            if (seat != null) __result.transform.localPosition = seat.localPosition;
        }
    }

    // One flare per press of the countermeasure button: holding it down does nothing more until it is let go. The game calls Fire on every
    // physics step while the button is down, so a gap in those calls means a new press. AI pilots hold the button for as long as a missile is
    // coming, so theirs are spaced out instead, to make 16 flares last.
    [HarmonyPatch(typeof(FlareEjector), nameof(FlareEjector.Fire))]
    internal static class OneFlarePerPress
    {
        private const float AiSpacing = 0.6f;
        private sealed class Button { public float lastCall = float.NegativeInfinity; public bool waiting; }

        private static readonly ConditionalWeakTable<FlareEjector, Button> buttons = new ConditionalWeakTable<FlareEjector, Button>();
        private static readonly AccessTools.FieldRef<FlareEjector, float> lastFlareRef = AccessTools.FieldRefAccess<FlareEjector, float>("lastEjectionTime");

        private static bool Prefix(FlareEjector __instance)
        {
            var ac = __instance.aircraft;
            if (!Plugin.IsKiowa(ac)) return true;
            if (ac.Player == null) return Time.timeSinceLevelLoad - lastFlareRef(__instance) >= AiSpacing;
            var b = buttons.GetOrCreateValue(__instance);
            if (Time.fixedTime - b.lastCall > Time.fixedDeltaTime * 1.5f) b.waiting = true;
            b.lastCall = Time.fixedTime;
            return b.waiting;
        }

        private static void Postfix(FlareEjector __instance)
        {
            if (lastFlareRef(__instance) == Time.timeSinceLevelLoad && buttons.TryGetValue(__instance, out var b)) b.waiting = false;      // it went off
        }
    }

    // What the mast sight does for the crew: spots targets out to 20 km instead of 10 and adds four laser markers to the hull's one, both
    // working from the ball above the rotor. The game sees a target at (its own visibility) x (magnification), capped at the range: a tank or
    // truck is 6 km x 3.5 = the full 20 km, light vehicles and aircraft less. Without the sight everything is back to the hull's own values.
    internal static class MastOptics
    {
        private const float Range = 20000f, Magnification = 3.5f;
        private const int ExtraMarkers = 4;

        private sealed class Hull { public TargetDetector eyes; public LaserDesignator laser; public float range, magnification; public int markers; public Transform eyePoint, laserPoint; }

        private static readonly ConditionalWeakTable<Aircraft, Hull> hulls = new ConditionalWeakTable<Aircraft, Hull>();
        private static readonly AccessTools.FieldRef<TargetDetector, float> rangeRef = AccessTools.FieldRefAccess<TargetDetector, float>("visualRange");
        private static readonly AccessTools.FieldRef<TargetDetector, float> magRef = AccessTools.FieldRefAccess<TargetDetector, float>("magnification");
        private static readonly AccessTools.FieldRef<TargetDetector, Transform> eyeRef = AccessTools.FieldRefAccess<TargetDetector, Transform>("scanner");
        private static readonly AccessTools.FieldRef<LaserDesignator, int> markersRef = AccessTools.FieldRefAccess<LaserDesignator, int>("maxTargets");
        private static readonly AccessTools.FieldRef<LaserDesignator, Transform> laserRef = AccessTools.FieldRefAccess<LaserDesignator, Transform>("xform");

        internal static void Boost(Aircraft a, Transform sight)
        {
            if (sight == null) return;
            if (!hulls.TryGetValue(a, out var h))                       // the hull's own values, noted once before anything changes them
            {
                h = new Hull { eyes = a.GetComponent<TargetDetector>(), laser = a.GetLaserDesignator() };
                if (h.eyes != null) { h.range = rangeRef(h.eyes); h.magnification = magRef(h.eyes); h.eyePoint = eyeRef(h.eyes); }
                if (h.laser != null) { h.markers = markersRef(h.laser); h.laserPoint = h.laser.transform; }
                hulls.Add(a, h);
            }
            Apply(h, Range, Magnification, h.markers + ExtraMarkers, sight, sight);
        }

        internal static void Restore(Aircraft a)
        {
            if (a != null && hulls.TryGetValue(a, out var h)) Apply(h, h.range, h.magnification, h.markers, h.eyePoint, h.laserPoint);
        }

        private static void Apply(Hull h, float range, float magnification, int markers, Transform eye, Transform laser)
        {
            if (h.eyes != null) { rangeRef(h.eyes) = range; magRef(h.eyes) = magnification; eyeRef(h.eyes) = eye; }
            if (h.laser != null) { markersRef(h.laser) = markers; laserRef(h.laser) = laser; }
        }
    }

    // The mast radar's cockpit side. The game's screen only listens to a radar that was there when the screen was made, plots its contacts
    // in the wrong place away from the map's centre, and drops the crew's own sightings. On the Kiowa both sources are plotted the way the
    // optical one is, and the sweep line shows only while the radar is on. Shoot the rotor hub off and the radar goes dead with it.
    internal sealed class MastRadar : MonoBehaviour
    {
        internal static readonly ConditionalWeakTable<Aircraft, TacScreen> Screens = new ConditionalWeakTable<Aircraft, TacScreen>();
        internal static readonly AccessTools.FieldRef<TacScreen, TargetDetector> sourceRef = AccessTools.FieldRefAccess<TacScreen, TargetDetector>("opticalScanner");
        internal static readonly AccessTools.FieldRef<TacScreen, UnityEngine.UI.Image> sweepRef = AccessTools.FieldRefAccess<TacScreen, UnityEngine.UI.Image>("scanLine");
        internal static readonly System.Reflection.MethodInfo Plot = AccessTools.Method(typeof(TacScreen), "TacScreen_OnOpticalScan");
        private const float PlotDelay = 0.4f;                          // a scan's answers arrive a few frames after it starts

        private Radar radar;
        private Aircraft aircraft;
        private UnitPart hub;

        internal static void Fit(GameObject mount, Aircraft aircraft, UnitPart hub)
        {
            var radar = mount.GetComponentInChildren<Radar>();
            if (radar == null) return;
            var m = mount.AddComponent<MastRadar>();
            m.radar = radar; m.aircraft = aircraft; m.hub = hub;
            radar.onScan += m.Scanned;
        }

        private TacScreen Screen => aircraft != null && Screens.TryGetValue(aircraft, out var s) && s != null ? s : null;

        private void Scanned() { if (Screen != null) { CancelInvoke(nameof(Draw)); Invoke(nameof(Draw), PlotDelay); } }

        private void Draw()
        {
            var s = Screen;
            if (s == null || radar == null || !radar.activated) return;
            var own = sourceRef(s);
            sourceRef(s) = radar;
            try { Plot.Invoke(s, null); } finally { sourceRef(s) = own; }
        }

        private void Update()
        {
            if (radar != null && radar.activated && hub != null && hub.IsDetached()) radar.activated = false;
            var s = Screen;
            if (s != null) sweepRef(s).enabled = radar != null && radar.activated;
        }

        private void OnDestroy()
        {
            if (radar != null) radar.onScan -= Scanned;
            var s = Screen;
            if (s != null) sweepRef(s).enabled = false;
        }
    }

    [HarmonyPatch(typeof(TacScreen), "TacScreen_OnRadarScan")]
    internal static class MastRadarPlot
    {
        private static readonly AccessTools.FieldRef<TacScreen, Aircraft> aircraftRef = AccessTools.FieldRefAccess<TacScreen, Aircraft>("aircraft");
        private static bool Prefix(TacScreen __instance) => !Plugin.IsKiowa(aircraftRef(__instance));       // MastRadar draws it instead
    }

    // With the mast-mounted sight fitted, the targeting camera looks from the sight ball instead of the nose.
    [HarmonyPatch(typeof(TargetCam), "Update")]
    internal static class MastSightCamera
    {
        private sealed class State { public Vector3 fwdHome, rearHome; }

        private static readonly ConditionalWeakTable<TargetCam, State> states = new ConditionalWeakTable<TargetCam, State>();
        private static readonly AccessTools.FieldRef<TargetCam, Aircraft> aircraftRef = AccessTools.FieldRefAccess<TargetCam, Aircraft>("aircraft");
        private static readonly AccessTools.FieldRef<TargetCam, Transform> fwdRef = AccessTools.FieldRefAccess<TargetCam, Transform>("camMountForward");
        private static readonly AccessTools.FieldRef<TargetCam, Transform> rearRef = AccessTools.FieldRefAccess<TargetCam, Transform>("camMountRear");

        private static void Prefix(TargetCam __instance)                // before the game aims, so it aims from the right place
        {
            var ac = aircraftRef(__instance);
            if (!Plugin.IsKiowa(ac)) return;
            var fwd = fwdRef(__instance); var rear = rearRef(__instance);
            if (fwd == null || rear == null) return;
            if (!states.TryGetValue(__instance, out var s))
            {
                s = new State { fwdHome = fwd.localPosition, rearHome = rear.localPosition };
                states.Add(__instance, s);
            }
            var sight = MastSight.Of(ac);
            if (sight != null && sight.Working && sight.SightPoint != null) fwd.position = rear.position = sight.SightPoint.position;
            else { fwd.localPosition = s.fwdHome; rear.localPosition = s.rearHome; }      // no sight, or the hub was shot off: nose camera
        }
    }

    // The game's pylon boxes only change colour ("WEAPON / ARMED" is fixed text). On the Kiowa's screen they name what hangs there and count it.
    // Runs when the game itself refreshes the boxes: on spawn, after firing and after rearming.
    [HarmonyPatch(typeof(PylonIndicator), "UpdateImages")]
    internal static class PylonReadout
    {
        private static readonly AccessTools.FieldRef<PylonIndicator, Aircraft> aircraftRef = AccessTools.FieldRefAccess<PylonIndicator, Aircraft>("attachedAircraft");

        private static void Postfix(PylonIndicator __instance)
        {
            var ac = aircraftRef(__instance);
            if (!Plugin.IsKiowa(ac)) return;
            Fill(__instance.transform.Find("Box_PylonR"), ac, 0);
            Fill(__instance.transform.Find("Box_PylonL"), ac, 1);
        }

        private static WeaponMount PodOn(Aircraft ac, int index)
        {
            foreach (var set in ac.weaponManager.hardpointSets)
                foreach (var h in set.hardpoints)
                    if (h.HardpointIndex == index) return h.mount.WeaponMount;
            return null;
        }

        private static void Fill(Transform box, Aircraft ac, int index)
        {
            if (box == null) return;
            string name = "EMPTY", count = "-";
            if (ac.weaponManager.HardpointsIndexes.TryGetValue(index, out var weapons))
            {
                int ammo = 0, full = 0;
                foreach (var w in weapons)
                {
                    if (w == null) continue;
                    ammo += w.ammo; full += w.GetFullAmmo();
                    if (w.info != null) name = string.IsNullOrEmpty(w.info.shortName) ? w.info.weaponName : w.info.shortName;
                }
                if (full > 0) count = ammo + " / " + full;
            }
            else if (PodOn(ac, index) is WeaponMount pod) name = pod.mountName.ToUpperInvariant();      // the ECM pod is no weapon to the game, so it isn't in that list
            box.Find("WPN").GetComponent<TMPro.TextMeshProUGUI>().text = name;
            box.Find("Value").GetComponent<TMPro.TextMeshProUGUI>().text = count;
        }
    }

    // Our screen page is a changed copy of the Ibis one. Three things on it can't travel through Blueprinter: the start-up text
    // sequence, the start-up video and the backdrop picture. They are taken from the Ibis itself when the page is created.
    [HarmonyPatch(typeof(TacScreen), nameof(TacScreen.Initialize))]
    internal static class ScreenStartup
    {
        private static readonly AccessTools.FieldRef<Cockpit, GameObject> pageRef = AccessTools.FieldRefAccess<Cockpit, GameObject>("tacScreenUIPrefab");
        private static readonly AccessTools.FieldRef<BootHandler, BootSequence> sequenceRef = AccessTools.FieldRefAccess<BootHandler, BootSequence>("bootSequence");
        private static readonly AccessTools.FieldRef<BootHandler, UnityEngine.Video.VideoPlayer> videoRef = AccessTools.FieldRefAccess<BootHandler, UnityEngine.Video.VideoPlayer>("bootVideoPlayer");

        private static void Prefix(TacScreen __instance, Aircraft aircraft)
        {
            if (!Plugin.IsKiowa(aircraft)) return;
            var boot = __instance.GetComponentInChildren<BootHandler>(true);
            if (boot == null) return;
            BootHandler donor = null; Transform donorPage = null;
            if (Encyclopedia.Lookup != null && Encyclopedia.Lookup.TryGetValue("UtilityHelo1", out var d) && d is AircraftDefinition ibis && ibis.unitPrefab != null)
            {
                var cockpit = ibis.unitPrefab.GetComponentInChildren<Cockpit>(true);
                var page = cockpit != null ? pageRef(cockpit) : null;
                if (page != null) { donorPage = page.transform; donor = page.GetComponentInChildren<BootHandler>(true); }
            }
            if (donor == null || sequenceRef(donor) == null)
            {
                Plugin.Log.LogWarning("Ibis start-up screens not found: Kiowa screens skip the boot sequence.");
                boot.gameObject.SetActive(false);                       // screens simply come on
                return;
            }
            sequenceRef(boot) = sequenceRef(donor);
            if (videoRef(boot) != null && videoRef(boot).clip == null && videoRef(donor) != null) videoRef(boot).clip = videoRef(donor).clip;   // the Kiowa brings its own film; the Ibis one only if that is missing
            var back = __instance.transform.Find("Canvas/Background"); var donorBack = donorPage.Find("Canvas/Background");
            if (back != null && donorBack != null) back.GetComponent<UnityEngine.UI.Image>().sprite = donorBack.GetComponent<UnityEngine.UI.Image>().sprite;
        }

        private static void Postfix(TacScreen __instance, Aircraft aircraft)
        {
            if (!Plugin.IsKiowa(aircraft)) return;
            MastRadar.Screens.Remove(aircraft); MastRadar.Screens.Add(aircraft, __instance);
            if (MastRadar.sourceRef(__instance) != null) return;       // no radar at take-off: the game already listens to the crew's own eyes
            var eyes = aircraft.GetComponent<TargetDetector>();
            if (eyes == null) return;
            MastRadar.sourceRef(__instance) = eyes;                    // the game unhooks this again when the screen goes
            eyes.onScan += AccessTools.MethodDelegate<Action>(MastRadar.Plot, __instance);
        }
    }
}
