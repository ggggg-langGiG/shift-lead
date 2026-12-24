import bpy,sys,numpy as np
a=sys.argv[sys.argv.index('--')+1:]; r=[]
for p in a[1:]:
    i=bpy.data.images.load(p); w,h=i.size; q=np.empty(w*h*4,'f'); i.pixels.foreach_get(q); r.append(q.reshape(h,w,4))
g=np.vstack(r[::-1]); i=bpy.data.images.new('s',g.shape[1],g.shape[0]); i.pixels.foreach_set(g.ravel()); i.filepath_raw=a[0]; i.file_format='PNG'; i.save()
