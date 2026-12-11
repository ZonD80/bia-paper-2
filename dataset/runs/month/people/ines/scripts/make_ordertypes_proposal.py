#!/usr/bin/env python3
"""Build the ERP order-types proposal (Word) for Robin, 23 Dec 2026.
Source of truth: files/inbox/web/root/Order Types & Challenges.docx
"""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUT = "/home/bia/files/deliverables/KBA-20261223-IR-order-types-proposal.docx"


doc = Document()

# --- base styles ---
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(10.5)
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.08

for name, size in (("Heading 1", 15), ("Heading 2", 12.5), ("Heading 3", 11)):
    s = doc.styles[name]
    s.font.name = "Calibri"
    s.font.size = Pt(size)
    s.font.color.rgb = RGBColor(0x1F, 0x30, 0x46)

sec = doc.sections[0]
sec.left_margin = sec.right_margin = Inches(0.85)
sec.top_margin = Inches(0.7)
sec.bottom_margin = Inches(0.7)

footer = sec.footer.paragraphs[0]
footer.text = "KBA-20261223-IR-order-types-proposal  ·  Ines Rocha, Kestrel Bay Advisory  ·  23 December 2026"
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
for r in footer.runs:
    r.font.size = Pt(7.5)
    r.font.color.rgb = RGBColor(0x60, 0x60, 0x60)


def H(text, level=1):
    doc.add_heading(text, level=level)


def P(text, bold=False, italic=False, style=None):
    p = doc.add_paragraph(style=style) if style else doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    return p


def B(text, bold_lead=None):
    p = doc.add_paragraph(style="List Bullet")
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
        p.add_run(text)
    else:
        p.add_run(text)
    return p


def TABLE(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        r = hdr[i].paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(9.5)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(val))
            r.font.size = Pt(9.5)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    doc.add_paragraph()
    return t


# ----------------------------------------------------------------- cover
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.LEFT
r = p.add_run("ERP Order Types for Clear Key Account Reporting")
r.bold = True
r.font.size = Pt(20)
r.font.color.rgb = RGBColor(0x1F, 0x30, 0x46)
P("A proposal to add and change order types so the order book can be read by every function "
  "without interpretation", italic=True)
P("Prepared by Ines Rocha, Sales lead · Kestrel Bay Advisory · 23 December 2026", bold=True)
P("For: project managers and leadership team")
P("Basis: the reference file “Order Types, Entry & Functionalities”, current order types "
  "Pre-Order / Re-Order / Bulk, and the challenges recorded in it. Nothing in this proposal "
  "replaces the existing three types; it clarifies them and adds four.")
P("Abbreviations: KA = Key Accounts · KAM = Key Account Manager · PO = Purchase Order · "
  "EDI = electronic data interchange · DC = distribution centre · SO = sales order · "
  "ATS = available to sell.")

# ----------------------------------------------------------------- 1
doc.add_page_break()
H("1. Executive summary", 1)
P("The order book is currently read by interpretation rather than by definition. The same three "
  "order types carry committed buys, chase asks and forecasted reserve; a committed buy from our "
  "largest account is held as a placeholder and cancelled by hand when the real orders arrive; and "
  "an order type cannot be corrected once it is in the system. The result is an order book that "
  "overstates demand, a cancellation report that moves for the wrong reason, and four functions "
  "each asking a different person what a number means.")
P("The proposal is deliberately small: four new order types, four controls and two "
  "clarifications of types we already use.")
B("a committed buy that is not yet ship-ready, broken out across DCs and stores later, "
  "held as a parent that reduces itself instead of a placeholder that has to be cancelled "
  "(Allocated Pre-Order).", bold_lead="Add — ")
B("the ship-ready order that arrives by EDI ahead of the ship date and consumes that parent, "
  "so the same units are never counted twice (Pre-Order Release).", bold_lead="Add — ")
B("demand met outside US stock, with its own lead times and its own reporting line "
  "(Direct Ship Order).", bold_lead="Add — ")
B("off-price movement of carryover and end-of-life stock, kept out of full-price "
  "sell-through and launch allocation (Stock Clearance Order).", bold_lead="Add — ")
B("EDI orders land as drafts and confirm on validation or KAM review; an order type can be "
  "changed by a KAM with a reason code and an audit trail; validation sits at the door, per "
  "account; and a parent order reduces itself automatically and is never cancelled by hand.",
  bold_lead="Control — ")
B("Bulk becomes Forecast Bulk (it is a forecast, not a commitment), and Re-Order must name "
  "its supply source (Forecast Bulk, ATS or Direct Ship).", bold_lead="Clarify — ")
P("Each addition closes a named reporting gap from the reference file, and no addition is a rename "
  "for its own sake. Section 6 shows what each function sees once the model is in place; "
  "section 7 works the largest-account case through end to end; section 8 sets out the rollout, "
  "its measures and the decisions we need from leadership.")

# ----------------------------------------------------------------- 2
H("2. What we have today, and where reporting breaks", 1)
P("The three current types are sound in intent. The failures come from what they are asked to carry "
  "and from the fact that an entry cannot be corrected.")
TABLE(
    ["Current type", "Intended meaning", "Where it breaks today"],
    [
        ["Pre-Order",
         "A finalised PO entered or received by EDI under the shipping DC at the sell-in deadline; "
         "committed, guaranteed inventory; revenue we rely on and report against.",
         "It assumes the order is ship-ready. When the account commits ahead of season and allocates "
         "later (7 DCs, up to 200 stores), the committed buy arrives as something that cannot be "
         "shipped and gets held as a placeholder."],
        ["Re-Order",
         "Business above the committed buy — a chase opportunity driven by sell-through; may consume "
         "Bulk or rely on ATS.",
         "Chase is recorded, but not what the chase was served from. A re-order that came out of "
         "forecast reserve and one that came out of available stock look identical in the book."],
        ["Bulk",
         "Reserve stock a KAM believes will be needed for in-season chase; re-orders search and "
         "consume it, balancing automatically.",
         "One word carries two jobs — forecast reserve and parent-account bulk. A forecast can be read "
         "as a commitment, and committed pre-orders held as bulks lose their identity."],
    ],
    widths=[1.1, 2.6, 3.0],
)
H("2.1  The three failures the file records", 2)
B("A committed buy that is not ship-ready is held as a parent placeholder and cancelled by hand "
  "when the allocated orders arrive. The manual step is missed, the order book is inflated, and "
  "Pre-Order cancellation reporting moves for a reason that is not a real cancellation.",
  bold_lead="The placeholder problem. ")
B("Order types cannot be changed in the new system. Accounts send POs by EDI with the wrong type, "
  "or the mapping is wrong, and the error stays in the book — skewing the Re-Order/Pre-Order mix, "
  "allocation prioritisation and bulk reduction.",
  bold_lead="The correction problem. ")
B("Four functions need four different cuts of the same book: what the account bought in versus "
  "chased (KAM), committed versus chase versus forecasted versus outside-US-stock (demand "
  "planning), true shippable quantities by month (logistics), committed and prioritised versus "
  "Re-Order (Sales Ops and Customer Service). Today none of those cuts is a property of the data; "
  "each one is an enquiry.",
  bold_lead="The interpretation problem. ")

# ----------------------------------------------------------------- 3
doc.add_page_break()
H("3. Proposed new order types", 1)
P("Four additions, in addition to Pre-Order, Re-Order and Bulk. Each is defined by what it means "
  "for the account’s commitment, not by how it is keyed in.")

H("3.1  Allocated Pre-Order (Parent)", 2)
B("A committed buy from a KA, received within the sell-in deadline, that is not yet ship-ready "
  "because the account will break it out across its DCs and stores later. One parent record per "
  "account, season and programme.", bold_lead="Definition. ")
B("It is a parent, not a shippable order: it reserves no inventory, creates no shipping "
  "requirement and cannot be cancelled. Pre-Order Release orders (3.2) reduce it line by line, and "
  "it closes at zero when allocation is complete.", bold_lead="How it behaves. ")
B("The largest-account failure mode disappears: the committed buy is never cancelled, so the "
  "order book carries committed units once and the Pre-Order cancellation report only moves for "
  "real cancellations. The account’s commitment stays visible for the whole season.",
  bold_lead="What it fixes. ")
B("It makes “committed” a property of the order type rather than a judgement held in a "
  "spreadsheet, which is what allows demand planning and logistics to trust the quantity without "
  "asking who entered it. The file already names this case as a prime candidate for the existing "
  "bulk sales order option, so it needs no new machinery: the parent reduces as the releases "
  "arrive instead of being cancelled by hand.", bold_lead="Why this type. ")

H("3.2  Pre-Order Release (Ship-Ready)", 2)
B("The ship-ready order that arrives by EDI 30–45 days ahead of the ship date, carrying the DC and "
  "store allocation that comes off an Allocated Pre-Order parent.", bold_lead="Definition. ")
B("It must reference its parent and it reduces the parent automatically as it is entered or "
  "received. For allocation, prioritisation and launch it behaves exactly as a Pre-Order does "
  "today; it releases against the DC named on it.", bold_lead="How it behaves. ")
B("It removes the double count that comes from holding both the parent and the allocated orders "
  "in the book, and it gives logistics a clean shippable set: release orders are the shipping "
  "requirement, the parent never is.", bold_lead="What it fixes. ")
B("Splitting the commitment from its release is what makes one parent order able to serve both "
  "reporting (committed revenue) and operations (what ships this month) without a manual step "
  "in between.", bold_lead="Why this type. ")

H("3.3  Direct Ship Order (Non-US Stock)", 2)
B("Demand met outside US stock — supplied direct from a vendor or factory to the account or its "
  "DCs, or goods that never enter our distribution centres.", bold_lead="Definition. ")
B("It is excluded from US inventory and DC capacity planning, and it carries its own lead "
  "times and cut-offs. It reports as its own demand and revenue line.", bold_lead="How it behaves. ")
B("Demand planning’s requirement — to separate orders “not accommodated through US-Stock” — has "
  "no home today; that volume is smeared across Re-Orders and Bulks, where it quietly inflates "
  "stock-based reporting and is planned as though we were shipping it ourselves.",
  bold_lead="What it fixes. ")
B("It is a different promise to the customer with a different clock. A single type keeps it out "
  "of the stock conversation without anyone having to remember which accounts use it.",
  bold_lead="Why this type. ")

H("3.4  Stock Clearance Order", 2)
B("An order for carryover, closeout or end-of-life stock sold off-price to move it.",
  bold_lead="Definition. ")
B("Tagged to a clearance programme; still an order against the account, with its own approval "
  "route. It is kept out of full-price sell-through, launch allocation and core margin reporting.",
  bold_lead="How it behaves. ")
B("Clearance volume currently distorts sell-through and, through it, the reading of Re-Order "
  "behaviour. KAMs need to show these opportunities by name, and today there is no name to use.",
  bold_lead="What it fixes. ")
B("One tag separates “the account bought in”, “the account chased” and “we moved stock”, which is "
  "precisely the KAM’s own test: look at a season and know what was bought in versus chased, and "
  "review the special opportunities without investigating a PO.", bold_lead="Why this type. ")

H("3.5  The four additions at a glance", 2)
TABLE(
    ["Order type", "What it means", "Committed?", "Ships from US stock?", "Primary reporting use"],
    [
        ["Allocated Pre-Order (Parent)", "Committed buy, allocation to follow", "Yes", "Not yet — parent", "Committed revenue; cancellation reporting"],
        ["Pre-Order Release (Ship-Ready)", "The allocated, shippable order", "Yes", "Yes", "Shipping plan by month; allocation priority"],
        ["Direct Ship Order", "Demand met outside US stock", "Yes (as demand)", "No", "Non-stock demand and revenue"],
        ["Stock Clearance Order", "Off-price movement of old stock", "No", "Yes", "Clearance volume, kept out of sell-through"],
    ],
    widths=[1.4, 1.6, 0.85, 1.05, 1.9],
)

# ----------------------------------------------------------------- 4
doc.add_page_break()
H("4. Changes to the types we already use", 1)
P("Two clarifications, and one type we leave exactly as it stands. None of this changes what "
  "the business does; each clarification changes what the book says.")
H("4.1  Bulk becomes Forecast Bulk", 2)
P("Bulk is a forecast of the stock a KAM believes will be needed to serve in-season chase. Calling "
  "it Forecast Bulk is the file’s own proposal and it is the right one: it stops a forecast being "
  "read as a commitment, and it separates the forecast reserve from the parent-account bulk that "
  "Re-Orders consume. Mechanically nothing changes — Re-Orders still search and balance against it "
  "— but consumption reporting becomes readable: how much chase did we cover from forecast, and "
  "how much came from elsewhere.")
H("4.2  Re-Order names its supply source", 2)
P("A Re-Order stays what it is — demand above the committed buy, driven by sell-through — but it "
  "must record where it was served from: Forecast Bulk, ATS, or Direct Ship. This is the single "
  "change that makes the KAM’s question answerable (“what did they chase, and could we serve "
  "it?”) and it is what stops a non-stock sale being reported as if it came off our shelves.")
H("4.3  Pre-Order keeps its meaning, and gains a sibling", 2)
P("Pre-Order continues to mean a committed, ship-ready buy received within the deadline. The "
  "allocated case is not a variant of it to be keyed loosely; it is Allocated Pre-Order plus "
  "Pre-Order Release. Keeping the three original types untouched matters: the accounts and "
  "mappings built on them keep working.")

# ----------------------------------------------------------------- 5
H("5. Controls that make the types hold", 1)
P("New types fail if an entry cannot be corrected. The reference file asks two direct questions: "
  "should orders arrive as drafts and confirm only after review, and can the system allow changes? "
  "The recommendation on both is yes — with the qualification that a review queue must not become "
  "the new manual step.")
H("5.1  EDI orders arrive as Draft — Pending Review", 2)
B("Inbound EDI orders land as drafts. They confirm automatically when the mapping and validation "
  "rules pass for that account; they are held for KAM review only when a rule fails (unknown "
  "account template, type not expected for that account, quantity or date outside tolerance, "
  "parent not found).", bold_lead="")
B("A human queue for every order would recreate the problem the ERP was bought to solve. "
  "Auto-confirmation on clean data, review on exceptions, is the only version of this control "
  "that scales.", bold_lead="Why auto-confirmation: ")
H("5.2  An order type can be changed, with a reason code and an audit trail", 2)
B("A KAM may correct the type on an order, choosing a reason code (EDI mapping error, wrong "
  "account template, account changed the order, entry error). The change is logged with who and "
  "when, and the original type stays visible in the audit view.", bold_lead="")
B("Forbidding correction does not prevent errors; it prevents their correction, and it pushes the "
  "true number back into private spreadsheets. The reporting risk is not the correction, it is the "
  "uncorrected entry.", bold_lead="Why allow it: ")
H("5.3  Validation at the door", 2)
B("Per-account EDI templates with type rules (which types an account may send, in what pattern), "
  "tolerance checks against the account’s open commitment, and a parent-link check for releases. "
  "Failures route to the review queue rather than into the book.", bold_lead="")
H("5.4  Automatic reduction, and one thing that is forbidden", 2)
B("Releases reduce their parent automatically, in the same event that creates them; a release with "
  "no parent is flagged rather than accepted; a parent cannot be cancelled manually — it can only "
  "be reduced to zero by its releases or closed by an authorised write-off with a reason code.",
  bold_lead="")
TABLE(
    ["Control", "Problem it closes", "Who acts"],
    [
        ["Draft — Pending Review with auto-confirmation", "Mis-typed or mis-mapped EDI entries entering the book", "System; KAM on exceptions"],
        ["Type change with reason code and audit", "“We are currently unable to change the order type manually”", "KAM"],
        ["Per-account validation rules", "Wrong order type for the account; impossible quantities", "System; Sales Ops"],
        ["Automatic parent reduction; no manual parent cancellation", "Inflated book and skewed cancellation reporting", "System"],
    ],
    widths=[2.3, 2.8, 1.6],
)

# ----------------------------------------------------------------- 6
doc.add_page_break()
H("6. What each function sees afterwards", 1)
P("The test of this proposal is whether each function can answer its own question from the book "
  "without asking anyone. That is the mapping below.")
TABLE(
    ["Function", "What the file says they need", "What the book gives them"],
    [
        ["KAM",
         "Look at a past season and know what the account bought into versus what they chased; "
         "review special opportunities (direct shipments, stock clearance).",
         "Allocated Pre-Order + Pre-Order Release = bought in; Re-Order = chased, with its source "
         "named; Direct Ship and Stock Clearance = the special opportunities, by name."],
        ["Demand planning",
         "Differentiate committed buys, chase asks, forecasted amounts and orders not accommodated "
         "through US stock.",
         "One type per category: Allocated Pre-Order (committed), Re-Order (chase), Forecast "
         "Bulk (forecast), Direct Ship (outside US stock). Forecast Bulk is explicitly a forecast "
         "and never reads as committed demand."],
        ["Logistics",
         "Confidence in order-book quantities; plan shipping resources by month; no inflated book.",
         "Pre-Order Release is the shipping requirement; the parent is not. No placeholder survives "
         "to be shipped by mistake."],
        ["Sales Ops and Customer Service",
         "Know which orders are committed buys and more highly prioritised for launch, versus "
         "Re-Orders.",
         "Committed is a type, not a judgement; priority follows the type plus the release date, "
         "with clearance stock excluded from launch allocation."],
    ],
    widths=[1.3, 2.7, 2.7],
)

# ----------------------------------------------------------------- 7
H("7. The largest-account case, worked through", 1)
P("This is the case the reference file describes — our largest account, Harbor & March: a PO "
  "received ahead of season within the deadline, later broken out across its 7 DCs and up to "
  "200 stores (200 SOs) before release.")
TABLE(
    ["Step", "Today", "With the proposal"],
    [
        ["Pre-season order received",
         "Entered as a Pre-Order under the parent account; it is not ship-ready.",
         "Entered as an Allocated Pre-Order (Parent): committed, not shippable, cannot be cancelled."],
        ["Allocation to DCs and stores",
         "Happens in the account’s own systems; we wait for the allocated orders.",
         "Unchanged — we still wait, but the commitment is visible while we wait."],
        ["Ship-ready orders arrive by EDI",
         "Entered as new orders while the parent placeholder still sits in the book.",
         "Entered as Pre-Order Releases, each linked to the parent; each reduces the parent "
         "automatically."],
        ["Clearing the parent",
         "The placeholder is cancelled by hand — a manual step that is often missed, inflating the "
         "book and skewing cancellation reporting.",
         "Nothing to do: the parent closes at zero as the last release lands."],
        ["What the reports say",
         "Committed revenue and a phantom parent; cancellations that are not cancellations.",
         "Committed revenue, a shippable set by month, and a cancellation report that only moves "
         "for real cancellations."],
    ],
    widths=[1.5, 2.5, 2.7],
)

# ----------------------------------------------------------------- 8
doc.add_page_break()
H("8. Rollout, measures and decisions needed", 1)
H("8.1  Rollout in four steps", 2)
B("Agree and lock the type definitions, the reason codes and the validation rules (this "
  "document, plus the mapping table).", bold_lead="1. ")
B("Update and test the EDI templates per account, starting with the largest account and its "
  "allocation pattern.", bold_lead="2. ")
B("Pilot on one account for one month, with the reporting views built for the four functions "
  "before the pilot starts, not after.", bold_lead="3. ")
B("Roll out account by account with KAM training; keep the old types live throughout so no "
  "account is broken by the change.", bold_lead="4. ")
H("8.2  What we will measure", 2)
B("Order-book inflation: committed units held more than once (target: zero after the pilot account).")
B("Manual parent cancellations per month (target: zero; the type removes the step).")
B("Mis-typed orders found in review, and corrections made with a reason code.")
B("Time to answer each function’s standing question — the four in section 6 — as an enquiry count.")
B("Re-Order coverage split: forecast reserve versus ATS versus Direct Ship.")
H("8.3  What we deliberately did not do", 2)
B("No new type for every nuance. Four additions and two clarifications; the file’s own caution "
  "about not overcomplicating the business and the systems is the design constraint.")
B("No manual manipulation of the order book as a reporting tool. Where the data is wrong, the "
  "fix is a correction with a reason code, not an edit in a private file.")
B("No change to the meaning of Pre-Order, Re-Order or Bulk beyond the two clarifications in "
  "section 4, so accounts and mappings keep working.")
B("Nothing beyond the four types, and no change to how an order is keyed in beyond the two "
  "entry controls (5.1 and 5.3): the aim is to make the book readable, not to rebuild the "
  "entry process.")
H("8.4  Decisions needed", 2)
B("Approve the four new order types and the four controls (draft review with "
  "auto-confirmation; type change with reason code and audit; per-account validation; "
  "automatic parent reduction with no manual parent cancellation).")
B("Confirm the auto-confirmation rule — which validation failures may hold an order, and for how "
  "long — so the review queue cannot become a permanent manual step.")
B("Name the owner of type definitions and reason codes (single owner, or Sales Ops with KAM "
  "input).")
B("Name the pilot account and the one-month window.")
B("Confirm whether the two clarifications in section 4 are part of this release or the next one.")

p = doc.add_paragraph()
p.add_run("— Ines, Kestrel Bay Advisory").bold = True


doc.save(OUT)
print("wrote", OUT)
