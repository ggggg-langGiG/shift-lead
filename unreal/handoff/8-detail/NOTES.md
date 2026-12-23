# 8 Detail: written and checked in Blender and with a stand-in for Unreal, never run in Unreal

## Run (Unreal closed)
1. `SL_DETAIL=new bash tools/ue.sh ../handoff/8-detail/apply.py detail`. Expect `pictures 41 failed []`, `new shapes 143 | PROBLEMS 0 []`, and bottle levels `[2734, 588]` and `[2734, 588, 262]`. The first run copies the present files to `build/backup-before-detail`.
2. Only some: `SL_PARTS=pictures`, `shapes`, `jugs` or a list. Measure with `tools/fps.sh` after each; `jugs` is the only one likely to show.
3. Back: `SL_DETAIL=old` (always puts all shapes back), or copy the backup over with Unreal closed.
4. `tools/import_assets.py` now does `old` first and `new` plus the gloss last, by itself. `build_level.py` can be run freely. Materials are not touched, so it goes with `7-gloss` in any order.

## Pictures seen from within 3 m, worst first
At 2560 wide the screen shows about 430 pixels per metre at 3 m and 1280 at 1 m.

| Picture | On | Was, px per m | Now |
|---|---|---|---|
| FloorPaint | walkway lines, crosswalks (it is stretched on long pieces) | 67 to 236 | 268 to 944 |
| BrushedSteel 128 | baler, cardboard bin | 102 | 410 |
| concrete floor (2) | both floors, 6,000 m2 | 128 | 512 |
| brushed steel (27) | washer, filler, all machines, belts, pipes | 186 to 227 | 372 to 454 |
| concrete wall (2) | all walls | 213 | 853 |
| rack upright | racking posts, 105 frames | 216 | 863 |
| lane chain (4) | robot lanes, leak tester, filler, washer bed | 413 | 3300 |
| Rejects label | reject tote | 427 | 1700 |
| eye white | the Watcher (high up) | 177 | 354 |

- `python measure.py` (Blender's Python) lists all 60. Machine paint, signs, robots and bottle racks have no picture: plain colours and shapes, so nothing there can be blurry but the edges.
- Many files named .png in `build/full/textures` are really JPEGs of small copies: the light .glb models held them shrunk and squeezed. That gave the grey concrete and steel blocks and colour patches.
- Settings in `import_assets.py`: mips, size limit, sRGB and normal maps are right, nothing is biased. One softener: BC1 compression, too coarse for low-contrast grey. The new ones are BC7.
- How they were made: steel and eye white are the finer source files. The rest is drawn again, larger, by the scripts that made them, with the same random numbers, so marks stay in place (shrunk back, 90 to 99% alike). Two choices of mine: concrete also gets the recipe's own grain at the new pixel size, and floor scratches are 4 mm instead of 8 mm. The baler's and bin's steel has no finer version: they get the plant's steel at their own brightness.

## Shapes
| Part | Pieces | Triangles as placed, was | Now |
|---|---|---|---|
| Signs, lettering, lane tags | 40 | 20,900 | 54,800 |
| All shapes but bottles and caps (signs included): guide rails, robots, rollers, fences, columns, stairs, claws, forklift parts | 139 | 227,800 | 557,700 |
| Bottle caps | 2 | 701,600 | 1,546,500 |
| Bottles | 2 | far: as now | within about 4 m: 2,734 each in place of 588 or 262 |

- All but the bottles are opaque and drawn by Nanite, so the count on screen hardly grows.
- Bottles are see-through, so no Nanite: they get levels. If all 9,360 rack bottles were near it would be 25 million, so check that the levels work: `SL_PARTS=jugs`, stand at a rack, `fps.sh`; `foliage.ForceLOD 0`, `1`, `2` (not `r.ForceLOD`, which rack bottles ignore) should change near bottles. If it is dear, raise .17 in `apply.py`.
- Slots and painted colours were copied from the nearest face of the old shape. All 143 were read back: names, slots, colours, tile coordinates right, sizes within .5 cm.
- Pictures: 2.6 -> 43.5 MB of video memory. Far inside 3 GB.

## Left alone
- Racking frames with real punched holes: 1.49 million more triangles (105 copies); the sharper picture does it.
- Trailers and tractors, roof, pipes, dock plates, wire fence as real wire, cap heaps: far away, or moved by code.
- Machine bodies are joined from many source parts and would have to be put together again: washer about 24,000 -> 90,000, filler 5,600 -> up to 40,000, leak tester 5,600 -> up to 31,000 (these two sources include their moving heads). Worth doing only if their edges still look rough.
- Step stand (size differs 1 cm), front door leaf (glass and rubber could not be told apart), 2 shortened belt bends (no source).
- Asphalt (73 px per m), rocks, bark, grass: outdoors, no finer source file.

## Worth a try elsewhere
`r.MaxAnisotropy=16` (Epic uses 8) keeps the floor sharp at a slant; cheap. Set it in `DefaultEngine.ini` `[SystemSettings]`.
