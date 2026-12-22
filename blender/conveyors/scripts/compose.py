# puts the old (top) and new (bottom) pictures together into out/photos.   python3 compose.py
import os
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
for s, n in (('belt', 'bottle-belt'), ('beltclose', 'bottle-belt-close'), ('fence', 'safety-fence'), ('stairs', 'crossover-stairs'), ('floor', 'safety-rail-and-floor-paint')):
    a, b = (Image.open(f'{H}/work/{s}-{w}.png').convert('RGB') for w in ('old', 'new')); c = Image.new('RGB', (a.width, a.height * 2 + 8), 'white'); c.paste(a, (0, 0)); c.paste(b, (0, a.height + 8)); c.save(f'{H}/out/photos/{n}-old-vs-new.jpg', quality=88)
Image.open(H + '/work/parts-new.png').convert('RGB').save(H + '/out/photos/all-parts.jpg', quality=88)
