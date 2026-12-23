# joins pictures in a grid: sheet.py out.jpg cols a.jpg b.jpg ...
import bpy, sys, numpy as np
o, c, *f = sys.argv[1:]; c = int(c); im = []
for p in f:
    i = bpy.data.images.load(p); w, h = i.size; a = np.empty(w * h * 4, 'f'); i.pixels.foreach_get(a); im.append(a.reshape(h, w, 4))
rows = [np.concatenate(im[i:i+c], 1) for i in range(0, len(im), c)]; W = max(r.shape[1] for r in rows)
rows = [r if r.shape[1] == W else np.pad(r, ((0, 0), (0, W - r.shape[1]), (0, 0))) for r in rows]; a = np.concatenate(rows[::-1], 0)
i = bpy.data.images.new('o', a.shape[1], a.shape[0]); i.pixels.foreach_set(a.astype('f').ravel()); i.file_format = 'JPEG'; i.filepath_raw = o; i.save(quality=88)
