"""bottle against panel, per level: light contrast (as WCAG, 1 = same lightness) and colour difference dE (CIE76)"""
import numpy as np, OpenImageIO as oiio
D='C:/Users/justi/Desktop/Shift Lead Unreal/build/shots/standalone/'
def px(n,b):
    a=oiio.ImageBuf(D+n+'.png').get_pixels(oiio.FLOAT)[:,:,:3]; x0,y0,x1,y1=b; return a[y0:y1,x0:x1].reshape(-1,3)
lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def Y(c): return lin(c)@[.2126,.7152,.0722]
def lab(c):
    x=lin(c)@np.array([[.4124,.2126,.0193],[.3576,.7152,.1192],[.1805,.0722,.9505]])/[.9505,1,1.089]; f=np.where(x>.008856,np.cbrt(x),7.787*x+16/116); return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
def pair(n,bot,pan):
    b=np.concatenate([px(n,q) for q in bot]); p=np.concatenate([px(n,q) for q in pan]); yb,yp=Y(b).mean(),Y(p).mean(); c=(max(yb,yp)+.05)/(min(yb,yp)+.05); return c,('lighter' if yb>yp else 'darker'),np.linalg.norm(lab(b).mean(0)-lab(p).mean(0)),(p.mean(0)*255).round().astype(int),(b.mean(0)*255).round().astype(int)
import sys,json; B=json.load(open('C:/Users/justi/Desktop/Shift Lead Unreal/handoff/11-standalone/hall-panel/boxes.json'))
for v,(bot,pan) in B.items():
    for g in sys.argv[1:]:
        c,w,d,p,b=pair(f'panel_{g}_{v}',bot,pan); print(f'{v:12} {g:4} contrast {c:.2f} bottle {w:7} dE {d:5.1f} | panel {p} bottle {b}')
