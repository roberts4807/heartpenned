"""Make the Elegant design tops: transparent PNGs in public/elegant/.

One image per occasion x design x color, 1200x400 (3:1), title and ornament only.
The card's background color and the frame (Classic, Soft frame, Corners) are drawn by
the site, so one image works on a tinted card on screen and on white paper in the PDF.

Needs: reportlab, Pillow, pdftocairo (poppler), and these fonts as TTF files in FONT_DIR:
  PlayfairDisplay-Italic.ttf, DancingScript-SemiBold.ttf
(from Google Fonts; @fontsource woff2 files converted with fontTools also work).
Run:  python3 tools/make-elegant.py FONT_DIR
Keep TITLES, DESIGNS and COLORS in step with EL_TITLES, EL_DESIGNS and EL_COLORS in index.html.
"""
import os, sys, subprocess, tempfile, glob
from reportlab.pdfgen import canvas
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from PIL import Image

FONT_DIR = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'elegant')
pdfmetrics.registerFont(TTFont('PFI', os.path.join(FONT_DIR, 'PlayfairDisplay-Italic.ttf')))
pdfmetrics.registerFont(TTFont('DS', os.path.join(FONT_DIR, 'DancingScript-SemiBold.ttf')))

W, H = 1200, 400
TITLES = {  # occasion key -> front title ('' = ornament only)
  'birthday': 'Happy Birthday', 'anniversary': 'Happy Anniversary', 'congratulations': 'Congratulations',
  'wedding': 'On Your Wedding Day', 'thankyou': 'Thank You', 'getwell': 'Get Well Soon',
  'thinkingofyou': 'Thinking of You', 'sympathy': 'With Sympathy', 'apology': "I'm Sorry",
  'newmilestone': 'Congratulations', 'valentines': "Happy Valentine's Day", 'easter': 'Happy Easter',
  'passover': 'Happy Passover', 'eid': 'Eid Mubarak', 'nursesday': 'Happy Nurses Day',
  'mothersday': "Happy Mother's Day", 'graduation': 'Congratulations, Graduate', 'fathersday': "Happy Father's Day",
  'july4': 'Happy Fourth of July', 'halloween': 'Happy Halloween', 'diwali': 'Happy Diwali',
  'thanksgiving': 'Happy Thanksgiving', 'hanukkah': 'Happy Hanukkah', 'christmas': 'Merry Christmas',
  'newyear': 'Happy New Year', 'other': '',
}
COLORS = {  # name -> (line, title)
  'white': ('#2A4A80', '#1F3A66'), 'ivory': ('#B8963E', '#6B5320'), 'blush': ('#C99A9E', '#7A3E48'),
  'sage': ('#9DB39A', '#3F5A44'), 'dusk': ('#9AA3C8', '#3B4377'), 'slate': ('#8C9AA8', '#3D4A57'),
}
DESIGNS = ['script', 'fine', 'botanical', 'classic', 'soft', 'corners']

def rgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))

def title(c, text, font, size, y, col, maxw=980):
    if not text: return
    while pdfmetrics.stringWidth(text, font, size) > maxw: size -= 2
    c.setFillColorRGB(*col); c.setFont(font, size); c.drawCentredString(W / 2, y, text)

def diamond(c, x, y, r, col):
    c.setFillColorRGB(*col)
    p = c.beginPath(); p.moveTo(x, y + r); p.lineTo(x + r, y); p.lineTo(x, y - r); p.lineTo(x - r, y); p.close()
    c.drawPath(p, stroke=0, fill=1)

def wave(c, cx, y, w, col, lw=3):
    c.setStrokeColorRGB(*col); c.setLineWidth(lw)
    p = c.beginPath(); p.moveTo(cx - w, y)
    p.curveTo(cx - w * 0.5, y + 24, cx - w * 0.25, y - 24, cx, y)
    p.curveTo(cx + w * 0.25, y + 24, cx + w * 0.5, y - 24, cx + w, y)
    c.drawPath(p, stroke=1, fill=0)

def leaf(c, x, y, ang, L):
    c.saveState(); c.translate(x, y); c.rotate(ang)
    p = c.beginPath(); p.moveTo(0, 0)
    p.curveTo(L * .35, L * .22, L * .75, L * .18, L, 0); p.curveTo(L * .75, -L * .18, L * .35, -L * .22, 0, 0)
    c.drawPath(p, stroke=1, fill=0); c.line(0, 0, L * .8, 0); c.restoreState()

def sprig(c, cx, y, col, s=3.4):
    c.setStrokeColorRGB(*col); c.setLineWidth(2.4)
    p = c.beginPath(); p.moveTo(cx - 70 * s, y); p.curveTo(cx - 30 * s, y + 4 * s, cx + 30 * s, y - 4 * s, cx + 70 * s, y)
    c.drawPath(p, stroke=1, fill=0)
    for i, t in enumerate([-60, -42, -24, -6, 12, 30, 48]):
        leaf(c, cx + t * s, y + (0.6 if t < 0 else -0.6) * s, (35 if i % 2 == 0 else -35), 13 * s)
    c.circle(cx + 72 * s, y, 1.8 * s, stroke=1, fill=0); c.circle(cx - 72 * s, y, 1.8 * s, stroke=1, fill=0)

def draw(c, design, text, line, ttl):
    L, T = rgb(line), rgb(ttl)
    if design == 'script':
        title(c, text, 'DS', 110, 180, T)
        wave(c, W / 2, 110 if text else 200, 170, L)
    elif design == 'fine':
        c.setStrokeColorRGB(*L); c.setLineWidth(2.6)
        if text:
            c.line(150, 320, W - 150, 320)
            title(c, text, 'PFI', 82, 190, T)
            c.line(150, 130, W / 2 - 36, 130); c.line(W / 2 + 36, 130, W - 150, 130); diamond(c, W / 2, 130, 13, L)
        else:
            c.line(150, 200, W / 2 - 36, 200); c.line(W / 2 + 36, 200, W - 150, 200); diamond(c, W / 2, 200, 13, L)
    elif design == 'botanical':
        title(c, text, 'PFI', 82, 200, T)
        sprig(c, W / 2, 120 if text else 200, L)
    elif design == 'classic':
        title(c, text, 'PFI', 84, 190, T)
        c.setStrokeColorRGB(*L); c.setLineWidth(2.4)
        if text: c.line(W / 2 - 90, 140, W / 2 + 90, 140)
        else: c.line(W / 2 - 120, 200, W / 2 - 24, 200); c.line(W / 2 + 24, 200, W / 2 + 120, 200); diamond(c, W / 2, 200, 10, L)
    elif design == 'soft':
        title(c, text, 'PFI', 84, 195, T)
        wave(c, W / 2, 140 if text else 200, 110, L, 2.6)
    elif design == 'corners':
        title(c, text, 'PFI', 84, 195, T)
        diamond(c, W / 2, 145 if text else 200, 10, L)

def main():
    os.makedirs(OUT, exist_ok=True)
    keys = list(TITLES)
    for d in DESIGNS:
        for col, (line, ttl) in COLORS.items():
            tmp = tempfile.mkdtemp()
            pdf = os.path.join(tmp, 'p.pdf')
            c = canvas.Canvas(pdf, pagesize=(W, H))
            for k in keys:
                draw(c, d, TITLES[k], line, ttl); c.showPage()
            c.save()
            subprocess.run(['pdftocairo', '-png', '-transp', '-r', '72', pdf, os.path.join(tmp, 'pg')], check=True)
            pages = sorted(glob.glob(os.path.join(tmp, 'pg-*.png')))
            assert len(pages) == len(keys)
            for k, pth in zip(keys, pages):
                im = Image.open(pth).convert('RGBA')
                im = im.quantize(colors=48, method=Image.Quantize.FASTOCTREE)
                im.save(os.path.join(OUT, f'{k}-el-{d}-{col}.png'), optimize=True)
    print(len(os.listdir(OUT)), 'files in', OUT)

main()
