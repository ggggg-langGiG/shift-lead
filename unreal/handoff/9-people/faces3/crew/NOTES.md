# The coworker (green vest)
The faces2 crew face, refined. `crew-hi.glb` = same points, order, UVs, bones, weights and body mesh as src; some head points moved (not the nose), new pictures, Walk and Run from walk2, and added pieces on the Head bone.
- **CrewHead** also carries a thin hair shell and the lashes. `crew-head-color|normal|orm.png` 2048 (1024 in the glb). Colour carries the alpha for the lashes: masked, two-sided, cut at .42.
- **CrewHair** (third material): 7500 small leaning cards with clumps of curls (tufts.py). `crew-hair-color|normal|orm.png` 1024, a 4 x 4 sheet, UVs inside 0..1. Masked, cut at .42, ONE-SIDED (backs of cards would shade black along the outline), roughness 1.
- Cheeks: cheeks.py, amounts per man in crew.py and helper.py. Version before: before-lastpass/ (older: before-touchup/).
- **CrewBody**: `crew-body-color.png` 2048, green vest, backs of the hands now in the colour of his face. Use this one, not the old green picture. Normal and orm unchanged.
- **Import the normals, don't let Unreal compute them.**
- Make again: `blender -b -P crew.py`, `bash previews.sh`, `python check.py`, `blender -b -P lidcheck.py`.
- kit.py (tools, lids, mouth), skin.py (skin, eyes, brows, hairline), cap.py (hair shell, writing into the glb), hair.py (painted strands, curls, lashes), hands.py (hands). The helper uses the same tools with his own numbers.
- Mid and lo levels are not done.
- All four men side by side (../all-front.png, ../all-three-quarter.png): all_four.py, call as in its first lines with SIDE=1 and view `0,0,1.0,.5` or `38,0,1.0,.5`.
