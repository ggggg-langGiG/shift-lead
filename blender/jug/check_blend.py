import bpy, os
D=os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.open_mainfile(filepath=D+'/jug-source.blend')
N=1024
for o in bpy.data.objects:
    m=o.data; u=m.uv_layers[0].data; hit={}; over=0; mn=min(min(x.uv) for x in u); mx=max(max(x.uv) for x in u); zero=0
    m.calc_loop_triangles()
    for t in m.loop_triangles:                       # paint every UV triangle on a grid: a cell centre hit twice = overlap
        a,b,c=[u[l].uv for l in t.loops]; d=(b.x-a.x)*(c.y-a.y)-(c.x-a.x)*(b.y-a.y)
        if abs(d)<1e-9: zero+=1; continue
        for i in range(int(min(a.x,b.x,c.x)*N),int(max(a.x,b.x,c.x)*N)+1):
            for j in range(int(min(a.y,b.y,c.y)*N),int(max(a.y,b.y,c.y)*N)+1):
                x,y=(i+.5031)/N,(j+.4967)/N; w1=((x-a.x)*(c.y-a.y)-(c.x-a.x)*(y-a.y))/d; w2=((b.x-a.x)*(y-a.y)-(x-a.x)*(b.y-a.y))/d
                if w1>1e-6 and w2>1e-6 and w1+w2<1-1e-6: over+=(i,j) in hit; hit[i,j]=1
    print(o.name, 'coll',o.users_collection[0].name,'scale',tuple(o.scale),'loc',tuple(round(v,3) for v in o.location),'uv %.2f..%.2f'%(mn,mx),'overlap cells',over,'of',len(hit),'zero-area',zero,[x.name for x in m.materials])
