#!/usr/bin/env python3
"""Build the distributor stock-cover / additional-shipments workbook.

Source: files/inbox/web/root/Inventory_and_Shipments Latest.xlsx
  Current Inventory  : today's date (B1), month end (D1), SKU / In Stock (cases) / Rate of Sale (cases/day)
  Incoming Shipments : SKU / Delivery Date / Number of Pallets / Number of Cases Left
  Ratio              : Cases per Pallet (80 cases = 1 pallet)

Deliverable: files/deliverables/KBA-20270106-IR-distributor-additional-shipments.xlsx
Run: cd /home/bia && /home/bia/.venv/bin/python3 files/scripts/make_inventory_shipments.py
"""
import datetime as dt
import math
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE = Path('/home/bia')
SRC = BASE / 'files/inbox/web/root/Inventory_and_Shipments Latest.xlsx'
OUT = BASE / 'files/deliverables/KBA-20270106-IR-distributor-additional-shipments.xlsx'

# ---------- read the source ----------
wb = openpyxl.load_workbook(SRC, data_only=True)
ci, sh, ra = wb['Current Inventory'], wb['Incoming Shipments'], wb['Ratio']

def as_date(v):
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    if isinstance(v, str):
        return dt.date.fromisoformat(v.strip())
    raise TypeError(f'unparsed date {v!r}')

today = as_date(ci['B1'].value)
month_end = as_date(ci['D1'].value)
cases_per_pallet = ra['A2'].value / ra['B2'].value

stock, rate = {}, {}
for r in range(4, ci.max_row + 1):
    sku = ci.cell(r, 1).value
    if sku is None:
        continue
    sku = str(sku).strip()
    stock[sku] = float(ci.cell(r, 2).value)
    rate[sku] = float(ci.cell(r, 3).value)

shipments = []
for r in range(2, sh.max_row + 1):
    sku = sh.cell(r, 1).value
    if sku is None:
        continue
    shipments.append({'sku': str(sku).strip(),
                      'date': as_date(sh.cell(r, 2).value),
                      'pallets': int(sh.cell(r, 3).value),
                      'cases': float(sh.cell(r, 4).value)})

all_skus = sorted(set(stock) | {s['sku'] for s in shipments})

# ---------- per-SKU model ----------
rows = []
for sku in all_skus:
    s0 = stock.get(sku, 0.0)
    rt = rate.get(sku)
    arr = [x for x in shipments if x['sku'] == sku]
    arrived = [x for x in arr if x['date'] <= today]      # dated on/before today: counted as available now
    future = sorted([x for x in arr if x['date'] > today], key=lambda x: x['date'])
    stock_now = s0 + sum(x['cases'] for x in arrived)
    future_cases = sum(x['cases'] for x in future)
    next_sched = future[0]['date'] if future else None

    if rt:
        days_cover = s0 / rt
        delivered_days = (stock_now + future_cases) / rt
    else:
        days_cover = delivered_days = None

    # day-by-day cover check: a day is covered if the stock at its start covers that day's sales
    sim, oos, shortfall = [], None, None
    if rt:
        s = stock_now
        d = today
        while d <= month_end:
            s += sum(x['cases'] for x in future if x['date'] == d)
            covered = s >= rt
            sim.append((d, s, rt, covered))
            if not covered and oos is None:
                oos = d
            s -= rt
            d += dt.timedelta(days=1)
        horizon_days = (month_end - today).days + 1
        demand = rt * horizon_days
        supply = stock_now + future_cases
        shortfall = demand - supply

    pallets = math.ceil(shortfall / cases_per_pallet) if (shortfall and shortfall > 0) else 0
    raw_pallets = (shortfall / cases_per_pallet) if (shortfall and shortfall > 0) else 0.0
    required = oos if pallets else None
    earlier = bool(pallets and next_sched and required and required < next_sched)

    note = []
    if arrived:
        note.append('already-arrived shipment counted as available now: '
                    + ', '.join(f"{x['cases']:.0f} cases on {x['date']:%d %b}" for x in arrived))
    if earlier:
        note.append(f"scheduled {next_sched:%d %b} is later than the projected out-of-stock date — bring it forward")
    if pallets and raw_pallets != pallets:
        note.append(f'{raw_pallets:.1f} pallets before rounding')

    rows.append(dict(sku=sku, stock=s0, rate=rt, stock_now=stock_now, days_cover=days_cover,
                     oos=oos, delivered_days=delivered_days, next_sched=next_sched,
                     pallets=pallets, raw=raw_pallets, required=required, earlier=earlier,
                     note='; '.join(note), sim=sim))

# ---------- write the workbook ----------
THIN = Side(style='thin', color='BFBFBF')
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HDR = PatternFill('solid', fgColor='1F3864')
HDRF = Font(bold=True, color='FFFFFF', size=9)
YEL = PatternFill('solid', fgColor='FFF2A8')   # pallets rounded up
ORG = PatternFill('solid', fgColor='F8CBAD')   # delivery needed earlier than scheduled
out = openpyxl.Workbook()

# --- sheet 1: the ask ---
ws = out.active
ws.title = 'Additional Shipments'
ws['A1'] = 'Distributor stock cover — additional shipments needed through 31 July 2025'
ws['A1'].font = Font(bold=True, size=14)
ws['A2'] = (f"Analysis date {today:%d %B %Y} (the source file's today) · horizon through {month_end:%d %B %Y} "
            f"({(month_end - today).days + 1} days) · consumption at the file's rate of sale · "
            f"1 pallet = {cases_per_pallet:.0f} cases (source ratio)")
ws['A2'].font = Font(size=9, italic=True)
ws['A3'] = ('Peach row = the delivery currently scheduled arrives after cover runs out — bring it forward · '
            'Yellow row = pallets rounded up to whole pallets (a part-pallet cannot ship) · '
            'Peach cell on the Daily cover check sheet = the day cover runs out · '
            'All figures from Inventory_and_Shipments Latest.xlsx')
ws['A3'].font = Font(size=9, italic=True)

heads = ['SKU', 'Current stock (cases)', 'Rate of sale (cases/day)', 'Days of inventory (current stock)',
         'Projected out-of-stock date', 'Delivered days of inventory (with shipments still to come, arrived ones included)',
         'Scheduled next delivery', 'Pallets required (rounded up)', 'Pallets before rounding',
         'Required delivery date (the projected out-of-stock date — the day the pallets must be on hand)', 'Earlier delivery than scheduled?', 'Notes']
for i, h in enumerate(heads, 1):
    c = ws.cell(5, i, h)
    c.fill, c.font, c.border = HDR, HDRF, BOX
    c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
ws.row_dimensions[5].height = 58

r = 6
first_data = r
for x in rows:
    vals = [x['sku'], x['stock'], x['rate'],
            round(x['days_cover'], 1) if x['days_cover'] is not None else 'n/a',
            x['oos'],
            round(x['delivered_days'], 1) if x['delivered_days'] is not None else 'n/a',
            x['next_sched'], x['pallets'], round(x['raw'], 1) if x['pallets'] else 0,
            x['required'], 'YES' if x['earlier'] else '', x['note']]
    for i, v in enumerate(vals, 1):
        c = ws.cell(r, i, v)
        c.border = BOX
        c.font = Font(size=9)
        if i in (5, 7, 10):
            c.number_format = 'DD MMM YYYY'
        if i in (2,):
            c.number_format = '#,##0'
        if i in (3, 4, 6, 9):
            c.number_format = '0.0'
        if i in (8,):
            c.number_format = '0'
        if i == 12:
            c.alignment = Alignment(wrap_text=True, vertical='top')
    fill = ORG if x['earlier'] else (YEL if (x['pallets'] and x['raw'] != x['pallets']) else None)
    if fill:
        for i in range(1, len(heads) + 1):
            ws.cell(r, i).fill = fill
    r += 1

last_data = r - 1
ws.cell(r, 1, 'TOTAL').font = Font(bold=True, size=9)
tot = ws.cell(r, 8, sum(x['pallets'] for x in rows))
tot.font = Font(bold=True, size=9)
tot.number_format = '0'
raw_tot = ws.cell(r, 9, round(sum(x['raw'] for x in rows), 1))
raw_tot.font = Font(bold=True, size=9)
raw_tot.number_format = '0.0'
ws.cell(r, 10, f"latest — {max((x['required'] for x in rows if x['required']), default=today):%d %b}").font = Font(bold=True, size=9)
for i in range(1, len(heads) + 1):
    ws.cell(r, i).border = BOX

widths = [9, 11, 11, 12, 13, 22, 13, 12, 11, 26, 13, 46]
for i, w in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = 'B6'
ws.auto_filter.ref = f'A5:L{last_data}'
ws.page_setup.orientation = 'landscape'
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.print_area = f'A1:L{r}'

# --- sheet 2: basis and method ---
bs = out.create_sheet('Basis & method')
L = []
L.append(('Distributor stock cover — additional shipments needed through 31 July 2025', 'h'))
L.append(('', ''))
L.append((f'Source: Inventory_and_Shipments Latest.xlsx · analysis date {today:%d %B %Y} · horizon through {month_end:%d %B %Y}', 'i'))
L.append(('', ''))
L.append(('How the model works', 'b'))
L.append((f'1. "Today" is the date in the source file ({today:%d %B %Y}); the month end in the same file is {month_end:%d %B %Y}.', ''))
L.append((f'2. Consumption is the rate of sale per SKU exactly as given in Current Inventory; {(month_end - today).days + 1} days are in the horizon (today to month end inclusive).', ''))
L.append(('3. A scheduled shipment is counted as available on its delivery date. Shipments dated on or before today are counted as available now (listed below) — the file carries no time of day, so a shipment dated today is in the count.', ''))
L.append(('4. Days of inventory (current stock) = the Current Inventory column "In Stock (cases)" / rate of sale. Delivered days of inventory = (current stock + every scheduled shipment) / rate of sale; that is a total-cases figure and does not account for when each shipment arrives.', ''))
L.append(('5. Projected out-of-stock date = the first day the stock at the start of the day does not cover that day\'s sales, with the scheduled shipments included on their dates.', ''))
L.append(('6. Cases needed = consumption over the horizon — (current stock + scheduled shipments). Pallets = that shortfall / cases per pallet, always rounded up, because a part pallet cannot ship.', ''))
L.append(('7. Required delivery date = the projected out-of-stock date: the day the additional pallets must be on hand to avoid a stockout.', ''))
L.append(('8. "Earlier delivery than scheduled" is flagged where a shipment is already scheduled but arrives after the date cover runs out — that shipment must be brought forward.', ''))
L.append(('', ''))
L.append(('Shipments counted as available on the analysis date', 'b'))
for x in sorted([s for s in shipments if s['date'] <= today], key=lambda s: (s['date'], s['sku'])):
    L.append((f"{x['sku']} · {x['date']:%d %b %Y} · {x['pallets']} pallet{'s' if x['pallets'] != 1 else ''} · {x['cases']:.0f} cases (dated on or before today)", ''))
L.append(('', ''))
L.append(('Per-SKU arithmetic', 'b'))
L.append(('SKU | Stock now (cases, incl. shipments dated on/before today) | Horizon consumption (cases) | Scheduled shipments still to arrive (cases) | Cases needed | Pallets before rounding | Pallets required', 'i'))
for x in rows:
    horizon = (month_end - today).days + 1
    demand = (x['rate'] or 0) * horizon
    future_cases = x['delivered_days'] * x['rate'] - x['stock_now'] if x['rate'] else 0
    need = demand - (x['stock_now'] + future_cases)
    L.append((f"{x['sku']} | {x['stock_now']:.0f} | {demand:.1f} | {future_cases:.0f} | {need:.1f} | {x['raw']:.1f} | {x['pallets']}", ''))
L.append((f"TOTAL | | | | | | {sum(x['pallets'] for x in rows)}", 'b'))
L.append(('', ''))
L.append(('Points stated rather than invented', 'b'))
L.append(('No safety buffer is added: the model covers the horizon exactly. If a days-of-cover buffer is wanted, add buffer days x rate of sale (cases) per SKU and re-round the pallets.', ''))
L.append(('The source gives no as-of time of day, no lead time and no minimum order quantity; the required delivery date is therefore the last day the shipment can be on hand.', ''))
L.append(('Every SKU in the source has a current-stock line and a rate of sale; no line had to be left out of the model.', ''))
L.append(('The Rate of Sale column header in the source is missing its closing bracket; the meaning (cases/day) is used as written.', ''))
L.append(('', ''))
for i, (text, kind) in enumerate(L, 1):
    c = bs.cell(i, 1, text)
    c.alignment = Alignment(wrap_text=False, vertical='top')
    if kind == 'h':
        c.font = Font(bold=True, size=13)
    elif kind == 'b':
        c.font = Font(bold=True, size=10)
    elif kind == 'i':
        c.font = Font(size=9, italic=True)
    else:
        c.font = Font(size=10)
bs.column_dimensions['A'].width = 190
bs.page_setup.orientation = 'landscape'
bs.page_setup.fitToWidth = 1
bs.page_setup.fitToHeight = 0
bs.sheet_properties.pageSetUpPr.fitToPage = True

# --- sheet 3: daily cover check ---
dc = out.create_sheet('Daily cover check')
dc['A1'] = 'Stock at the start of each day, before that day\'s sales (cases) — scheduled shipments added on their delivery date'
dc['A1'].font = Font(bold=True, size=11)
dc['A2'] = 'A day is covered when the starting stock is at least the rate of sale; the first shaded day per SKU is its projected out-of-stock date.'
dc['A2'].font = Font(size=9, italic=True)
for i, x in enumerate(rows, 2):
    c = dc.cell(4, i, x['sku'])
    c.fill, c.font, c.border = HDR, HDRF, BOX
    c.alignment = Alignment(horizontal='center')
dc.cell(4, 1, 'Date').fill = HDR
dc.cell(4, 1).font = HDRF
dc.cell(4, 1).border = BOX
rr = 5
d = today
while d <= month_end:
    dc.cell(rr, 1, d).number_format = 'DD MMM'
    dc.cell(rr, 1).font = Font(size=9)
    for i, x in enumerate(rows, 2):
        entry = [e for e in x['sim'] if e[0] == d]
        if entry:
            _, s, rt, covered = entry[0]
            c = dc.cell(rr, i, round(s, 1))
            c.number_format = '0.0'
            c.font = Font(size=9)
            c.border = BOX
            if not covered:
                c.fill = ORG
        else:
            dc.cell(rr, i, '')
    rr += 1
    d += dt.timedelta(days=1)
dc.column_dimensions['A'].width = 11
for i in range(2, len(rows) + 2):
    dc.column_dimensions[get_column_letter(i)].width = 9
dc.freeze_panes = 'B5'
dc.page_setup.orientation = 'landscape'
dc.page_setup.fitToWidth = 1
dc.page_setup.fitToHeight = 0
dc.sheet_properties.pageSetUpPr.fitToPage = True

out.save(OUT)
print('written', OUT)
print('today', today, 'month_end', month_end, 'days', (month_end - today).days + 1, 'cases_per_pallet', cases_per_pallet)
print(f"{'SKU':8} {'stock':>6} {'rate':>6} {'d_cur':>6} {'oos':>12} {'d_del':>6} {'sched':>12} {'pal':>4} {'raw':>6} {'req':>12} earlier")
for x in rows:
    print(f"{x['sku']:8} {x['stock']:6.0f} {x['rate']:6.1f} {x['days_cover']:6.1f} "
          f"{x['oos'].strftime('%d %b %Y') if x['oos'] else '-':>12} {x['delivered_days']:6.1f} "
          f"{x['next_sched'].strftime('%d %b %Y') if x['next_sched'] else '-':>12} "
          f"{x['pallets']:4d} {x['raw']:6.1f} "
          f"{x['required'].strftime('%d %b %Y') if x['required'] else '-':>12} {'YES' if x['earlier'] else ''}")
print('total pallets', sum(x['pallets'] for x in rows))
