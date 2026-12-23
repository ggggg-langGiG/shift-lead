"""Baked maps + painted eyes, lashes and hair tufts -> the two texture sets of one person."""
import sys, os, math; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pylib'))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, median_filter, map_coordinates
EYE = (.79, .79, .20); LASH = (.79, .60, .20, .17); TUFT = (.005, .79, .77, .20); HAIRDARK = .70; NT = 6      # places in the head picture (u, v from below, size)
srgb = lambda x: np.where(x <= .0031308, 12.92*x, 1.055*np.clip(x,1e-9,None)**(1/2.4)-.055)
def vnoise(shape, cells, rng): g = rng.random((cells[0]+4, cells[1]+4)); y, x = np.mgrid[0:shape[0],0:shape[1]]; return map_coordinates(g, [1+y*cells[0]/shape[0], 1+x*cells[1]/shape[1]], order=3)*2-1
def eyepic(n, iris, rng):
    y, x = np.mgrid[0:n,0:n]; x = (x+.5)/n*2-1; y = 1-(y+.5)/n*2; r = np.hypot(x, y)*1.55; t = r/.485; a = np.arctan2(y, x)
    ring = vnoise((8, 1024), (6, 90), rng); ring[:, -40:] = ring[:, -40:]*np.linspace(1,0,40)+ring[:, :1]*np.linspace(0,1,40); fib = map_coordinates(ring, [np.clip(t,0,1)*7, (a+math.pi)/(2*math.pi)*1023], order=1)
    I = np.array(iris)*(1+.6*fib[...,None])*(1+.55*np.exp(-((t-.5)/.16)**2))[...,None]; c = np.array([.44,.40,.365])*(1-.3*np.clip((t-1.2)/1.6,0,1)[...,None]*np.array([.2,1,1]))
    ss = lambda a_, b_, x_: (lambda q: q*q*(3-2*q))(np.clip((x_-a_)/(b_-a_), 0, 1))
    w = ss(1.06,.93,t)[...,None]; c = c*(1-w)+w*I*(1-.72*ss(.72,1.,t)[...,None]); w = ss(.41,.34,t)[...,None]; return (c*(1-w)+w*.004)*(1-.55*ss(.02,.34,y))[...,None]
def strands(w, h, n, rng, col, base, L0=(.6,1.), wid=(1.3,3.2), lean=.35, S=2):
    """tuft with roots at the bottom: linear colour, alpha"""
    im = Image.new('L', (w*S,h*S), 0); sh = Image.new('L', (w*S,h*S), 128); d, e = ImageDraw.Draw(im), ImageDraw.Draw(sh)
    for i in range(n):
        x0 = (.10+.80*rng.random())*w; l = rng.uniform(*L0)*h*(1-.75*abs(x0/w-.5)**1.6*2); b = rng.normal(0,lean)*w*.45+(x0-w/2)*-.25; wd = rng.uniform(*wid); v = int(rng.uniform(70,215)); t = np.linspace(0,1,14); X = x0+b*t**1.7; Y = h-l*t
        for k in range(13): q = max(1, int(wd*S*(1-t[k])**.6)); s = [X[k]*S,Y[k]*S,X[k+1]*S,Y[k+1]*S]; d.line(s, 255, q); e.line(s, v, q)
    a = np.asarray(im.resize((w,h), Image.LANCZOS), float)/255; s = np.asarray(sh.resize((w,h), Image.LANCZOS), float)/255; y = np.linspace(1,0,h)[:,None]
    return np.array(col)[None,None]*(.35+1.3*s)[...,None]*(base+(1-base)*np.clip(y*2.2,0,1))[...,None], a
def build(who, iris, hair, size, seed=3):
    D = np.load(f'../work/{who}/maps.npz'); rng = np.random.default_rng(seed); out = {}
    for at in ('head', 'body'):
        C, N, R, O = [D[f'{at}_{m}'].astype(np.float32) for m in ('color','normal','rough','ao')]; T = C.shape[0]; ao = np.clip(O[...,:1],0,1); occ = O[...,3:4] > .5
        ao = np.where(occ, ao, 1); ao = np.maximum(ao, .35 if at == 'head' else .15); k = .55 if at == 'head' else .60; c = C[...,:3]*(1-k*(1-ao)); al = np.ones((T,T,1), np.float32); r = R[...,:1].copy(); n = np.clip(N[...,:3],0,1).copy()
        m = C[...,3:4] < .5; mean = (.30,.18,.12) if at == 'head' else (.2,.2,.2); c = np.where(m, mean, c); r = np.where(m, .7, r); n = np.where(N[...,3:4] < .5, np.array([.5,.5,1.]), n)
        if at == 'head':
            def put(u, v, pic, a, rr):
                h, w = pic.shape[:2]; y1 = T-int(v*T); x0 = int(u*T); s = np.s_[y1-h:y1, x0:x0+w]; c[s] = pic; al[s] = a[...,None]; r[s] = rr; n[s] = (.5,.5,1.)
            L = np.load(f'../work/{who}/low.npz'); ce = L['head_v'][L['head_f']].mean(1); u = L['head_uv']; hc = ce-np.array([0,167.0,1.3])
            z = Image.new('L', (T,T), 0); d = ImageDraw.Draw(z); near = np.linalg.norm(np.c_[np.abs(hc[:,0])-3.2, hc[:,1], hc[:,2]-6.85], axis=1) < 2.5
            for t in u[near]: d.polygon([(p[0]*T, (1-p[1])*T) for p in t], 255)
            z = gaussian_filter(np.asarray(z, float)/255, T/170)[...,None]; c0 = C[...,:3]; keep = np.where(m, mean, c0); c = c*(1-z)+keep*z
            H = L['head_h'][L['head_f']].mean(1); d2 = Image.new('L', (T,T), 0); d = ImageDraw.Draw(d2)
            for t in u[(hc[:,1] > 7)&(H > np.percentile(H, 80))]: d.polygon([(p[0]*T, (1-p[1])*T) for p in t], 255)
            top = c[(np.asarray(d2) > 0)&~m[...,0]]; med = np.median(top, 0); hair = tuple(med*HAIRDARK*1.05); print('hair', hair)
            d2 = Image.new('L', (T,T), 0); d = ImageDraw.Draw(d2)
            for t, h in zip(u, H):
                if h > .004: d.polygon([(p[0]*T, (1-p[1])*T) for p in t], int(255*min(1, h/.30)))
            g = gaussian_filter(np.asarray(d2, float)/255, T/90)[...,None]; lum = c.mean(2, keepdims=True); k = max(3, T//170)|1; soft = np.stack([median_filter(c[...,i], k) for i in range(3)], 2)
            c = np.where((g > .35)&(lum > 1.35*soft.mean(2, keepdims=True)), soft, c); lum = c.mean(2, keepdims=True); w = np.clip((.17-lum)/.10, 0, 1)*g      # hair: strands shade each other, no sheen
            c = c*(1-w*(1-HAIRDARK)); r = r*(1-w)+w
            yy, xx = np.mgrid[0:T,0:T]; free = m[...,0]&(((1-yy/T) > .783)|((xx/T > .783)&(1-yy/T > .592)&(1-yy/T < .778))); al[free] = 0; c[free] = hair
            q = int(EYE[2]*T); put(EYE[0], EYE[1], eyepic(q, iris, rng), np.ones((q,q)), .06)
            w, h = int(LASH[2]*T), int(LASH[3]*T); im = Image.new('L', (w*3,h*3), 0); d = ImageDraw.Draw(im)      # one lash strip, inner corner left
            for x in np.linspace(.04,.97,34): x += rng.normal(0,.006); l = h*3*(.45+.5*math.sin(math.pi*x**.8))*rng.uniform(.8,1.05); t = np.linspace(0,1,9); X = (x+(x-.40)*.10*t**1.4)*w*3; Y = h*3-l*t; [d.line([X[i],Y[i],X[i+1],Y[i+1]], 255, max(1,int(T/2048*19*(1-t[i])**.6+3))) for i in range(8)]
            a = np.asarray(im.resize((w,h), Image.LANCZOS), float)/255; put(LASH[0], LASH[1], np.full((h,w,3), .011), a, .6)
            w, h = int(TUFT[2]*T/NT), int(TUFT[3]*T)
            for i in range(NT): p, a = strands(w, h, 24+4*i, rng, hair, .8, L0=(.5,1.), wid=(T/2048*2.6, T/2048*5.5), lean=.30); a[:, :2] = a[:, -2:] = 0; put(TUFT[0]+i*w/T, TUFT[1], p, a, 1.)
        orm = np.concatenate([ao, np.clip(r,.04,1), np.zeros_like(r)], 2)
        for nm, x in (('color', srgb(np.clip(c,0,1))), ('normal', n), ('orm', orm)):
            a8 = (np.concatenate([x, al], 2) if (at, nm) == ('head','color') else x); a8 = (np.clip(a8,0,1)*255+.5).astype(np.uint8); im = Image.fromarray(a8)
            out[at, nm] = im if im.size[0] == size else im.resize((size,size), Image.LANCZOS)
    return out
