#!/usr/bin/env python3
"""Beutist set-selling recap (xlsx) from DATA_Beutist_Set_Selling_v2.xlsx.

Built for Robin's task of 31 Dec 2026 (message bcb53dafbe7cb).
All values are derived from the four tabs of the source file; nothing is invented.
"""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

SRC = 'files/inbox/web/root/DATA_Beutist_Set_Selling_v2.xlsx'
OUT = 'files/deliverables/KBA-20261231-IR-beutist-set-selling-recap.xlsx'

# ---------- read source ----------
src = openpyxl.load_workbook(SRC, data_only=True)

def rows(ws, start=1):
    for r in ws.iter_rows(min_row=start, values_only=True):
        yield list(r)

def g(row, i):
    return row[i] if i < len(row) else None

# TAB 1 - set sales
t1 = src['TAB 1']
axis_order, brands, axis_tot, grand = [], {}, {}, {}
last = None
for row in rows(t1, 3):
    a = (g(row, 0) or '')
    b = (g(row, 1) or '')
    a = a.strip() if isinstance(a, str) else a
    b = b.strip() if isinstance(b, str) else b
    if not a and not b:
        continue
    vals = dict(ytd=g(row, 2) or 0, prior=g(row, 3) or 0,
                q1_23=g(row, 5) or 0, q4_22=g(row, 6) or 0, q3_22=g(row, 7) or 0)
    if b.lower() == 'grand total':
        grand = vals
        continue
    if str(a).endswith('Total') or str(b).endswith('Total'):
        name = str(a).replace(' Total', '').strip()
        axis_tot[name] = vals
        continue
    if a:
        last = a
        if last not in axis_order:
            axis_order.append(last)
    brands.setdefault(last, []).append(dict(brand=b, **vals))

# Tab 2 - OH+OO
t2 = src['Tab 2']
ohoo, oh_tot = {}, {}
last = None
for row in rows(t2, 4):
    a = (g(row, 0) or '')
    a = a.strip() if isinstance(a, str) else a
    b = (g(row, 1) or '')
    b = b.strip() if isinstance(b, str) else b
    v = g(row, 2)
    if not a and not b and v is None:
        continue
    if a == 'Grand Total':
        oh_grand = v or 0
        continue
    if str(a).endswith('Total'):
        oh_tot[str(a).replace(' Total', '').strip()] = v or 0
        continue
    if a:
        last = a
    if b:
        ohoo[(last, b)] = v or 0

# Tab 3 - October 2023 expected shipments
t3 = src['Tab 3']
oct = {}
for row in rows(t3, 5):
    b = (g(row, 9) or '')
    v = g(row, 10)
    if isinstance(b, str) and b.strip() and v is not None and b.strip().lower() != 'brand':
        oct[b.strip()] = v

# Tab 4 - Q1 2024 expected shipments
t4 = src['Tab 4']
q124 = {}
for row in rows(t4, 5):
    b = (g(row, 5) or '')
    v = g(row, 6)
    if isinstance(b, str) and b.strip() and v is not None and b.strip().lower() != 'brand':
        q124[b.strip()] = v

# canonical brand map (lower -> canonical)
canon = {}
for ax in axis_order:
    for br in brands[ax]:
        canon[br['brand'].lower()] = br['brand']

def norm(d):
    out = {}
    for k, v in d.items():
        c = canon.get(k.lower())
        if c is None:
            raise SystemExit('unknown brand in shipment data: %r' % k)
        out[c] = out.get(c, 0) + v
    return out

oct = norm(oct)
q124 = norm(q124)

# ---------- controls: the source's own totals ----------
for ax in axis_order:
    for key in ('ytd', 'prior', 'q1_23', 'q4_22', 'q3_22'):
        mine = sum(b[key] for b in brands[ax])
        assert abs(mine - axis_tot[ax][key]) < 1e-6, (ax, key, mine, axis_tot[ax][key])
for key in ('ytd', 'prior', 'q1_23', 'q4_22', 'q3_22'):
    assert abs(sum(axis_tot[a][key] for a in axis_order) - grand[key]) < 1e-6, key
for ax in axis_order:
    mine = sum(v for (a, b), v in ohoo.items() if a == ax)
    assert abs(mine - oh_tot[ax]) < 1e-6, (ax, mine, oh_tot[ax])
assert abs(sum(oh_tot.values()) - oh_grand) < 1e-6
assert abs(sum(oct.values()) - 2365.0) < 1e-6
assert abs(sum(q124.values()) - 2121.6) < 1e-6
print('controls ok')

# ---------- derived rows ----------
recap = []          # (axis, brand, dict)
for ax in axis_order:
    for b in brands[ax]:
        br = b['brand']
        exp = b['q3_22'] + b['q4_22'] + b['q1_23']
        oh = ohoo.get((ax, br), 0.0)
        o = oct.get(br, 0.0)
        q = q124.get(br, 0.0)
        sup = oh + o + q
        diff = sup - exp
        pct_chg = (b['ytd'] - b['prior']) / b['prior'] if b['prior'] > 0 else None
        pct_cov = diff / exp if exp > 0 else None
        recap.append((ax, br, dict(ytd=b['ytd'], prior=b['prior'], pct_chg=pct_chg, exp=exp,
                                   oh=oh, oct=o, q124=q, sup=sup, diff=diff, pct_cov=pct_cov)))

# ---------- write ----------
out = openpyxl.Workbook()
ws = out.active
ws.title = 'Recap'

F_TITLE = Font(name='Calibri', size=14, bold=True, color='1F3864')
F_SUB = Font(name='Calibri', size=9, italic=True, color='595959')
F_HDR = Font(name='Calibri', size=9, bold=True, color='FFFFFF')
F_BODY = Font(name='Calibri', size=10)
F_BOLD = Font(name='Calibri', size=10, bold=True)
F_TOT = Font(name='Calibri', size=10, bold=True, color='1F3864')
FILL_HDR = PatternFill('solid', fgColor='1F3864')
FILL_AX = PatternFill('solid', fgColor='DCE6F1')
FILL_TOT = PatternFill('solid', fgColor='EDF2F9')
FILL_CMT = PatternFill('solid', fgColor='FFF8E7')
THIN = Side(style='thin', color='BFBFBF')
BORD = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical='top')
CTR = Alignment(horizontal='center', vertical='top', wrap_text=True)
NUM = '#,##0.0'
PCT = '0.0%'

ws['A1'] = 'Beutist — Set Selling Recap'
ws['A1'].font = F_TITLE
ws['A2'] = ('Set sales through 9/22/2023 · prior year through 9/21/2022 · analysis date 9/25/2023 · USD as supplied')
ws['A2'].font = F_SUB
ws['A3'] = ('Expected set sales are projected from Q3 2022–Q1 2023; supply is OH+OO plus expected shipments in October 2023 and Q1 2024. '
            'Derivations and controls: see the Basis & method sheet.')
ws['A3'].font = F_SUB

hdr = ['Axis', 'Brand', 'YTD set sales\n(through 9/22/2023)', 'Prior-year YTD set sales\n(through 9/21/2022)',
       'YTD % change', 'Expected set sales\n(now → end of Q1 2024)', 'OH + OO inventory',
       'Expected shipments\n(October 2023)', 'Expected shipments\n(Q1 2024)', 'Total supply\n(OH+OO+Oct+Q1 2024)',
       'Supply less expected sales\n($)', 'Supply less expected sales\n(% of expected)',
       'Comments\n(blank — risks, drivers, actions)']
HR = 5
for i, h in enumerate(hdr, 1):
    c = ws.cell(row=HR, column=i, value=h)
    c.font = F_HDR
    c.fill = FILL_HDR
    c.alignment = CTR
    c.border = BORD
ws.row_dimensions[HR].height = 56

r = HR + 1
first_data = r
axis_total_rows = {}
for ax in axis_order:
    ax_rows = [x for x in recap if x[0] == ax]
    start = r
    for (a, br, d) in ax_rows:
        ws.cell(row=r, column=1, value=a)
        ws.cell(row=r, column=2, value=br)
        ws.cell(row=r, column=3, value=round(d['ytd'], 1)).number_format = NUM
        ws.cell(row=r, column=4, value=round(d['prior'], 1)).number_format = NUM
        c = ws.cell(row=r, column=5, value=(round(d['pct_chg'], 4) if d['pct_chg'] is not None else 'n/a'))
        c.number_format = PCT
        ws.cell(row=r, column=6, value=round(d['exp'], 1)).number_format = NUM
        ws.cell(row=r, column=7, value=round(d['oh'], 1)).number_format = NUM
        ws.cell(row=r, column=8, value=round(d['oct'], 1)).number_format = NUM
        ws.cell(row=r, column=9, value=round(d['q124'], 1)).number_format = NUM
        ws.cell(row=r, column=10, value=round(d['sup'], 1)).number_format = NUM
        ws.cell(row=r, column=11, value=round(d['diff'], 1)).number_format = NUM
        c = ws.cell(row=r, column=12, value=(round(d['pct_cov'], 4) if d['pct_cov'] is not None else 'n/a'))
        c.number_format = PCT
        ws.cell(row=r, column=13, value=None).fill = FILL_CMT
        for col in range(1, 14):
            cc = ws.cell(row=r, column=col)
            cc.border = BORD
            if col <= 2:
                cc.font = F_BODY
            else:
                cc.font = F_BODY
                if col >= 3:
                    cc.alignment = Alignment(horizontal='right', vertical='top')
        r += 1
    # axis total
    end = r - 1
    ws.cell(row=r, column=1, value=ax)
    ws.cell(row=r, column=2, value=ax + ' Total')
    for col, key in ((3, 'ytd'), (4, 'prior'), (6, 'exp'), (7, 'oh'), (8, 'oct'), (9, 'q124'), (10, 'sup'), (11, 'diff')):
        ws.cell(row=r, column=col, value=round(sum(x[2][key] for x in ax_rows), 1)).number_format = NUM
    ws.cell(row=r, column=5, value=round((sum(x[2]['ytd'] for x in ax_rows) - sum(x[2]['prior'] for x in ax_rows)) / sum(x[2]['prior'] for x in ax_rows), 4)).number_format = PCT
    e_tot = sum(x[2]['exp'] for x in ax_rows)
    ws.cell(row=r, column=12, value=round(sum(x[2]['diff'] for x in ax_rows) / e_tot, 4)).number_format = PCT
    ws.cell(row=r, column=13, value=None).fill = FILL_CMT
    for col in range(1, 14):
        cc = ws.cell(row=r, column=col)
        cc.font = F_TOT
        cc.fill = FILL_TOT
        cc.border = BORD
        if col >= 3:
            cc.alignment = Alignment(horizontal='right', vertical='top')
    axis_total_rows[ax] = r
    r += 1

# grand total
gt = r
ws.cell(row=gt, column=1, value='')
ws.cell(row=gt, column=2, value='Grand Total')
allrows = [x[2] for x in recap]
for col, key in ((3, 'ytd'), (4, 'prior'), (6, 'exp'), (7, 'oh'), (8, 'oct'), (9, 'q124'), (10, 'sup'), (11, 'diff')):
    ws.cell(row=gt, column=col, value=round(sum(d[key] for d in allrows), 1)).number_format = NUM
ws.cell(row=gt, column=5, value=round((sum(d['ytd'] for d in allrows) - sum(d['prior'] for d in allrows)) / sum(d['prior'] for d in allrows), 4)).number_format = PCT
exp_g = sum(d['exp'] for d in allrows)
ws.cell(row=gt, column=12, value=round(sum(d['diff'] for d in allrows) / exp_g, 4)).number_format = PCT
ws.cell(row=gt, column=13, value=None).fill = FILL_CMT
for col in range(1, 14):
    cc = ws.cell(row=gt, column=col)
    cc.font = Font(name='Calibri', size=10, bold=True, color='FFFFFF')
    cc.fill = PatternFill('solid', fgColor='1F3864')
    cc.border = BORD
    if col >= 3:
        cc.alignment = Alignment(horizontal='right', vertical='top')

for _r in range(first_data, gt + 1):
    for _c in (5, 12):
        _cell = ws.cell(row=_r, column=_c)
        if isinstance(_cell.value, str):
            _cell.alignment = Alignment(horizontal='right', vertical='top')
note = gt + 2
notes = [
    'n/a = percentage not meaningful where the base is zero or negative: Lash BOOSTER and Other skincare (YTD % change, prior-year base); Luxe ROUGE (supply less expected sales, expected sales −0.2).',
    'Three percentages come from small bases and are shown in full, not capped: Skincare 2 (+654.0% YTD on a $292.2 prior-year base), Fragrance 4 (supply less expected sales 3,070% on $1.0 expected) and Star (362.8% on $87.7 expected).',
    'Projected totals are the sum of the source\u2019s own quarterly figures and can differ by up to $0.1 from the YTD column (source rounding).',
    'Values, not formulas \u2014 every figure here is derived and checked on the Basis & method sheet; the Comments column is intentionally empty.',
]
for i, t in enumerate(notes):
    ws.cell(row=note + i, column=1, value=t).font = F_SUB

widths = [11, 16, 13, 15, 10, 15, 12, 13, 12, 13, 14, 17, 30]
for i, w in enumerate(widths, 1):
    ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
ws.freeze_panes = 'C6'
ws.auto_filter.ref = 'A%d:M%d' % (HR, gt - 1)
ws.sheet_view.showGridLines = False
ws.page_setup.orientation = 'landscape'
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.print_title_rows = '%d:%d' % (HR, HR)

# ---------- Basis & method ----------
b = out.create_sheet('Basis & method')
b.column_dimensions['A'].width = 34
b.column_dimensions['B'].width = 88
for col in 'CDEFG':
    b.column_dimensions[col].width = 12
b.column_dimensions['D'].width = 26
b.column_dimensions['E'].width = 26
b.sheet_view.showGridLines = False
b.page_setup.orientation = 'landscape'
b.page_setup.fitToWidth = 1
b.page_setup.fitToHeight = 0
b.sheet_properties.pageSetUpPr.fitToPage = True

b['A1'] = 'Beutist — Set Selling Recap: basis and method'
b['A1'].font = F_TITLE
b['A2'] = 'Analysis date: 9/25/2023. Set sales this year through 9/22/2023; prior year through 9/21/2022.'
b['A2'].font = F_SUB
b['A3'] = 'Sources (all in DATA_Beutist_Set_Selling_v2.xlsx): TAB 1 set sales by quarter and YTD; Tab 2 OH+OO inventory; Tab 3 expected shipments October 2023; Tab 4 expected shipments Q1 2024.'
b['A3'].font = F_SUB
b['A4'] = 'All figures in USD as supplied. Nothing is invented: every figure comes from the four source tabs, and none is estimated, inflated or adjusted.'
b['A4'].font = F_SUB

row = 6
b.cell(row=row, column=1, value='Recap column').font = F_HDR
b.cell(row=row, column=2, value='Derivation').font = F_HDR
b.cell(row=row, column=1).fill = FILL_HDR
b.cell(row=row, column=2).fill = FILL_HDR
row += 1
cols = [
    ('Axis / Brand', 'As in the source (SKIN CARE, MAKEUP, FRAGRANCE); every brand row of TAB 1 and Tab 2 is carried, including brands with no shipments.'),
    ('YTD set sales (9/22/2023)', 'TAB 1, column C.'),
    ('Prior-year YTD set sales (9/21/2022)', 'TAB 1, column D (blank in the source = 0.0).'),
    ('YTD % change', '(YTD − prior-year YTD) / prior-year YTD. n/a where the prior-year figure is zero or negative.'),
    ('Expected set sales (now → end of Q1 2024)', 'Projected from the equivalent window last year: Q3 2022 + Q4 2022 + Q1 2023 set sales by brand (TAB 1, columns H, G, F).'),
    ('OH + OO inventory', 'Tab 2, Sum of OH+OO by brand (as of the YTD cut).'),
    ('Expected shipments October 2023', 'Tab 3, $ shipments 10/23/23 by brand.'),
    ('Expected shipments Q1 2024', 'Tab 4, Total shipment $ Q1 2024 sets by brand.'),
    ('Total supply', 'OH + OO + October 2023 + Q1 2024.'),
    ('Supply less expected sales ($)', 'Total supply − expected set sales. Negative = the supply in hand and on order does not cover the projection.'),
    ('Supply less expected sales (% of expected)', '(Total supply − expected set sales) / expected set sales. n/a where expected sales are zero or negative.'),
    ('Comments', 'Left blank by design, for the team: risks, drivers behind the numbers, recommended actions.'),
]
for k, v in cols:
    b.cell(row=row, column=1, value=k).font = F_BOLD
    c = b.cell(row=row, column=2, value=v)
    c.font = F_BODY
    c.alignment = WRAP
    row += 1

row += 1
b.cell(row=row, column=1, value='Notes on the brief\u2019s wording').font = F_BOLD
row += 1
for t in [
    'The brief asks for expected sales \u201cthrough to the end of Q1 2023\u201d and a comparison \u201cfrom now until Q1 2023\u201d. The analysis date is 9/25/2023 and the stated purpose is planning Q1 2024, so both are read as Q1 2024; the projection basis (Q3 2022 through Q1 2023) is used exactly as stated.',
    'The projection window is therefore the prior-year equivalent of the remaining period: the rest of Q3 2023, Q4 2023 and Q1 2024 against Q3 2022, Q4 2022 and Q1 2023. If a different window was intended, the projection column can be re-cut without touching the rest of the recap.',
    'Two percentages read n/a rather than being forced: Lash BOOSTER and Other skincare have no positive prior-year base (YTD % change), and Luxe ROUGE has expected sales of −0.2 (supply less expected sales). The underlying dollars are shown on those rows.',
    'Brand names are matched across tabs case-insensitively (\u201cluxe skincare\u201d, \u201cskincare 1\u201d, \u201ccity lash\u201d in Tab 3 are Luxe Skincare, Skincare 1, City Lash). \u201cStar\u201d is the fragrance brand; \u201cLASH Star\u201d is the makeup brand.',
    'Three percentages come from small bases and are shown in full rather than capped: Skincare 2 (+654.0% YTD on a $292.2 prior-year base), Fragrance 4 (supply less expected sales 3,070% on $1.0 expected) and Star (362.8% on $87.7 expected).',
]:
    c = b.cell(row=row, column=1, value='\u2022 ' + t)
    c.font = F_BODY
    c.alignment = WRAP
    b.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
    row += 2

row += 1
b.cell(row=row, column=1, value='Control totals: source vs recap').font = F_BOLD
row += 1
b.cell(row=row, column=1, value='Measure').font = F_HDR
b.cell(row=row, column=2, value='Source states').font = F_HDR
b.cell(row=row, column=3, value='Recap sums to').font = F_HDR
b.cell(row=row, column=4, value='Check').font = F_HDR
for col in (1, 2, 3, 4):
    b.cell(row=row, column=col).fill = FILL_HDR
row += 1
checks = [
    ('YTD set sales, this year', grand['ytd'], sum(d['ytd'] for d in allrows)),
    ('Prior-year YTD set sales', grand['prior'], sum(d['prior'] for d in allrows)),
    ('Q1 2023 set sales', grand['q1_23'], sum(br['q1_23'] for ax in axis_order for br in brands[ax])),
    ('Q4 2022 set sales', grand['q4_22'], sum(br['q4_22'] for ax in axis_order for br in brands[ax])),
    ('Q3 2022 set sales', grand['q3_22'], sum(br['q3_22'] for ax in axis_order for br in brands[ax])),
    ('OH + OO inventory', oh_grand, sum(d['oh'] for d in allrows)),
    ('Expected shipments October 2023', 2365.0, sum(d['oct'] for d in allrows)),
    ('Expected shipments Q1 2024', 2121.6, sum(d['q124'] for d in allrows)),
    ('Expected set sales (projection)', grand['q3_22'] + grand['q4_22'] + grand['q1_23'], sum(d['exp'] for d in allrows)),
    ('Total supply', oh_grand + 2365.0 + 2121.6, sum(d['sup'] for d in allrows)),
]
for name, stated, mine in checks:
    b.cell(row=row, column=1, value=name).font = F_BODY
    b.cell(row=row, column=2, value=round(stated, 1)).number_format = NUM
    b.cell(row=row, column=3, value=round(mine, 1)).number_format = NUM
    b.cell(row=row, column=4, value=('OK' if abs(stated - mine) < 1e-6 else 'DIFF')).font = F_BODY
    row += 1

row += 1
b.cell(row=row, column=1, value='Headline figures (grand total)').font = F_BOLD
row += 1
head = [
    ('YTD set sales, this year', round(sum(d['ytd'] for d in allrows), 1), NUM),
    ('Prior-year YTD set sales', round(sum(d['prior'] for d in allrows), 1), NUM),
    ('YTD % change', round((sum(d['ytd'] for d in allrows) - sum(d['prior'] for d in allrows)) / sum(d['prior'] for d in allrows), 4), PCT),
    ('Expected set sales, now → end of Q1 2024', round(exp_g, 1), NUM),
    ('OH + OO inventory', round(sum(d['oh'] for d in allrows), 1), NUM),
    ('Expected shipments October 2023', round(sum(d['oct'] for d in allrows), 1), NUM),
    ('Expected shipments Q1 2024', round(sum(d['q124'] for d in allrows), 1), NUM),
    ('Total supply', round(sum(d['sup'] for d in allrows), 1), NUM),
    ('Supply less expected sales', round(sum(d['diff'] for d in allrows), 1), NUM),
    ('Supply less expected sales (% of expected)', round(sum(d['diff'] for d in allrows) / exp_g, 4), PCT),
]
for name, v, fmt in head:
    b.cell(row=row, column=1, value=name).font = F_BODY
    c = b.cell(row=row, column=2, value=v)
    c.number_format = fmt
    c.font = F_BOLD
    row += 1

row += 1
b.cell(row=row, column=1, value='Axis coverage').font = F_BOLD
row += 1
b.cell(row=row, column=1, value='Axis').font = F_HDR
b.cell(row=row, column=2, value='Expected set sales').font = F_HDR
b.cell(row=row, column=3, value='Total supply').font = F_HDR
b.cell(row=row, column=4, value='Supply less expected sales ($)').font = F_HDR
b.cell(row=row, column=5, value='Supply less expected sales (% of expected)').font = F_HDR
for _c in range(1, 6):
    b.cell(row=row, column=_c).alignment = CTR
b.row_dimensions[row].height = 44
for col in range(1, 6):
    b.cell(row=row, column=col).fill = FILL_HDR
row += 1
for ax in axis_order:
    ax_rows = [x[2] for x in recap if x[0] == ax]
    e = sum(d['exp'] for d in ax_rows)
    s = sum(d['sup'] for d in ax_rows)
    b.cell(row=row, column=1, value=ax).font = F_BODY
    b.cell(row=row, column=2, value=round(e, 1)).number_format = NUM
    b.cell(row=row, column=3, value=round(s, 1)).number_format = NUM
    b.cell(row=row, column=4, value=round(s - e, 1)).number_format = NUM
    b.cell(row=row, column=5, value=round((s - e) / e, 4)).number_format = PCT
    row += 1

row += 1
b.cell(row=row, column=1, value='Projection basis by brand').font = F_BOLD
row += 1
b.cell(row=row, column=1, value='Brand').font = F_HDR
for j, h in enumerate(['Q3 2022', 'Q4 2022', 'Q1 2023', 'Expected set sales'], 2):
    b.cell(row=row, column=j, value=h).font = F_HDR
for col in range(1, 6):
    b.cell(row=row, column=col).fill = FILL_HDR
row += 1
for ax in axis_order:
    for br in brands[ax]:
        b.cell(row=row, column=1, value=br['brand']).font = F_BODY
        b.cell(row=row, column=2, value=round(br['q3_22'], 1)).number_format = NUM
        b.cell(row=row, column=3, value=round(br['q4_22'], 1)).number_format = NUM
        b.cell(row=row, column=4, value=round(br['q1_23'], 1)).number_format = NUM
        b.cell(row=row, column=5, value=round(br['q3_22'] + br['q4_22'] + br['q1_23'], 1)).number_format = NUM
        row += 1
b.cell(row=row, column=1, value='Grand Total').font = F_BOLD
for j, k in enumerate(['q3_22', 'q4_22', 'q1_23'], 2):
    c = b.cell(row=row, column=j, value=round(grand[k], 1))
    c.number_format = NUM
    c.font = F_BOLD
c = b.cell(row=row, column=5, value=round(exp_g, 1))
c.number_format = NUM
c.font = F_BOLD
row += 2
b.cell(row=row, column=1, value='Prepared by Ines Rocha, Kestrel Bay Advisory — 12/31/2026. Comments column left blank for the national accounts team.').font = F_SUB

out.save(OUT)
print('built', OUT)
