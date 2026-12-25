OH-58G KIOWA CHIEF - MOD KIT (Nuclear Option)

MODEL
  OH58D_Kiowa.fbx             the whole aircraft: 72 meshes, 52,590 triangles, textures linked
                              (keep the Textures folder next to it)
  OH58D_Kiowa_Extras.fbx      collision shapes, internals seen when parts break, simple interior,
                              inside glass, spinning-rotor discs. Same position as the aircraft.
  OH58D_Kiowa_MastHeads.fbx   mast-top radar and jammer (the mast sight is on the aircraft)
  OH58D_Kiowa_PylonRacks.fbx  weapon racks, left and right, without weapons

  Units: metres. Origin: under the rotor mast, 1.25 m above the ground.
  Nose points to -Y in Blender and +Z in Unity.
  Parts keep their game names and sit on their own pivots (doors on hinges, blades in four
  sections, sight turns and tilts).
  Metallic and roughness are separate maps. For Unity, put 1 - roughness in the alpha of metallic.

  Left out because they belong to the game: the two rifles between the seats, the weapons and
  the game's metal textures on the internals (plain colours here).

MAST SIGHT CHANGED (December 2026)
  This folder has the remodelled mast sight, for mod version 1.0.1 and later. Version 1.0.0
  still has the old sight. The aircraft's own part of the sheet is exactly the same as before,
  so older liveries keep working; only the sight's small area needs repainting.
  To update an older livery: put sight_only.png on top of it as a layer, recolour it to match.

LIVERIES  (Livery_Template folder)
  blank_template.png   4096 x 4096 grey paint with dirt and panel wear, no markings. Paint on this.
  uv_guide.png / .svg  see-through overlay: part names, outlines, yellow arrow to the nose (FWD) or up
  sight_only.png       just the mast sight's pieces in grey, the rest transparent
  skin_ao.png          soft shadows, useful as a multiply layer while painting (do not bake it in)
  The four finished liveries are in Textures (livery_*.png) as examples.

  1. Open blank_template.png, put uv_guide.png on top as a layer, paint in between.
  2. Hide the guide, save as a 4096 x 4096 PNG.
  3. Check it by swapping it for livery_boscali_drab.png on the FBX's Kiowa_Skin material.
  4. For the game, build it as an Aircraft Livery with the aircraft name exactly:
     OH-58G Kiowa Chief
     (This step has not been tested on this aircraft yet.)

  The same sheet covers left and right separately, so text is never mirrored.
  The rotor blades and the cockpit use their own textures and are not on this sheet.
