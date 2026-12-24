"""Contrast of every fault against what is right around it, for four wall colours, from wall.py's pictures (rounds 1-3).
The bottle without the fault = the middle value of all pictures of that colour (with and without water apart). Fault = where the picture differs from that.
contrast = light ratio as used for text on screens (1 = same lightness); dE = difference with colour counted (CIE76; about 2 = barely visible)"""
import numpy as np, OpenImageIO as oi, os
D='C:/Users/justi/Desktop/Shift Lead Unreal/build/shots/fixes1/wall/'; COL=('old','A','mid','B'); K=['candy','butt','cap','leaf','bug','straw','coin','tape']
X0,X1,Y0,Y1=735,1045,300,840
def rd(n): return oi.ImageBuf(D+n+'.png').get_pixels(oi.FLOAT)[:,:,:3].astype(np.float32)
lin=lambda a: np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
lum=lambda a: lin(a)@np.array([.2126,.7152,.0722])
def lab(a):
    x=lin(a)@np.array([[.4124,.3576,.1805],[.2126,.7152,.0722],[.0193,.1192,.9505]]).T/np.array([.9505,1,1.089]); f=np.where(x>.008856,np.cbrt(x),7.787*x+16/116)
    return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
cr=lambda a,b:(max(a,b)+.05)/(min(a,b)+.05)
R={}; W={}
for c in COL:
    P={}; full={}
    for r in (1,2,3):
        for n in [k+s for s in ('','_side') for k in K]:
            f=f'{n}_r{r}_{c}'
            if os.path.exists(D+f+'.png'): full=rd(f); P[n,r]=full[Y0:Y1,X0:X1]
            if (n,r)==('candy',1):
                g=full; W[c]=(lum(g[500:700,1170:1230]).mean(), lum(g[380:700,1660:1690]).mean(), lum(g[420:680,1580:1610]).mean(), g)
    wat={k:v[-45:-20].mean((0,1))[2]-v[-45:-20].mean((0,1))[0] for k,v in P.items()}; t=(max(wat.values())+min(wat.values()))/2
    bg={w:np.median([P[k] for k in P if (wat[k]>t)==w],0) for w in (0,1)}
    for k,v in P.items():
        b=bg[int(wat[k]>t)]; d=np.linalg.norm(lab(v)-lab(b),axis=-1); m=d>max(4,.5*np.percentile(d,99.9)); R[k+(c,)]=(cr(lum(v)[m].mean(),lum(b)[m].mean()),d[m].mean(),int(m.sum()))
print('fault        '+''.join(f'{c:>24}' for c in COL)+'\n             '+'    contrast   dE  points'*4)
for s in ('','_side'):
    for k in K:
        n=k+s; row=''
        for c in COL:
            q=np.array([R[n,r,c] for r in (1,2,3) if (n,r,c) in R]); row+=f'{np.median(q[:,0]):12.2f}{np.median(q[:,1]):6.1f}{int(np.median(q[:,2])):6d}'
        print(f'{n:13}'+row+'   contrast lowest of the rounds: '+' '.join(f'{min(R[n,r,c][0] for r in (1,2,3) if (n,r,c) in R):.2f}' for c in COL))
print('\nclean bottle, vapour, sticker (light ratio, dE)')
for c in COL:
    o=[]
    for r in (1,2,3):
        g=rd(f'bug_r{r}_{c}'); wall=g[400:650,1500:1520].mean((0,1)); body=g[420:680,1560:1610].mean((0,1)); b2=g[420:680,1640:1690].mean((0,1)); w2=g[400:650,1840:1860].mean((0,1))
        o.append((cr(lum(body),lum(wall)),np.linalg.norm(lab(body)-lab(wall)),cr(lum(b2),lum(w2)),np.linalg.norm(lab(b2)-lab(w2))))
    print(c,'clean bottle against wall: left edge %.2f dE %.1f, right edge %.2f dE %.1f'%tuple(np.mean(o,0)),end=' | ')
    v=[]
    for r in (1,2,3):
        for n in K:
            g=rd(f'{n}_r{r}_{c}')[70:300,1180:1400]; L=lab(g); wl=np.median(rd(f'{n}_r{r}_{c}')[70:300,1420:1460],(0,1)); d=np.linalg.norm(L-lab(wl),axis=-1); m=d>12
            v.append((cr(lum(g)[m].mean(),lum(wl)),d[m].mean(),m.sum()))
    print('vapour against wall %.2f dE %.1f, seen on %d points'%tuple(np.median(v,0)))
