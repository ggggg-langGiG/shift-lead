# Lead and driver, polish round
Tried in Blender only. Nothing is in the Unreal project. Numbers per man are in men.py and shapes3.py.

Files: `<who>-hi.glb` (pictures inside at 1024), `<who>-head-*.png` and `<who>-hair-*.png` at 2048 (use these: the pores need them), front, three-quarter, old-new (top = faces2), talking-distance; for the lead also back, above-behind and talking-distance-behind (3 m, the game camera).

Make again, here only: `bash go.sh lead`. The driver is frozen and has his own, slightly older scripts in driver/: never run `go.sh driver` from this folder. (makes, gives the lead the clips of walk2, checks against src, takes the pictures with faces2/render.py).

## For the import
- One new material slot per man: LeadHair / DriverHair. Cut-out (mask .42), two sided, own color/normal/orm. It holds hair or beard, lashes and the pink corner of the eye. Every point is 100% on the bone Head.
- LeadHead / DriverHead use changed pictures, metal is 0 everywhere now. The old lash cards are still there but empty.
- Import Normals, not Recompute: the hair cards borrow the normals of the head.
- The hair picture must repeat sideways (Wrap in U).
- The lead's Walk and Run are the new ones and belong together with walk2/SLPeople.cpp. The driver has the clips of src.
- mid and lo files are not made: they still have the old heads.

## Last touch-up
Temple corner rounded (LY2 in men.py), fringe finer and calmer, short strands off the outline ("outline" cards, faces on both sides), 13,831 added triangles. Head mesh, body and clips unchanged; head pictures changed only under the hair. Previous version: before-touchup/. dim-light.png: top = before, bottom = now. Build only with `bash go.sh lead` in this folder.

## Last pass (READY3)
Cheekbones lower and softer (shapes3.py `cheeks`, `cheekskin`; normal picture relaxed there). Hair rebuilt without a closed under-layer: layered cards in locks.py + painted scalp; 23,844 added triangles. Hair material: masked, two sided, clip 0.42, small copies must keep alpha coverage at 0.42. lead-hair-orm now has lower roughness (about 0.66 to 0.90). Before: before-lastpass/.

## Hair correction (READY5)
Lead's hair only. Finer, narrower cards in one brown, common flow, inner layer in mid brown, short cards running out into the painted sides, no hair starts on bare skin; 34,804 added triangles (limit raised to 35,000). Hair roughness mostly 0.67 to 0.79. Head mesh unchanged; head pictures changed only under the hair. Material settings as before. Before: before-hairfix/, compared in before-after-hairfix.png (top = READY3). before-after.png compares with before-lastpass/.
