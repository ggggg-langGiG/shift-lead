"""python montage.py out.jpg title pic label [pic label ...]  : pictures side by side (rows of 4 at most) with labels."""
import sys
from PIL import Image, ImageDraw, ImageFont
out, cols = sys.argv[1], int(sys.argv[2]); a = sys.argv[3:]; P = [(Image.open(a[i]).convert('RGB'), a[i + 1]) for i in range(0, len(a), 2)]
w = 1000 // cols; f = ImageFont.load_default(22 if cols < 3 else 15); rows = [P[i:i + cols] for i in range(0, len(P), cols)]; hs = [max(round(p.height * w / p.width) for p, _ in r) for r in rows]
im = Image.new('RGB', (w * cols, sum(hs)), '#c9ccd0'); y = 0
for r, h in zip(rows, hs):
    for i, (p, t) in enumerate(r):
        q = p.resize((w, round(p.height * w / p.width)), Image.LANCZOS); im.paste(q, (i * w, y)); d = ImageDraw.Draw(im); b = d.textbbox((0, 0), t, font=f); d.rectangle((i * w, y, i * w + b[2] + 16, y + b[3] + 10), fill='#22262b'); d.text((i * w + 8, y + 4), t, font=f, fill='white')
    y += h
im.save(out, quality=88)
