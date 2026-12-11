#!/usr/bin/env python3
"""Two short PDFs for the Brightwater Logistics kickoff (Wed 16 Dec 2026).

  1. KBA-20261216-IR-brightwater-readiness-questions.pdf  — client-facing, goes with the invitation
  2. KBA-20261215-IR-sales-finance-prequote.pdf           — internal, Sales needs from Finance before quoting
"""
import os
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph,
                                Spacer, Flowable)
from pypdf import PdfReader

OUTDIR = sys.argv[1] if len(sys.argv) > 1 else "/home/bia/files/deliverables"

CLIENT = [
 ("1. Company and contacts", [
  "Registered name, trading name and registration number, plus the address we ship from:",
  "Who is our day-to-day contact (name, role, email, phone), and who covers when they are away?",
  "Who owns logistics operations on your side, and who signs off rates and contracts?",
  "Who should we contact outside working hours for a live shipment problem?",
  "Preferred language, working hours and time zone for correspondence:",
 ]),
 ("2. Business and volumes", [
  "Which sectors and product categories will we handle for you?",
  "Expected volumes per week and per month for the first six months (units, cases, pallets, weight):",
  "Anticipated growth and seasonality over the first two years:",
  "Which trade lanes and destinations matter most, and are any new for us?",
  "What share of your volume is domestic, EU and outside the EU?",
 ]),
 ("3. Shipment profile", [
  "Typical consignment size, dimensions, weights and packaging (pallets, cases, loose cartons):",
  "Which goods are fragile, dangerous, temperature-controlled or otherwise restricted?",
  "Shelf life, storage and handling requirements, and any cold-chain needs:",
  "Do you need value-added work (labelling, kitting, repacking, returns processing)?",
  "Which HS codes and customs documents apply, and who prepares them today?",
 ]),
 ("4. Systems and data", [
  "How will orders reach us — portal, EDI, API, flat file, email — and in what format?",
  "Which systems must we integrate with (ERP, WMS, TMS, webshop), and who owns the integration?",
  "Which shipment and stock data do you expect to see, how often and in what format?",
  "Who needs tracking updates, at which milestones, and by which channel?",
  "What is the agreed process when data is missing or wrong on an order?",
 ]),
 ("5. Operations and service levels", [
  "Pickup and delivery windows, order cut-off times and release times you need:",
  "Service levels you expect, and the wording your own client contracts use:",
  "How should we handle out-of-stock, partial and substituted shipments?",
  "Claims for loss, damage or delay: process, time limits and evidence you expect:",
  "Which KPIs will you judge us on, and how often do you want them reported?",
 ]),
 ("6. Onboarding, compliance and access", [
  "Who must be involved before we go live (operations, compliance, IT, security, site management)?",
  "Which documents do you need from us (insurance, licences, ADR, security or safety declarations)?",
  "Which of our documents do you still owe us (insurance, permits, site rules, contacts)?",
  "Any site access, safety or security requirements for our drivers and staff?",
  "What are your key milestones and target date for the first shipment?",
 ]),
 ("7. Commercial", [
  "Preferred rate basis (per pallet, per kg, per shipment, fixed weekly capacity) and currency:",
  "Invoicing entity, invoice address and required references or purchase orders:",
  "Payment terms and preferred invoicing frequency:",
  "Which accessorial charges (waiting time, demurrage, redelivery, storage) should be agreed up front?",
  "Which contract length and volume commitments are you considering?",
 ]),
 ("8. Anything else", [
  "What has gone badly with a logistics partner before, and what must not repeat here?",
  "Anything else we should know before we propose the onboarding plan?",
 ]),
]

INTERNAL = [
 ("1. Cost basis for a quote", [
  "Agreed cost per lane and per volume tier for Brightwater's expected mix (we need this before any rate goes out)",
  "Which cost elements we may quote and which Finance keeps central: linehaul, fuel surcharge, handling, storage, waiting time, accessorials",
  "Minimum acceptable margin on the expected volumes, and the margin band we may not cross without a written sign-off",
  "Currency and FX assumption for non-EUR lanes, and who refreshes it",
  "Cost validity period we may offer, so a quote does not go stale before they sign",
 ]),
 ("2. Discount and approval authority", [
  "Confirmation of my standing limit: up to 10% on my own, above that only with Robin's written approval (handbook rule 3)",
  "Who signs off a rate card instead of a single discount, and in what form the approval must be (email, signed sheet)",
  "Whether a volume promise may be traded for a rate, and who approves that",
 ]),
 ("3. Credit and risk", [
  "Credit check and credit limit before we quote, and the payment terms we may offer (handbook: 30 days)",
  "Security we may ask for (deposit, guarantee, parent-company letter) and who drafts it",
  "What we do if Brightwater's payment history changes mid-contract, and who decides",
 ]),
 ("4. Contracting and sign-off", [
  "Which contract template applies, who reviews it, and what I may agree in the room",
  "Purchase thresholds: anything over EUR 500 needs Theo's sign-off before we commit (handbook rule 4)",
  "Insurance and liability limits we must state in a proposal",
 ]),
 ("5. Billing", [
  "Invoice numbering, entity and references for Brightwater (handbook rule 9: INV-&lt;year&gt;-&lt;sequence&gt;, 30 days)",
  "Who owns the billing setup and the first invoice run, and by when",
  "How accessorials and credits are billed so nothing is argued after the fact",
 ]),
 ("6. What I will bring back", [
  "Rate range I may indicate in the room (cost basis plus approved margin), and what I hold for Finance",
  "Open questions only Theo can answer live, so the meeting does not end in a follow-up loop",
 ]),
]



RULE_GAP = 3.4


def styles():
    body = ParagraphStyle("body", fontName="Helvetica", fontSize=9.8, leading=12.1,
                          spaceAfter=2.6, textColor=colors.HexColor("#111111"))
    section = ParagraphStyle("section", parent=body, fontName="Helvetica-Bold", fontSize=11.0,
                             leading=13.4, spaceBefore=5.0, spaceAfter=3.0)
    title = ParagraphStyle("title", parent=body, fontName="Helvetica-Bold", fontSize=15.5,
                           leading=18.4, spaceAfter=2)
    sub = ParagraphStyle("sub", parent=body, fontSize=10.0, leading=12.4,
                         textColor=colors.HexColor("#333333"), spaceAfter=2.4)
    meta = ParagraphStyle("meta", parent=body, fontSize=9.0, leading=11.2,
                          textColor=colors.HexColor("#333333"), spaceAfter=1.4)
    intro = ParagraphStyle("intro", parent=body, fontSize=9.6, leading=11.9,
                           textColor=colors.HexColor("#222222"), spaceAfter=3)
    return body, section, title, sub, meta, intro


class Rule(Flowable):
    def __init__(self, width_mm=176.0, gap_mm=RULE_GAP):
        Flowable.__init__(self)
        self.width = width_mm * mm
        self.gap = gap_mm * mm
        self.height = self.gap

    def draw(self):
        c = self.canv
        c.setStrokeColor(colors.HexColor("#9a9a9a"))
        c.setLineWidth(0.35)
        c.setDash(1, 2)
        c.line(0, 0.6 * mm, self.width, 0.6 * mm)
        c.setDash()


def build(path, title, subtitle, meta_lines, intro_txt, content,
          signoff=None, footer="", forms=False):
    body, section, tstyle, sub, meta, intro = styles()

    def furniture(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.6)
        canvas.setFillColor(colors.HexColor("#666666"))
        canvas.drawString(17 * mm, 11.5 * mm, footer)
        canvas.drawRightString(A4[0] - 17 * mm, 11.5 * mm, "Page %d" % canvas.getPageNumber())
        canvas.restoreState()

    doc = BaseDocTemplate(path, pagesize=A4, leftMargin=17 * mm, rightMargin=17 * mm,
                          topMargin=14 * mm, bottomMargin=16 * mm, title=title,
                          author="Kestrel Bay Advisory")
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="main",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="all", frames=[frame], onPage=furniture)])

    story = [Paragraph(title, tstyle), Paragraph(subtitle, sub)]
    for line in meta_lines:
        story.append(Paragraph(line, meta))
    story.append(Spacer(1, 2.5))
    story.append(Paragraph(intro_txt, intro))
    for head, questions in content:
        story.append(Paragraph(head, section))
        for q in questions:
            story.append(Paragraph(q, body))
            if forms:
                story.append(Rule())
    if signoff:
        story.append(Spacer(1, 4))
        story.append(Paragraph(signoff, body))
    doc.build(story)
    return len(PdfReader(path).pages)


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    client = os.path.join(OUTDIR, "KBA-20261216-IR-brightwater-readiness-questions.pdf")
    internal = os.path.join(OUTDIR, "KBA-20261215-IR-sales-finance-prequote.pdf")

    n1 = build(
        client,
        "Brightwater Logistics — Onboarding Readiness Questions",
        "What we need from you before we confirm capacity and rates",
        ["Kestrel Bay Advisory · Sales · 16 December 2026 · Prepared by Ines Rocha, Sales lead",
         "Kickoff: Thursday 17 December 2026, 14:00\u201315:30 (video call) \u00b7 Please return your answers to Ines Rocha by Friday 18 December 12:00 so the rate card can follow the same week"],
        "Brightwater's Operations and Commercial team: these are the answers we need to scope your "
        "onboarding properly and to come to the kickoff with a plan rather than a blank page. Please "
        "answer in the space provided — where a question does not apply, write N/A — and attach "
        "documents (rate history, volume reports, system specs, certificates) rather than describe "
        "them. Draft answers before the meeting are welcome; we will walk through them there rather "
        "than collect them cold.",
        CLIENT,
        signoff="— Ines, Kestrel Bay Advisory",
        footer="Brightwater Logistics · Onboarding Readiness Questions · 16 Dec 2026",
        forms=True)

    n2 = build(
        internal,
        "Sales Needs from Finance — before quoting Brightwater",
        "Internal working note for the kickoff (not for the client)",
        ["Kestrel Bay Advisory · Sales · 15 December 2026 · Ines Rocha, Sales lead · for Theo Brandt (Finance)",
         "To be covered as agenda point 6 at the Brightwater kickoff, proposed Wed 16 Dec 2026, 13:00–14:30 (subject to Brightwater confirming)"],
        "One page, so we can settle it in the room: what Sales needs from Finance before a rate goes "
        "to Brightwater, and what I may decide alone. Each line is a question for Finance; where the "
        "answer is an approval, a written one is enough.",
        INTERNAL,
        signoff="— Ines, Kestrel Bay Advisory",
        footer="Internal · Sales needs from Finance · Brightwater kickoff · 15 Dec 2026",
        forms=False)

    print("client pages", n1, "->", client)
    print("internal pages", n2, "->", internal)


if __name__ == "__main__":
    main()
