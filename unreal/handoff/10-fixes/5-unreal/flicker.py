"""Flicker of one tag in the 12 creep frames: the tag is followed sideways by the post's holes just above it, then consecutive frames are compared. 0-255 screen values."""
import numpy as np, OpenImageIO as oi
D='C:/Users/justi/Desktop/Shift Lead Unreal/build/shots/fixes1/'
def rd(n):
    b=oi.ImageBuf(D+n+'.png'); return b.get_pixels(oi.FLOAT)[:,:,:3].astype(float)@[.2126,.7152,.0722]*255
for w in ('before','after'):
    F=[rd(f'{w}_barcode_creep_{i:02d}') for i in range(12)]
    ref=F[0][430:520,1966:2024]; xs=[0]
    for f in F[1:]:
        c=[np.abs(f[430:520,1966+d:2024+d]-ref).mean() for d in range(0,90)]; xs.append(int(np.argmin(c)))
    out={}
    for k,(y0,y1,x0,x1) in dict(bars=(612,730,1987,2023),plain_plate=(740,775,1987,2023),post=(430,520,1980,2020)).items():
        P=np.array([f[y0:y1,x0+d:x1+d] for f,d in zip(F,xs)]); A=np.abs(np.diff(P,axis=0)); out[k]=(A.mean(),np.percentile(A,99),(A>40).mean()*100,P.mean())
    print(w,'shifts',xs)
    for k,v in out.items(): print('   %-12s average change %.2f | worst 1%% of points %.1f | points jumping more than 40: %.2f %% | average brightness %.1f'%(k,*v))
