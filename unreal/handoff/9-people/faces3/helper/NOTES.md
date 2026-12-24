# The helper (blue vest), a man of his own
About fifty, tan skin, broad face, short side-parted salt-and-pepper hair (grey in helper-head-color.png only). `helper-hi.glb`: the crew's points, UVs, bones, weights, body mesh and clips (Walk and Run from walk2); materials HelperHead and HelperBody. There is NO HelperHair any more: the hair is one smooth raised shell with painted strands, on HelperHead.
- HelperHead is masked (cut at .42) and two-sided, for the lashes. Keep the roughness picture, or black hair turns grey under roof lamps.
- `helper-head-*.png` 2048, `helper-body-color.png` 2048 (blue vest, his own hands). Body normal and orm are the crew's.
- **Import the normals, don't let Unreal compute them.**
- The mesh and skeleton nodes inside are still called Crew, so the crew's skeleton and clips fit.
- Make again: `blender -b -P helper.py` (tools are in ../crew); pictures and checks with ../crew/previews.sh, check.py, lidcheck.py.
- Mid and lo levels are not done.
- Last pass: cheekbones very lightly softened (../crew/cheeks.py). Version before: before-lastpass/.
