# The three small tiling pictures: the building kit's concrete and the game's punched rack steel, stored so that a normal sRGB reader gets the game's colour numbers.
#   python3 make_textures.py ../../building/out/textures
import sys, os, numpy as np
from PIL import Image, ImageDraw
D, O = sys.argv[1], os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textures')
def enc(im):
    a = np.asarray(im.convert('RGB')).astype(float) / 255
    return Image.fromarray((np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055) * 255 + .5).astype('uint8'))
enc(Image.open(D + '/concrete-floor.jpg')).save(O + '/floor.jpg', quality=84)      # the building kit's two concrete pictures (4 m and 2.4 m a tile)
enc(Image.open(D + '/concrete-wall.jpg')).save(O + '/wall.jpg', quality=84)
im = Image.new('RGB', (256, 512), '#8aa898'); d = ImageDraw.Draw(im)
for x in (.2, .8):
    for y in (.25, .75):
        X, Y = x * 256, y * 512; r = 24
        d.ellipse((X - r - 4, Y - r - 4, X + r + 4, Y + r + 4), fill='#7a9787'); d.ellipse((X - r, Y - r, X + r, Y + r), fill='#1f2422'); d.arc((X - r, Y - r, X + r, Y + r), 20, 160, fill='#a9c4b5', width=4)
enc(im.resize((64, 128), 1)).save(O + '/upright.png')
