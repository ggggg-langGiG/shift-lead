# The white of the watcher eye: yellowed ivory, pinker and darker toward the back and corners, branching red vessels. 2048 px sRGB.
# Flat map looking straight at the pupil: distance from the middle = angle from the pupil (eye_r), so there is no seam anywhere.
import numpy as np, os, math
from PIL import Image, ImageDraw, ImageFilter
O=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'textures');N=2048;SS=2;W=N*SS
A0,A1,R0=.46,2.3,.15                                   # iris edge, where the picture ends (rad), radius of the iris edge in the picture
r_of=lambda t:R0+(1-R0)*np.clip((t-A0)/(A1-A0),-.2,1)*.98
y,x=np.mgrid[0:N,0:N];u=(x+.5)/N*2-1;v=1-(y+.5)/N*2;rr=np.hypot(u,v);ph=np.arctan2(v,u);th=A0+(rr-R0)/((1-R0)*.98)*(A1-A0)
def noise(seed,cell):
    r=np.random.default_rng(seed).standard_normal((N,N));f=np.fft.fftfreq(N)[:,None]**2+np.fft.fftfreq(N)[None]**2
    q=np.fft.ifft2(np.fft.fft2(r)*np.exp(-f*(cell*np.pi)**2)).real;return q/q.std()
sm=lambda a,b,t:np.clip((t-a)/(b-a),0,1)**2*(3-2*np.clip((t-a)/(b-a),0,1))
C=lambda *c:np.array(c,float)
corner=np.abs(np.cos(ph))**3
t=th+.10*noise(1,150)+.05*noise(2,45)+.22*corner*sm(.6,1.3,th)
img=C(227,212,184)[None,None]*np.ones((N,N,1))
mix=lambda k,c:img+(C(*c)-img)*k[...,None]
img=mix(np.clip(.16+.13*noise(3,120),0,.5),(214,190,138))                            # yellow patches
img=mix(.6*sm(.65,1.4,t),(208,142,120));img=mix(.85*sm(1.1,2.1,t),(146,72,60))      # pinker, then darker
img=mix(np.clip(.16*noise(4,60),0,.25)*sm(.7,1.3,th),(204,112,94))                    # blotches
img=mix(.34*np.exp(-((th-A0-.01)/.065)**2)*np.clip(.9+.3*noise(23,60),.3,1.4),(168,52,40))                               # faint red ring round the iris
rng=np.random.default_rng(11);thick=Image.new('L',(W,W),0);fine=Image.new('L',(W,W),0);dt,df=ImageDraw.Draw(thick),ImageDraw.Draw(fine)
P=lambda a,p:((1+r_of(a)*math.cos(p))*W/2,(1-r_of(a)*math.sin(p))*W/2)
PX=(1-R0)*.98/(A1-A0)*W/2                              # pixels per radian
count=[0]
def grow(a,p,h,w,stop,depth,s):
    """One vessel: walks in toward the iris (h = heading off that line), wriggles, thins out, throws branches."""
    d=df if w<.0085 else dt;L=max(a-stop,.05);a0=a;drift=0;k=0;w0=w;count[0]+=1;ph1,ph2=rng.uniform(0,6.3,2);f1,f2=rng.uniform(14,22),rng.uniform(38,60);tr=0;length=rng.uniform(*((1.25,1.6) if depth==0 else (.8,1.5)))*L
    while a>stop and tr<length and k<900:
        drift=drift*.97+rng.normal(0,.055);hd=h+drift+.55*math.sin(f1*tr+ph1)+.42*math.sin(f2*tr+ph2);h*=.985 if depth==0 else .993
        step=.007;na=a-math.cos(hd)*step;np_=p+math.sin(hd)*step/max(math.sin(a),.3);frac=min(1,max((a0-a)/L,tr/length));ww=max(w0*(1-.78*frac**1.1),.0026)
        q0,q1=P(a,p),P(na,np_);wp=ww*PX;val=int(s*(1-.55*frac**2));d.line([q0,q1],fill=val,width=max(2,round(wp)))
        if wp>4:e=wp/2;d.ellipse([q1[0]-e,q1[1]-e,q1[0]+e,q1[1]+e],fill=val)
        a,p=na,np_;tr+=step;k+=1
        if depth<3 and rng.random()<(.036,.028,.012)[depth] and tr>.05:
            sg=rng.choice((-1,1));grow(a,p,hd*.4+sg*rng.uniform(.5,1.15),ww*rng.uniform(.4,.72),max(.52,stop+rng.uniform(-.05,.35)),depth+1,s*rng.uniform(.7,.95))
def phi():                                             # crowded at the two corners of the eye, uneven elsewhere
    return (rng.choice((0,math.pi))+rng.normal(0,.5)) if rng.random()<.5 else rng.uniform(0,6.283)
for p,w,st in ((.16,.028,.56),(-.42,.020,.66),(3.0,.026,.60),(3.62,.021,.54),(1.25,.018,.72),(4.35,.019,.62),(5.35,.017,.7),(2.2,.018,.6)): grow(A1-.02,p,rng.normal(0,.3),w,st,0,255)
for _ in range(24): grow(rng.uniform(1.1,2.0),phi(),rng.normal(0,.5),rng.uniform(.0075,.0125),rng.uniform(.54,.85),1,rng.uniform(170,235))
for _ in range(75): grow(rng.uniform(.85,1.9),phi(),rng.normal(0,.7),rng.uniform(.0035,.006),rng.uniform(.54,1.0),2,rng.uniform(110,200))
g=lambda im,b:np.asarray(im.filter(ImageFilter.GaussianBlur(b)).resize((N,N),Image.LANCZOS) if b else im.resize((N,N),Image.LANCZOS),float)/255
far=1-sm(A1-.4,A1-.06,th)
both=Image.fromarray(np.maximum(np.asarray(thick),np.asarray(fine)))
img=mix(np.clip(g(both,14*SS)*.8,0,.32)*far,(206,92,80))                             # the flesh round a vessel is flushed
img=mix(g(fine,.5*SS)*.88*far,(172,38,32));img=mix(g(thick,1.0*SS)*.92*far,(138,18,18))
img=mix(np.clip(g(thick,1*SS)-g(thick.transform(thick.size,Image.AFFINE,(1,0,-5*SS,0,1,-5*SS)),1.5*SS),0,1)*.35*far,(205,80,66))  # lit edge: they stand up a little
img+=(noise(5,3)*1.6)[...,None]
edge=C(146,72,60);img=img+(edge-img)*sm(A1-.4,A1-.04,th)[...,None]                       # ends in one colour: the plain back of the ball
lw=.012*noise(21,70)+.006*noise(22,22);img=mix(.28*(1-sm(.41,.52,th+lw)),(112,52,38));img=mix(.95*(1-sm(.380,.458,th+lw)),(30,13,10))   # the soft dark ring round the iris, melting into the white
img=img*(1-.30*sm(.35,1.0,np.sin(ph))*sm(.45,1.0,th))[...,None]                          # soft shadow from the upper lid
Image.fromarray(np.clip(img,0,255).astype('uint8')).save(os.path.join(O,'eye-white.jpg'),quality=90,subsampling=0);print('vessels',count[0])
