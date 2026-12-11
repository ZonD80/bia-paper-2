#!/usr/bin/env python3
"""Men's fragrance MSRP repricing model (root's task bf486bb5ce866, 8 Jan 2027).

Builds the competitive benchmark from the collected Ulta + Sephora men's fragrance
prices (per size), pools them into size-band x concentration averages, and recommends
a new MSRP per SKU inside the brief's +/-6% band, with COGS/markup and concentration
premium checks.

Sources
  files/state/fragrance/ulta_products.json     176 lines, per-size list prices
  files/state/fragrance/sephora_products.json  216 lines, per-size list prices
  files/inbox/web/root/Current Product Price List.xlsx  (10 own SKUs, md5 85a2a6ba...)
Output
  files/deliverables/KBA-20270108-IR-fragrance-msrp-model.xlsx
Run:  cd /home/bia && /home/bia/.venv/bin/python3 files/scripts/make_fragrance_msrp_model.py
"""
import json, re, statistics, collections, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

HERE = '/home/bia/files'
STATE = f'{HERE}/state/fragrance'
OUT = f'{HERE}/deliverables/KBA-20270108-IR-fragrance-msrp-model.xlsx'
SRC = f'{HERE}/inbox/web/root/Current Product Price List.xlsx'

BANDS = [('0.66 oz', 0.30, 1.40), ('1.7 oz', 1.50, 2.90), ('3.4 oz', 3.00, 4.20), ('5.0 oz', 4.30, 6.80)]
EXCL_NAME = re.compile(r'(gift|coffret|discovery|sampler|\bset\b|duo|trio|multi-pack|multipack|bundle|refill|limited edition|limited-edition|body mist|body spray|deodorant|after shave|aftershave|shower|hair|beard|candle|soap|solid|\bmini\b)', re.I)
EXCL_SIZE = re.compile(r'(refill|duo|trio|discovery|mini|gift|coffret|travel spray refill|twist and spray|\d+\s*x\s*\d+|,|\bw/\b|with case)', re.I)
ELIXIR = re.compile(r'\b(elixir|extrait)\b', re.I)
EDT = re.compile(r'eau de toilette|\bedt\b', re.I)
EDP = re.compile(r'eau de parfum|\bedp\b', re.I)

SKUS = [
    # line, concentration, size oz, COGS $, current MSRP $
    ('Obsidian Vale', 'EDT', 0.66, 10.0, 35),
    ('Obsidian Vale', 'EDT', 1.7, 11.0, 89),
    ('Obsidian Vale', 'EDT', 3.4, 13.0, 110),
    ('Obsidian Vale', 'EDT', 5.0, 14.25, 148),
    ('Atlas Meridian', 'EDP', 0.66, 12.0, 48),
    ('Atlas Meridian', 'EDP', 1.7, 14.0, 99),
    ('Atlas Meridian', 'EDP', 3.4, 16.0, 125),
    ('Atlas Meridian', 'EDP', 5.0, 17.5, 168),
    ('Ironwood Reverie', 'Elixir', 3.4, 22.8, 152),
    ('Ironwood Reverie', 'Elixir', 5.0, 27.0, 180),
]
TOL = 0.06

def concentration(name):
    if ELIXIR.search(name): return 'Elixir'
    if EDT.search(name): return 'EDT'
    if EDP.search(name): return 'EDP'
    return None

def to_oz(label):
    s = str(label).lower().replace('\u00a0', ' ')
    m = re.search(r'([0-9]+(?:\.[0-9]+)?)\s*(oz|ml)\b', s)
    if not m: return None
    v = float(m.group(1))
    return round(v, 2) if m.group(2) == 'oz' else round(v / 29.5735, 2)

def to_usd(p):
    m = re.search(r'([0-9]+(?:\.[0-9]{2})?)', str(p or ''))
    return float(m.group(1)) if m else None

def band_for(oz):
    for name, lo, hi in BANDS:
        if lo <= oz <= hi: return name
    return None

def collect():
    recs = []
    ul = json.load(open(f'{STATE}/ulta_products.json'))
    sp = json.load(open(f'{STATE}/sephora_products.json'))['products']
    for kind, data, skey, lkey, pkey in (('Ulta', ul, 'sizes', 'label', 'listPrice'),
                                         ('Sephora', sp, 'skus', 'size', 'price')):
        for r in data:
            brand = r.get('brand') or ''
            name = r.get('name') or ''
            if EXCL_NAME.search(name): continue
            conc = concentration(name)
            if conc is None: continue
            for s in (r.get(skey) or []):
                label = s.get(lkey); price = s.get(pkey)
                if not label or not price: continue
                if EXCL_SIZE.search(str(label)): continue
                oz = to_oz(label)
                if oz is None: continue
                band = band_for(oz)
                if band is None: continue
                usd = to_usd(price)
                if usd is None: continue
                recs.append({'source': kind, 'brand': brand, 'name': name, 'conc': conc,
                             'size': str(label), 'oz': oz, 'band': band, 'price': usd,
                             'ppo': round(usd / oz, 2), 'url': r.get('url')})
    # de-duplicate identical listings (same source, brand, line, size, price)
    seen, dedup = set(), []
    for r in recs:
        k = (r['source'], r['brand'], r['name'], r['size'], r['price'])
        if k in seen: continue
        seen.add(k); dedup.append(r)
    return dedup, len(recs) - len(dedup)

def band_table(rows):
    g = collections.defaultdict(list)
    for r in rows:
        g[(r['conc'], r['band'])].append(r)
    out = {}
    for (conc, band), rs in g.items():
        pp = sorted(x['ppo'] for x in rs)
        out[f'{conc}|{band}'] = {
            'conc': conc, 'band': band, 'n': len(rs),
            'brands': len({x['brand'] for x in rs}),
            'avg': round(statistics.mean(pp), 2),
            'median': round(statistics.median(pp), 2),
            'lo': round(min(pp), 2), 'hi': round(max(pp), 2),
            'src': '+'.join(sorted({x['source'] for x in rs})),
        }
    return out

def price_point(target):
    """Nearest retail price point inside the +/-6% band, preferring a .9 ending."""
    cands = []
    for p in range(5, 501):
        if p % 10 in (0, 5, 9):
            cands.append(p)
    inside = [p for p in cands if abs(p / target - 1) <= TOL]
    pool = inside or cands
    nines = [p for p in pool if p % 10 == 9]
    pick = min(nines or pool, key=lambda p: abs(p / target - 1))
    return pick

def main():
    rows, dupes = collect()
    bands = band_table(rows)
    model = []
    for line, conc, size, cogs, msrp in SKUS:
        band = band_for(size)
        b = bands[f'{conc}|{band}']
        cur_ppo = msrp / size
        target = b['avg'] * size
        new = price_point(target)
        new_ppo = new / size
        model.append({
            'line': line, 'conc': conc, 'size': size, 'band': band, 'cogs': cogs,
            'msrp': msrp, 'cur_ppo': round(cur_ppo, 2),
            'bench': b['avg'], 'n': b['n'], 'brands': b['brands'], 'src': b['src'],
            'cur_dev': cur_ppo / b['avg'] - 1,
            'new': new, 'new_ppo': round(new_ppo, 2), 'new_dev': new_ppo / b['avg'] - 1,
            'cur_markup': msrp / cogs, 'new_markup': new / cogs,
            'cur_gm': 1 - cogs / msrp, 'new_gm': 1 - cogs / new,
        })

    # concentration premium checks (own SKUs, per size)
    prem = []
    by = {(m['conc'], m['size']): m for m in model}
    for size in (0.66, 1.7, 3.4, 5.0):
        e, d = by.get(('EDT', size)), by.get(('EDP', size))
        if e and d:
            prem.append({'size': size, 'cogs_prem': d['cogs'] / e['cogs'] - 1,
                         'msrp_prem_now': d['msrp'] / e['msrp'] - 1,
                         'msrp_prem_new': d['new'] / e['new'] - 1})
    elx = []
    for size in (3.4, 5.0):
        d, x = by.get(('EDP', size)), by.get(('Elixir', size))
        if d and x:
            elx.append({'size': size, 'cogs_prem': x['cogs'] / d['cogs'] - 1,
                        'msrp_prem_now': x['msrp'] / d['msrp'] - 1,
                        'msrp_prem_new': x['new'] / d['new'] - 1})

    json.dump({'rows': len(rows), 'deduped': dupes, 'bands': bands, 'model': model,
               'edp_premium': prem, 'elixir_premium': elx},
              open(f'{STATE}/msrp_model.json', 'w'), indent=1)

    print(f"competitor rows pooled {len(rows)} (duplicates removed {dupes})")
    print(f"{'line':<17}{'conc':<7}{'size':>5}{'COGS':>7}{'MSRP':>6}{'$/oz':>8}{'bench':>8}{'n':>4}{'dev%':>7}  {'new':>5}{'new$/oz':>8}{'dev%':>7}{'chg%':>7}{'markup':>7}")
    for m in model:
        print(f"{m['line']:<17}{m['conc']:<7}{m['size']:>5}{m['cogs']:>7}{m['msrp']:>6}{m['cur_ppo']:>8.2f}{m['bench']:>8.2f}{m['n']:>4}"
              f"{m['cur_dev']*100:>7.1f}  {m['new']:>5}{m['new_ppo']:>8.2f}{m['new_dev']*100:>7.1f}"
              f"{(m['new']/m['msrp']-1)*100:>7.1f}{m['new_markup']:>7.2f}")
    print('\nEDP vs EDT premium:', [(p['size'], f"cogs {p['cogs_prem']*100:.0f}%", f"now {p['msrp_prem_now']*100:.0f}%", f"new {p['msrp_prem_new']*100:.0f}%") for p in prem])
    print('Elixir vs EDP premium:', [(p['size'], f"cogs {p['cogs_prem']*100:.0f}%", f"now {p['msrp_prem_now']*100:.0f}%", f"new {p['msrp_prem_new']*100:.0f}%") for p in elx])
    print('\nbands:')
    for k in sorted(bands, key=lambda k: (k.split('|')[0], k.split('|')[1])):
        b = bands[k]
        print(f"  {b['conc']:<7}{b['band']:<9}n={b['n']:>4} brands={b['brands']:>3} avg={b['avg']:>7.2f} med={b['median']:>7.2f} range {b['lo']:.2f}-{b['hi']:.2f} [{b['src']}]")

    build_workbook(rows, bands, model, prem, elx, dupes)
    print('written', OUT)

# ---------------------------------------------------------------- workbook
HDR = PatternFill('solid', fgColor='1F3864')
HDRF = Font(bold=True, color='FFFFFF', size=9)
BOLD = Font(bold=True, size=9)
BODY = Font(size=9)
TITLE = Font(bold=True, size=13)
SUB = Font(size=9, italic=True)
OKF = PatternFill('solid', fgColor='C6E0B4')     # inside the band already / recommendation check passes
WARNF = PatternFill('solid', fgColor='FFF2A8')   # change proposed
THINF = PatternFill('solid', fgColor='F8CBAD')   # thin competitor band
BOX = Border(*[Side(style='thin', color='BFBFBF')] * 4)
WRAP = Alignment(wrap_text=True, vertical='top')
CTR = Alignment(horizontal='center', vertical='center', wrap_text=True)

def head(ws, row, heads, widths, height=44):
    for i, h in enumerate(heads, 1):
        c = ws.cell(row, i, h)
        c.fill, c.font, c.border, c.alignment = HDR, HDRF, BOX, CTR
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.row_dimensions[row].height = height

def setup(ws, cols, rows_n):
    ws.print_area = f'A1:{get_column_letter(cols)}{rows_n}'
    ws.page_setup.orientation = 'landscape'
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True

def build_workbook(rows, bands, model, prem, elx, dupes):
    wb = Workbook()

    # ---- 1 Recommendation
    ws = wb.active; ws.title = 'Recommendation'
    ws['A1'] = 'Men\u2019s fragrance \u2014 current MSRP benchmarked and recommended new MSRP per SKU'
    ws['A1'].font = TITLE
    ws['A2'] = ('Competitor set: Ulta + Sephora men\u2019s fragrance, regular non-sale list prices, September 2025 \u00b7 '
                'benchmark = average price per oz of the same size band and concentration \u00b7 '
                'rule: recommended price per oz within \u00b16% of that average')
    ws['A2'].font = SUB
    ws['A3'] = ('Yellow row = a price change is proposed \u00b7 Peach = the competitor band is thin (fewer than 8 price points or fewer than 5 brands) and the '
                'recommendation rests on few observations; peach replaces yellow on those rows')
    ws['A3'].font = SUB
    heads = ['SKU (line + concentration)', 'Size (oz)', 'Size band', 'COGS ($)', 'Current MSRP ($)', 'Current price / oz ($)',
             'Competitor avg price / oz ($)', 'Competitor price points (n)', 'Brands (n)', 'Current vs competitor avg (%)',
             'Recommended MSRP ($)', 'Recommended price / oz ($)', 'Recommended vs competitor avg (%)', 'Change vs current MSRP (%)']
    head(ws, 5, heads, [26, 8, 9, 8, 10, 10, 11, 11, 8, 11, 11, 11, 12, 11], 52)
    r = 6
    for m in model:
        thin = m['n'] < 8 or m['brands'] < 5
        vals = [f"{m['line']} {m['conc']}", m['size'], m['band'], m['cogs'], m['msrp'], m['cur_ppo'],
                m['bench'], m['n'], m['brands'], m['cur_dev'] * 100, m['new'], m['new_ppo'],
                m['new_dev'] * 100, (m['new'] / m['msrp'] - 1) * 100]
        for i, v in enumerate(vals, 1):
            c = ws.cell(r, i, v); c.font, c.border = BODY, BOX
            if i in (2, 3, 8, 9): c.alignment = CTR
            if i in (4, 5, 6, 7, 11, 12): c.number_format = '#,##0.00'
            if i in (10, 13, 14): c.number_format = '+0.0;-0.0'
        fill = THINF if thin else (WARNF if m['new'] != m['msrp'] else OKF)
        for i in range(1, len(heads) + 1):
            ws.cell(r, i).fill = fill
        r += 1
    ws.cell(r, 1, 'TOTAL / average').font = BOLD
    ws.cell(r, 5, sum(m['msrp'] for m in model)).font = BOLD
    ws.cell(r, 5).number_format = '#,##0'
    ws.cell(r, 11, sum(m['new'] for m in model)).font = BOLD
    ws.cell(r, 11).number_format = '#,##0'
    ws.cell(r, 14, (sum(m['new'] for m in model) / sum(m['msrp'] for m in model) - 1) * 100).font = BOLD
    ws.cell(r, 14).number_format = '+0.0;-0.0'
    for i in range(1, len(heads) + 1): ws.cell(r, i).border = BOX
    ws.freeze_panes = 'B6'
    setup(ws, len(heads), r)

    # ---- 2 Benchmark
    bs = wb.create_sheet('Competitor benchmark')
    bs['A1'] = 'Competitor benchmark \u2014 average price per oz by size band and concentration'
    bs['A1'].font = TITLE
    bs['A2'] = ('Ulta and Sephora men\u2019s fragrance, regular non-sale list prices, September 2025 \u00b7 '
                'size bands from the brief: 0.66 oz vs 0.30\u20131.40, 1.7 oz vs 1.50\u20132.90, 3.4 oz vs 3.00\u20134.20, 5.0 oz vs 4.30\u20136.80 oz')
    bs['A2'].font = SUB
    heads2 = ['Concentration', 'Size band', 'Price points (n)', 'Brands (n)', 'Average price / oz ($)',
              'Median price / oz ($)', 'Lowest ($/oz)', 'Highest ($/oz)', '\u00b16% lower bound ($/oz)', '\u00b16% upper bound ($/oz)', 'Retailers']
    head(bs, 4, heads2, [14, 10, 10, 9, 12, 12, 10, 10, 12, 12, 12], 46)
    r = 5
    for k in sorted(bands, key=lambda k: (k.split('|')[0], k.split('|')[1])):
        b = bands[k]
        thin = b['n'] < 8 or b['brands'] < 5
        vals = [b['conc'], b['band'], b['n'], b['brands'], b['avg'], b['median'], b['lo'], b['hi'],
                round(b['avg'] * (1 - TOL), 2), round(b['avg'] * (1 + TOL), 2), b['src']]
        for i, v in enumerate(vals, 1):
            c = bs.cell(r, i, v); c.font, c.border = BODY, BOX
            if i in (2, 3, 4, 11): c.alignment = CTR
            if i in (5, 6, 7, 8, 9, 10): c.number_format = '#,##0.00'
        if thin:
            for i in range(1, len(heads2) + 1): bs.cell(r, i).fill = THINF
        r += 1
    bs.cell(r, 1, 'A peach band has fewer than 8 price points or fewer than 5 brands: the recommendation for a SKU in that band rests on few observations.').font = SUB
    bs.cell(r, 1).alignment = WRAP
    bs.row_dimensions[r].height = 26
    setup(bs, len(heads2), r)

    # ---- 3 COGS and premiums
    cs = wb.create_sheet('COGS and premiums')
    cs['A1'] = 'COGS to MSRP relationship and the concentration premium'
    cs['A1'].font = TITLE
    cs['A2'] = ('Markup = MSRP \u00f7 COGS; gross margin = 1 \u2212 COGS \u00f7 MSRP. The premium check compares the MSRP gap between concentrations '
                'with the COGS gap: a premium narrower than the cost gap dilutes margin.')
    cs['A2'].font = SUB
    heads3 = ['SKU', 'Size (oz)', 'COGS ($)', 'MSRP now ($)', 'MSRP new ($)', 'Markup now (\u00d7COGS)',
              'Markup new (\u00d7COGS)', 'Gross margin now (%)', 'Gross margin new (%)', 'Price / oz now ($)', 'Price / oz new ($)']
    head(cs, 4, heads3, [24, 8, 8, 10, 10, 11, 11, 11, 11, 10, 10], 46)
    r = 5
    for m in model:
        vals = [f"{m['line']} {m['conc']}", m['size'], m['cogs'], m['msrp'], m['new'],
                round(m['cur_markup'], 2), round(m['new_markup'], 2),
                round(m['cur_gm'] * 100, 1), round(m['new_gm'] * 100, 1), m['cur_ppo'], m['new_ppo']]
        for i, v in enumerate(vals, 1):
            c = cs.cell(r, i, v); c.font, c.border = BODY, BOX
            if i == 2: c.alignment = CTR
            if i in (3, 4, 5, 6, 7, 10, 11): c.number_format = '#,##0.00'
            if i in (8, 9): c.number_format = '0.0'
        r += 1
    r += 1
    cs.cell(r, 1, 'Concentration premium \u2014 EDP against EDT, and Elixir against EDP (own SKUs, same size)').font = BOLD
    r += 1
    heads4 = ['Comparison', 'Size (oz)', 'COGS premium (%)', 'MSRP premium now (%)', 'MSRP premium new (%)', 'Read']
    head(cs, r, heads4, [24, 8, 11, 12, 12, 40], 30)
    r += 1
    for p in prem:
        read = 'premium below the cost gap' if p['msrp_prem_now'] < p['cogs_prem'] else 'premium at or above the cost gap'
        vals = ['EDP vs EDT', p['size'], p['cogs_prem'] * 100, p['msrp_prem_now'] * 100, p['msrp_prem_new'] * 100, read]
        for i, v in enumerate(vals, 1):
            c = cs.cell(r, i, v); c.font, c.border = BODY, BOX
            if i in (2,): c.alignment = CTR
            if i in (3, 4, 5): c.number_format = '+0.0;-0.0'
            if i == 6: c.alignment = WRAP
        r += 1
    for p in elx:
        read = 'premium below the cost gap' if p['msrp_prem_now'] < p['cogs_prem'] else 'premium at or above the cost gap'
        vals = ['Elixir vs EDP', p['size'], p['cogs_prem'] * 100, p['msrp_prem_now'] * 100, p['msrp_prem_new'] * 100, read]
        for i, v in enumerate(vals, 1):
            c = cs.cell(r, i, v); c.font, c.border = BODY, BOX
            if i in (2,): c.alignment = CTR
            if i in (3, 4, 5): c.number_format = '+0.0;-0.0'
            if i == 6: c.alignment = WRAP
        r += 1
    setup(cs, 11, r)

    # ---- 4 Rationale
    rs = wb.create_sheet('Rationale')
    rs['A1'] = 'Rationale per SKU \u2014 (a) COGS to MSRP, (b) concentration relationship, (c) comparison with the competitor averages'
    rs['A1'].font = TITLE
    rs.column_dimensions['A'].width = 24
    rs.column_dimensions['B'].width = 132
    r = 3
    for m in model:
        rs.cell(r, 1, f"{m['line']} {m['conc']} {m['size']} oz").font = BOLD
        rs.cell(r, 1).alignment = WRAP
        txt = rationale(m, model, bands)
        c = rs.cell(r, 2, txt); c.font = BODY; c.alignment = WRAP
        rs.row_dimensions[r].height = max(58, 13 * (len(txt) // 118 + 1))
        r += 1
    rs.cell(r, 1, 'Method').font = BOLD
    c = rs.cell(r, 2, ('Recommended MSRP = the retail price point ($x9, or $x5/$x0 where $x9 falls outside the band) nearest to the competitor band average, '
                       'so the recommended price per oz sits inside \u00b16% of that average. Markup and gross margin are reported for the current and the '
                       'recommended price so the COGS relationship can be read across the ladder.'))
    c.font, c.alignment = BODY, WRAP
    rs.row_dimensions[r].height = 44
    setup(rs, 2, r)

    # ---- 5 Competitor set
    ks = wb.create_sheet('Competitor set')
    ks['A1'] = 'Competitor price points used in the benchmark (men\u2019s fragrance, regular non-sale list prices, September 2025)'
    ks['A1'].font = TITLE
    ks['A2'] = (f"{len(rows)} size-level price points from Ulta and Sephora after the brief\u2019s exclusions "
                '(gift sets, refills, limited editions, multi-packs, minis, travel-with-case, duos) and after removing duplicate listings. '
                'Concentrations outside EDP / EDT / Elixir (bare parfum, cologne) are not part of the set.')
    ks['A2'].font = SUB
    ks.merge_cells('A2:I2')
    ks['A2'].alignment = WRAP
    ks.row_dimensions[2].height = 42
    heads5 = ['Retailer', 'Brand', 'Product', 'Size as listed', 'Size (oz)', 'Size band', 'Concentration',
              'List price ($)', 'Price / oz ($)']
    head(ks, 4, heads5, [9, 20, 52, 20, 8, 9, 12, 10, 10], 30)
    r = 5
    for x in sorted(rows, key=lambda x: (x['conc'], x['band'], x['brand'], x['name'], x['oz'])):
        vals = [x['source'], x['brand'], x['name'], x['size'], x['oz'], x['band'], x['conc'], x['price'], x['ppo']]
        for i, v in enumerate(vals, 1):
            c = ks.cell(r, i, v); c.font, c.border = BODY, BOX
            if i in (3, 4): c.alignment = WRAP
            if i in (5, 6, 7): c.alignment = CTR
            if i in (8, 9): c.number_format = '#,##0.00'
        lines = max(1, -(-len(str(x['name'])) // 50), -(-len(str(x['size'])) // 18))
        ks.row_dimensions[r].height = 13.5 * lines
        r += 1
    ks.freeze_panes = 'A5'
    ks.auto_filter.ref = f'A4:I{r-1}'
    setup(ks, len(heads5), r)

    # ---- 6 Method and sources
    ms = wb.create_sheet('Method and sources')
    ms['A1'] = 'Method, readings and sources'
    ms['A1'].font = TITLE
    ms.column_dimensions['A'].width = 92
    lines = [
        ('h', 'What the model does'),
        ('', '1. The benchmark is the average price per oz of competitor men\u2019s fragrance in the same size band and the same concentration as our SKU.'),
        ('', '2. Size bands are the brief\u2019s: 0.66 oz vs 0.30\u20131.40 oz, 1.7 oz vs 1.50\u20132.90 oz, 3.4 oz vs 3.00\u20134.20 oz, 5.0 oz vs 4.30\u20136.80 oz.'),
        ('', '3. Only EDP, EDT and Elixir/Extrait are part of the set. A product described only as \u201cparfum\u201d or \u201ccologne\u201d is left out, because the brief admits only the three concentrations above.'),
        ('', '4. Excluded by name: gift sets, coffrets, discovery and sampler sets, duos, trios, multi-packs, bundles, refills, limited editions, body mists, deodorants, after-shaves, shower and hair products, minis, solids.'),
        ('', '5. Excluded by size label: refills, duos, trios, discovery sizes, mini sizes, twist-and-spray, travel sprays with a case, and multi-piece size strings.'),
        ('', '6. Prices are regular, non-sale list prices as displayed in September 2025 on the retailer\u2019s product pages. No promotional price is used.'),
        ('', '7. The recommended MSRP is the retail price point nearest to the band average: a $x9 price where one falls inside the band, otherwise $x5 or $x0. The recommended price per oz is then inside \u00b16% of the competitor average, as the brief requires.'),
        ('', '8. The COGS relationship is reported as markup (MSRP \u00f7 COGS) and gross margin at the current and the recommended price, so the ladder can be read across sizes and concentrations.'),
        ('h', 'Readings and limits'),
        ('', '\u00b7 \u201cCompetitor\u201d means the two retailers collected: Ulta (176 men\u2019s fragrance lines) and Sephora (216 lines). Macy\u2019s is named in the brief but its pages refuse automated collection: curl returns 403, and the page opened in the browser returns \u201cAccess Denied \u2013 Macy\u2019s\u201d. Macy\u2019s prices are therefore not in the set, and the two collected retailers are the benchmark.'),
        ('', '\u00b7 Brand-site MSRPs were the first choice in the brief. Dior and Chanel brand pages render but refuse scripted reads, so retailer list prices are used throughout; brand sites are a gap, not a substitute.'),
        ('', f'\u00b7 Duplicate listings (the same brand, line, size and price appearing more than once in a retailer\u2019s catalogue) are counted once. {dupes} duplicate rows were removed.'),
        ('', '\u00b7 A thin band (fewer than 8 price points or fewer than 5 brands) is marked peach. The Elixir bands are the thin ones: Elixir is a young concentration and few houses list it in every size.'),
        ('', '\u00b7 The client\u2019s own four average price-per-oz lines in the source file (Rollerball 62.88, Small 55.29, Large 37.94, Jumbo 33.07) are the client\u2019s own figures and are not competitor data; they are not used in the benchmark.'),
        ('h', 'Sources'),
        ('', f"\u00b7 Ulta men\u2019s fragrance category, product pages with per-size list prices: files/state/fragrance/ulta_products.json ({len([x for x in rows if x['source']=='Ulta'])} price points used)."),
        ('', f"\u00b7 Sephora men\u2019s fragrance category, per-size list prices: files/state/fragrance/sephora_products.json ({len([x for x in rows if x['source']=='Sephora'])} price points used)."),
        ('', '\u00b7 Own SKUs, sizes, COGS and current MSRPs: Current Product Price List.xlsx (sheet \u201cMen\u2019s\u201d), md5 85a2a6ba46c2615df3f2e68d047e4fcc.'),
        ('', '\u00b7 Pooled price points and the band averages: files/state/fragrance/pool_banded.json, pool_bands.json. Model: files/state/fragrance/msrp_model.json.'),
    ]
    r = 3
    for kind, txt in lines:
        c = ms.cell(r, 1, txt)
        c.font = BOLD if kind == 'h' else BODY
        c.alignment = WRAP
        ms.row_dimensions[r].height = max(15, 13 * (len(txt) // 84 + 1))
        r += 1
    setup(ms, 1, r)

    wb.save(OUT)

def money(x):
    return f'${x:,.2f}'

def rationale(m, model, bands):
    b = bands[f"{m['conc']}|{m['band']}"]
    thin = b['n'] < 8 or b['brands'] < 5
    parts = []
    # (a) COGS to MSRP
    parts.append(f"(a) COGS to MSRP: COGS is {money(m['cogs'])} on a current MSRP of ${m['msrp']:,.0f}, a markup of {m['cur_markup']:.2f}\u00d7 "
                 f"and a gross margin of {m['cur_gm']*100:.1f}%. The recommendation is ${m['new']:,.0f} "
                 f"({m['new_markup']:.2f}\u00d7 COGS, {m['new_gm']*100:.1f}% margin). ")
    # (b) concentration relationship
    if m['conc'] == 'EDT':
        d = next(x for x in model if x['conc'] == 'EDP' and x['size'] == m['size'])
        parts.append(f"(b) Concentration: at {m['size']} oz the EDP carries {d['cogs']/m['cogs']-1:+.0%} COGS over this EDT "
                     f"and {d['msrp']/m['msrp']-1:+.0%} MSRP today; the recommended pair is ${m['new']:,.0f} / ${d['new']:,.0f} "
                     f"({d['new']/m['new']-1:+.0%} MSRP against {d['cogs']/m['cogs']-1:+.0%} COGS). ")
    elif m['conc'] == 'EDP':
        e = next(x for x in model if x['conc'] == 'EDT' and x['size'] == m['size'])
        parts.append(f"(b) Concentration: at {m['size']} oz this EDP carries {m['cogs']/e['cogs']-1:+.0%} COGS over the EDT "
                     f"and {m['msrp']/e['msrp']-1:+.0%} MSRP today; the recommended pair is ${e['new']:,.0f} / ${m['new']:,.0f} "
                     f"({m['new']/e['new']-1:+.0%} MSRP against {m['cogs']/e['cogs']-1:+.0%} COGS). ")
    else:
        d = next(x for x in model if x['conc'] == 'EDP' and x['size'] == m['size'])
        parts.append(f"(b) Concentration: the Elixir carries {m['cogs']/d['cogs']-1:+.0%} COGS over the EDP at {m['size']} oz "
                     f"but only {m['msrp']/d['msrp']-1:+.0%} MSRP today \u2014 the premium is narrower than the cost gap. "
                     f"Recommended: ${d['new']:,.0f} EDP / ${m['new']:,.0f} Elixir ({m['new']/d['new']-1:+.0%} against {m['cogs']/d['cogs']-1:+.0%} COGS). ")
    # (c) competitor comparison
    dirn = 'below' if m['cur_ppo'] < b['avg'] else 'above'
    parts.append(f"(c) Competitors: the {m['band']} {m['conc']} band averages {money(b['avg'])}/oz across {b['n']} price points from "
                 f"{b['brands']} brands ({b['src']}; range {money(b['lo'])} to {money(b['hi'])}). At {money(m['cur_ppo'])}/oz the current price sits "
                 f"{abs(m['cur_dev']):.1%} {dirn} that average")
    if abs(m['cur_dev']) <= TOL:
        parts.append(f", inside the \u00b16% band; ${m['new']:,.0f} re-centres it on the band average "
                     f"({money(m['new_ppo'])}/oz, {m['new_dev']:+.1%}), the rule applied to every SKU.")
    else:
        parts.append(f"; ${m['new']:,.0f} puts it at {money(m['new_ppo'])}/oz, {m['new_dev']:+.1%} against the average, inside \u00b16%.")
    if thin:
        parts.append(f"This band is thin ({b['n']} price points, {b['brands']} brands): treat the recommendation as indicative and re-check when more Elixir sizes are listed.")
    # join so generated prose never carries a double space or a space before punctuation
    out = ''
    for p in parts:
        p = p.strip()
        if out and p[:1] not in ',;.':
            out += ' '
        out += p
    return out

if __name__ == '__main__':
    main()
