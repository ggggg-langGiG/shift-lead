# Shift Lead in Unreal Engine 5.9

The whole plant, imported from `blender/`, that you can walk around in. No game systems yet.

- `ShiftLeadGame/`: the Unreal project. Open `ShiftLeadGame.uproject` and press Play. Start map: `/Game/ShiftLead/Lvl_Plant`.
- `tools/`: scripts that export from Blender, import, build the map, light it, set up walking and test it. Paths inside are for Justin's PC (`Desktop\Shift Lead Unreal`).
- `build/full/plant.json`: where every piece goes, and its materials. `build/shots/`: test pictures.

## Not on GitHub
- Epic's starter files (mannequin, input, third-person template) and the two blueprints copied from them (`BP_Lead`, `BP_PlantMode`). After a fresh download, run `tools/restore_starter_files.sh`, then `bash tools/ue.sh setup_walk.py walk`. This restore has not been tried on a clean copy yet.
- The exported `meshes.glb` and textures: `tools/export_plant.py` makes them again.

## Known problems
- Washer steel is too dark and grainy. Most ceiling lamps don't look lit.
- No sprint yet. The front door stays shut. Keyboard and mouse play, jumping and most of the outdoors are untested.
- Uses the lighter `.glb` models, so some sign letters are slightly rough.
