import sys; sys.path.insert(0,'../pylib')
from PIL import Image, ImageDraw, ImageFont
def row(ks, d=''):
    im=[Image.open(f'../work/{d}_{k}.png').convert('RGB') for k in ks]; H=1100
    im=[i.resize((round(i.width*H/i.height),H),Image.LANCZOS) for i in im]
    o=Image.new('RGB',(sum(i.width for i in im)+10*(len(im)-1),H),(235,235,235));x=0
    for i in im:o.paste(i,(x,0));x+=i.width+10
    return o
def fit(o,w):return o.resize((w,round(o.height*w/o.width)),Image.LANCZOS)
P='../out/photos/'
fit(row(('full','back','head')),1400).save(P+'lead-first-look.jpg',quality=90); fit(row(('head',)),880).save(P+'lead-first-look-face.jpg',quality=90); fit(row(('hf','side2')),1400).save(P+'lead-first-look-front-side.jpg',quality=90)
ks=('full','head','hf','side2'); a,b=fit(row(ks,'bak2/'),1400),fit(row(ks),1400); o=Image.new('RGB',(1400,a.height+b.height+70),(235,235,235)); f=ImageFont.load_default(24); d=ImageDraw.Draw(o)
d.text((12,3),'Before',fill=(30,30,30),font=f);o.paste(a,(0,35));d.text((12,a.height+38),'Now',fill=(30,30,30),font=f);o.paste(b,(0,a.height+70)); o.save(P+'lead-old-vs-new.jpg',quality=88); print(o.size)
