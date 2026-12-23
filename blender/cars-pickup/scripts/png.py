# numpy pictures -> files, with the system's own python
import sys, numpy as np; from PIL import Image
c, o = np.load('tex_col.npy'), np.load('tex_orm.npy'); k = (c == c[0, 0]).all(2) & (o == (255, 204, 0)).all(2); print('empty', k.mean(), c[0, 0]); c[k] = (196, 197, 196); o[k] = (255, 60, 0); np.save('tex_col.npy', c); np.save('tex_orm.npy', o)      # unused picture = paint white, so far-off versions never pick up black
for n, q in (('tex_col', 90), ('tex_orm', 86), ('tex_nrm', 92)): Image.fromarray(np.load(n + '.npy')).save(n + '.jpg', quality=q, subsampling=0 if n != 'tex_orm' else 2)
Image.fromarray(np.concatenate([np.load(n + '.npy')[::2, ::2] for n in ('tex_col', 'tex_nrm')], 1)).save('atlas.jpg')
