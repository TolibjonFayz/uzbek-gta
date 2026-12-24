# art/start/{off,on}.png -> assets/start/{off,on}.webp : nur gardi (bloom), vinyetka, siqish.   python tools/start-post.py
from PIL import Image, ImageFilter, ImageChops, ImageEnhance, ImageDraw
import os
os.makedirs('assets/start', exist_ok=True)
for n in ('off', 'on'):
    im = Image.open('art/start/%s.png' % n).convert('RGB'); W, H = im.size
    hot = im.point(lambda v: max(0, v - 205) * 5)                       # faqat eng yorug' joylar
    glow = Image.new('RGB', im.size)
    for r, k in ((W // 240, .55), (W // 70, .45), (W // 24, .40)): glow = ImageChops.add(glow, ImageEnhance.Brightness(hot.filter(ImageFilter.GaussianBlur(r))).enhance(k))
    im = ImageChops.screen(im, glow)
    v = Image.new('L', (W // 8, H // 8), 0); d = ImageDraw.Draw(v); d.ellipse((-W // 40, -H // 28, W // 8 + W // 40, H // 8 + H // 28), fill=255)
    v = v.filter(ImageFilter.GaussianBlur(W // 60)).resize((W, H)); im = Image.composite(im, ImageEnhance.Brightness(im).enhance(.55), v)
    im.save('assets/start/%s.webp' % n, quality=82, method=6); print(n, os.path.getsize('assets/start/%s.webp' % n) // 1024, 'KB')
small = Image.open('assets/start/off.webp').resize((32, 18)); small.save('assets/start/off-mini.webp', quality=60); print('mini', os.path.getsize('assets/start/off-mini.webp'), 'B')
