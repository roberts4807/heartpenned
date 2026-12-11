"""Make the Elegant design tops: transparent PNGs in public/elegant/.

One image per occasion x design x color, 1200x400 (3:1), title and ornament only.
The card's background color and the frame (Classic, Soft frame, Corners) are drawn by
the site, so one image works on a tinted card on screen and on white paper in the PDF.

Needs: reportlab, Pillow, pdftocairo (poppler), and these fonts as TTF files in FONT_DIR:
  PlayfairDisplay-Italic.ttf, DancingScript-SemiBold.ttf
(from Google Fonts; @fontsource woff2 files converted with fontTools also work).
Run:  python3 tools/make-elegant.py FONT_DIR [occasion,keys]   (e.g. christmas to remake only those)
Keep TITLES, DESIGNS and COLORS in step with EL_TITLES, EL_DESIGNS and EL_COLORS in index.html.
"""
import os, sys, subprocess, tempfile, glob, math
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
  'valentines': "Happy Valentine's Day", 'easter': 'Happy Easter',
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


# --- Christmas: the same six layouts with Christmas ornaments in place of the plain lines (Dec 2026).
# Accents are fixed (red berries, bows and bulbs, green leaves, gold stars); lines and title follow the color.
RED, GREEN, GOLD, BULBS = '#A3313B', '#3E6B4C', '#B8963E', ['#A3313B', '#3E6B4C', '#B8963E']

def bezier(t, p0, p1, p2, p3):
    u = 1 - t
    return (u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
            u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1])

def bulb(c, x, y, wire, col, s=1.0):
    c.setFillColorRGB(*wire); c.rect(x - 4 * s, y - 9 * s, 8 * s, 9 * s, stroke=0, fill=1)
    c.setFillColorRGB(*col); p = c.beginPath(); p.moveTo(x, y - 9 * s)
    p.curveTo(x + 10 * s, y - 12 * s, x + 9 * s, y - 26 * s, x, y - 32 * s)
    p.curveTo(x - 9 * s, y - 26 * s, x - 10 * s, y - 12 * s, x, y - 9 * s); p.close()
    c.drawPath(p, stroke=0, fill=1)

def light_swag(c, cx, y, w, wire, n=9, sag=42):
    pts = ((cx - w, y), (cx - w * 0.4, y - sag), (cx + w * 0.4, y - sag), (cx + w, y))
    c.setStrokeColorRGB(*wire); c.setLineWidth(2.6)
    p = c.beginPath(); p.moveTo(*pts[0]); p.curveTo(*pts[1], *pts[2], *pts[3]); c.drawPath(p, stroke=1, fill=0)
    for i in range(n):
        x, yy = bezier((i + 0.5) / n, *pts); bulb(c, x, yy, wire, rgb(BULBS[i % 3]))

def xstar(c, x, y, r, col):
    c.setFillColorRGB(*col); p = c.beginPath()
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5; rr = r if i % 2 == 0 else r * 0.45
        (p.moveTo if i == 0 else p.lineTo)(x + rr * math.cos(a), y + rr * math.sin(a))
    p.close(); c.drawPath(p, stroke=0, fill=1)

def north_star(c, x, y, r, col, tail=1.1):
    """The nativity star: four long points (the bottom one longest) with four short ones between."""
    c.setFillColorRGB(*col); p = c.beginPath()
    for i in range(16):
        a = math.pi / 2 - i * math.pi / 8
        rr = r * (1 + tail if i == 8 else 1) if i % 4 == 0 else (r * 0.42 if i % 2 == 0 else r * 0.17)
        (p.moveTo if i == 0 else p.lineTo)(x + rr * math.cos(a), y + rr * math.sin(a))
    p.close(); c.drawPath(p, stroke=0, fill=1)

def holly_leaf(c, ang, L, col):
    """A holly leaf from (0,0) pointing at angle ang: three scallops a side, filled."""
    c.saveState(); c.rotate(ang); c.setFillColorRGB(*col); c.setStrokeColorRGB(*col); c.setLineWidth(1)
    w = L * 0.26; tips = [(L * 0.22, w * 0.85), (L * 0.5, w), (L * 0.78, w * 0.8)]
    p = c.beginPath(); p.moveTo(0, 0); prev = (0, 0)
    for tx, ty in tips + [(L, 0)]:
        p.curveTo(prev[0] + (tx - prev[0]) * 0.35, ty * 0.55, prev[0] + (tx - prev[0]) * 0.75, ty * 0.5, tx, ty); prev = (tx, ty)
    for tx, ty in [(x, -yv) for x, yv in reversed(tips)] + [(0, 0)]:
        p.curveTo(prev[0] - (prev[0] - tx) * 0.35, ty * 0.5 if ty else prev[1] * 0.5, prev[0] - (prev[0] - tx) * 0.75, ty * 0.55 if ty else prev[1] * 0.3, tx, ty); prev = (tx, ty)
    p.close(); c.drawPath(p, stroke=1, fill=1)
    c.setStrokeColorRGB(1, 1, 1); c.setLineWidth(1.6); c.line(L * 0.08, 0, L * 0.86, 0)
    c.restoreState()

def holly(c, cx, y, s=1.0):
    for ang in (168, 12):
        c.saveState(); c.translate(cx, y); holly_leaf(c, ang, 110 * s, rgb(GREEN)); c.restoreState()
    c.setFillColorRGB(*rgb(RED))
    for dx, dy in [(-12, -4), (12, -4), (0, 13)]: c.circle(cx + dx * s, y + dy * s, 11 * s, stroke=0, fill=1)

def bow(c, cx, y, col, lw=3.0, s=1.0):
    c.setStrokeColorRGB(*col); c.setFillColorRGB(*col); c.setLineWidth(lw)
    for sg in (-1, 1):
        p = c.beginPath(); p.moveTo(cx, y)
        p.curveTo(cx + sg * 30 * s, y + 34 * s, cx + sg * 62 * s, y + 22 * s, cx + sg * 50 * s, y + 2 * s)
        p.curveTo(cx + sg * 42 * s, y - 12 * s, cx + sg * 18 * s, y - 6 * s, cx, y); c.drawPath(p, stroke=1, fill=0)
        t = c.beginPath(); t.moveTo(cx, y); t.curveTo(cx + sg * 10 * s, y - 16 * s, cx + sg * 22 * s, y - 30 * s, cx + sg * 34 * s, y - 44 * s)
        c.drawPath(t, stroke=1, fill=0)
    c.circle(cx, y, 7.5 * s, stroke=0, fill=1)

def wreath(c, cx, cy, r):
    g = rgb(GREEN); c.setStrokeColorRGB(*g); c.setLineWidth(2.4); c.circle(cx, cy, r, stroke=1, fill=0)
    for i in range(18):
        a = 2 * math.pi * i / 18; x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        for off in (-30, 30):
            c.saveState(); c.translate(x, y); c.rotate(math.degrees(a) + 90 + off)
            p = c.beginPath(); p.moveTo(0, 0); p.curveTo(6, 5, 13, 5, 19, 0); p.curveTo(13, -5, 6, -5, 0, 0)
            c.setFillColorRGB(*g); c.drawPath(p, stroke=0, fill=1); c.restoreState()
    c.setFillColorRGB(*rgb(RED))
    for a in (40, 140, 200, 340): ar = math.radians(a); c.circle(cx + r * math.cos(ar), cy + r * math.sin(ar), 5, stroke=0, fill=1)
    bow(c, cx, cy - r, rgb(RED), 2.6, 0.6)

def draw_christmas(c, design, text, line, ttl):
    L, T = rgb(line), rgb(ttl)
    if design == 'script':        # Lights: a swag of lights under the title
        title(c, text, 'DS', 110, 195, T); light_swag(c, W / 2, 152, 270, L)
    elif design == 'fine':        # Lights and star: lights along the top line, a star in the bottom line
        c.setStrokeColorRGB(*L); c.setLineWidth(2.6); c.line(150, 342, W - 150, 342)
        for i in range(13): bulb(c, 150 + (W - 300) * (i + 0.5) / 13, 342, L, rgb(BULBS[i % 3]), 0.8)
        title(c, text, 'PFI', 82, 188, T)
        c.line(150, 128, W / 2 - 44, 128); c.line(W / 2 + 44, 128, W - 150, 128); xstar(c, W / 2, 128, 24, rgb(GOLD))
    elif design == 'botanical':   # Holly
        title(c, text, 'PFI', 82, 205, T); holly(c, W / 2, 122)
    elif design == 'classic':     # Bow on a short line
        title(c, text, 'PFI', 84, 200, T)
        c.setStrokeColorRGB(*L); c.setLineWidth(2.4)
        c.line(W / 2 - 160, 132, W / 2 - 64, 132); c.line(W / 2 + 64, 132, W / 2 + 160, 132)
        bow(c, W / 2, 134, rgb(RED))
    elif design == 'soft':        # Wreath
        title(c, text, 'PFI', 84, 215, T); wreath(c, W / 2, 112, 50)
    elif design == 'corners':     # North star above the title
        north_star(c, W / 2, 322, 36, rgb(GOLD)); title(c, text, 'PFI', 82, 172, T)


# --- Hanukkah (Dec 2026): blue symbols with gold flames; title and lines follow the color.
H_BLUE, H_GOLD, H_OLIVE = '#2E5AA8', '#C9A13B', '#6E7F45'

def h_flame(c, x, y, s=1.0):
    c.setFillColorRGB(*rgb(H_GOLD)); p=c.beginPath(); p.moveTo(x,y)
    p.curveTo(x+7*s,y+6*s,x+5*s,y+14*s,x,y+22*s); p.curveTo(x-5*s,y+14*s,x-7*s,y+6*s,x,y); p.close(); c.drawPath(p,stroke=0,fill=1)

def h_candles(c, cx, y, col, gap=34, h=34, s=1.0):
    """Nine candles: four, the taller helper candle, four."""
    c.setFillColorRGB(*col)
    for i in range(9):
        x=cx+(i-4)*gap*s; hh=(h+14 if i==4 else h)*s
        c.setFillColorRGB(*col); c.rect(x-4*s,y,8*s,hh,stroke=0,fill=1); h_flame(c,x,y+hh+3*s,s)

def h_menorah(c, cx, y, col, s=1.0, lw=3):
    """Line-art menorah: eight branches as nested arcs plus a taller center stem; flames in gold."""
    c.setStrokeColorRGB(*col); c.setLineWidth(lw)
    top=y+70*s
    c.line(cx,y,cx,top+14*s)                      # center stem (helper, a little higher)
    for k in range(1,5):
        r=k*22*s
        p=c.beginPath(); p.moveTo(cx-r,top); p.curveTo(cx-r,top-r*1.1,cx+r,top-r*1.1,cx+r,top); c.drawPath(p,stroke=1,fill=0)
    c.line(cx-34*s,y,cx+34*s,y)                   # base
    c.line(cx-14*s,y,cx,y+16*s); c.line(cx+14*s,y,cx,y+16*s)
    xs=[cx+k*22*s for k in (-4,-3,-2,-1,1,2,3,4)]
    c.setFillColorRGB(*col)
    for x in xs: c.setFillColorRGB(*col); c.rect(x-3.5*s,top,7*s,10*s,stroke=0,fill=1); h_flame(c,x,top+12*s,0.7*s)
    c.setFillColorRGB(*col); c.rect(cx-3.5*s,top+14*s,7*s,10*s,stroke=0,fill=1); h_flame(c,cx,top+26*s,0.7*s)

def h_magen(c, x, y, r, col, lw=3.2):
    """Star of David: two interlaced triangles, outline."""
    c.setStrokeColorRGB(*col); c.setLineWidth(lw); c.setLineJoin(1)
    for off in (90, 270):
        p=c.beginPath()
        for i in range(3):
            a=math.radians(off+i*120); (p.moveTo if i==0 else p.lineTo)(x+r*math.cos(a),y+r*math.sin(a))
        p.close(); c.drawPath(p,stroke=1,fill=0)

def h_olive(c, cx, y, s=1.0):
    g=rgb(H_OLIVE); c.setStrokeColorRGB(*g); c.setFillColorRGB(*g); c.setLineWidth(2.4)
    p=c.beginPath(); p.moveTo(cx-150*s,y); p.curveTo(cx-60*s,y+10*s,cx+60*s,y-10*s,cx+150*s,y); c.drawPath(p,stroke=1,fill=0)
    for i,t in enumerate(range(-130,140,26)):
        sg=1 if i%2==0 else -1; x=cx+t*s
        c.saveState(); c.translate(x,y); c.rotate(sg*38+(0 if t<0 else 180*0))
        q=c.beginPath(); q.moveTo(0,0); q.curveTo(8*s,6*s,22*s,6*s,30*s,0); q.curveTo(22*s,-6*s,8*s,-6*s,0,0); c.drawPath(q,stroke=0,fill=1); c.restoreState()
    c.setFillColorRGB(*rgb(H_GOLD))
    for t in (-90,-12,70): c.ellipse(cx+t*s-6*s,y-18*s,cx+t*s+6*s,y-4*s,stroke=0,fill=1)

def h_dreidel(c, cx, y, col, s=1.0, lw=2.8):
    c.setStrokeColorRGB(*col); c.setLineWidth(lw)
    c.line(cx,y+70*s,cx,y+56*s)                     # handle
    p=c.beginPath(); p.moveTo(cx-20*s,y+56*s); p.lineTo(cx+20*s,y+56*s); p.lineTo(cx+20*s,y+22*s); p.lineTo(cx,y); p.lineTo(cx-20*s,y+22*s); p.close(); c.drawPath(p,stroke=1,fill=0)
    c.line(cx-20*s,y+56*s,cx-8*s,y+60*s); c.line(cx+20*s,y+56*s,cx+8*s,y+60*s)
    c.setFillColorRGB(*rgb(H_GOLD)); c.circle(cx,y+36*s,6*s,stroke=0,fill=1)

def draw_hanukkah(c, d, t, line, ttl):
    L,T=rgb(line),rgb(ttl); B=rgb(H_BLUE)
    if d=='script':     # nine candles under a Script title
        title(c,t,'DS',110,210,T); h_candles(c,W/2,86,B)
    elif d=='fine':     # lines with a Star of David in the bottom one
        c.setStrokeColorRGB(*L); c.setLineWidth(2.6); c.line(150,320,W-150,320)
        title(c,t,'PFI',82,190,T)
        c.line(150,128,W/2-44,128); c.line(W/2+44,128,W-150,128); h_magen(c,W/2,128,24,B)
    elif d=='botanical':# olive branch (the oil), with gold olives
        title(c,t,'PFI',82,210,T); h_olive(c,W/2,120,1.45)
    elif d=='classic':  # small menorah
        title(c,t,'PFI',84,240,T); h_menorah(c,W/2,58,B,1.0)
    elif d=='soft':     # a dreidel between two short lines
        title(c,t,'PFI',84,215,T)
        c.setStrokeColorRGB(*L); c.setLineWidth(2.4); c.line(W/2-150,120,W/2-50,120); c.line(W/2+50,120,W/2+150,120)
        h_dreidel(c,W/2,74,B,1.3)
    elif d=='corners':  # Star of David above the title
        h_magen(c,W/2,315,40,B,3.6); title(c,t,'PFI',82,172,T)


DESIGN_SETS = {'christmas': draw_christmas, 'hanukkah': draw_hanukkah}   # occasions with their own ornaments

def main():
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[2].split(',') if len(sys.argv) > 2 else None   # optional: just these occasion keys
    keys = [k for k in TITLES if not only or k in only]
    for d in DESIGNS:
        for col, (line, ttl) in COLORS.items():
            tmp = tempfile.mkdtemp()
            pdf = os.path.join(tmp, 'p.pdf')
            c = canvas.Canvas(pdf, pagesize=(W, H))
            for k in keys:
                DESIGN_SETS.get(k, draw)(c, d, TITLES[k], line, ttl); c.showPage()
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
