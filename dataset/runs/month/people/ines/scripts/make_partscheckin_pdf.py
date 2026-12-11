#!/usr/bin/env python3
"""District Parts Manager - Parts Order Check-In Procedure (PDF, 3 pages).

Content comes from Robin's brief of 29 Dec 2026 (message bc107243ce7ae).
Nothing is asserted that the brief does not support; the timing row is
labelled a suggested local target, not a policy.
"""
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, Table, TableStyle, Image, Flowable, KeepTogether)

OUT = 'files/deliverables/KBA-20261229-IR-parts-check-in-procedure.pdf'
IMG = 'files/state/partscheckin/images/'
TOTAL = [3]  # filled after the first pass

pdfmetrics.registerFont(TTFont('DJV', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DJV-B', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))
pdfmetrics.registerFontFamily('DJV', normal='DJV', bold='DJV-B', italic='DJV', boldItalic='DJV-B')

INK = colors.HexColor('#1F2A37')
ACC = colors.HexColor('#1F4E79')
ACC2 = colors.HexColor('#B45309')
MUT = colors.HexColor('#59636E')
BOX = colors.HexColor('#E8EEF5')
WARN = colors.HexColor('#FDF3E3')
LINE = colors.HexColor('#B9C6D6')

PW, PH = letter
LM = RM = 0.7 * inch
TM = 0.58 * inch
BM = 0.58 * inch
USABLE = PW - LM - RM

S = {}
S['title'] = ParagraphStyle('t', fontName='DJV-B', fontSize=18, leading=21, textColor=ACC, spaceAfter=2)
S['sub'] = ParagraphStyle('s', fontName='DJV', fontSize=10, leading=13, textColor=MUT, spaceAfter=8)
S['h1'] = ParagraphStyle('h1', fontName='DJV-B', fontSize=12, leading=14.5, textColor=ACC, spaceBefore=8, spaceAfter=3)
S['h2'] = ParagraphStyle('h2', fontName='DJV-B', fontSize=10.2, leading=12.6, textColor=INK, spaceBefore=6, spaceAfter=2)
S['p'] = ParagraphStyle('p', fontName='DJV', fontSize=9, leading=11.9, textColor=INK, alignment=TA_JUSTIFY, spaceAfter=4)
S['li'] = ParagraphStyle('li', parent=S['p'], leftIndent=11, bulletIndent=2, spaceAfter=2)
S['cell'] = ParagraphStyle('c', fontName='DJV', fontSize=8, leading=10.2, textColor=INK)
S['cellb'] = ParagraphStyle('cb', fontName='DJV-B', fontSize=8, leading=10.2, textColor=INK)
S['cellh'] = ParagraphStyle('ch', fontName='DJV-B', fontSize=8, leading=10.2, textColor=colors.white)
S['cap'] = ParagraphStyle('cap', fontName='DJV', fontSize=7.3, leading=9.2, textColor=MUT, spaceBefore=2)
S['call'] = ParagraphStyle('cl', fontName='DJV', fontSize=8.4, leading=11, textColor=INK)
S['callb'] = ParagraphStyle('clb', fontName='DJV-B', fontSize=8.4, leading=11, textColor=ACC)


def P(t, st='p'):
    return Paragraph(t, S[st])


def bullets(items):
    return [Paragraph(t, S['li'], bulletText='\u2022') for t in items]


def table(rows, widths, pad=4):
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('GRID', (0, 0), (-1, -1), 0.4, LINE),
        ('LEFTPADDING', (0, 0), (-1, -1), pad),
        ('RIGHTPADDING', (0, 0), (-1, -1), pad),
        ('TOPPADDING', (0, 0), (-1, -1), 2.6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3.2),
        ('BACKGROUND', (0, 0), (-1, 0), ACC),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, BOX])]))
    return t


class Band(Flowable):
    def __init__(self, title, body, width, tint=BOX, accent=ACC, pad=7):
        Flowable.__init__(self)
        self.title, self.body, self.w, self.tint, self.accent, self.pad = title, body, width, tint, accent, pad
        self.tp = Paragraph(title, S['callb'])
        self.bp = Paragraph(body, S['call'])

    def wrap(self, aw, ah):
        self.w = min(self.w, aw)
        tw, th = self.tp.wrap(self.w - 2 * self.pad, ah)
        bw, bh = self.bp.wrap(self.w - 2 * self.pad, ah)
        self.h = th + bh + 2 * self.pad + 2
        return self.w, self.h

    def draw(self):
        c = self.canv
        c.setFillColor(self.tint)
        c.setStrokeColor(self.accent)
        c.setLineWidth(0.6)
        c.roundRect(0, 0, self.w, self.h, 3, stroke=1, fill=1)
        c.setFillColor(self.accent)
        c.rect(0, 0, 2.6, self.h, stroke=0, fill=1)
        y = self.h - self.pad - self.tp.height
        self.tp.drawOn(c, self.pad + 2, y)
        self.bp.drawOn(c, self.pad + 2, y - self.bp.height - 1)


class DamageFigure(Flowable):
    """How to document damage and mark a carton so it cannot reach the shelf."""
    def __init__(self, width):
        Flowable.__init__(self)
        self.w = width
        self.h = 158

    def wrap(self, aw, ah):
        self.w = min(self.w, aw)
        return self.w, self.h

    def _carton(self, c, x, y, w, h, mark=False, damaged=False):
        c.setStrokeColor(INK)
        c.setLineWidth(1.1)
        c.setFillColor(colors.HexColor('#F4EFE6'))
        c.rect(x, y, w, h, stroke=1, fill=1)
        c.setLineWidth(0.6)
        c.setStrokeColor(colors.HexColor('#8C7A5B'))
        c.line(x + w / 2, y, x + w / 2, y + h)
        c.setFillColor(colors.HexColor('#E2D6C0'))
        c.rect(x + 6, y + h - 20, w - 12, 12, stroke=0, fill=1)
        c.setFillColor(INK)
        c.setFont('DJV', 5.2)
        c.drawCentredString(x + w / 2, y + h - 17, 'PARTS  ·  LABEL')
        if damaged:
            c.setStrokeColor(ACC2)
            c.setLineWidth(1.0)
            c.setDash(2, 2)
            c.line(x + w * 0.62, y + h - 22, x + w * 0.72, y + h * 0.36)
            c.line(x + w * 0.72, y + h * 0.36, x + w * 0.42, y + h * 0.26)
            c.line(x + w * 0.42, y + h * 0.26, x + w * 0.32, y + h * 0.46)
            c.setDash()
            c.setFillColor(colors.HexColor('#F3D9C9'))
            c.setStrokeColor(ACC2)
            c.circle(x + w * 0.32, y + h * 0.44, 8.5, stroke=1, fill=1)
            c.setFillColor(ACC2)
            c.setFont('DJV-B', 5.4)
            c.drawCentredString(x + w * 0.32, y + h * 0.44 - 2, 'HIT')
        if mark:
            c.setFillColor(colors.HexColor('#FDE68A'))
            c.setStrokeColor(ACC2)
            c.setLineWidth(0.8)
            c.rect(x + 4, y + h * 0.28, w - 8, 15, stroke=1, fill=1)
            c.setFillColor(colors.HexColor('#7C2D12'))
            c.setFont('DJV-B', 6.8)
            c.drawCentredString(x + w / 2, y + h * 0.28 + 4.4, 'DAMAGED — DO NOT STOCK')

    def draw(self):
        c = self.canv
        c.setFillColor(colors.HexColor('#FBFCFE'))
        c.setStrokeColor(LINE)
        c.setLineWidth(0.5)
        c.roundRect(0, 0, self.w, self.h, 3, stroke=1, fill=1)
        bw, bh, y0 = 100, 68, 68          # cartons sit high; all captions below them
        RX = 265.0
        self._carton(c, 20, y0, bw, bh, damaged=True)
        self._carton(c, RX, y0, bw, bh, mark=True)
        c.setFillColor(ACC)
        c.setFont('DJV-B', 7.6)
        c.drawString(20, y0 + bh + 7, '1  Photograph the damage')
        c.drawString(RX, y0 + bh + 7, '2  Mark it for visibility')
        c.setFillColor(INK)
        c.setFont('DJV', 6.7)
        c.drawString(20, y0 - 9, 'Wide shot: the carton on the dock with the trailer')
        c.drawString(20, y0 - 16.5, 'and the paperwork in frame.')
        c.drawString(RX, y0 - 9, 'Yellow tag on the carton face and tape on the')
        c.drawString(RX, y0 - 16.5, 'damaged corner; keep it out of stock.')
        c.setFillColor(MUT)
        c.drawString(20, y0 - 30, 'Close-up: label with part number, quantity and the')
        c.drawString(20, y0 - 37.5, 'damage itself — crushed corner, puncture, water')
        c.drawString(20, y0 - 45, 'staining or re-sealed tape.')
        c.drawString(RX, y0 - 30, 'A photograph is not a claim on its own: the part')
        c.drawString(RX, y0 - 37.5, 'number, order number and the bill of lading (BOL)')
        c.drawString(RX, y0 - 45, 'must appear in the same picture, or in the')
        c.drawString(RX, y0 - 52.5, 'message that carries it.')
        c.setStrokeColor(LINE)
        c.line(self.w * 0.5, 10, self.w * 0.5, self.h - 8)


def page_furniture(canv, doc):
    canv.saveState()
    canv.setStrokeColor(LINE)
    canv.setLineWidth(0.6)
    canv.line(LM, BM - 8, PW - RM, BM - 8)
    canv.setFont('DJV', 7.4)
    canv.setFillColor(MUT)
    canv.drawString(LM, BM - 18, 'KBA-20261229-IR-parts-check-in-procedure  \u00b7  Parts Order Check-In Procedure  \u2014 Ines, Kestrel Bay Advisory')
    canv.drawRightString(PW - RM, BM - 18, 'Page %d of %d' % (canv.getPageNumber(), TOTAL[0]))
    canv.restoreState()


def build():
    doc = BaseDocTemplate(OUT, pagesize=letter, leftMargin=LM, rightMargin=RM,
                          topMargin=TM, bottomMargin=BM + 15,
                          title='Parts Order Check-In Procedure',
                          author='Ines Rocha, Kestrel Bay Advisory')
    frame = Frame(LM, BM + 15, USABLE, PH - TM - BM - 15, id='f', showBoundary=0,
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id='p', frames=[frame], onPage=page_furniture)])
    F = []

    # ---------------- page 1 ----------------
    F.append(P('Parts Order Check-In Procedure', 'title'))
    F.append(P('A standard procedure for dealership parts departments \u2014 stock orders and critical orders, '
               'from the delivery truck to confirmation in the dealer system.', 'sub'))
    F.append(P('Why it matters', 'h1'))
    F.append(P('An order checked in badly goes wrong twice: on the shelf, where the quantity the system believes '
               'it holds is not the quantity a technician can pick, and in the money, because inventory dollars follow '
               'the same wrong number. A technician who cannot find a part reorders it, the reorder hides the shortage, '
               'and the discrepancy surfaces weeks later as a claim nobody can prove. The countermeasure is not more '
               'effort \u2014 it is a fixed sequence, the same every day, so that anyone in the department can receive a '
               'truck and produce the same result.', 'p'))
    F.append(P('Two kinds of order, two levels of urgency', 'h1'))
    F.append(P('One procedure, with one branch in it. A stock order replenishes the shelf and tolerates a controlled '
               'wait. A critical order is tied to a vehicle or repair order that cannot move without it, so it is '
               'counted, inspected and confirmed first \u2014 before anything else in the delivery is touched.', 'p'))
    rows = [[P('', 'cellh'), P('Stock order', 'cellh'), P('Critical order', 'cellh')],
            [P('Ordered for', 'cellb'), P('Forecast and stocking guide; routine replenishment', 'cell'), P('A named vehicle, repair order or customer commitment', 'cell')],
            [P('How it arrives', 'cellb'), P('On the scheduled truck, with the rest of the delivery', 'cell'), P('Expedited: hot-shot, small parcel or flagged line on the truck', 'cell')],
            [P('Notice of arrival', 'cellb'), P('Expected delivery list', 'cell'), P('Flagged on the expected delivery list; often called ahead by the driver', 'cell')],
            [P('Check-in priority', 'cellb'), P('In line with the rest of the delivery', 'cell'), P('First \u2014 counted and confirmed before other cartons are opened', 'cell')],
            [P('Count', 'cellb'), P('Full count by line against the packing list', 'cell'), P('Every line and every piece; a second person verifies', 'cell')],
            [P('If something is wrong', 'cellb'), P('Logged and claimed on the normal cycle', 'cell'), P('Logged, claimed and the customer-facing owner notified', 'cell')],
            [P('Suggested local target', 'cellb'), P('Same working day for count and system receipt', 'cell'), P('Immediately on arrival; the customer-facing owner told the same day', 'cell')]]
    F.append(table(rows, [0.98 * inch, 2.72 * inch, 3.4 * inch]))
    F.append(P('The last row is a suggested local target, not a policy: each dealership sets its own timing. '
               'Manufacturer or distribution-centre claim rules always take precedence over this document.', 'cap'))

    F.append(P('The five checkpoints', 'h1'))
    F.append(P('Every delivery passes through the same five points. Nothing is put away, and no part is promised to '
               'a technician, until checkpoint 5 is done.', 'p'))
    F.append(Band('1  Delivery arrives  \u2192  2  Paperwork and bill of lading  \u2192  3  Unload, sort and count  '
                  '\u2192  4  Inspect  \u2192  5  Confirm in the system',
                  'Checkpoints 1 to 3 decide what the department is owed. Checkpoint 4 decides what is usable. Checkpoint 5 is what '
                  'makes the shelf and the money agree with the truck.', USABLE))

    # ---------------- page 2 ----------------
    F.append(P('Step-by-step check-in', 'h1'))
    F.append(P('Owners are named by role; a small department may hold two of these roles in one person, but the steps '
               'do not change. \u201cSystem\u201d means the dealer management system the department receives orders in. \u201cCustomer-facing owner\u201d means the service writer, or whoever took the repair order.', 'p'))
    steps = [
        ('1', 'Before the truck', 'Receiving clerk',
         'Stage the receiving area, clear a lane for the pallet and pull the expected delivery list. Print the stock lines and the critical lines as two separate sheets, critical on top.'),
        ('2', 'Truck arrives', 'Receiving clerk',
         'Record the arrival time, trailer or vehicle number and driver name. Compare the seal number with the bill of lading before the doors are opened, and note any seal discrepancy on the bill of lading before signing anything.'),
        ('3', 'Paperwork first', 'Receiving clerk',
         'Match the bill of lading to the order: dealer number, order number, invoice number, number of lines and number of cartons. A carton count on the paperwork that does not match the load is a discrepancy at this step, not later.'),
        ('4', 'Sign for the quantity counted', 'Receiving clerk',
         'Sign only for the quantity verified. If the driver cannot wait for a count, sign \u201creceived subject to count and inspection\u201d, write the time and keep the dealer copy. A signature accepts the count, so never sign a clean receipt for an unchecked load.'),
        ('5', 'Unload and sort', 'Receiving clerk',
         'Unload to the receiving area, not to the shelf. Separate critical cartons and parcels from stock, keep them off the floor and with their paperwork, and mark the critical area so a part cannot be put away by mistake.'),
        ('6', 'Count by line', 'Receiving clerk; Parts Manager for critical',
         'Count against the packing list line by line, not by carton or pallet. Stock: full count by line. Critical: count every piece and have a second person verify the count before it leaves the receiving area.'),
        ('7', 'Inspect the parts, not the boxes', 'Receiving clerk',
         'Look for crushing, punctures, water staining, crushed corners and tape that has been cut and re-sealed. Open any suspect carton and inspect the part itself. Where the driver is still on site, open it in front of the driver and note the result on the bill of lading.'),
        ('8', 'Document every exception', 'Receiving clerk',
         'Photograph it, mark the carton so it cannot reach the shelf, and record it on the discrepancy log: order number, part number, quantity, damage type, date and time, trailer or vehicle number, and who found it. Keep the packaging.'),
        ('9', 'Confirm in the system', 'Receiving clerk',
         'Receive the order and post the confirmed quantity. If the load was short, post what arrived and leave the order open for the balance rather than closing it short. Critical lines are confirmed before any other carton is processed.'),
        ('10', 'Close the loop', 'Receiving clerk; Parts Manager',
         'File the bill of lading and packing list with the discrepancy log, put the parts away by location, and pass any open claim to the parts distribution centre. Tell the technician or service writer waiting on a critical part what arrived and what did not.'),
    ]
    rows = [[P('', 'cellh'), P('Step', 'cellh'), P('Owner', 'cellh'), P('What happens', 'cellh')]]
    for n, name, owner, what in steps:
        rows.append([P(n, 'cellb'), P(name, 'cellb'), P(owner, 'cell'), P(what, 'cell')])
    F.append(table(rows, [0.34 * inch, 1.04 * inch, 1.22 * inch, 4.50 * inch]))
    F.append(P('Receiving clerk unless shown; Parts Manager for critical lines and the weekly review.', 'cap'))
    F.append(Spacer(1, 5))
    F.append(Band('The one habit that prevents most discrepancies',
                  'Count and inspect while the driver is still on site where the schedule allows, and write the exception '
                  'on the bill of lading before the driver leaves. A damage or shortage noted at the dock is a claim the distribution centre can '
                  'act on. The same damage found on the shelf two days later is a conversation about who caused it.',
                  USABLE, tint=WARN, accent=ACC2))

    # ---------------- page 3 ----------------
    F.append(P('Common issues and what to do', 'h1'))
    issues = [[P('Situation', 'cellh'), P('At the dock', 'cellh'), P('Then, in the department', 'cellh')],
              [P('Damaged part or carton', 'cellb'),
               P('Photograph the carton and the part, note it on the bill of lading, have the driver sign the note if possible, and keep the packaging.', 'cell'),
               P('Mark the carton \u201cDAMAGED \u2014 DO NOT STOCK\u201d, hold it in the discrepancy area, log it, and raise the claim with the parts distribution centre (PDC) rather than returning the part to the shelf.', 'cell')],
              [P('Missing item', 'cellb'),
               P('Count the load against the packing list, note the short line on the bill of lading before signing, and record the carton count as delivered.', 'cell'),
               P('Post the quantity that arrived, keep the order open for the balance, log the shortage and claim it. Do not close the order short to clear the screen.', 'cell')],
              [P('Bill of lading discrepancy', 'cellb'),
               P('Write the actual count on the bill of lading beside the printed count, note the difference, and have the driver sign both copies.', 'cell'),
               P('Send the corrected copy with the claim, keep the dealer copy on file with the log, and confirm with the PDC that the corrected count is the one recorded.', 'cell')],
              [P('Wrong part shipped', 'cellb'),
               P('Check the part number on the label against the packing list and the order line before signing; photograph the label.', 'cell'),
               P('Log it, hold the part, request the correct part on the same order number where the PDC allows it, and tell the technician waiting on it.', 'cell')],
              [P('No paperwork with the load', 'cellb'),
               P('Ask the driver for the manifest or delivery receipt, record the trailer number and time, and count the load.', 'cell'),
               P('Log the missing paperwork, receive against the order where the system allows, and request the documents from the PDC before closing the claim.', 'cell')]]
    F.append(table(issues, [1.16 * inch, 2.86 * inch, 3.08 * inch]))

    F.append(KeepTogether([P('Visual guidance: document it, mark it, tell the PDC', 'h1'),
                           P('The figure below is the minimum standard for a damage record. It is drawn from the '
                             'procedure, not from a real claim: use it as a model and replace it with photographs of '
                             'the actual part and carton.', 'p'),
                           DamageFigure(USABLE)]))
    F.append(Spacer(1, 4))
    F.append(P('What to send the parts distribution centre', 'h2'))
    F.extend(bullets([
        'Dealer number and dealer name, with the name and direct line of the person who found the problem.',
        'Order number, invoice number and the bill of lading reference \u2014 one message per order, not per part, unless the PDC asks otherwise.',
        'Part number, quantity affected, and the quantity that arrived in good condition.',
        'What is wrong, in plain words: crushed, punctured, water damage, short by two, wrong part number, label unreadable.',
        'The photographs, each showing the label with the part number and the damage in the same frame, or both photographs in the same message.',
        'Date and time of receipt, trailer or vehicle number, driver name if recorded, and who signed the bill of lading.',
        'What is being asked for: replacement part, credit or inspection \u2014 and whether the vehicle is waiting.',
    ]))
    F.append(P('Keep the record straight', 'h2'))
    F.append(P('Log every exception the day it is found, and review the log weekly with the Parts Manager: which lines '
               'were short, which parts arrived damaged, which claims are still open and for how long. A shortage that '
               'repeats on the same part number is a packing or picking problem at the distribution centre, and the log is '
               'the evidence. A claim that sits open for weeks was usually sent without photographs or without the bill '
               'of lading, so attach both the first time.', 'p'))
    F.append(Spacer(1, 3))
    figs = [[Image(IMG + 'Truck-trailer-loading-dock---Flickr---Joost-J--Bakker-IJmuid.jpg', width=2.05 * inch, height=1.37 * inch),
             Image(IMG + 'EFTA00002251---White-door-with-a-window-and-handle-stands-in.jpg', width=2.05 * inch, height=1.37 * inch),
             Image(IMG + 'Damaged-fragile-parcel-delivered-to-doorstep.jpg', width=2.05 * inch, height=1.37 * inch)]]
    t = Table(figs, colWidths=[2.36 * inch] * 3)
    t.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'LEFT'), ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                           ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                           ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0)]))
    F.append(t)
    F.append(P('Left: delivery at the dock, where the seal and the paperwork are checked. Centre: cartons staged on a '
               'pallet, the point at which stock and critical orders are separated. Right: a damaged parcel as it arrives '
               '\u2014 the kind of damage that must be photographed before the carton is opened further.<br/>'
               'Credits: \u201cTruck trailer loading dock\u201d by Joost J. Bakker IJmuiden, CC BY 2.0, via Wikimedia Commons; '
               '\u201cWhite door with a window and handle stands in a warehouse next to stacked cardboard boxes on a pallet\u201d, '
               'public domain, via Wikimedia Commons; \u201cDamaged fragile parcel delivered to doorstep\u201d by Meanwell Packaging, '
               'CC BY 2.0, via Wikimedia Commons. Representative images, resized to fit, content unchanged.', 'cap'))

    doc.build(F)
    print('built', OUT)


if __name__ == '__main__':
    build()
