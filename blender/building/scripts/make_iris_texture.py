# The watcher eye's iris (with the pupil), 1024 px sRGB, seen straight on, and the clear cornea's see-through picture.
# Drawn unrolled (angle across, pupil edge -> outer edge down) as thousands of fibres, then rolled up into the round picture.
import numpy as np, os, math
from PIL import Image, ImageDraw, ImageFilter
O=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'textures')
RI,RP=.5713/.58,.3023*.97/.58                          # outer edge and pupil edge; the picture's half width is .58 m
W,H=7200,760;rng=np.random.default_rng(21);tau=2*math.pi
C=lambda *c:np.array(c,float);sm=lambda a,b,t:np.clip((t-a)/(b-a),0,1)**2*(3-2*np.clip((t-a)/(b-a),0,1))
def noise(seed,ca,cr,w=W,h=H):                         # smooth noise, wraps in angle; ca, cr = blob size across / down
    r=np.random.default_rng(seed).standard_normal((h*2,w));f=np.fft.fftfreq(h*2)[:,None]**2*(cr*np.pi)**2+np.fft.rfftfreq(w)[None]**2*(ca*np.pi)**2
    q=np.fft.irfft2(np.fft.rfft2(r)*np.exp(-f),(h*2,w))[:h];return q/q.std()
q=(np.arange(H)[:,None]+.5)/H*np.ones((1,W));a=(np.arange(W)[None]+.5)/W*tau*np.ones((H,1))
wob=noise(1,260,4000)*.045+noise(2,60,4000)*.03+noise(3,20,4000)*.014                      # the collarette's ragged line round the pupil
cl=.30+wob
img=C(150,62,30)[None,None]*np.ones((H,W,1))
def mix(k,c):
    global img;img=img+(np.asarray(c,float)-img)*np.clip(k,0,1)[...,None]
mix(.8*sm(.45,1.0,q+.05*noise(4,300,200)),(104,36,20));mix(.68*np.clip(noise(5,420,240)-.1,0,1.2),(84,36,20))    # deeper outward; rust-brown patches
mix(.45*np.clip(noise(6,300,170)-.2,0,1),(188,84,34))
mix(.8*(1-sm(-.11,.09,q-cl)),(196,112,50))                                          # the lighter amber zone round the pupil
def strokes(n,lo,hi,ln,wd,al,seed,blur):
    """n fibres running outward: start between lo and hi (0 pupil .. 1 edge), length ln, width wd px, strength al."""
    r=np.random.default_rng(seed);im=Image.new('L',(W+800,H),0);d=ImageDraw.Draw(im);lay=np.zeros((H,W),np.float32);per=max(1,n//5)
    for g in range(0,n,per):
        im.paste(0,(0,0,W+800,H))
        for _ in range(min(per,n-g)):
            x=r.uniform(0,W);y0=r.uniform(lo,hi);l=r.uniform(*ln);w=r.uniform(*wd);v=r.uniform(*al)*255;p1,p2=r.uniform(0,tau,2);am,sl=r.uniform(2,11),r.normal(0,16);m=22;P=[]
            for k in range(m+1):
                y=y0+l*k/m
                if y>1.02:break
                P.append((x+am*math.sin(p1+y*9)+am*.45*math.sin(p2+y*23)+sl*(y-y0),y*H))
            for k in range(len(P)-1):
                t=k/m;ww=max(1,round(w*(1-.75*t)));vv=int(v*min(1,(1-t)*1.6)*min(1,.35+t*6))
                for ox in (0,W) if P[k][0]<800 else (0,):d.line([(P[k][0]+ox,P[k][1]),(P[k+1][0]+ox,P[k+1][1])],fill=vv,width=ww)
        A=np.asarray(im.filter(ImageFilter.GaussianBlur(blur)),np.float32)/255;A=np.concatenate([A[:,W:W+400]*0+np.maximum(A[:,:400],A[:,W:W+400]),A[:,400:W]],1);lay=1-(1-lay)*(1-A)
    return lay
mix(strokes(520,-.05,.5,(.4,1.1),(6,18),(.25,.6),1,3),(74,26,14))                     # broad dark gaps between the bundles
mix(.5*np.clip(noise(31,34,1500)-.1,0,1.3)*sm(.1,.4,q),(82,30,15));mix(.42*np.clip(noise(32,26,1200)-.2,0,1.2)*sm(.1,.4,q),(212,104,46))    # fibres run in bundles
mix(strokes(700,.05,.5,(.3,.9),(4,12),(.2,.55),2,2),(178,76,34))
mix(strokes(900,.1,.75,(.15,.7),(2,6),(.25,.75),3,1.1),(58,20,12))
mix(strokes(1100,.12,.7,(.12,.65),(2,5),(.2,.7),4,1),(206,104,48))
mix(strokes(420,.1,.55,(.1,.55),(1.5,4),(.35,.9),5,.8),(234,152,84))                  # the few that catch the light
mix(strokes(1300,-.03,.1,(.12,.32),(2,6),(.2,.6),6,1),(226,156,84))                   # short fine ones round the pupil
mix(strokes(700,-.03,.14,(.1,.28),(2,5),(.3,.7),7,1),(112,50,22))
mix(.34*np.exp(-((q-cl)/.026)**2)*(.5+.6*noise(7,40,300)),(238,172,98));mix(.55*np.exp(-((q-cl-.05)/.03)**2)*np.clip(.6+.5*noise(8,50,300),0,1),(66,24,13))   # collarette: raised ragged rope and its shadow
im=Image.new('L',(W,H),0);lit=Image.new('L',(W,H),0);d,dl=ImageDraw.Draw(im),ImageDraw.Draw(lit)          # crypts: little pits between the fibres, just outside the collarette
for k in range(46):
    x,y=rng.uniform(120,W-120),rng.uniform(.30,.62)*H;w,h=rng.uniform(9,30)*(1.6 if rng.random()<.25 else 1),rng.uniform(26,92);n=14;P=[(x+w*math.cos(tau*i/n)*abs(math.cos(tau*i/n))**.5*(1+rng.normal(0,.12)),y+h*math.sin(tau*i/n)*(1+rng.normal(0,.1))) for i in range(n)]
    d.polygon(P,fill=int(rng.uniform(70,235)));dl.line(P+P[:2],fill=int(rng.uniform(40,120)),width=4)
mix(np.asarray(lit.filter(ImageFilter.GaussianBlur(4)),float)/255*.8,(214,122,62));mix(np.asarray(im.filter(ImageFilter.GaussianBlur(6)),float)/255*.85,(46,17,10))
for r0,s in ((.66,.022),(.78,.018),(.88,.016)): u=q-r0-.02*noise(int(r0*100),500,4000)-.006*noise(int(r0*90),90,4000);mix(.26*np.exp(-(u/s)**2)*np.clip(.5+.6*noise(int(r0*80),300,200),0,1),(70,24,14));mix(.16*np.exp(-((u-.03)/s)**2),(210,112,60))   # folds from opening and closing
img*=(1+.05*noise(9,14,14)+.05*noise(10,50,40))[...,None]                              # mottling
mix(.88*sm(.83,1.05,q+.03*noise(11,120,120)+.012*noise(12,30,60)),(30,13,10))          # runs into the dark limbal ring, which goes on in eye-white.jpg
mix(.75*(1-sm(.0,.05,q+.012*noise(13,26,60))),(50,20,12))                             # brown frill at the pupil's edge
# ---- roll it up
N=1024;S=2;M=N*S;y,x=np.mgrid[0:M,0:M];u=(x+.5)/M*2-1;v=1-(y+.5)/M*2;rr=np.hypot(u,v);ph=np.arctan2(v,u)%tau
pw=.012*np.sin(2*ph+.7)+.007*np.sin(3*ph+2.1)+.004*np.sin(7*ph)+.003*np.sin(13*ph+1)      # the pupil is not a perfect circle
Q=(rr-RP*(1+pw))/(RI-RP*(1+pw));yy=np.clip(Q*H-.5,0,H-1.001);xx=(ph/tau*W-.5)%W
i,j=yy.astype(int),xx.astype(int);fy,fx=(yy-i)[...,None],(xx-j)[...,None];j1=(j+1)%W
out=(img[i,j]*(1-fx)+img[i,j1]*fx)*(1-fy)+(img[i+1,j]*(1-fx)+img[i+1,j1]*fx)*fy
out=out+(C(4,3,3)-out)*(1-sm(-.045,.02,Q))[...,None]                                     # the pupil, soft at its edge
out=out+(C(30,13,10)-out)*sm(.985,1.0,Q)[...,None]
out*=C(1.42,1.21,1.00)                                                 # (the see-through cornea in front takes a fifth of the light)
out*=(1-.27*sm(.05,1.0,v/RI+.10*u*u))[...,None]                                          # the upper lid's soft shadow

im=Image.fromarray(np.clip(out,0,255).astype('uint8')).resize((N,N),Image.LANCZOS);im.save(os.path.join(O,'eye-iris.jpg'),quality=92,subsampling=0)
# ---- cornea: a thin mirror coat (metallic, so it adds no colour of its own and its glints stay bright although it is see-through); its strength fades to nothing at the rim, so no edge shows
n=256;y,x=np.mgrid[0:n,0:n];r=np.hypot((x+.5)/n*2-1,(y+.5)/n*2-1);al=.19*(1-sm(.74,.98,r));z=np.zeros((n,n))
Image.fromarray(np.stack([z+146,z+148,z+152,al*255],-1).astype('uint8'),'RGBA').save(os.path.join(O,'eye-cornea.png'),optimize=True)
