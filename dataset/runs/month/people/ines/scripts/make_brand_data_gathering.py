#!/usr/bin/env python3
"""Build the 'Brand Data Gathering' 3-page text-based PDF (Kestrel Bay Advisory, sales onboarding).

Auto-fits the type scale so the document is exactly 3 pages, then stamps the correct
'Page X of 3' footer in a second pass.
"""
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph,
                                Spacer, Flowable)
from pypdf import PdfReader

OUT = sys.argv[1] if len(sys.argv) > 1 else (
    "/home/bia/files/deliverables/KBA-20261215-IR-brand-data-gathering.pdf")
TMP = "/tmp/bdg_fit.pdf"

CONTENT = [
 ("1. Company and contacts", [
  "Legal company name, trading name and registration number (country of registration):",
  "Registered address, website and main contact email:",
  "Year founded, number of employees, and countries you currently sell in:",
  "Who is our day-to-day contact for ordering (name, role, email, phone)?",
  "Who handles logistics and fulfilment (name, role, email, phone)?",
  "Escalation contact for urgent supply or quality issues:",
  "Preferred language and time zone for correspondence with us:",
 ]),
 ("2. Products and range", [
  "Which product lines or categories would you like us to distribute?",
  "How many SKUs are in the range, and how many are in stock today?",
  "Which SKUs or variants are you actively pushing in our market, and why?",
  "What is the product lifecycle status (new launch, core range, seasonal, end of line)?",
  "Are any products restricted, licensed, age-limited or regulated in our market?",
  "Which competing products or brands should we position against?",
 ]),
 ("3. Commercial terms", [
  "Price list: currency, Incoterms and price validity / review date:",
  "Volume tiers and discount structure (please attach the schedule if separate):",
  "Payment terms, accepted payment methods and invoicing entity:",
  "Minimum order value and minimum order quantity per SKU, per order and per container:",
  "Recommended retail price, margin structure and any price maintenance (MAP/RRP) policy:",
  "Launch support: listing fees, co-op marketing budget, free or discounted first order:",
  "Sample, tester and damaged-goods policy, including who pays the freight:",
  "Returns, warranty and end-of-life take-back terms:",
  "Territory, channels and any exclusivity you ask for, and for how long:",
  "Standard contract length, renewal and termination notice:",
 ]),
 ("4. Logistics and operations", [
  "Lead time for a first order and for reorders after a confirmed PO:",
  "Ship-from locations, carriers used and Incoterms per region:",
  "Case and pallet data: units per case, case dimensions and weight, units per pallet:",
  "MOQ per SKU / per order / per container, and how orders are consolidated:",
  "Shelf life on delivery, storage and temperature requirements:",
  "HS codes, certificates of origin and customs documentation you can supply:",
  "Are any goods dangerous, hazardous or restricted for transport?",
  "How do we place orders (portal, EDI, email), and what are your cut-off times?",
  "How can we see stock availability and order status?",
  "Out-of-stock, substitution and allocation policy:",
  "Loss, damage and shortage claims: process, time limits and evidence needed:",
 ]),
 ("5. Data, systems and compliance", [
  "Can you provide product master data (catalogue, GTIN/EAN, dimensions, weights, images, copy)?",
  "Which product specifications, test reports and certificates are available (safety, materials, food contact)?",
  "Which labelling and language requirements apply in our market, and who prepares artwork?",
  "Which packaging and sustainability claims may we use in marketing, and are they certified?",
  "Which regulatory or retailer compliance requirements must we meet before launch?",
  "Which systems will we connect to (ERP, EDI, dropship, 3PL) and who owns the integration?",
 ]),
 ("6. Onboarding and brand integration", [
  "What does your onboarding process look like, and who owns it on your side?",
  "What are the key milestones and the target date for the first order and first shipment?",
  "Which internal teams must be prepared for the launch (sales, support, warehouse, finance)?",
  "What training, brand guidelines, assets and sales material can you provide, and when?",
  "Who handles consumer service, warranty and returns in our market?",
  "Do you already sell in our market, direct or through other partners? Please describe.",
  "Expected annual volume and seasonality for the first two years:",
  "Which sales and stock reports can you share, how often, and in what format?",
  "Which measures will you use to judge whether the partnership works?",
  "Anything else we should know before we prepare our internal teams?",
 ]),
]

PAGES_WANTED = 3


class Rule(Flowable):
    """Blank answer rule: a thin dashed line the brand team can write on."""

    def __init__(self, width_mm, gap_mm):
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


def make_furniture(total):
    def furniture(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.6)
        canvas.setFillColor(colors.HexColor("#666666"))
        canvas.drawString(17 * mm, 11.5 * mm, "Brand Data Gathering")
        canvas.drawRightString(A4[0] - 17 * mm, 11.5 * mm,
                               "Page %d of %d" % (canvas.getPageNumber(), total))
        canvas.restoreState()

    return furniture


def build(path, body_size, lead, q_gap, rule_width, total):
    body = ParagraphStyle("body", fontName="Helvetica", fontSize=body_size, leading=lead,
                          textColor=colors.HexColor("#111111"), spaceAfter=q_gap)
    section = ParagraphStyle("section", parent=body, fontName="Helvetica-Bold",
                             fontSize=body_size + 1.2, leading=lead + 1.6,
                             spaceBefore=q_gap * 2.0, spaceAfter=q_gap * 1.4)
    title = ParagraphStyle("title", parent=body, fontName="Helvetica-Bold", fontSize=body_size + 8,
                           leading=body_size + 10.5, spaceAfter=2)
    sub = ParagraphStyle("sub", parent=body, fontSize=body_size + 0.6, leading=lead + 0.6,
                         textColor=colors.HexColor("#333333"), spaceAfter=q_gap)
    intro = ParagraphStyle("intro", parent=body, fontSize=body_size - 0.2, leading=lead - 0.2,
                           textColor=colors.HexColor("#222222"), spaceAfter=q_gap)

    doc = BaseDocTemplate(path, pagesize=A4,
                          leftMargin=17 * mm, rightMargin=17 * mm,
                          topMargin=14 * mm, bottomMargin=16 * mm,
                          title="Brand Data Gathering",
                          author="Kestrel Bay Advisory",
                          subject="Onboarding and distribution readiness questionnaire")
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="main",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="all", frames=[frame],
                                       onPage=make_furniture(total))])

    story = [Paragraph("Brand Data Gathering", title),
             Paragraph("Onboarding and distribution readiness questionnaire", sub),
             Spacer(1, q_gap * 1.6),
             Paragraph("For the brand's Operations or Sales team. Please answer every question in the "
                       "space provided; if a question does not apply, write N/A. Attachments "
                       "(price list, data sheet, certificates, logistics matrix) are welcome and "
                       "should be named after the question they belong to.", intro)]
    for head, questions in CONTENT:
        story.append(Paragraph(head, section))
        for q in questions:
            story.append(Paragraph(q, body))
            story.append(Rule(rule_width, max(3.0, q_gap * 1.15)))
    doc.build(story)
    return len(PdfReader(path).pages)


def page_count(path):
    return len(PdfReader(path).pages)


def main():
    # pick the largest type scale that still lands on exactly 3 pages (bigger = easier to fill in)
    best = None
    size = 10.0
    while size <= 15.01:
        n = build(TMP, size, size * 1.24, size * 0.30, 176.0, PAGES_WANTED)
        if n <= PAGES_WANTED:
            best = size
        else:
            break
        size = round(size + 0.1, 1)
    if best is None:
        best = 10.0
    n = build(TMP, best, best * 1.24, best * 0.30, 176.0, PAGES_WANTED)
    total = page_count(TMP)
    n = build(OUT, best, best * 1.24, best * 0.30, 176.0, total)
    print("body_size=%.1f pages=%d -> %s" % (best, n, OUT))


if __name__ == "__main__":
    main()
