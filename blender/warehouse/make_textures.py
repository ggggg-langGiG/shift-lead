# The three small tiling pictures: the building kit's concrete and the game's punched rack steel, all stored exactly as drawn (the game marks its canvas pictures sRGB, and so does the GLB loader).
#   python3 make_textures.py ../../building/out/textures
import sys, os, shutil
from PIL import Image, ImageDraw
D, O = sys.argv[1], os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textures')
shutil.copy(D + '/concrete-floor.jpg', O + '/floor.jpg')      # the building kit's two concrete pictures (4 m and 2.4 m a tile)
shutil.copy(D + '/concrete-wall.jpg', O + '/wall.jpg')
im = Image.new('RGB', (256, 512), '#8aa898'); d = ImageDraw.Draw(im)
for x in (.2, .8):
    for y in (.25, .75):
        X, Y = x * 256, y * 512; r = 24
        d.ellipse((X - r - 4, Y - r - 4, X + r + 4, Y + r + 4), fill='#7a9787'); d.ellipse((X - r, Y - r, X + r, Y + r), fill='#1f2422'); d.arc((X - r, Y - r, X + r, Y + r), 20, 160, fill='#a9c4b5', width=4)
im.resize((64, 128), 1).save(O + '/upright.png')
