import sys; sys.path.insert(0,'../pylib')
from PIL import Image
w=sys.argv[1]; r=[Image.open(f'../work/{w}/cmp_{k}_{n}.png').convert('RGB') for k in ('full','head') for n in ('hi','game')]
im=Image.new('RGB',(sum(i.width for i in r),r[0].height)); x=0
for i in r: im.paste(i,(x,0)); x+=i.width
im.save(sys.argv[2],quality=88); print(im.size)
