# Build the Best Jeans US regional fit performance deck as a PDF (slide layout).
import json, os, html
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import landscape
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak

STATE = '/home/bia/files/state/bestjeans'
CH = STATE + '/charts'
OUT = '/home/bia/files/deliverables/KBA-20261217-IR-bestjeans-us-fit-recap.pdf'
os.makedirs(CH, exist_ok=True)

agg = json.load(open(STATE + '/aggregates.json'))
REGIONS = ['Midwest', 'South', 'Northeast', 'West Coast']
GENDERS = ['Men', 'Women']

NAVY = colors.HexColor('#12263a')
ACC = colors.HexColor('#2f6f9f')
LIGHT = colors.HexColor('#eef3f7')
GREY = colors.HexColor('#5b6b7a')

def d(v):
    return '{:,}'.format(int(round(v)))

def k(v):
    if v >= 1000000:
        return '$%.2fM' % (v / 1000000.0)
    if v >= 1000:
        return '${:,.0f}k'.format(v / 1000.0)
    return '${:,.0f}'.format(v)

def esc(s):
    return str(s)

# ---------------- charts ----------------
def barh_chart(path, fits, title, color):
    """fits: list of (fit, units, revenue) sorted by units desc."""
    fits = list(reversed(fits))
    labels = [f[0] for f in fits]
    units = [f[1] for f in fits]
    revs = [f[2] for f in fits]
    fig, ax = plt.subplots(figsize=(7.0, 4.7), dpi=190)
    y = range(len(fits))
    ax.barh(list(y), units, color=color, height=0.66)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels, fontsize=10)
    ax.set_xlabel('Units ordered', fontsize=10, color='#5b6b7a')
    ax.set_title(title, fontsize=11.5, color='#12263a', loc='left', pad=10)
    xmax = max(units) if units else 1
    for i, (u, r) in enumerate(zip(units, revs)):
        ax.text(u + xmax * 0.015, i, '%s u  ·  %s' % (d(u), k(r)), va='center', fontsize=8.6, color='#12263a')
    ax.set_xlim(0, xmax * 1.34)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.spines['left'].set_color('#c9d4dd')
    ax.spines['bottom'].set_color('#c9d4dd')
    ax.tick_params(axis='x', colors='#5b6b7a', labelsize=9)
    ax.grid(axis='x', color='#e6ecf1', linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path, transparent=False)
    plt.close(fig)

def grouped_chart(path, men, women, title):
    """men/women: list of (fit, units, revenue) sorted by units desc."""
    names = [f[0] for f in men]
    wmap = {f[0]: f for f in women}
    fig, ax = plt.subplots(figsize=(11.6, 4.5), dpi=190)
    x = range(len(names))
    w = 0.4
    ax.bar([i - w / 2 for i in x], [f[1] for f in men], width=w, color='#2f6f9f', label="Men's")
    ax.bar([i + w / 2 for i in x], [wmap[n][1] if n in wmap else 0 for n in names], width=w, color='#c98a3c', label="Women's")
    ax.set_xticks(list(x))
    ax.set_xticklabels(names, fontsize=9.5, rotation=18, ha='right')
    ax.set_ylabel('Units ordered', fontsize=10, color='#5b6b7a')
    ax.set_title(title, fontsize=11.5, color='#12263a', loc='left', pad=10)
    ax.legend(frameon=False, fontsize=9.5)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.grid(axis='y', color='#e6ecf1', linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)

# ---------------- styles ----------------
H1 = ParagraphStyle('H1', fontName='Helvetica-Bold', fontSize=21, leading=25, textColor=NAVY)
H2 = ParagraphStyle('H2', fontName='Helvetica-Bold', fontSize=16, leading=20, textColor=NAVY)
LEAD = ParagraphStyle('LEAD', fontName='Helvetica', fontSize=11.5, leading=15.5, textColor=GREY)
BODY = ParagraphStyle('BODY', fontName='Helvetica', fontSize=10.5, leading=14.5, textColor=colors.HexColor('#22303c'))
SMALL = ParagraphStyle('SMALL', fontName='Helvetica', fontSize=8.6, leading=11.5, textColor=GREY)
CELL = ParagraphStyle('CELL', fontName='Helvetica', fontSize=8.6, leading=10.6, textColor=colors.HexColor('#22303c'))
CELLB = ParagraphStyle('CELLB', fontName='Helvetica-Bold', fontSize=8.6, leading=10.6, textColor=NAVY)

story = []
PAGE_W, PAGE_H = landscape((13.333 * inch, 7.5 * inch))

def footer(canv, doc):
    canv.saveState()
    canv.setStrokeColor(colors.HexColor('#d7e0e8'))
    canv.setLineWidth(0.6)
    canv.line(0.55 * inch, 0.62 * inch, PAGE_W - 0.55 * inch, 0.62 * inch)
    canv.setFont('Helvetica', 7.6)
    canv.setFillColor(GREY)
    canv.drawString(0.55 * inch, 0.45 * inch, 'Best Jeans  |  U.S. Regional Fit Performance Recap  |  July 9, 2025')
    canv.drawRightString(PAGE_W - 0.55 * inch, 0.45 * inch, 'Kestrel Bay Advisory  |  page %d' % doc.page)
    canv.restoreState()

def slide(title, lead=None):
    story.append(Paragraph(esc(title), H1))
    if lead:
        story.append(Spacer(1, 4))
        story.append(Paragraph(esc(lead), LEAD))
    story.append(Spacer(1, 12))

def tbl(rows, widths, header=True, align_right_from=1):
    t = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    st = [('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
          ('TOPPADDING', (0, 0), (-1, -1), 3.6),
          ('BOTTOMPADDING', (0, 0), (-1, -1), 3.6),
          ('LEFTPADDING', (0, 0), (-1, -1), 5),
          ('RIGHTPADDING', (0, 0), (-1, -1), 5),
          ('LINEBELOW', (0, 0), (-1, -2), 0.4, colors.HexColor('#dde5ec'))]
    if header:
        st += [('BACKGROUND', (0, 0), (-1, 0), LIGHT),
               ('TEXTCOLOR', (0, 0), (-1, 0), NAVY),
               ('LINEBELOW', (0, 0), (-1, 0), 0.8, ACC)]
    for c in range(align_right_from, len(widths)):
        st.append(('ALIGN', (c, 0), (c, -1), 'RIGHT'))
    t.setStyle(TableStyle(st))
    return t

# ---------------- 1. title ----------------
story.append(Spacer(1, 40))
story.append(Paragraph('Best Jeans', ParagraphStyle('t0', fontName='Helvetica-Bold', fontSize=13, leading=16, textColor=ACC)))
story.append(Spacer(1, 6))
story.append(Paragraph('U.S. Regional Fit Performance Recap', ParagraphStyle('t1', fontName='Helvetica-Bold', fontSize=32, leading=37, textColor=NAVY)))
story.append(Spacer(1, 10))
story.append(Paragraph('Top-selling men’s and women’s fits by region — Midwest, South, Northeast, West Coast', LEAD))
story.append(Spacer(1, 22))
story.append(Paragraph('Prepared for merchandising and planning teams  |  July 9, 2025  |  Sell-in by fit, gender and account location', SMALL))
story.append(Spacer(1, 30))
story.append(Paragraph('— Ines, Kestrel Bay Advisory', ParagraphStyle('sig', fontName='Helvetica-Oblique', fontSize=11, textColor=NAVY)))
story.append(PageBreak())

# ---------------- 2. scope and method ----------------
total_units = sum(agg['%s|%s' % (r, g)]['units'] for r in REGIONS for g in GENDERS)
total_rev = sum(agg['%s|%s' % (r, g)]['revenue'] for r in REGIONS for g in GENDERS)
slide('Scope and method', 'What the numbers are, how the ranking is built, and where the base is thin.')
rows = [[Paragraph('Item', CELLB), Paragraph('Detail', CELLB)],
        [Paragraph('Source', CELL), Paragraph('Territory Fit Report — sell-in by fit name, gender and account location (Sheet1)', CELL)],
        [Paragraph('Coverage', CELL), Paragraph('316 line items · 50 stores · 31 states · 4 regions · 18 fits · no missing values · no reporting period stated in the file', CELL)],
        [Paragraph('Volume in view', CELL), Paragraph('%s units ordered and %s total revenue' % (d(total_units), k(total_rev)), CELL)],
        [Paragraph('Ranking', CELL), Paragraph('Fits ranked twice — by total units ordered and by total revenue — separately for men’s and women’s fits, nationally and in each region', CELL)],
        [Paragraph('Regions', CELL), Paragraph('Midwest (11 stores) · South (15) · Northeast (19) · West Coast (5)', CELL)],
        [Paragraph('Read with care', CELL), Paragraph('West Coast rests on 5 stores and 15 line items (8 men’s / 7 women’s fits) — directional only; not a substitute for the Northeast’s scale', CELL)],
        [Paragraph('Rounding', CELL), Paragraph('Revenue is shown rounded to the nearest $1,000; $ / unit is calculated on exact values.', CELL)]]
story.append(tbl(rows, [1.9 * inch, 10.0 * inch]))
story.append(Spacer(1, 14))
story.append(Paragraph('Units ordered drive the assortment decision; revenue shows where a lower-volume fit still earns — the two rankings are shown side by side so neither is lost.', BODY))
story.append(PageBreak())

# ---------------- 3. executive summary - national ----------------
# national totals per gender, recomputed from regions
nat = {}
for g in GENDERS:
    fitmap = {}
    for r in REGIONS:
        for fit, u, v in agg['%s|%s' % (r, g)]['by_units']:
            a = fitmap.setdefault(fit, [0, 0.0])
            a[0] += u; a[1] += v
    nat[g] = sorted([(k2, v2[0], v2[1]) for k2, v2 in fitmap.items()], key=lambda x: (-x[1], -x[2]))

slide('Executive summary — the national picture', 'Men’s sell-in is the larger book and more concentrated at the top; women’s volume is spread more evenly across fits.')
men_u = sum(f[1] for f in nat['Men']); men_r = sum(f[2] for f in nat['Men'])
wom_u = sum(f[1] for f in nat['Women']); wom_r = sum(f[2] for f in nat['Women'])
rows = [[Paragraph('', CELLB), Paragraph("Men’s", CELLB), Paragraph('Women’s', CELLB), Paragraph('Total', CELLB)],
        [Paragraph('Units ordered', CELL), Paragraph(d(men_u), CELL), Paragraph(d(wom_u), CELL), Paragraph(d(men_u + wom_u), CELL)],
        [Paragraph('Total revenue', CELL), Paragraph(k(men_r), CELL), Paragraph(k(wom_r), CELL), Paragraph(k(men_r + wom_r), CELL)],
        [Paragraph('Average revenue per unit', CELL), Paragraph('$%.0f' % (men_r / men_u), CELL), Paragraph('$%.0f' % (wom_r / wom_u), CELL), Paragraph('$%.0f' % ((men_r + wom_r) / (men_u + wom_u)), CELL)],
        [Paragraph('Fits with sell-in', CELL), Paragraph(str(len(nat['Men'])), CELL), Paragraph(str(len(nat['Women'])), CELL), Paragraph('18 distinct (Relaxed and Straight sell in both)', CELL)],
        [Paragraph('Top fit', CELL), Paragraph('%s — %s units, %s' % (nat['Men'][0][0], d(nat['Men'][0][1]), k(nat['Men'][0][2])), CELL),
         Paragraph('%s — %s units, %s' % (nat['Women'][0][0], d(nat['Women'][0][1]), k(nat['Women'][0][2])), CELL),
         Paragraph('—', CELL)],
        [Paragraph('Top 3 share of units', CELL),
         Paragraph('%.0f%%' % (100.0 * sum(f[1] for f in nat['Men'][:3]) / men_u), CELL),
         Paragraph('%.0f%%' % (100.0 * sum(f[1] for f in nat['Women'][:3]) / wom_u), CELL), Paragraph('—', CELL)]]
story.append(tbl(rows, [2.9 * inch, 3.1 * inch, 3.1 * inch, 2.4 * inch]))
story.append(Spacer(1, 14))
story.append(Paragraph('Men’s: %s leads on units and revenue, with %s and %s behind it. Women’s: %s leads, then %s and %s — the women’s book spreads its volume more evenly, so no single fit carries the national women’s book.'
                       % (nat['Men'][0][0], nat['Men'][1][0], nat['Men'][2][0], nat['Women'][0][0], nat['Women'][1][0], nat['Women'][2][0]), BODY))
story.append(PageBreak())

# ---------------- 4. executive summary - region grid -------------
slide('Executive summary — region at a glance', 'Units, revenue and the leading fit on each side, by region.')
rows = [[Paragraph('Region', CELLB), Paragraph("Men’s units", CELLB), Paragraph("Men’s revenue", CELLB), Paragraph("Men’s top fit", CELLB),
         Paragraph("Women’s units", CELLB), Paragraph("Women’s revenue", CELLB), Paragraph("Women’s top fit", CELLB)]]
for r in REGIONS:
    m = agg['%s|Men' % r]; w = agg['%s|Women' % r]
    rows.append([Paragraph(r, CELLB),
                 Paragraph(d(m['units']), CELL), Paragraph(k(m['revenue']), CELL), Paragraph('%s (%s u)' % (m['by_units'][0][0], d(m['by_units'][0][1])), CELL),
                 Paragraph(d(w['units']), CELL), Paragraph(k(w['revenue']), CELL), Paragraph('%s (%s u)' % (w['by_units'][0][0], d(w['by_units'][0][1])), CELL)])
rows.append([Paragraph('Total', CELLB), Paragraph(d(sum(agg['%s|Men' % r]['units'] for r in REGIONS)), CELLB),
             Paragraph(k(sum(agg['%s|Men' % r]['revenue'] for r in REGIONS)), CELLB), Paragraph('Carpenter', CELL),
             Paragraph(d(sum(agg['%s|Women' % r]['units'] for r in REGIONS)), CELLB),
             Paragraph(k(sum(agg['%s|Women' % r]['revenue'] for r in REGIONS)), CELLB), Paragraph('Relaxed', CELL)])
t = tbl(rows, [1.35 * inch, 1.4 * inch, 1.5 * inch, 1.85 * inch, 1.5 * inch, 1.6 * inch, 1.9 * inch])
t.setStyle(TableStyle([('BACKGROUND', (0, len(rows) - 1), (-1, len(rows) - 1), LIGHT),
                       ('LINEABOVE', (0, len(rows) - 1), (-1, len(rows) - 1), 0.8, ACC)]))
story.append(t)
story.append(Spacer(1, 14))
story.append(Paragraph('The Northeast and the South carry two thirds of the U.S. volume between them. The South is the strongest men’s region on revenue; the Northeast leads on men’s units. The Midwest is a women’s-led region (women’s units exceed men’s by 29%), while the South and Northeast are more balanced.', BODY))
story.append(PageBreak())

# ---------------- 5/6. national by gender ----------------
def paired_chart(path, men, women, title):
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.35), dpi=190)
    for ax, data, label, color in ((axes[0], men, 'Men’s', '#2f6f9f'), (axes[1], women, 'Women’s', '#c98a3c')):
        fits = list(reversed(data))
        names = [f[0] for f in fits]
        units = [f[1] for f in fits]
        y = range(len(fits))
        ax.barh(list(y), units, color=color, height=0.66)
        ax.set_yticks(list(y))
        ax.set_yticklabels(names, fontsize=9.5)
        ax.set_title(label + ' fits', fontsize=11.5, color='#12263a', loc='left', pad=8)
        xmax = max(units) if units else 1
        for i, f in enumerate(fits):
            ax.text(f[1] + xmax * 0.02, i, '%s u  ·  %s' % (d(f[1]), k(f[2])), va='center', fontsize=8.2, color='#12263a')
        ax.set_xlim(0, xmax * 1.5)
        for sp in ('top', 'right'):
            ax.spines[sp].set_visible(False)
        ax.spines['left'].set_color('#c9d4dd')
        ax.spines['bottom'].set_color('#c9d4dd')
        ax.tick_params(axis='x', colors='#5b6b7a', labelsize=8.5)
        ax.grid(axis='x', color='#e6ecf1', linewidth=0.8)
        ax.set_axisbelow(True)
    fig.suptitle(title, fontsize=11.5, color='#12263a', x=0.008, ha='left')
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(path)
    plt.close(fig)

paired_chart(CH + '/national.png', nat['Men'], nat['Women'], 'Units ordered by fit — national')
story.append(Paragraph('National fit ranking', H2))
story.append(Spacer(1, 6))
story.append(Image(CH + '/national.png', width=11.9 * inch, height=4.62 * inch))
story.append(Spacer(1, 6))
story.append(Paragraph('Each bar is total units ordered across all four regions; men’s and women’s fits are shown in their own panel. Region-by-region fit detail begins on slide 7.', SMALL))
story.append(PageBreak())

story.append(Paragraph("National top five — Men’s (by units)", H2))
story.append(Spacer(1, 8))
rows = [[Paragraph('#', CELLB), Paragraph('Fit', CELLB), Paragraph('Units', CELLB), Paragraph('Revenue', CELLB), Paragraph('$ / unit', CELLB)]]
for i, (fit, u, v) in enumerate(nat['Men'][:5], 1):
    rows.append([Paragraph(str(i), CELL), Paragraph(fit, CELL), Paragraph(d(u), CELL), Paragraph(k(v), CELL), Paragraph('$%.0f' % (v / u), CELL)])
story.append(tbl(rows, [0.7 * inch, 3.2 * inch, 2.0 * inch, 2.2 * inch, 1.8 * inch]))
story.append(Spacer(1, 16))
story.append(Paragraph("National top five — Women’s (by units)", H2))
story.append(Spacer(1, 8))
rows = [[Paragraph('#', CELLB), Paragraph('Fit', CELLB), Paragraph('Units', CELLB), Paragraph('Revenue', CELLB), Paragraph('$ / unit', CELLB)]]
for i, (fit, u, v) in enumerate(nat['Women'][:5], 1):
    rows.append([Paragraph(str(i), CELL), Paragraph(fit, CELL), Paragraph(d(u), CELL), Paragraph(k(v), CELL), Paragraph('$%.0f' % (v / u), CELL)])
story.append(tbl(rows, [0.7 * inch, 3.2 * inch, 2.0 * inch, 2.2 * inch, 1.8 * inch]))
story.append(Spacer(1, 10))
story.append(Paragraph('Revenue is shown rounded to the nearest $1,000; $ / unit is calculated on exact values.', SMALL))
story.append(PageBreak())

# ---------------- 7-14. region x gender slides ----------------
for r in REGIONS:
    for g in GENDERS:
        key = '%s|%s' % (r, g)
        a = agg[key]
        by_units = a['by_units']
        by_rev = a['by_rev']
        rev_rank = {f[0]: i + 1 for i, f in enumerate(by_rev)}
        chart = CH + '/%s-%s.png' % (r.replace(' ', ''), g)
        barh_chart(chart, by_units, '%s’s fits — units ordered by fit' % g, '#2f6f9f' if g == 'Men' else '#c98a3c')
        title = '%s — %s’s fits' % (r, g)
        lead = '%s units · %s revenue · %d fits sold in the region' % (d(a['units']), k(a['revenue']), len(by_units))
        slide(title, lead)
        rows = [[Paragraph('#', CELLB), Paragraph('Fit', CELLB), Paragraph('Units', CELLB), Paragraph('Revenue', CELLB), Paragraph('Share of units', CELLB), Paragraph('$ / unit', CELLB), Paragraph('Rev. rank', CELLB)]]
        for i, (fit, u, v) in enumerate(by_units, 1):
            style = CELLB if i <= 3 else CELL
            rows.append([Paragraph(str(i), style), Paragraph(fit, style), Paragraph(d(u), style), Paragraph(k(v), style),
                         Paragraph('%.1f%%' % (100.0 * u / a['units']), style), Paragraph('$%.0f' % (v / u), style), Paragraph(str(rev_rank[fit]), style)])
        inner = tbl(rows, [0.34 * inch, 1.28 * inch, 0.68 * inch, 0.78 * inch, 0.82 * inch, 0.62 * inch, 0.62 * inch])
        body = Table([[Image(chart, width=6.3 * inch, height=4.23 * inch), inner]], colWidths=[6.5 * inch, 5.6 * inch])
        body.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 6)]))
        story.append(body)
        story.append(Spacer(1, 8))
        top3 = by_units[:3]
        story.append(Paragraph('Top three: %s. ' % ', '.join('%s (%s u, %s)' % (f[0], d(f[1]), k(f[2])) for f in top3) +
                               'Best revenue per unit: %s at $%.0f.' % (max(by_units, key=lambda f: f[2] / f[1])[0], max(f[2] / f[1] for f in by_units)), BODY))
        story.append(Spacer(1, 4))
        story.append(Paragraph('Revenue is shown rounded to the nearest $1,000; $ / unit is calculated on exact values.', SMALL))
        story.append(PageBreak())

# ---------------- 15/16. cross-region view ----------------
for g in GENDERS:
    fit_names = [f[0] for f in nat[g]]
    slide('Fit demand across regions — %s’s' % g, 'Units ordered, and where each fit ranks in the region. Blank = no sell-in recorded.')
    rows = [[Paragraph('Fit', CELLB)] + [Paragraph(r, CELLB) for r in REGIONS] + [Paragraph('U.S. units', CELLB)]]
    for fit in fit_names:
        line = [Paragraph(fit, CELL)]
        tot = 0
        for r in REGIONS:
            hit = [f for f in agg['%s|%s' % (r, g)]['by_units'] if f[0] == fit]
            if hit:
                u = hit[0][1]; tot += u
                rank = [i + 1 for i, f in enumerate(agg['%s|%s' % (r, g)]['by_units']) if f[0] == fit][0]
                line.append(Paragraph('%s <font color="#5b6b7a">(#%d)</font>' % (d(u), rank), CELL))
            else:
                line.append(Paragraph('—', CELL))
        line.append(Paragraph(d(tot), CELLB))
        rows.append(line)
    t = tbl(rows, [1.75 * inch, 2.1 * inch, 2.1 * inch, 2.1 * inch, 2.1 * inch, 1.6 * inch])
    story.append(t)
    story.append(PageBreak())

# ---------------- 17. findings ----------------
slide('What this means for assortment planning', 'Five readings of the data, and what they mean for planning.')
findings = [
    ('Men’s demand is style-led and concentrated', 'Carpenter is the single biggest men’s fit nationally (%s units) and the top men’s fit in the Midwest and West Coast. Carpenter, Baggy and Loose together are 41%% of men’s units — depth in these three protects the bulk of men’s sell-in.' % d(nat['Men'][0][1])),
    ('Men’s regions do not buy the same fits', 'Baggy leads the South on units and Selvage earns the most per unit there; Relaxed and Tapered lead the Northeast; Carpenter leads the West Coast, with Slim second. Regional buy plans for men should not be a single national curve.'),
    ('Women’s demand is broad, with a different leader per region', 'Relaxed leads nationally and in the Northeast, Boyfriend in the South, Cargo in the Midwest, Flare on the West Coast. Breadth, not depth, is what the women’s book is buying.'),
    ('Selvage is the premium signal in the men’s book', 'It is the South’s second men’s revenue line and the highest revenue per unit nationally at $150 — small in units, disproportionate in value.'),
    ('The Midwest skews women’s; the South is balanced, the Northeast leans men’s', 'Midwest women’s units run 29% above men’s, on the narrowest men’s fit range (9). Plan the Midwest women’s range deepest of the four regions.'),
]
rows = [[Paragraph('Finding', CELLB), Paragraph('Detail', CELLB)]]
for a, b in findings:
    rows.append([Paragraph(a, CELLB), Paragraph(b, CELL)])
story.append(tbl(rows, [3.6 * inch, 8.3 * inch]))
story.append(Spacer(1, 12))
story.append(Paragraph('Caveats: West Coast rests on 5 stores and 15 line items in total, so its fit mix is directional; sell-in units and revenue are as recorded in the reference file, with no returns, markdowns or inventory position in view.', SMALL))
story.append(PageBreak())

# ---------------- 18. close ----------------
story.append(Spacer(1, 30))
story.append(Paragraph('Next steps', H2))
story.append(Spacer(1, 10))
for line in ['Review of the regional fit leaders by merchandising and planning before the seasonal assortment lock.',
             'Confirmation of any change to the regional fit curve against the West Coast base before it is committed.',
             'Aggregate data held by Kestrel Bay, cuttable by state, store or revenue tier on request.']:
    story.append(Paragraph('·  ' + line, BODY))
    story.append(Spacer(1, 6))
story.append(Spacer(1, 26))
story.append(Paragraph('— Ines, Kestrel Bay Advisory', ParagraphStyle('sig2', fontName='Helvetica-Oblique', fontSize=11, textColor=NAVY)))

doc = SimpleDocTemplate(OUT, pagesize=(13.333 * inch, 7.5 * inch), leftMargin=0.55 * inch, rightMargin=0.55 * inch,
                        topMargin=0.5 * inch, bottomMargin=0.75 * inch,
                        title='Best Jeans - U.S. Regional Fit Performance Recap', author='Ines, Kestrel Bay Advisory')
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print('written', OUT)
