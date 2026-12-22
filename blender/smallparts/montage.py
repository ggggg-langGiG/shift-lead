# Puts the rendered pictures together and labels them (needs Pillow)
import os
from PIL import Image, ImageDraw, ImageFont
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'photos'); op = lambda n: Image.open(f'{P}/_{n}.jpg').convert('RGB')
def tag(im, *t):
    d = ImageDraw.Draw(im); f = ImageFont.load_default(26)
    for s, x, y in t: d.text((x, y), s, fill='white', font=f, stroke_width=3, stroke_fill='#222')
    return im
def save(im, n): im.save(f'{P}/{n}.jpg', quality=88)
have = lambda *n: all(os.path.exists(f'{P}/_{k}.jpg') for k in n)      # only what was just rendered
for n in ('stack-light', 'photo-eye', 'gear-motor', 'panels'):
    if have(n): save(tag(op(n), ('OLD', 14, 10), ('NEW', 520, 10)), n + '-old-vs-new')
def stack(ims):
    o = Image.new('RGB', (ims[0].width, sum(i.height for i in ims) + 6 * (len(ims) - 1)), 'white'); y = 0
    for i in ims: o.paste(i, (0, y)); y += i.height + 6
    return o
if have('close-old', 'close-new'): save(stack([tag(op('close-old'), ('OLD', 14, 10)), tag(op('close-new'), ('NEW', 14, 10))]), 'motor-closeup-old-vs-new')
if have('motor-guard', 'states'): save(stack([tag(op('motor-guard'), ('Guard on', 14, 10)), tag(op('states'), ('Snapped chain, jammed cap, tripped overload', 14, 10))]), 'motor-closeup-states')
if have('all-parts'): save(op('all-parts'), 'all-parts')
for f in os.listdir(P):
    if f[0] == '_': os.remove(f'{P}/{f}')
