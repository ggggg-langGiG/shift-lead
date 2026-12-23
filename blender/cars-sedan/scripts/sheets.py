"""joins the finished pictures into out/photos"""
from PIL import Image
def sh(o, l):
    s = Image.new('RGB', (1400, 450 * (len(l) // 2)))
    for i, p in enumerate(l): s.paste(Image.open(p + '.jpg').convert('RGB') if not p.startswith('t_') else Image.open(p + '.png').convert('RGB'), ((i % 2) * 700, (i // 2) * 450))
    s.save(o, quality=90)
sh('../out/photos/sedan.jpg', ['p_front', 'p_side', 'p_rear', 'p_corner']); sh('../out/photos/sedan-game.jpg', ['p_front', 'g_hi_front', 'p_rear', 'g_hi_rear']); sh('th.jpg', ['t_%d' % i for i in range(6)])
