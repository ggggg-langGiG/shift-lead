Order: pickup.py h=.02 (shape -> parts.npy) | shoot.py 700x450x32 front side rear close (pictures) | src.py (the .blend)
low.py h=.034 | bake.py 2048 | png.py (needs Pillow) | lod.py h=.034 | pack.py pickup.glb | gshoot.py pickup.glb hi 700x450x24 front rear
Run from this folder with Blender's Python (bpy 5.3). THREE_DIR=<three r128> node check.js pickup.glb
