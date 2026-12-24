"""Takes the 2048 pictures out of a person's source .blend (Blender only reads it, never saves it).
blender -b handoff/9-people/src/lead-source.blend --python tools/people_textures.py -- C:/.../handoff/9-people/tex"""
import bpy, os, sys, numpy as np
out = sys.argv[sys.argv.index('--') + 1]; os.makedirs(out, exist_ok=True)
for i in bpy.data.images:
    if not i.packed_file: continue
    n = i.name.split('.')[0]; i.alpha_mode = 'CHANNEL_PACKED'          # colour under see-through hair stays as it is
    w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a)     # a packed picture is written as it is (webp), so its values go through a new one
    o = bpy.data.images.new('out', w, h, alpha=i.depth == 32); o.colorspace_settings.name = i.colorspace_settings.name; o.alpha_mode = 'CHANNEL_PACKED'; o.pixels.foreach_set(a); o.update()
    o.filepath_raw = f'{out}/{n}.png'; o.file_format = 'PNG'; o.save(); print('PICTURE', n, w, h, i.depth); bpy.data.images.remove(o)
