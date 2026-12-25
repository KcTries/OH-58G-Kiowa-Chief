# OH-58G Kiowa Chief

A flyable scout helicopter for Nuclear Option, for both factions. Based on the Bell OH-58D.

- Mast options: optics, radar, jammer or empty
- Main pylons with guns, rockets and missiles, plus optional end pylons for one IRM-S1 or AGM-48 each
- 16 flares in two buckets
- Four liveries: BDF Army, BDF Navy, PALA black, PALA desert

Needs BepInEx and Blueprinter 2.2.0. The mod is one file: put `KCT_OH58G_KiowaChief-<version>.dll` in `BepInEx/plugins`.
Remove any older Kiowa DLL first (`OH58G_KiowaChief.dll`, `OH58D_Kiowa.dll` or an earlier version number).

## Folders

| Folder | What it is |
|---|---|
| `plugin/` | The BepInEx plugin (C#). The finished aircraft package is built into the DLL. |
| `unity/KiowaBuild/` | Unity editor scripts that build and test the aircraft, copied from the Blueprinter project by `tools/pipeline/sync_unity.sh` |
| `blender/` | Python scripts that build, paint and render the model |
| `tools/` | Build pipeline, checks and small calculators |
| `share/OH58D_Kiowa_ModKit/` | The model as FBX with its textures |
| `share/OH58D_Kiowa_LiveryTemplate/` | Template for making liveries |

## Building

1. `bash tools/pipeline/unity.sh Build Package` makes the aircraft package in `build/`
2. `cd plugin && dotnet build -c Release` makes the DLL

The scripts use fixed folder paths from the original PC, so they need changing to run anywhere else.

## Not in this repo

- The game's own files. The scripts read them from a local export of the game. The two rifles in the cockpit are the game's own model: the mod takes them from the game while it loads and ships no copy.
- Reference photos, renders and backups
- Built files (`build/`, the DLL)

## Good to know

- The hidden ID is still `OH58D_Kiowa`, so saved missions and loadouts keep working. Don't change it.
- Never run `build_kiowa.py --export` for a small change: it repacks the paint sheet and breaks every livery made so far.
- Custom liveries must use the aircraft name `OH-58G Kiowa Chief`.
