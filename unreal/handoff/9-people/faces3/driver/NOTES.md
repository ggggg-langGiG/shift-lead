# Lead and driver, polish round
Tried in Blender only. Nothing is in the Unreal project. The same scripts lie in lead/ and driver/; numbers per man are in men.py and shapes3.py.

Files: `<who>-hi.glb` (pictures inside at 1024), `<who>-head-*.png` and `<who>-hair-*.png` at 2048 (use these: the pores need them), front, three-quarter, old-new (top = faces2), talking-distance; for the lead also back, above-behind and talking-distance-behind (3 m, the game camera).

Make again: `bash go.sh driver`, here only (makes, gives the lead the clips of walk2, checks against src, takes the pictures with faces2/render.py).

## For the import
- One new material slot per man: LeadHair / DriverHair. Cut-out (mask .42), two sided, own color/normal/orm. It holds hair or beard, lashes and the pink corner of the eye. Every point is 100% on the bone Head.
- LeadHead / DriverHead use changed pictures, metal is 0 everywhere now. The old lash cards are still there but empty.
- Import Normals, not Recompute: the hair cards borrow the normals of the head.
- The hair picture must repeat sideways (Wrap in U).
- The lead's Walk and Run are the new ones and belong together with walk2/SLPeople.cpp. The driver has the clips of src.
- mid and lo files are not made: they still have the old heads.

## Last touch-up
Beard border uneven (`rough`, `gaps` in men.py) with stray hairs. The flat grey chin came from the hair picture on the closed under-layer: its fine strands average to one grey in the small copies used at talking distance. The under-layer is gone; the chin is now locks over painted skin like the cheeks. 11,276 added triangles. Previous version: before-touchup/. dim-light.png: top = before, bottom = now.
Build only with `bash go.sh driver` in this folder; the lead has his own, different scripts in ../lead.

## Last pass
Beard border much rougher: `lump` noise in `rough` (bays 0.5-1 cm), `gaps` (patches), `tuft` (uneven length and lift). 11,440 added triangles. Previous version: before-lastpass/. before-after.png, before-after-far.png (small picture copies) and dim-light.png: top = before, bottom = now.

## Beard correction (READY4)
The pale flakes on the rear jaw were painted hairs: the head picture has 24 px/cm there and 49 in front, so the same 2 px stroke was twice as wide. Now 1 px strokes there, longer, along the growth. No hairs apart from the beard, none on the ear, sideburn joined to the head hair. 12,298 added triangles. Material settings unchanged.
