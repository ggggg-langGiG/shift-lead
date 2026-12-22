# Tileable concrete pictures (512 px): wall 2.4 m a tile (a cast panel's form-tie holes every 1.2 m), floor 4 m a tile (worn, polished).
import numpy as np, os
from PIL import Image, ImageFilter, ImageDraw
O=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'textures');N=512
def noise(seed,cell):                                  # smooth, wraps round
    r=np.random.default_rng(seed).standard_normal((N,N));f=np.fft.fftfreq(N)[:,None]**2+np.fft.fftfreq(N)[None]**2
    x=np.fft.ifft2(np.fft.fft2(r)*np.exp(-f*(cell*np.pi)**2)).real;return x/x.std()
def save(n,rgb,q): Image.fromarray(np.clip(rgb,0,255).astype('uint8')).save(os.path.join(O,n),quality=q)
base=147+noise(1,60)*3.2+noise(2,18)*2.2+noise(3,2.2)*2.6
im=Image.new('L',(N,N),128);d=ImageDraw.Draw(im);rng=np.random.default_rng(4)
for x,y in rng.uniform(8,N-8,(150,2)): r=rng.uniform(.5,1.4);d.ellipse([x-r,y-r,x+r,y+r],fill=int(rng.uniform(70,105)))
for x in (N/4,3*N/4):
    for y in (N/4,3*N/4): d.ellipse([x-5,y-5,x+5,y+5],fill=142);d.ellipse([x-2.4,y-2.4,x+2.4,y+2.4],fill=62)
m=np.asarray(im.filter(ImageFilter.GaussianBlur(.6)),float)-128
g=base+m*.55;w=np.clip(np.stack([g,g+2.4,g+.6],-1)/255,0,1)  # the game uses the wall colour as a linear number: stored sRGB so it decodes to that
save('concrete-wall.jpg',255*np.where(w<.0031308,w*12.92,1.055*w**(1/2.4)-.055),84)
g=127+noise(11,60)*2.4+noise(12,22)*2.6+noise(13,2)*2.6
im=Image.new('L',(N*3,N*3),0);d=ImageDraw.Draw(im)
for k in range(5):                                      # tyre marks
    x,y,r=rng.uniform(N,2*N),rng.uniform(N,2*N),rng.uniform(90,260);a=rng.uniform(0,360)
    for ox in (-N,0,N):
        for oy in (-N,0,N): d.arc([x+ox-r,y+oy-r,x+ox+r,y+oy+r],a,a+rng.uniform(40,41)+30,fill=15,width=7)
for k in range(110):
    x,y,a,l=rng.uniform(N,2*N),rng.uniform(N,2*N),rng.uniform(0,6.3),rng.uniform(4,18)
    for ox in (-N,0,N):
        for oy in (-N,0,N): d.line([x+ox,y+oy,x+ox+np.cos(a)*l,y+oy+np.sin(a)*l],fill=34,width=1)
m=np.asarray(im.filter(ImageFilter.GaussianBlur(.8)).crop((N,N,2*N,2*N)),float)
g=g-m*.8;save('concrete-floor.jpg',np.stack([g-1.5,g+1,g+2],-1),84)
