OH-58G KIOWA CHIEF - LIVERY TEMPLATE (Nuclear Option)

SkinTemplateKiowa.fbx   painted shell only, same layout as the Revoker template
  Kiowa_Shell           the airframe: one mesh, one material
  MastHead_Sight        mast sight, painted from the same sheet as the airframe
  MastHead_Radar        \ alternative mast heads, parked beside the sight.
  MastHead_Jammer       / Set X to 0 (and hide the sight) to see one on the mast.

Kiowa_skin_base.png     PAINT THIS ONE: 4096 x 4096, grey with dirt and panel wear, no markings
uv_guide.png / .svg     see-through overlay: part names, outlines, arrows to the nose (FWD) or up
sight_only.png          just the mast sight's pieces in grey, the rest transparent
Kiowa_skin_*.png        normal, metallic, roughness, soft shadows (for the preview, no need to edit)
masthead_*.png          preview textures of the radar and jammer
Example_Liveries        the four finished liveries, on the same sheet

MAST SIGHT CHANGED (December 2026)
  This folder has the remodelled mast sight, for mod version 1.0.1 and later. Version 1.0.0
  still has the old sight. The aircraft's own part of the sheet is exactly the same as before,
  so older liveries keep working; only the sight's small area needs repainting.
  To update an older livery: put sight_only.png on top of it as a layer, recolour it to match.

HOW TO
  1. Import SkinTemplateKiowa.fbx in Blender. Keep the PNGs next to it.
  2. Paint Kiowa_skin_base.png, with uv_guide.png as a layer on top. Hide the guide before saving.
  3. Reload the image in Blender to see it on the aircraft.
  4. Build it for the game as an Aircraft Livery with the aircraft name exactly:
     OH-58G Kiowa Chief
     (This step has not been tested on this aircraft yet.)

GOOD TO KNOW
  Left and right have their own space on the sheet, so text never comes out mirrored.
  The radar and jammer heads do not use the livery sheet. The game tints them with the
  livery's first colour, so their grey here is only a stand-in.
  Not included: glass, cockpit, rotor blades, weapon racks and the four small door hinges.
  The hinges do use the sheet (tiny pieces), so fill the background there with your base colour.
