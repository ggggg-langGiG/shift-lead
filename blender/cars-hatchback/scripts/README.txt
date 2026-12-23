Run in this folder with Blender's Python (bpy 5):
hatch.py h=.016     detailed car -> parts.npy, wheel.npy, caliper.npy (add t=.0007 for the lighter mesh used in the .blend)
game_mesh.py        light meshes -> game.npy
bake.py             picture set tex_*.png from the detailed car
export.py ../hatchback.glb      source.py ../hatchback-source.blend
shoot.py 700x450x36 front side rear corner     pictures (add glb=../hatchback.glb lv=hi|mid|lo for the game version)
Change the form in hatch_shape.py, the cut lines in lines.py.
