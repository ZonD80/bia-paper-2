#!/usr/bin/env python3
"""Agence Marquetia - Amazon & TikTok capability deck.
16:9 PDF, 18 slides. All written content is from SERVICESV5.docx.
Visuals: drawn in reportlab + openly licensed photographs (licences on the closing slide).
"""
import os, pathlib
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import landscape
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image

W, H = 13.333 * inch, 7.5 * inch
INK    = HexColor('#0E1A2B')
INK2   = HexColor('#16273C')
SLATE  = HexColor('#3C5670')
SLATE_L= HexColor('#7C93A8')
GOLD   = HexColor('#B08A2E')
GOLD_L = HexColor('#D9C48A')
SAND   = HexColor('#F2EDE3')
PAPER  = HexColor('#FBFAF7')
GREY   = HexColor('#6B7684')
WHITE  = HexColor('#FFFFFF')

F = {
 'Head' : '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf',
 'HeadR': '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
 'Body' : '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
 'BodyB': '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
 'BodyI': '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
}
for n, p in F.items():
    pdfmetrics.registerFont(TTFont(n, p))

IMG = pathlib.Path('/home/bia/files/state/marquetia/images')
OUT = pathlib.Path('/tmp/mq_v2.pdf')
TITLE = 'Agence Marquetia  |  Amazon & TikTok Growth'

# ---------------------------------------------------------------- helpers
def wrap(text, font, size, maxw):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if pdfmetrics.stringWidth(t, font, size) <= maxw:
            cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def para(c, x, y, text, font='Body', size=11, leading=16, color=SLATE, maxw=6*inch):
    c.setFont(font, size); c.setFillColor(color)
    for ln in wrap(text, font, size, maxw):
        c.drawString(x, y, ln); y -= leading
    return y

def spaced(c, x, y, text, font='BodyB', size=9, color=GOLD, tracking=1.9):
    c.setFont(font, size); c.setFillColor(color)
    for ch in text:
        c.drawString(x, y, ch)
        x += pdfmetrics.stringWidth(ch, font, size) + tracking
    return x

def bullets(c, x, y, items, maxw=6.1*inch, size=11, leading=15.5, gap=6.5,
            font='Body', color=INK2, marker=GOLD):
    for it in items:
        c.setFillColor(marker)
        c.rect(x, y + 3.2, 4.2, 4.2, stroke=0, fill=1)
        yy = para(c, x + 15, y, it, font=font, size=size, leading=leading, color=color, maxw=maxw - 15)
        y = yy - gap + (leading - 15.5)
    return y

def chip(c, x, y, text, size=8.6, pad=9, h=19, fill=SAND, fg=INK2, border=None):
    w = pdfmetrics.stringWidth(text, 'BodyB', size) + 2 * pad
    c.setFillColor(fill)
    if border: c.setStrokeColor(border); c.setLineWidth(0.5)
    c.roundRect(x, y, w, h, 2.5, stroke=1 if border else 0, fill=1)
    c.setFont('BodyB', size); c.setFillColor(fg)
    c.drawString(x + pad, y + 6.2, text)
    return x + w + 7

def card(c, x, y, w, h, fill=WHITE, border=HexColor('#E3DDD1'), r=4, lw=0.7):
    c.setFillColor(fill); c.setStrokeColor(border); c.setLineWidth(lw)
    c.roundRect(x, y, w, h, r, stroke=1, fill=1)

def img_cover(c, name, x, y, w, h):
    p = IMG / name
    im = Image.open(p).convert('RGB'); iw, ih = im.size
    tgt, src = w / h, iw / ih
    if src > tgt:
        nw = int(ih * tgt); l = (iw - nw) // 2; box = (l, 0, l + nw, ih)
    else:
        nh = int(iw / tgt); t = int((ih - nh) * 0.38); box = (0, t, iw, t + nh)
    tmp = '/tmp/_crop_%s' % name
    im.crop(box).save(tmp, quality=88)
    c.drawImage(tmp, x, y, w, h, mask=None)

def scrim(c, x, y, w, h, color=INK, alpha=0.62):
    c.saveState(); c.setFillColor(color); c.setFillAlpha(alpha)
    c.rect(x, y, w, h, stroke=0, fill=1); c.restoreState()

def footer(c, n, dark=False):
    c.setStrokeColor(GOLD_L if dark else HexColor('#DCD6C9'))
    c.setLineWidth(0.6); c.line(0.62*inch, 0.62*inch, W - 0.62*inch, 0.62*inch)
    c.setFont('Body', 7.8); c.setFillColor(GOLD_L if dark else GREY)
    c.drawString(0.62*inch, 0.44*inch, 'AGENCE MARQUETIA')
    c.setFont('Body', 7.8)
    c.drawRightString(W - 0.62*inch, 0.44*inch, '%02d' % n)

def head(c, eyebrow, title, dark=False, ty=None):
    spaced(c, 0.62*inch, (ty or H - 1.02*inch) + 0.30*inch, eyebrow.upper(),
           size=8.6, color=GOLD_L if dark else GOLD)
    c.setFont('Head', 25); c.setFillColor(WHITE if dark else INK)
    c.drawString(0.62*inch, ty or H - 1.02*inch, title)
    c.setStrokeColor(GOLD); c.setLineWidth(1.6)
    c.line(0.62*inch, (ty or H - 1.02*inch) - 0.19*inch, 1.42*inch, (ty or H - 1.02*inch) - 0.19*inch)

# ---------------------------------------------------------------- slides
def s_cover(c):
    img_cover(c, 'warehouse-1.jpg', 0, 0, W, H)
    scrim(c, 0, 0, W, H, INK, 0.72)
    c.setFillColor(GOLD); c.rect(0.9*inch, H - 2.0*inch, 0.9*inch, 3.2, stroke=0, fill=1)
    spaced(c, 0.9*inch, H - 1.72*inch, 'AMAZON  +  TIKTOK  GROWTH', size=9.4, color=GOLD_L, tracking=2.6)
    c.setFont('Head', 52); c.setFillColor(WHITE)
    c.drawString(0.9*inch, H - 3.05*inch, 'Agence Marquetia')
    c.setFont('HeadR', 20); c.setFillColor(GOLD_L)
    c.drawString(0.9*inch, H - 3.62*inch, 'A full-service growth partner for brands scaling on Amazon and TikTok.')
    c.setStrokeColor(HexColor('#4A5F78')); c.setLineWidth(0.8)
    c.line(0.9*inch, H - 4.15*inch, 11.2*inch, H - 4.15*inch)
    para(c, 0.9*inch, H - 4.55*inch,
         'MARQUETIA PROVIDES A RANGE OF SERVICES WITH PACKAGES FOR SELLERS AT ALL STAGES OF THEIR '
         'AMAZON JOURNEY. WE HAVE SOMETHING TO SUIT ANY BUDGET.',
         font='Body', size=10.5, leading=15, color=HexColor('#CFD8E2'), maxw=8.4*inch)
    x = 0.9*inch
    for t in ['Account management', 'PPC & DSP', 'Creative optimisation', 'TikTok Shop', 'Analytics']:
        x = chip(c, x, 1.5*inch, t, fill=HexColor('#1B2C42'), fg=GOLD_L)
    c.setFont('Body', 8.6); c.setFillColor(SLATE_L)
    c.drawString(0.9*inch, 1.02*inch, 'Capability overview  |  Prepared for brand owners, founders and commercial leads')

def s_who(c):
    c.setFillColor(PAPER); c.rect(0, 0, W, H, stroke=0, fill=1)
    head(c, 'Who we are', 'A full-service Amazon growth partner')
    para(c, 0.62*inch, H - 1.72*inch,
         'Agence Marquetia is a full-service Amazon growth partner providing scalable solutions for sellers at every '
         'stage of their journey - from emerging brands to high-volume operations.',
         size=12.5, leading=18, color=INK2, maxw=6.5*inch)
    y = bullets(c, 0.62*inch, H - 2.72*inch, [
        'Flexible service packages tailored to all budgets',
        'A hybrid agency and embedded brand team',
        'Measurable results across advertising, operations, analytics, creative and account growth',
        'Built for emerging brands and for high-volume operations alike',
    ], maxw=6.5*inch)
    card(c, 0.62*inch, y - 1.62*inch, 6.5*inch, 1.28*inch, fill=SAND, border=GOLD_L)
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(0.86*inch, y - 0.78*inch, 'WHAT THAT MEANS IN PRACTICE')
    para(c, 0.86*inch, y - 1.10*inch,
         'One team accountable for advertising, operations, analytics and creative - with a package that fits '
         'your stage and your budget, not the other way round.',
         size=10.5, leading=14.5, color=INK2, maxw=6.0*inch)
    img_cover(c, 'desk-2.jpg', 7.62*inch, 2.42*inch, 5.1*inch, 3.5*inch)
    c.setStrokeColor(GOLD); c.setLineWidth(0.8)
    c.rect(7.62*inch, 2.42*inch, 5.1*inch, 3.5*inch, stroke=1, fill=0)
    c.setFont('BodyI', 8); c.setFillColor(GREY)
    c.drawString(7.62*inch, 2.22*inch, 'Planning, reporting and iteration - the working side of the account.')
    footer(c, 2)

_BOTTOM = 0
def s_service(c, n, eyebrow, title, summary, items, visual, note=None, img=None, cap=None):
    c.setFillColor(PAPER); c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(INK); c.rect(0, H - 0.30*inch, W, 0.30*inch, stroke=0, fill=1)
    head(c, eyebrow, title)
    y = para(c, 0.62*inch, H - 1.70*inch, summary, size=12.2, leading=17.5, color=INK2, maxw=6.5*inch)
    y = bullets(c, 0.62*inch, y - 0.20*inch, items, maxw=6.5*inch)
    global _BOTTOM
    _BOTTOM = y
    if note:
        c.setStrokeColor(GOLD_L); c.setLineWidth(0.7)
        c.line(0.62*inch, y - 0.10*inch, 2.0*inch, y - 0.10*inch)
        y = para(c, 0.62*inch, y - 0.36*inch, note, font='BodyI', size=9.4, leading=13, color=GREY, maxw=6.3*inch)
    if y < 1.05*inch:
        print('  !! tight slide %d: content bottom %.2f in' % (n, y/inch))
    card(c, 7.52*inch, 1.30*inch, 5.20*inch, 4.62*inch, fill=WHITE)
    visual(c, 7.72*inch, 1.50*inch, 4.80*inch, 4.22*inch)
    if img:
        img_cover(c, img, 7.72*inch, 3.30*inch, 4.80*inch, 2.42*inch)
        c.setStrokeColor(GOLD); c.setLineWidth(0.7)
        c.rect(7.72*inch, 3.30*inch, 4.80*inch, 2.42*inch, stroke=1, fill=0)
        if cap:
            c.setFont('BodyI', 7.8); c.setFillColor(GREY)
            c.drawString(7.72*inch, 3.10*inch, cap)
    footer(c, n)

# --- visual builders -------------------------------------------------
def v_ppc(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'CAMPAIGN PERFORMANCE VIEW')
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + h - 26, 'Illustrative - the structure of the reporting you receive.')
    ax, ay, aw, ah = x + 8, y + 66, w - 16, h - 150
    c.setStrokeColor(HexColor('#E1DCD1')); c.setLineWidth(0.5)
    for i in range(5):
        yy = ay + ah * i / 4
        c.line(ax, yy, ax + aw, yy)
    roas = [0.32, 0.42, 0.38, 0.55, 0.62, 0.58, 0.74, 0.80, 0.86, 0.92]
    acos = [0.78, 0.70, 0.74, 0.62, 0.55, 0.58, 0.46, 0.40, 0.34, 0.29]
    step = aw / (len(roas) - 1)
    c.setStrokeColor(SLATE_L); c.setLineWidth(1.4); c.setDash(3, 3)
    p = c.beginPath(); p.moveTo(ax, ay + ah * acos[0])
    for i, v in enumerate(acos[1:], 1): p.lineTo(ax + step * i, ay + ah * v)
    c.drawPath(p); c.setDash()
    c.setStrokeColor(GOLD); c.setLineWidth(2.2)
    p = c.beginPath(); p.moveTo(ax, ay + ah * roas[0])
    for i, v in enumerate(roas[1:], 1): p.lineTo(ax + step * i, ay + ah * v)
    c.drawPath(p)
    c.setFillColor(GOLD)
    for i, v in enumerate(roas):
        c.circle(ax + step * i, ay + ah * v, 2.1, stroke=0, fill=1)
    c.setFont('Body', 7.4); c.setFillColor(GOLD)
    c.drawString(ax, ay - 14, 'ROAS')
    c.setFillColor(SLATE_L); c.drawString(ax + 40, ay - 14, 'ACOS (inverted scale)')
    for i, lab in enumerate(['W1', 'W2', 'W3', 'W4', 'W5']):
        c.setFont('Body', 7); c.setFillColor(GREY)
        c.drawCentredString(ax + step * (i * 2 + 1), ay - 27, lab)
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + 18, 'Portfolios, keywords, search terms, bids and budgets reviewed daily.')

def v_dashboard(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'DASHBOARD - METRICS AT A GLANCE')
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + h - 26, 'Illustrative layout of the automated client dashboard.')
    tiles = [('PPC spend', '$8,420'), ('CTR', '0.42%'), ('ACOS', '31%'),
             ('TACOS', '12%'), ('Profit', '$14,180'), ('Blended CPA', '$11.60')]
    tw, th, gx, gy = (w - 12) / 2, 44, 12, 10
    for i, (k, v) in enumerate(tiles):
        col, row = i % 2, i // 2
        tx = x + col * (tw + gx)
        ty = y + h - 62 - row * (th + gy)
        card(c, tx, ty - th, tw, th, fill=SAND, border=HexColor('#E7E1D6'), r=3)
        c.setFont('Body', 7.6); c.setFillColor(GREY); c.drawString(tx + 8, ty - 14, k)
        c.setFont('BodyB', 13); c.setFillColor(INK); c.drawString(tx + 8, ty - 32, v)
    c.setFont('Body', 7.4); c.setFillColor(GREY)
    c.drawString(x, y + 30, 'View trends by date, SKU or ASIN - and forecast inventory against demand.')

def v_account(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'ONE ACCOUNT, SIX WORKSTREAMS')
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + h - 26, 'Everything below runs as a single managed account.')
    streams = ['Listing creation', 'SEO', 'Operational support', 'Shipping plans',
               'Case handling', 'A/B testing']
    for i, t in enumerate(streams):
        by = y + h - 82 - i * 30
        c.setFillColor(SAND); c.roundRect(x, by, w - 42, 23, 2, stroke=0, fill=1)
        c.setFillColor(GOLD); c.rect(x, by, 3.2, 23, stroke=0, fill=1)
        c.setFont('BodyB', 8.8); c.setFillColor(INK)
        c.drawString(x + 12, by + 7.5, t)
        c.setFillColor(GOLD_L); c.circle(x + w - 20, by + 11.5, 5.4, stroke=0, fill=1)
        c.setFont('BodyB', 6.6); c.setFillColor(INK)
        c.drawCentredString(x + w - 20, by + 9.4, str(i + 1))
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + 30, 'Up to 5 ASINs. Creatives quoted separately.')

def v_startup(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'FIRST WEEKS - TRACTION TO REINVESTMENT')
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + h - 26, 'Illustrative trajectory for a 1-2 ASIN brand.')
    ax, ay, aw, ah = x + 10, y + 74, w - 20, h - 168
    c.setStrokeColor(HexColor('#E1DCD1')); c.setLineWidth(0.5)
    for i in range(4):
        c.line(ax, ay + ah * i / 3, ax + aw, ay + ah * i / 3)
    vals = [0.10, 0.22, 0.38, 0.55, 0.70, 0.86, 0.95]
    step = aw / (len(vals) - 1)
    c.setStrokeColor(GOLD); c.setLineWidth(2.2)
    p = c.beginPath(); p.moveTo(ax, ay + ah * vals[0])
    for i, v in enumerate(vals[1:], 1): p.lineTo(ax + step * i, ay + ah * v)
    c.drawPath(p)
    c.setFillColor(GOLD)
    for i, v in enumerate(vals): c.circle(ax + step * i, ay + ah * v, 2.0, stroke=0, fill=1)
    c.setFont('Body', 7.4); c.setFillColor(GOLD)
    c.drawString(ax, ay - 14, 'weeks 1-2')
    c.setFillColor(SLATE); c.drawString(ax + aw - 46, ay - 14, 'reinvest')
    for i, t in enumerate(['Aggressive PPC', 'Keyword refinement', 'Listing optimisation', 'Brand protection']):
        bx = x + (i % 2) * (w / 2)
        by = y + 44 - (i // 2) * 16
        c.setFillColor(GOLD); c.rect(bx, by, 3.4, 3.4, stroke=0, fill=1)
        c.setFont('Body', 7.8); c.setFillColor(SLATE)
        c.drawString(bx + 9, by - 1, t)

def v_dsp(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'DSP - AUDIENCE REACH')
    cx, cy = x + w / 2, y + h * 0.46
    for i, (r, a, col) in enumerate([(74, 0.16, GOLD), (52, 0.26, GOLD), (32, 0.42, GOLD)]):
        c.saveState(); c.setFillColor(col); c.setFillAlpha(a)
        c.circle(cx, cy, r, stroke=0, fill=1); c.restoreState()
    c.setFillColor(INK); c.circle(cx, cy, 15, stroke=0, fill=1)
    c.setFont('BodyB', 8); c.setFillColor(WHITE); c.drawCentredString(cx, cy - 3, 'KPI')
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawCentredString(cx, y + 34, 'Enterprise-level targeting across the Amazon ecosystem,')
    c.drawCentredString(cx, y + 24, 'measured weekly and adjusted to your KPIs.')

def v_creative(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'FIVE CREATIVE SERVICES')
    names = ['A+ Content Design', 'Main Image Revamp', 'Brand Story Design',
             'Full Page Optimization', 'Listing Audit + Optimization Scope']
    bh = 40
    for i, nm in enumerate(names):
        by = y + h - 70 - i * (bh + 8)
        card(c, x, by, w, bh, fill=WHITE, border=HexColor('#E3DDD1'), r=3)
        c.setFillColor(GOLD); c.rect(x, by, 3.2, bh, stroke=0, fill=1)
        c.setFont('BodyB', 10); c.setFillColor(INK)
        c.drawString(x + 14, by + bh - 17, nm)
        c.setFont('Body', 7.8); c.setFillColor(GREY)
        sub = {'A+ Content Design': 'Copywriting, design, layout, keywords, upload',
               'Main Image Revamp': 'Listing analysis, retouching, A/B testing',
               'Brand Story Design': 'Discovery, storytelling, copy, multimedia',
               'Full Page Optimization': 'Imagery, A+ content, brand story, SEO keywords',
               'Listing Audit + Optimization Scope': 'Category, keywords, copy, pricing, compliance'}[nm]
        c.drawString(x + 14, by + 13, sub)

def v_aplus(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'A+ MODULE STRUCTURE')
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + h - 26, 'Illustrative layout of a brand-aligned A+ page.')
    c.setFillColor(SAND); c.roundRect(x, y + h - 150, w, 108, 3, stroke=0, fill=1)
    c.setFillColor(GOLD_L); c.roundRect(x + 10, y + h - 142, w - 20, 40, 2, stroke=0, fill=1)
    c.setFont('Body', 7.4); c.setFillColor(INK2)
    c.drawCentredString(x + w / 2, y + h - 126, 'hero module')
    for i in range(3):
        c.setFillColor(WHITE); c.roundRect(x + 10 + i * ((w - 20) / 3), y + h - 96, (w - 20) / 3 - 8, 50, 2, stroke=0, fill=1)
        c.setFont('Body', 7.2); c.setFillColor(GREY)
        c.drawCentredString(x + 10 + i * ((w - 20) / 3) + ((w - 20) / 3 - 8) / 2, y + h - 72, 'module %d' % (i + 1))
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + 46, 'Keyword-optimised copy and layout, uploaded to Amazon for you.')

def v_image(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'MAIN IMAGE - BEFORE / AFTER')
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + h - 26, 'Illustrative frames - compliant, click-through-led imagery.')
    fw = (w - 24) / 2
    for i, lab in enumerate(['current listing', 'revamped + A/B tested']):
        fx = x + i * (fw + 24)
        c.setFillColor(HexColor('#EDE8DE') if i == 0 else SAND)
        c.roundRect(fx, y + h - 190, fw, 148, 3, stroke=0, fill=1)
        c.setStrokeColor(GOLD_L if i else HexColor('#D8D2C6')); c.setLineWidth(0.8)
        c.roundRect(fx, y + h - 190, fw, 148, 3, stroke=1, fill=0)
        if i == 0:
            c.setFillColor(HexColor('#F6F2EA'))
            c.roundRect(fx + 14, y + h - 176, fw - 28, 108, 2, stroke=0, fill=1)
        else:
            img_cover(c, 'cosmetics-1.jpg', fx + 14, y + h - 176, fw - 28, 108)
        c.setFont('Body', 7.4); c.setFillColor(GREY)
        c.drawCentredString(fx + fw / 2, y + h - 204, lab)
    c.setFillColor(GOLD); c.circle(x + w / 2, y + h - 116, 11, stroke=0, fill=1)
    c.setFont('BodyB', 8); c.setFillColor(WHITE); c.drawCentredString(x + w / 2, y + h - 119, 'A/B')

def v_story(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'STORY ARC - DISCOVERY TO TOUCHPOINTS')
    steps = ['Discovery', 'Storytelling strategy', 'Branded copy', 'Multimedia design', 'Touchpoint integration']
    for i, s in enumerate(steps):
        by = y + h - 78 - i * 34
        c.setFillColor(GOLD if i % 2 == 0 else SLATE)
        c.circle(x + 8, by + 8, 5, stroke=0, fill=1)
        if i < len(steps) - 1:
            c.setStrokeColor(HexColor('#DDD7CB')); c.setLineWidth(1)
            c.line(x + 8, by + 3, x + 8, by - 21)
        c.setFont('BodyB', 9.6); c.setFillColor(INK)
        c.drawString(x + 26, by + 4, s)
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + 44, 'One narrative across storefront and listings, kept Amazon-compliant.')

def v_pageaudit(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'FULL PAGE + AUDIT SCOPE')
    c.setFont('BodyB', 8.4); c.setFillColor(INK2)
    c.drawString(x, y + h - 34, 'Full Page Optimization')
    for i, t in enumerate(['Main and lifestyle imagery', 'A+ content', 'Brand story development',
                           'SEO keyword integration']):
        c.setFillColor(GOLD); c.rect(x, y + h - 50 - i * 15, 3.4, 3.4, stroke=0, fill=1)
        c.setFont('Body', 8.2); c.setFillColor(SLATE)
        c.drawString(x + 10, y + h - 50 - i * 15, t)
    c.setStrokeColor(HexColor('#E1DCD1')); c.setLineWidth(0.6)
    c.line(x, y + h - 124, x + w, y + h - 124)
    c.setFont('BodyB', 8.4); c.setFillColor(INK2)
    c.drawString(x, y + h - 144, 'Listing Audit + Optimization Scope')
    for i, t in enumerate(['Product category selection', 'Keyword research', 'Image review', 'Copy creation',
                           'Pricing recommendations', 'Compliance checks', 'Review strategies']):
        c.setFillColor(SLATE); c.rect(x, y + h - 160 - i * 15, 3.4, 3.4, stroke=0, fill=1)
        c.setFont('Body', 8.2); c.setFillColor(SLATE)
        c.drawString(x + 10, y + h - 160 - i * 15, t)
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + 22, 'Built to strengthen organic rankings and visibility.')

def v_launch(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'LAUNCH ROADMAP - SETUP TO SCALE')
    steps = ['Seller Central setup', 'Brand Registry & trademark', 'FBA logistics & inventory',
             'Keyword-optimised listings', 'EBC', 'PPC & external traffic', 'Monitor & iterate']
    for i, s in enumerate(steps):
        by = y + h - 74 - i * 32
        c.setFillColor(GOLD_L); c.roundRect(x, by, 74, 22, 2, stroke=0, fill=1)
        c.setFont('BodyB', 7.4); c.setFillColor(INK)
        c.drawCentredString(x + 37, by + 7.5, 'STEP %d' % (i + 1))
        c.setFont('Body', 8.8); c.setFillColor(SLATE)
        c.drawString(x + 84, by + 7.5, s)

def v_social(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'SOCIAL PROOF ENGINE')
    for i in range(5):
        c.setFillColor(GOLD if i < 4 else HexColor('#DED8CC'))
        c.circle(x + 12 + i * 26, y + h - 56, 9, stroke=0, fill=1)
    c.setFont('BodyB', 9); c.setFillColor(INK2)
    c.drawString(x + 148, y + h - 60, 'verified reviews')
    ax, ay, aw, ah = x + 6, y + 74, w - 12, h - 176
    c.setStrokeColor(HexColor('#E1DCD1')); c.setLineWidth(0.5)
    for i in range(4):
        c.line(ax, ay + ah * i / 3, ax + aw, ay + ah * i / 3)
    bars = [0.18, 0.30, 0.46, 0.60, 0.72, 0.86, 0.96]
    bw = aw / (len(bars) * 1.7)
    for i, v in enumerate(bars):
        bx = ax + i * aw / len(bars) + bw * 0.35
        c.setFillColor(GOLD if i > 3 else GOLD_L)
        c.rect(bx, ay, bw, ah * v, stroke=0, fill=1)
    c.setFont('Body', 7.2); c.setFillColor(GREY)
    c.drawString(ax, ay - 14, 'campaign week 1')
    c.drawRightString(ax + aw, ay - 14, 'week 7')
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + 46, 'Review volume builds as creators publish and follow-ups run.')
    c.drawString(x, y + 34, 'Illustrative shape - the mix is set per campaign.')

def v_tiktok(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'TIKTOK SHOP - SETUP TO TRAINING')
    px, py, pw, ph = x + 10, y + 60, 128, h - 150
    c.setFillColor(INK); c.roundRect(px, py, pw, ph, 12, stroke=0, fill=1)
    c.setFillColor(HexColor('#20344C')); c.roundRect(px + 8, py + 10, pw - 16, ph - 20, 8, stroke=0, fill=1)
    for i in range(3):
        c.setFillColor(GOLD_L if i == 0 else HexColor('#3A5471'))
        c.roundRect(px + 16, py + ph - 52 - i * 42, pw - 32, 32, 4, stroke=0, fill=1)
    c.setFont('Body', 7); c.setFillColor(WHITE)
    c.drawCentredString(px + pw / 2, py + 14, 'shop')
    for i, t in enumerate(['Product setup', 'Integration with existing platforms', 'Payment systems',
                           'Testing', 'Training']):
        by = y + h - 76 - i * 30
        c.setFillColor(GOLD); c.rect(x + 160, by, 4, 4, stroke=0, fill=1)
        c.setFont('Body', 9); c.setFillColor(SLATE)
        c.drawString(x + 172, by - 2, t)

def v_influencer(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'MONTHLY CREATOR PROGRAMME')
    for i, t in enumerate(['Creator identification', 'Outreach', 'Campaign briefing', 'Execution',
                           'User-generated content']):
        by = y + h - 74 - i * 30
        c.setFillColor(GOLD_L); c.roundRect(x, by, w, 22, 2, stroke=0, fill=1)
        c.setFont('BodyB', 8.6); c.setFillColor(INK)
        c.drawString(x + 10, by + 7, t)
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + 44, 'UGC that feeds TikTok Shop performance, month after month.')

def v_pricing(c, x, y, w, h):
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(x, y + h - 14, 'LAUNCH PACKAGES')
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + h - 26, 'New clients')
    for i, (a, b) in enumerate([('$1,500 setup', 'Brand Registry support'),
                                ('$2,000 setup', 'Account + Registry support'),
                                ('$150 / hour', 'Additional services')]):
        by = y + h - 96 - i * 46
        card(c, x, by, w, 38, fill=WHITE, border=HexColor('#E3DDD1'), r=3)
        c.setFont('BodyB', 12); c.setFillColor(INK); c.drawString(x + 12, by + 18, a)
        c.setFont('Body', 8); c.setFillColor(GREY); c.drawString(x + 12, by + 6, b)
    c.setFont('Body', 7.6); c.setFillColor(GREY)
    c.drawString(x, y + 82, 'Active clients (on retainer):  $200 one-time setup')
    c.drawString(x, y + 68, 'Inactive accounts:  $150 / hour')
    c.setFont('BodyB', 7.6); c.setFillColor(GOLD)
    c.drawString(x, y + 44, 'SCOPE INCLUDES')
    c.setFont('Body', 7.6); c.setFillColor(SLATE)
    c.drawString(x, y + 30, '30-minute consultation  |  Seller account setup (ASINs, shipping plan,')
    c.drawString(x, y + 18, 'inventory, product creation)  |  SOP and Slack support for 30 days')

def s_pricing(c, n):
    c.setFillColor(PAPER); c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(INK); c.rect(0, H - 0.30*inch, W, 0.30*inch, stroke=0, fill=1)
    head(c, 'Packages & pricing', 'Packages, pricing and consultation')
    para(c, 0.62*inch, H - 1.70*inch,
         'Packages for sellers at every stage, with a consultation route for brands that need flexible or '
         'ad-hoc guidance.', size=12.2, leading=17.5, color=INK2, maxw=6.4*inch)
    y = bullets(c, 0.62*inch, H - 2.60*inch, [
        'New clients: setup fee with Brand Registry support, or account and registry support',
        'Active clients on retainer: one-time setup',
        'Additional services and inactive accounts: hourly rate',
    ], maxw=6.4*inch)
    card(c, 0.62*inch, 1.24*inch, 6.4*inch, 1.30*inch, fill=SAND, border=GOLD_L)
    c.setFont('BodyB', 9); c.setFillColor(GOLD)
    c.drawString(0.86*inch, 2.24*inch, 'CONSULTATION SERVICES')
    para(c, 0.86*inch, 1.94*inch,
         'Expert strategy support via a 1:1 session for brands needing flexible or ad-hoc guidance.',
         size=10.6, leading=14.5, color=INK2, maxw=5.9*inch)
    card(c, 7.52*inch, 1.24*inch, 5.20*inch, 4.68*inch, fill=WHITE)
    v_pricing(c, 7.72*inch, 1.44*inch, 4.80*inch, 4.28*inch)
    footer(c, n)

def s_close(c, n):
    c.setFillColor(INK); c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(INK2); c.rect(0, 0, W, 3.05*inch, stroke=0, fill=1)
    spaced(c, 0.9*inch, H - 1.30*inch, 'NEXT STEPS', size=9.4, color=GOLD_L, tracking=2.6)
    c.setFont('Head', 34); c.setFillColor(WHITE)
    c.drawString(0.9*inch, H - 2.05*inch, 'One team, from listing to launch.')
    para(c, 0.9*inch, H - 2.70*inch,
         'Choose the package that fits your stage, or start with a consultation to scope what growth looks like '
         'for your brand. We then run the work - advertising, operations, creative, analytics - and report it '
         'in one place.', size=12, leading=17.5, color=HexColor('#D6DEE7'), maxw=7.4*inch)
    items = [('1', 'Book a consultation', 'A 30-minute session to scope goals and fit.'),
             ('2', 'Agree the package', 'Setup or retainer, matched to your ASIN count and budget.'),
             ('3', 'Launch and scale', 'Account setup, PPC, creative and TikTok Shop, monitored and iterated.')]
    bx = 0.9*inch
    for num, t, d in items:
        card(c, bx, 1.30*inch, 3.62*inch, 1.42*inch, fill=HexColor('#16273C'), border=HexColor('#2C4359'), r=4)
        c.setFillColor(GOLD); c.circle(bx + 0.42*inch, 2.44*inch, 15, stroke=0, fill=1)
        c.setFont('BodyB', 12); c.setFillColor(INK); c.drawCentredString(bx + 0.42*inch, 2.40*inch, num)
        c.setFont('BodyB', 11.4); c.setFillColor(WHITE); c.drawString(bx + 0.78*inch, 2.40*inch, t)
        para(c, bx + 0.24*inch, 2.06*inch, d, size=9.4, leading=13, color=HexColor('#AFC0D2'), maxw=3.1*inch)
        bx += 3.86*inch
    c.setStrokeColor(HexColor('#2C4359')); c.setLineWidth(0.7)
    c.line(0.9*inch, 1.02*inch, W - 0.9*inch, 1.02*inch)
    img_cover(c, 'warehouse-2.jpg', 9.80*inch, 3.02*inch, 2.63*inch, 2.15*inch)
    c.setStrokeColor(HexColor('#2C4359')); c.setLineWidth(0.8)
    c.rect(9.80*inch, 3.02*inch, 2.63*inch, 2.15*inch, stroke=1, fill=0)
    c.setFont('Body', 6.9); c.setFillColor(SLATE_L)
    c.drawString(0.9*inch, 0.84*inch, 'Photographs used under open licences: warehouse interior - Axisadman, CC BY-SA 3.0; workspace - Shixart1985, CC BY 2.0;')
    c.drawString(0.9*inch, 0.74*inch, 'automated storage and retrieval system - QmcBeQ3G7DZCmY84uPgT, CC BY 4.0; product still life - rawpixel, CC0 1.0.')
    c.drawString(0.9*inch, 0.64*inch, 'Full source links are listed in the handover note supplied with this deck.')
    c.setFont('Body', 7.4); c.setFillColor(GOLD_L)
    c.drawRightString(W - 0.9*inch, 0.74*inch, 'Agence Marquetia')

# ---------------------------------------------------------------- build
def build():
    c = canvas.Canvas(str(OUT), pagesize=landscape((W, H)))
    c.setTitle('Agence Marquetia - Amazon & TikTok growth capability deck')
    c.setAuthor('Agence Marquetia')
    s_cover(c); c.showPage()
    s_who(c); c.showPage()
    n = 3
    def svc(*a, **k):
        nonlocal n
        s_service(c, n, *a, **k); c.showPage(); n += 1
    svc('Amazon services', 'Amazon Division Management',
        'End-to-end oversight of your Amazon presence - built to increase traffic, conversions and '
        'profitability while managing logistics for long-term scalable growth.',
        ['Product listing creation', 'SEO', 'Operational support', 'Shipping plans',
         'Case handling', 'A/B testing', 'Up to 5 ASINs'],
        v_account,
        note='Creatives are not included in this package and require a separate quote.')
    svc('Amazon services', 'PPC Management',
        'Strategic campaign builds with a focus on ROAS and ACOS optimisation, managed daily and measured '
        'end to end.',
        ['Portfolio creation', 'Keyword targeting', 'Campaign restructuring',
         'Competitor and search term analysis', 'Daily optimisations', 'Complete performance analytics'],
        v_ppc)
    svc('Amazon services', 'Startup Management for New Brands',
        'Designed for brands with 1-2 ASINs: aggressive PPC strategies combined with listing optimisation to '
        'generate immediate traction and enable reinvestment for growth.',
        ['Aggressive PPC strategies', 'Keyword refinement', 'Listing optimisations', 'Brand protection'],
        v_startup)
    svc('Amazon services', 'DSP Management',
        'Enterprise-level targeting using Amazon DSP, from onboarding through to custom recommendations tied '
        'to your KPIs.',
        ['Onboarding', 'Strategy development', 'Campaign launch', 'Weekly metric reporting',
         'Bid adjustments', 'Budget and creative optimisation', 'Custom recommendations tied to your KPIs'],
        v_dsp)
    svc('Amazon services', 'Analytics & Performance Dashboard',
        'Automated dashboards deliver real-time insight into the metrics that decide where the next dollar goes '
        '- and support inventory forecasting.',
        ['PPC spend', 'CTR', 'ACOS', 'TACOS', 'Profit', 'Blended CPA',
         'Trends by date, SKU or ASIN', 'Less time deciding, more time acting'],
        v_dashboard)
    svc('Creative optimisation', 'Creative Optimization',
        'Strategy-led creative that keeps every customer touchpoint brand-aligned, premium and Amazon-compliant.',
        ['A+ Content Design', 'Main Image Revamp', 'Brand Story Design', 'Full Page Optimization',
         'Listing Audit + Optimization Scope'],
        v_creative)
    svc('Creative optimisation', 'A+ Content Design',
        'Strategy-led content development for brand-aligned A+ modules, from copy to upload.',
        ['Copywriting', 'Design', 'Layout', 'Keyword optimisation', 'Seamless upload to Amazon'],
        v_aplus)
    svc('Creative optimisation', 'Main Image Revamp',
        'Analysis of current listings, image retouching and A/B testing - Amazon-compliant imagery, visually '
        'optimised to drive click-throughs and conversion.',
        ['Listing analysis', 'Image retouching', 'A/B testing', 'Amazon-compliant imagery',
         'Optimised for click-through and conversion'],
        v_image)
    svc('Creative optimisation', 'Brand Story Design',
        'Narrative-driven branding for storefronts and listings - one story across every customer touchpoint.',
        ['Discovery', 'Storytelling strategy', 'Branded copy', 'Multimedia design',
         'Integration across all customer touchpoints', 'Amazon compliance maintained'],
        v_story)
    svc('Creative optimisation', 'Full Page Optimization & Listing Audit',
        'End-to-end listing upgrades, and the audit that decides what to change first.',
        ['Main and lifestyle imagery', 'A+ content', 'Brand story development', 'SEO keyword integration',
         'Keyword research', 'Pricing recommendations', 'Compliance checks', 'Review strategies'],
        v_pageaudit)
    svc('Launch services', 'Product Launch Services',
        'Seamless Amazon launches, from account setup through to scale.',
        ['Seller Central account setup', 'Brand Registry and trademark support',
         'FBA logistics and inventory planning', 'Keyword-optimised listings',
         'Enhanced Brand Content (EBC)', 'PPC and external traffic launches',
         'Performance monitoring and ongoing iteration'],
        v_launch)
    svc('Social proof', 'Social Proof & Review Strategy',
        'Influencer-driven campaigns designed to generate verified reviews and social validation.',
        ['Targeting', 'Cold outreach', 'Budget setup', 'Review follow-ups'],
        v_social)
    svc('TikTok services', 'TikTok Shop Setup',
        'Full configuration of TikTok Shops, from product setup through testing and team training.',
        ['Product setup', 'Integration with existing platforms', 'Payment systems', 'Testing', 'Training'],
        v_tiktok)
    svc('TikTok services', 'Influencer Outreach (Monthly Content Creation)',
        'Creator identification, outreach, campaign briefing and execution - generating user-generated content '
        'that drives TikTok Shop performance.',
        ['Creator identification', 'Outreach', 'Campaign briefing', 'Execution',
         'User-generated content at scale'],
        v_influencer)
    s_pricing(c, n); c.showPage(); n += 1
    s_close(c, n); c.showPage()
    c.save()
    print('wrote', OUT, n, 'pages')

if __name__ == '__main__':
    build()
