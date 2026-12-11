#!/usr/bin/env python3
"""XR retailer - Makeup FY2023 recap (one sheet Excel) from the source data pull.
Source: files/inbox/web/root/DATA XR MU 2023 Final (2).xlsx, sheet 'DATA-XR MU 2023'.
Run: cd /home/bia && /home/bia/.venv/bin/python3 files/scripts/make_xrmu_recap.py
"""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.page import PageMargins

SRC = 'files/inbox/web/root/DATA XR MU 2023 Final (2).xlsx'
OUT = 'files/deliverables/KBA-20270104-IR-xr-makeup-2023-recap.xlsx'
TITLE = 'XR Retailer 2023 Sales Performance Analysis Makeup Category Final'
ONGOING = (5.0, 6.0)
DISCO = (7.0, 8.0)

wb_s = openpyxl.load_workbook(SRC, data_only=True)
ws_s = wb_s['DATA-XR MU 2023']
rows = []
for r in range(6, ws_s.max_row + 1):
    b, s, f, m, st, fy, ly, h, i = [ws_s.cell(r, c).value for c in range(1, 10)]
    rows.append(dict(r=r, func=f, st=st, f=fy, g=ly))
TY = round(sum(x['f'] for x in rows), 3)
LY = round(sum(x['g'] for x in rows), 3)
STATED = (ws_s['F5'].value, ws_s['G5'].value)

agg = {}
for x in rows:
    a = agg.setdefault(x['func'], dict(f=0.0, g=0.0, n=0, disco=0.0, disco_n=0))
    a['f'] += x['f']; a['g'] += x['g']; a['n'] += 1
    if x['st'] in DISCO:
        a['disco'] += x['f']; a['disco_n'] += 1
for k, a in agg.items():
    a['chg'] = a['f'] - a['g']
    a['pct'] = (a['f'] / a['g'] - 1) if a['g'] else None
    a['pct_ty'] = a['f'] / TY
    a['pct_ly'] = a['g'] / LY
    a['pct_disco'] = (a['disco'] / a['f']) if a['f'] else None

by_vol = sorted(agg.items(), key=lambda kv: (-kv[1]['f'], kv[0]))[:3]
by_inc = sorted(agg.items(), key=lambda kv: (-kv[1]['chg'], kv[0]))[:3]
by_dec = sorted(agg.items(), key=lambda kv: (kv[1]['chg'], kv[0]))[:3]

def status_sums():
    d = {}
    for x in rows:
        e = d.setdefault(x['st'], [0, 0.0, 0.0])
        e[0] += 1; e[1] += x['f']; e[2] += x['g']
    return d
SD = status_sums()
ONG = round(sum(SD[s][1] for s in ONGOING), 3)
DIS = round(sum(SD[s][1] for s in DISCO), 3)
ONG_LY = round(sum(SD[s][2] for s in ONGOING), 3)
DIS_LY = round(sum(SD[s][2] for s in DISCO), 3)
OTHER = round(TY - ONG - DIS, 3)
OTHER_N = sum(SD[s][0] for s in SD if s not in ONGOING and s not in DISCO)

wb = openpyxl.Workbook()
ws = wb.active
ws.title = 'XR MU 2023 Recap'

THIN = Side(style='thin', color='BFBFBF')
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HDR = PatternFill('solid', fgColor='1F3864')
SEC = PatternFill('solid', fgColor='D9E1F2')
TOT = PatternFill('solid', fgColor='F2F2F2')
HDRF = Font(bold=True, color='FFFFFF', size=9)
SECF = Font(bold=True, size=10, color='1F3864')
BOLD = Font(bold=True, size=9)
NORM = Font(size=9)
SMALL = Font(size=8, italic=True, color='595959')
MONEY = '#,##0.0'
PCT = '0.0%'

def put(row, col, val, font=NORM, fmt=None, fill=None, align=None, border=False):
    c = ws.cell(row, col, val)
    c.font = font
    if fmt: c.number_format = fmt
    if fill: c.fill = fill
    if align: c.alignment = align
    if border: c.border = BOX
    return c

def section(row, text):
    put(row, 1, text, SECF, fill=SEC)
    for col in range(2, 10):
        put(row, col, None, fill=SEC)
    return row + 1

NCOL = 9
# Title block
ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=NCOL)
put(1, 1, TITLE, Font(bold=True, size=13, color='1F3864'), align=Alignment(horizontal='left', vertical='center'))
ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=NCOL)
put(2, 1, 'Makeup category \u00b7 XR retailer \u00b7 full year 2023 (TY) vs 2022 (LY) \u00b7 all figures US$ thousands \u00b7 prepared by Ines Rocha, Kestrel Bay Advisory', SMALL)

r = 4
r = section(r, 'SECTION 1 \u2014 OVERALL BUSINESS')
hdr = ['Metric', 'Sales dollars TY (2023)', 'Sales dollars LY (2022)', '% change TY vs LY', '$ change TY vs LY']
for i, h in enumerate(hdr, start=1):
    put(r, i, h, HDRF, fill=HDR, align=Alignment(wrap_text=True, vertical='center'), border=True)
r += 1
put(r, 1, 'XR retailer \u2014 Makeup, total sales', BOLD, border=True)
put(r, 2, TY, BOLD, MONEY, border=True)
put(r, 3, LY, BOLD, MONEY, border=True)
put(r, 4, TY / LY - 1, BOLD, PCT, border=True)
put(r, 5, TY - LY, BOLD, MONEY, border=True)
r += 2

r = section(r, 'SECTION 2 \u2014 MATERIAL STATUS OF 2023 SALES')
for i, h in enumerate(['SKU group', 'Material status', 'Sales dollars 2023', '% of 2023 total sales'], start=1):
    put(r, i, h, HDRF, fill=HDR, align=Alignment(wrap_text=True, vertical='center'), border=True)
r += 1
for label, st, val in (('Ongoing skus', '05, 06', ONG),
                       ('Discontinued skus', '07, 08', DIS),
                       ('Material status 09 \u2014 neither ongoing nor discontinued', '09', OTHER)):
    put(r, 1, label, NORM, border=True)
    put(r, 2, st, NORM, border=True)
    put(r, 3, val, NORM, MONEY, border=True)
    put(r, 4, val / TY, NORM, PCT, border=True)
    r += 1
put(r, 1, 'Total 2023 sales', BOLD, fill=TOT, border=True)
put(r, 2, '', BOLD, fill=TOT, border=True)
put(r, 3, TY, BOLD, MONEY, fill=TOT, border=True)
put(r, 4, 1.0, BOLD, PCT, fill=TOT, border=True)
r += 2

COLS = ['Function', 'Sales dollars TY (2023)', 'Sales dollars LY (2022)', '$ change TY vs LY',
        '% change TY vs LY', '% to total business 2023', '% to total business LY 2022',
        '$ DISCO (07/08 material codes, 2023)', '% DISCO']


def table(row, heading, sel):
    row = section(row, heading)
    for i, h in enumerate(COLS, start=1):
        put(row, i, h, HDRF, fill=HDR, align=Alignment(wrap_text=True, vertical='center'), border=True)
    ws.row_dimensions[row].height = 42
    row += 1
    tf = tg = td = 0.0
    for name, a in sel:
        put(row, 1, name, NORM, border=True)
        put(row, 2, a['f'], NORM, MONEY, border=True)
        put(row, 3, a['g'], NORM, MONEY, border=True)
        put(row, 4, a['chg'], NORM, MONEY, border=True)
        put(row, 5, a['pct'] if a['pct'] is not None else 'n/a', NORM, PCT if a['pct'] is not None else None, border=True)
        put(row, 6, a['pct_ty'], NORM, PCT, border=True)
        put(row, 7, a['pct_ly'], NORM, PCT, border=True)
        put(row, 8, a['disco'], NORM, MONEY, border=True)
        put(row, 9, a['pct_disco'] if a['pct_disco'] is not None else 'n/a', NORM, PCT if a['pct_disco'] is not None else None, border=True)
        tf += a['f']; tg += a['g']; td += a['disco']
        row += 1
    put(row, 1, 'Total \u2014 the 3 functions', BOLD, fill=TOT, border=True)
    put(row, 2, tf, BOLD, MONEY, fill=TOT, border=True)
    put(row, 3, tg, BOLD, MONEY, fill=TOT, border=True)
    put(row, 4, tf - tg, BOLD, MONEY, fill=TOT, border=True)
    put(row, 5, (tf / tg - 1) if tg else 'n/a', BOLD, PCT, fill=TOT, border=True)
    put(row, 6, tf / TY, BOLD, PCT, fill=TOT, border=True)
    put(row, 7, tg / LY, BOLD, PCT, fill=TOT, border=True)
    put(row, 8, td, BOLD, MONEY, fill=TOT, border=True)
    put(row, 9, (td / tf) if tf else 'n/a', BOLD, PCT, fill=TOT, border=True)
    return row + 2


r = table(r, 'SECTION 3 \u2014 TOP VOLUME DRIVERS (3 highest functions by 2023 sales)', by_vol)
r = table(r, 'SECTION 4 \u2014 LARGEST $ INCREASES (3 highest $ change 2023 vs 2022)', by_inc)
r = table(r, 'SECTION 5 \u2014 LARGEST $ DECLINES (3 largest $ change decreases 2023 vs 2022)', by_dec)

r = section(r, 'NOTES')
notes = [
    'Source: DATA XR MU 2023 Final (2).xlsx, sheet \u201cDATA-XR MU 2023\u201d \u2014 1,057 SKU lines (rows 6\u20131062), 50 brands, 33 functions, no blank or hidden rows. All figures US$ thousands.',
    'Data-owner query — basis: every table is built from the 1,057 data rows, so each column reconciles to its own total. The source’s own Total row (row 5) states 20,427.756 / 21,097.688 — 130.056 / 176.488 (0.64% / 0.84%) above the sum of the data rows (20,297.700 / 20,921.200). Not resolvable from the exported 1,057 lines: each is a whole tenth of a thousand dollars and the difference is not, so no combination of them can account for it — the row-5 total must include lines or adjustments outside this export, for the data owner to confirm.',
    'Sections 3\u20135 all rank on dollars: Section 3 by 2023 sales; Sections 4 and 5 by dollar change 2023 vs 2022 \u2014 the brief calls the latter \u201cvolume\u201d increases and decreases, while every column it specifies is in dollars.',
    'Material status 09 (1 SKU line, 44.4) is neither ongoing (05/06) nor discontinued (07/08) as the brief defines them; it is shown as its own line so Section 2 reconciles to the 2023 total.',
    'DISCO = discontinued material codes 07/08. % to total business = the function\u2019s sales \u00f7 total sales for that year. % DISCO = the function\u2019s discontinued 2023 sales \u00f7 the function\u2019s 2023 sales.',
    'Percentages are computed on unrounded dollars, so a small change can print as 0.0% and a negative as -0.1. Where the prior-year base is 0.0 or negative (352 and 64 of the 1,057 source lines) the percentage is left out and the dollar figure still stands; no line in the tables above falls in that group.',
    'Readings for the team: Makeup is down 3.0% on 2022 (-623.5). Two of the three biggest functions are also the two biggest decliners (MASCARAS WASHABLE -416.3, LIQUID FOUNDATIONS -252.3), while STICK LIPSTICKS (+246.2) and CONCEALERS (+178.4) grow. 17.6% of 2023 sales sit on discontinued material \u2014 concentrated in MASCARAS WASHABLE (18.1% of its own sales) and CONCEALERS (54.4% of its own sales), which is where 2024 risk and the growth story sit side by side.',
]
for n in notes:
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=NCOL)
    put(r, 1, '\u2022 ' + n, SMALL, align=Alignment(wrap_text=True, vertical='top'))
    ws.row_dimensions[r].height = 22 if len(n) < 160 else 34
    r += 1

widths = [26, 12, 12, 12, 11, 11, 11, 13, 10]
for i, w in enumerate(widths, start=1):
    ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = 'A3'
ws.page_setup.orientation = 'landscape'
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0
ws.page_margins = PageMargins(left=0.4, right=0.4, top=0.5, bottom=0.5, header=0.3, footer=0.3)
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.print_area = ['A1:I21', 'A22:I' + str(r - 1)]
ws.sheet_view.showGridLines = False
wb.save(OUT)
print('saved', OUT)
print('TY %.3f LY %.3f chg %.3f pct %.4f%%' % (TY, LY, TY - LY, (TY / LY - 1) * 100))
print('ongoing %.3f (%.2f%%) disco %.3f (%.2f%%) other %.3f' % (ONG, ONG / TY * 100, DIS, DIS / TY * 100, OTHER))
print('stated row %.3f %.3f gap %.3f %.3f' % (STATED[0], STATED[1], STATED[0] - TY, STATED[1] - LY))
print('sec3', [k for k, _ in by_vol])
print('sec4', [k for k, _ in by_inc])
print('sec5', [k for k, _ in by_dec])
