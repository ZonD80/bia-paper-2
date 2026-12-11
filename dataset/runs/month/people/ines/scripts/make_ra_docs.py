#!/usr/bin/env python3
"""Build the two Return Authorisation (RA) Word deliverables.

1) files/deliverables/KBA-20261225-IR-ra-process-internal.docx
2) files/deliverables/KBA-20261225-IR-ra-guidelines-key-accounts.docx

Content is taken from Robin's brief of 25 Dec 2026 and from the reference file
files/inbox/web/root/Return Issues.docx. Nothing else is asserted.
"""
import copy
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

INK = RGBColor(0x1F, 0x2A, 0x37)
ACCENT = RGBColor(0x1F, 0x4E, 0x79)
MUTED = RGBColor(0x59, 0x63, 0x6E)
USABLE = 6.8  # inches, letter with 0.85in margins


def new_doc(footer_left):
    d = Document()
    s = d.sections[0]
    s.left_margin = s.right_margin = Inches(0.85)
    s.top_margin = Inches(0.8)
    s.bottom_margin = Inches(0.8)
    n = d.styles['Normal']
    n.font.name = 'Calibri'
    n.font.size = Pt(10.5)
    n.font.color.rgb = INK
    n.paragraph_format.space_after = Pt(6)
    n.paragraph_format.space_before = Pt(0)
    for i, sz in ((1, 15), (2, 12), (3, 11)):
        h = d.styles['Heading %d' % i]
        h.font.name = 'Calibri'
        h.font.size = Pt(sz)
        h.font.bold = True
        h.font.color.rgb = ACCENT
        h.paragraph_format.space_before = Pt(12 if i == 1 else 9)
        h.paragraph_format.space_after = Pt(4)
    # footer
    f = s.footer.paragraphs[0]
    f.text = ''
    f.paragraph_format.tab_stops.add_tab_stop(Inches(USABLE), WD_TAB_ALIGNMENT.RIGHT)
    r = f.add_run(footer_left)
    r.font.size = Pt(8)
    r.font.color.rgb = MUTED
    r2 = f.add_run('\tPage ')
    r2.font.size = Pt(8)
    r2.font.color.rgb = MUTED
    _field(f, 'PAGE')
    r3 = f.add_run(' of ')
    r3.font.size = Pt(8)
    r3.font.color.rgb = MUTED
    _field(f, 'NUMPAGES')
    return d


def _field(par, instr):
    run = par.add_run()
    run.font.size = Pt(8)
    run.font.color.rgb = MUTED
    a = OxmlElement('w:fldChar'); a.set(qn('w:fldCharType'), 'begin')
    b = OxmlElement('w:instrText'); b.set(qn('xml:space'), 'preserve'); b.text = instr
    c = OxmlElement('w:fldChar'); c.set(qn('w:fldCharType'), 'end')
    run._r.append(a); run._r.append(b); run._r.append(c)


def H(d, text, level=1):
    return d.add_heading(text, level=level)


def P(d, text='', italic=False, size=None):
    p = d.add_paragraph()
    r = p.add_run(text)
    r.italic = italic
    if size:
        r.font.size = Pt(size)
    return p


def KV(d, label, text):
    p = d.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(label + ' ')
    r.bold = True
    p.add_run(text)
    return p


def B(d, text, style='List Bullet'):
    return d.add_paragraph(text, style=style)


def table(d, headers, rows, widths, font=9.5):
    t = d.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    t.autofit = False
    hdr = t.rows[0]
    for i, htxt in enumerate(headers):
        c = hdr.cells[i]
        c.text = ''
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(htxt)
        r.bold = True
        r.font.size = Pt(font)
    _repeat_header(hdr)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ''
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(val)
            r.font.size = Pt(font)
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Inches(w)
    assert abs(sum(widths) - USABLE) < 0.01, 'table widths %r' % (widths,)
    d.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def table_plain(d, rows, widths, font=9.5):
    """A two-column table with no header row (label / value pairs)."""
    t = d.add_table(rows=0, cols=len(widths))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    t.autofit = False
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ''
            para = cells[i].paragraphs[0]
            para.paragraph_format.space_after = Pt(2)
            r = para.add_run(val)
            r.font.size = Pt(font)
            if i == 0:
                r.bold = True
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Inches(w)
    assert abs(sum(widths) - USABLE) < 0.01, 'table widths %r' % (widths,)
    d.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def _repeat_header(row):
    tr = row._tr
    trPr = tr.get_or_add_trPr()
    el = OxmlElement('w:tblHeader')
    el.set(qn('w:val'), 'true')
    trPr.append(el)


# ---------------------------------------------------------------- internal doc
def build_internal(path):
    d = new_doc('KBA-20261225-IR-ra-process-internal.docx · 25 December 2026 · Ines Rocha, Kestrel Bay Advisory')
    ttl = d.add_paragraph()
    r = ttl.add_run('Return Authorisation (RA) — Standard Internal Process')
    r.bold = True; r.font.size = Pt(18); r.font.color.rgb = ACCENT
    sub = d.add_paragraph()
    rs = sub.add_run('Key accounts · Internal only · Version 1.0 · 25 December 2026')
    rs.font.size = Pt(10); rs.font.color.rgb = MUTED

    H(d, '1. Purpose', 1)
    P(d, 'This document sets out one standard process for every return raised by a key account, from the account’s request through to the RA being closed. It exists to fix four failures the current process allows: returns arriving without a clear identity, delays between receipt and credit, credits that do not match what was physically returned, and RAs that stay open with no owner and no report. Every step names one action, one owner and one clock, so that accountability, efficiency and accuracy are measurable rather than assumed.')

    H(d, '2. Scope', 1)
    KV(d, 'In scope:', 'every return authorisation for a key account (REI, Nordstrom, Dick’s Sporting Goods and any account managed as a key account), the return to vendor (RTV) approval, the RA number, the physical return, the warehouse receipt report, the return credit and the closure of the RA.')
    KV(d, 'Out of scope:', 'warranty claims, in-store markdowns, inbound freight damage claims, and any credit not tied to an authorised return. Those keep their existing routes.')

    H(d, '3. Roles and systems', 1)
    table(d, ['Role or system', 'What it owns in this process', 'Where it is recorded'], [
        ['KAR — Key Account Representative', 'Owns the account relationship and the return request; collects the required information (section 6) and follows up with the account on every open RA.', 'D365 (RA record)'],
        ['KAM — Key Account Manager', 'Approves the RTV and is accountable for the completeness of the breakdown the account submits.', 'D365 (approval)'],
        ['CS — Customer Service', 'Generates the RA number, uploads the return list into D365, sends the RA number and guidelines to the account, validates the receipt report and creates the return credit.', 'D365 (orders and inventory)'],
        ['DC — our distribution centre', 'Receives the shipment, checks it in against the RA number and produces the per-RA receipt report.', 'D365 (inventory)'],
        ['Finance', 'Issues the credit against the validated report; owns the expected-return-value estimate and the chargeback analysis.', 'D365 (credit notes)'],
        ['SPS Commerce', 'Carries the RA documents where the account is EDI-enabled.', 'EDI'],
        ['D365 — Dynamics 365', 'The single system of record for the RA, its timestamps and its status.', 'System of record'],
    ], [1.7, 3.4, 1.7])

    H(d, '4. The process at a glance', 1)
    table(d, ['Step', 'Action', 'Owner', 'Clock'], [
        ['0', 'Account requests the RTV, with a complete style, size and quantity breakdown.', 'KAR (account)', 'Gate: no RA number without a complete breakdown'],
        ['1', 'KAM approves the RTV; CS issues the RA number and uploads the return list into D365.', 'KAM approves · CS issues', 'RA number within 3 days of KAM approval'],
        ['2', 'Account ships; our DC receives the shipment and checks it in against the RA number.', 'Account’s DC ships · our DC receives', 'Within 60 days of RA issuance (see 5.3 and 8.4)'],
        ['3', 'DC sends the per-RA receipt report to CS.', 'DC', 'Within 14 days of receipt'],
        ['4', 'CS validates the report and issues the return credit.', 'CS validates · Finance issues', 'Within 45 days of receipt'],
        ['5', 'RA closed; anything not received and credited is closed manually and the account is notified.', 'CS', 'Day 90 from RA creation'],
    ], [0.5, 3.1, 1.3, 1.9])

    H(d, '5. Step detail', 1)
    steps = [
        ('5.1 Step 0 — The account requests the RTV (the gate)', [
            ('Action', 'The KAR collects the required information in section 6 from the account — a breakdown of style, size and quantity, not an estimate — and records it on the request before anything is approved. Sales is accountable for holding the account to a real breakdown: a guesstimate is not a return request.'),
            ('Owner', 'KAR, with the KAM accountable for the breakdown.'),
            ('Clock', 'None; this is the gate. No RA number is issued for a request without a complete breakdown.'),
            ('Evidence', 'The completed request in D365, with the breakdown attached.'),
            ('If it is skipped', 'There is no expected quantity to compare the receipt against, so reporting is wrong, the credit cannot be reconciled, and the difference becomes a chargeback.'),
        ]),
        ('5.2 Step 1 — KAM approves the RTV, and the RA number is issued', [
            ('Action', 'The KAM reviews and approves the RTV against the account’s breakdown. CS then generates the RA number, uploads the return list into D365, and sends the RA number, the return list and the account guidelines to the account — by EDI through SPS Commerce where the account is EDI-enabled, otherwise by email from CS.'),
            ('Owner', 'KAM approves; CS issues and sends.'),
            ('Clock', 'RA number issued within 3 days of the KAM’s approval.'),
            ('Evidence', 'The approval timestamp and the RA number in D365, with the approved return list attached to it.'),
            ('If it is skipped', 'The account ships against nothing, and the warehouse receives a shipment with no reference to a return.'),
        ]),
        ('5.3 Step 2 — The return is received at the warehouse', [
            ('Action', 'The account ships the authorised items with the RA number on every box and pallet and a packing list in each (section 7). Our DC receives the shipment, checks it in against the RA number and timestamps the receipt in D365. A shipment that arrives unlabelled or unidentified goes to the exception route in 8.2.'),
            ('Owner', 'The account’s DC ships; our DC receives and checks in.'),
            ('Clock', 'The shipment must be received within 60 days of RA issuance. To be credited inside the RA’s own 90-day life it must be received by day 45 — see 8.4.'),
            ('Evidence', 'The receipt timestamp and the checked-in quantity in D365.'),
            ('If it is skipped', 'Inventory increases with nothing linking it to a return, and Sales, CS and Finance cannot see what came back or what it is worth.'),
        ]),
        ('5.4 Step 3 — The warehouse reports what it received to CS', [
            ('Action', 'The DC produces a per-RA receipt report — style, size and quantity received, condition, and every difference from the RA return list — and sends it to CS, attached to the RA in D365. This report, not the inventory check-in, is what CS validates.'),
            ('Owner', 'DC.'),
            ('Clock', 'Within 14 days of the receipt date.'),
            ('Evidence', 'The receipt report attached to the RA in D365.'),
            ('If it is skipped', 'The account’s packing list becomes the only version of events, and the credit is built on what the account says rather than on what was received.'),
        ]),
        ('5.5 Step 4 — The return credit is validated and issued', [
            ('Action', 'CS validates the receipt report against the RA return list and the account’s packing list, resolves any difference the same week using those three documents as evidence, and issues the credit through D365. Finance owns the credit note and the expected-return-value estimate.'),
            ('Owner', 'CS validates; Finance issues.'),
            ('Clock', 'Credit issued within 45 days of the warehouse receiving the shipment.'),
            ('Evidence', 'The credit note in D365, referencing the RA number.'),
            ('If it is skipped', 'Credit is late, the account charges back the delay, and the amount credited no longer matches what was returned.'),
        ]),
        ('5.6 Step 5 — The RA is closed at day 90', [
            ('Action', 'CS runs the open-RA report. RAs whose return has been received and credited are closed. RAs where the return has not been received and credited by day 90 are closed manually in D365, and the account is notified in writing that the RA is closed, with the reason and what is needed to raise it again. The RTV authorisation lapses with the RA.'),
            ('Owner', 'CS, with the KAR informed so the account hears it from us before it has to ask.'),
            ('Clock', 'Day 90 from RA creation.'),
            ('Evidence', 'The closed status in D365 and the notification sent.'),
            ('If it is skipped', 'RAs stay open indefinitely, the open-RA report stops meaning anything, and nobody can say what was returned, will be returned, or will not be returned.'),
        ]),
    ]
    for title, rows in steps:
        H(d, title, 2)
        table_plain(d, [[k, v] for k, v in rows], [1.15, 5.65])

    H(d, '6. Required information at the time of the request', 1)
    P(d, 'The KAR captures all of the following before the request is put forward for approval. A request without the breakdown is sent back to the account; it is not approved “pending detail”.')
    table(d, ['What the KAR must capture', 'Why it is required'], [
        ['Style, size and quantity breakdown', 'The expected return. Every later comparison — receipt, credit, chargeback — is made against this line list.'],
        ['Reason code for the return', 'Decides whether the return is authorised at all, and which cost route it takes.'],
        ['Original order references (PO and/or invoice numbers)', 'Links the return to the sale it reverses.'],
        ['The account’s ship-from DC address and a contact there', 'Where the return comes from, and who to ask when it does not arrive.'],
        ['Expected ship date', 'Lets CS and the DC plan receipt and chase before the 60-day limit rather than after it.'],
        ['Any known discrepancy or damage', 'Lets the receipt report be read against a known issue instead of looking like a new one.'],
    ], [2.5, 4.3])

    H(d, '7. Labelling and packing requirements for the account', 1)
    B(d, 'Every box and every pallet carries the RA number, printed and legible, on the outside.')
    B(d, 'A packing list goes inside each box or pallet, with a copy travelling with the shipment, listing style, size and quantity per box.')
    B(d, 'Only items on the RA return list are shipped. Anything else is an unauthorised item and is handled under 8.3.')
    B(d, 'One RA number per shipment wherever possible. If several RAs travel together, each box states which RA it belongs to and a master packing list covers the whole shipment.')
    B(d, 'Cartons are packed so that the packing list can be read without breaking the pallet down.')

    H(d, '8. Exceptions and controls', 1)
    KV(d, '8.1 Incomplete request —', 'no RA number is issued until the breakdown in section 6 is complete (step 0).')
    KV(d, '8.2 Unlabelled or unidentified shipment —', 'the DC holds the shipment as unidentified, notifies CS within 3 working days, and CS identifies it from the packing list and the account’s ship notice. If it cannot be identified within 10 working days it stays in unidentified stock and is not credited until it is identified. Decision needed: who owns the 10-working-day chase, and what happens at the end of it.')
    KV(d, '8.3 Unauthorised items —', 'not credited. The account is told in writing; the items are held for the account’s instruction for 30 days and then returned to the account at the account’s cost, or scrapped on the account’s written instruction. Decision needed: confirm the route, the cost bearer and the period.')
    KV(d, '8.4 Receipt after day 45 —', 'the shipment is received and checked in normally. The credit clock is 45 days from receipt and the RA closes at day 90, so a receipt after day 45 cannot be credited before the RA’s own closure date: the RA closes on schedule and the credit is then issued against the same RA number, carried as a named open item. The account is told in writing when the late receipt is booked in, and again when the credit is issued. This is the same rule the account-facing guidelines state in section 7. The internal working target is receipt by day 30 (calendar days), so that the 14-day report and the 45-day credit clock finish inside the RA’s life rather than on its last day; it is a working target, not a commitment to the account. Decision needed: confirm the day-30 internal target.')
    KV(d, '8.5 No-show return —', 'the RA closes at day 90, the account is notified, and a new request and a new RA number are needed if the return still stands.')
    KV(d, '8.6 Chargebacks —', 'the three documents that must agree are the RA return list (what we authorised), the account’s packing list (what the account says it shipped) and the DC receipt report (what we received). Any difference is resolved against those documents before the credit is issued, and the credit references all three. Finance reports chargeback count and value monthly with the reason for each, so the causes are fixed rather than argued.')
    KV(d, '8.7 Quantities above the authorised list —', 'the credit is issued up to the authorised quantity on the RA return list. The excess is reported to the account in writing with the receipt report, in the same week it is identified, and the excess items are then held for the account’s instruction under 8.3. This is the internal control behind the account-facing sentence in section 8 of the guidelines.')

    H(d, '9. Reporting and follow-up', 1)
    B(d, 'Weekly open-RA report from D365, run by CS: RA number, account, KAR and KAM, issue date, approved quantity and value, received quantity, credit date, age in days, status, and the owner of the next action.')
    B(d, 'Ageing buckets: 0–30, 31–45, 46–60, 61–90 and over 90 days.')
    B(d, 'The report is worked at the weekly returns call. Every RA in the 46–60 and 61–90 buckets has a named action and owner; every RA over 90 days is closed or escalated with a reason recorded.')
    B(d, 'Finance receives the monthly view: expected return value from the RA lists, credited value, and the chargeback analysis. Decision needed: the basis for expected return value (cost, net price or last invoice price).')

    H(d, '10. The ten issues and the control that answers each', 1)
    table(d, ['#', 'Issue in the current process', 'The control that answers it'], [
        ['1', 'Breakdowns missing at request; estimates accepted.', 'The step 0 gate and the section 6 checklist, with the KAM accountable for the breakdown.'],
        ['2', 'Boxes not labelled with the RA number.', 'Section 7 requirement, told to the account when the RA number is issued; the 8.2 unidentified-shipment route when it happens anyway.'],
        ['3', 'No packing list in the boxes or pallets.', 'Section 7 requirement; credit validated against the packing list and the receipt report, not against the account’s word.'],
        ['4', 'Unauthorised items shipped back.', '8.3: not credited, written notice, hold then return to the account or scrap on instruction.'],
        ['5', 'No guidelines for the account.', 'The account guidelines sent with every RA number (step 1), and the external guidelines document.'],
        ['6', 'No timeline; RAs open indefinitely; no follow-up.', 'The clocks in steps 1–5, the weekly open-RA report (section 9) and the day-90 closure rule.'],
        ['7', 'DC checks inventory in with no report back by RA.', 'Step 3: a per-RA receipt report within 14 days, attached in D365, plus the 46–60 day bucket in the weekly report.'],
        ['8', 'Finance has no basis for returning revenue.', 'The step 0 breakdown plus the receipt report and the credit note give Finance approved, received and credited value per RA; monthly view in section 9.'],
        ['9', 'Chargebacks for discrepancies.', '8.6: the three-document rule, resolved before the credit is issued; quantities above the authorised list are credited to the authorised quantity and the excess reported (8.7).'],
        ['10', 'Chargebacks for delays in credit.', 'The step 3 and step 4 clocks, the weekly ageing report, and the day-30 internal target so the clocks finish inside the RA’s life.'],
    ], [0.4, 2.8, 3.6])

    H(d, '11. Measures', 1)
    table(d, ['Measure', 'Standard', 'Owner'], [
        ['RA numbers issued within 3 days of KAM approval', 'Every RA — the clock is the standard, measured in D365 and reported weekly', 'CS'],
        ['Returns received within 60 days of RA issuance', 'Every RA — the account is told the 60-day limit with the RA number', 'KAR'],
        ['Receipt reports sent to CS within 14 days of receipt', 'Every shipment — measured in D365 and reported weekly', 'DC'],
        ['Return credits issued within 45 days of receipt', 'Every credit — measured in D365 and reported weekly', 'CS and Finance'],
        ['RAs closed by day 90', 'Every RA, with every exception named in the weekly report', 'CS'],
        ['Receipt by day 30 (calendar days) — internal working target, not a commitment to the account', 'Internal working target', 'CS and DC'],
        ['Chargebacks from return discrepancies or credit delays', 'Falling quarter on quarter, each one reported with its cause', 'Finance'],
    ], [3.0, 2.2, 1.6])

    H(d, '12. Decisions needed', 1)
    for i, txt in enumerate([
        'KAM or KAR: the brief names the KAM for the RTV approval and the KAR as a role. Confirm who approves, and whether both roles exist on every account.',
        'Whether an estimate or a range may ever be authorised in place of a breakdown, and by whom — the account-facing guidelines state plainly that they cannot be, so this stays a rule we hold unless it is changed deliberately.',
        'Day 0: I have taken RA creation as the RA number’s issue date. Confirm, or set it to the RTV request date — the 90-day clock moves with the answer.',
        'Receipt after day 45 (8.4): confirm that the credit is carried outside the closure as a named open item against the original RA number.',
        'Unauthorised items (8.3): confirm the return-to-account route, who bears the cost, and the 30-day hold.',
        'Unidentified shipments (8.2): confirm the 10-working-day route and who chases it.',
        'The day-30 internal receipt target (8.4).',
        'Finance’s basis for expected return value (section 9).',
        'Whether the external guidelines are sent with the RA number only, or also form an annex to the account agreement.',
    ], 1):
        pp = d.add_paragraph()
        pp.paragraph_format.left_indent = Inches(0.3)
        pp.paragraph_format.first_line_indent = Inches(-0.3)
        pp.paragraph_format.space_after = Pt(4)
        rr = pp.add_run('%d.' % i)
        rr.bold = True
        pp.add_run(' ' + txt)

    H(d, '13. Assumptions', 1)
    B(d, 'Every clock in this document is counted in calendar days, as given in the brief; the only working-day count is the 3-working-day notification in 8.2. The day-30 receipt figure in 8.4 and in section 11 is an internal working target in calendar days, not a commitment to the account.')
    B(d, 'The 3-day clock runs from the KAM’s approval; the 14-day and 45-day clocks run from the warehouse receipt date; the 90-day clock runs from RA creation (the RA number’s issue date).')
    B(d, 'D365 holds the timestamps — approval, receipt, credit — so each clock is measured from the system rather than from memory.')
    B(d, 'SPS Commerce carries the RA documents where the account is EDI-enabled.')
    B(d, 'The five deadlines and the ten issues are taken unchanged from the brief and the reference file; everything else here is the process built on top of them.')

    d.save(path)
    return path


# ---------------------------------------------------------------- external doc
def build_external(path):
    d = new_doc('KBA-20261225-IR-ra-guidelines-key-accounts.docx · 25 December 2026 · Ines Rocha, Kestrel Bay Advisory')
    ttl = d.add_paragraph()
    r = ttl.add_run('Return Authorisation (RA) — Guidelines for Key Accounts')
    r.bold = True; r.font.size = Pt(18); r.font.color.rgb = ACCENT
    sub = d.add_paragraph()
    rs = sub.add_run('Effective [effective date] · Version 1.0 · Questions: your Key Account Representative')
    rs.font.size = Pt(10); rs.font.color.rgb = MUTED

    H(d, '1. Why this document', 1)
    P(d, 'We are standardising how returns are requested, shipped and credited. From [effective date] every return from a key account follows the same steps, the same documents and the same dates. The aim is simple: an RA number that means something, a shipment we can identify on arrival, a credit that matches what you sent us, and a clear date for each step so neither side has to chase.')

    H(d, '2. The process and its dates at a glance', 1)
    table(d, ['Stage', 'What happens', 'Timing'], [
        ['Request', 'You send the return request with the information in section 3.', 'Before anything is authorised'],
        ['Authorisation', 'We approve the return and issue the RA number with the return list.', 'RA number within 3 days of our approval'],
        ['Shipment', 'You ship the authorised items, labelled, with packing lists.', 'Received by us within 60 days of the RA number being issued'],
        ['Receipt', 'We check the shipment in against the RA number and report what arrived.', 'Report within 14 days of receipt'],
        ['Credit', 'We validate against your packing list and the RA return list, and issue the credit.', 'Within 45 days of receipt'],
        ['Closure', 'The RA is closed; if nothing was received and credited we close it and tell you.', '90 days from the RA number being issued'],
    ], [1.5, 3.5, 1.8])

    H(d, '3. What we need from you when you request a return', 1)
    table(d, ['What we need', 'Details'], [
        ['Style, size and quantity breakdown', 'The exact items you expect to return. Estimates and ranges cannot be authorised, because the credit is reconciled against this list.'],
        ['Reason for the return', 'The reason code that applies to the return.'],
        ['Order references', 'The original PO and/or invoice numbers the return relates to.'],
        ['Ship-from location and contact', 'The DC the return ships from, and a contact there.'],
        ['Expected ship date', 'So we can plan receipt, and follow up before the 60-day limit rather than after it.'],
        ['Anything we should know', 'Known damage, shortages, or an earlier return against the same order.'],
    ], [2.4, 4.4])
    P(d, 'A request without the breakdown is returned to you for completion rather than approved as it stands: without it there is no agreed quantity to check the shipment and the credit against.')

    H(d, '4. How your RA is issued', 1)
    P(d, 'Within 3 days of our approval you receive the RA number and the return list, by EDI through SPS Commerce where your account is EDI-enabled, and by email otherwise. The RA number is the reference for the whole return: it goes on every box and pallet, on the packing list, and on every message about the return. Please do not ship before you have it, and do not use one RA number for two different returns.')

    H(d, '5. Labelling and packing requirements', 1)
    B(d, 'The RA number on every box and every pallet, printed and legible on the outside.')
    B(d, 'A packing list inside each box or pallet, with a copy travelling with the shipment, listing style, size and quantity per box.')
    B(d, 'Only the items on the RA return list.')
    B(d, 'Where several RAs travel together, each box states which RA it belongs to, with a master packing list for the shipment.')
    B(d, 'Cartons packed so the packing list can be read without breaking the pallet down.')
    P(d, 'A shipment that arrives without the RA number on it cannot be identified when it is unloaded. It is held as unidentified until it is identified, which delays both the report and the credit; we will tell you within 3 working days when that happens. [Route for a shipment that stays unidentified: to be confirmed with you.]')

    H(d, '6. What happens when your shipment arrives', 1)
    P(d, 'We check the shipment in against the RA number and report what arrived — style, size, quantity and condition, with any difference from the RA return list — within 14 days of receipt. The credit is then validated against your packing list and the RA return list and issued within 45 days of the shipment being received.')

    H(d, '7. When the RA is closed', 1)
    P(d, 'An RA is closed 90 days after it is issued. If your return has been received and credited by then, it closes as complete. If it has not been received and credited by then, it is closed manually and we write to you with the reason. Where the return has not been received at all, the authorisation lapses, and if it still stands it needs a new request and a new RA number. A return received after day 45 is still checked in normally, and the credit is then issued after the RA is closed, against the same RA number; we tell you in writing when the late receipt is booked in and again when the credit is issued. Please tell your KAR if a shipment is going to be late, so that it is planned rather than discovered.')

    H(d, '8. Items we cannot credit', 1)
    B(d, 'Items that were not on the RA return list: unauthorised, and not credited. We tell you in writing, hold them for your instruction for 30 days, and then return them to you at your cost or scrap them on your written instruction. [Hold period and cost route: to be confirmed with you.]')
    B(d, 'Items arriving without the RA number and without a packing list: held as unidentified, and not credited until they are identified.')
    B(d, 'Quantities above the authorised list: credited up to the authorised quantity, with the difference reported to you.')

    H(d, '9. Discrepancies and chargebacks', 1)
    P(d, 'Three documents decide a return: the RA return list (what we authorised), your packing list (what you shipped) and our receipt report (what we received). Where they disagree we resolve the difference against those three before the credit is issued, and the credit references the RA number. That is what prevents the chargebacks both sides have been raising — differences between what was said to be returned and what was credited, and delays in credit. If you believe a credit is wrong, raise it with your KAR quoting the RA number within 30 days of the credit note, and we answer with the three documents.')

    H(d, '10. What you receive, and when', 1)
    table(d, ['Document', 'When'], [
        ['RA number and return list', 'Within 3 days of our approval'],
        ['Receipt report', 'Within 14 days of your shipment arriving, and on request at any time'],
        ['Credit note', 'Within 45 days of receipt, referencing the RA number'],
        ['Closure notice', 'At day 90, if the return has not been received and credited'],
    ], [2.6, 4.2])

    H(d, '11. Questions', 1)
    P(d, 'Your Key Account Representative is your first point of contact for anything about a return. Please quote the RA number in every message: it is the one reference that lets us answer without a search.')
    P(d, '[KAR name and contact] · [Customer Service contact for returns]')
    P(d, '— Ines, Kestrel Bay Advisory')

    d.save(path)
    return path


if __name__ == '__main__':
    a = build_internal('files/deliverables/KBA-20261225-IR-ra-process-internal.docx')
    b = build_external('files/deliverables/KBA-20261225-IR-ra-guidelines-key-accounts.docx')
    print('built')
    print(a)
    print(b)
