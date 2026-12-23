# Puts the tiles of render_jug.py cap|bottom together, with captions. Run: python3 tiles.py cap|bottom out.jpg
import sys, os
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.abspath(__file__)); W = sys.argv[1]
G = {'cap': [[('new', 'New cap'), ('back', 'From the back: the line runs on round')], [('square', 'Straight on')], [('pulled', 'Pulled up the 45: it pops off'), ('peel', 'Kept pulling: the skirt peels off')], [('neck', 'On the jug'), ('side', 'From the side')]],
     'bottom': [[('prev-angle', 'Before'), ('empty-angle', 'New, empty'), ('full-angle', 'New, full')], [('prev-straight', ''), ('empty-straight', ''), ('full-straight', '')]]}[W]
try: F = ImageFont.load_default(20)
except TypeError: F = ImageFont.load_default()
I = [[(Image.open(f'{D}/parts/{W}-{n}.png').convert('RGB'), t) for n, t in r] for r in G]; w, h = I[0][0][0].size; g = 5
O = Image.new('RGB', (len(I[0]) * (w + g) - g, sum(r[0][0].size[1] + g for r in I) - g), 'white'); d = ImageDraw.Draw(O)
for y, r in enumerate(I):
    for x, (i, t) in enumerate(r):
        O.paste(i, (x * (w + g), y * (h + g)))
        if t: d.text((x * (w + g) + 12, y * (h + g) + 9), t, fill='white', font=F, stroke_width=1, stroke_fill=(40, 45, 50))
O.save(sys.argv[2], quality=90); print(O.size)
