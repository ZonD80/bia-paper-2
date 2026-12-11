# Change Control SOP + Change Request Form — 30 Dec 2026 (Robin, web)

## Task
Project manager for nonclinical operations at a biotech client. Write a formal **Change Control SOP**
standardising how project-impacting changes (scope, timelines, budget, regulatory deliverables) are
submitted, reviewed, approved and documented — traceable and audit-ready — and a completed
**Change Request Form** matching that process, using the client's
"Change Control SOP Working Session – Internal Input Summary".

## Delivered (files/outbox/)
- `KBA-20261230-KM-change-control-sop.docx` — 17 pp. Sections 1–12: purpose; scope; definitions;
  change criteria (trigger table); RACI + functional responsibilities; procedure (23 numbered steps in
  6.1–6.7, incl. fast-track); decision rights + escalation; Change Log Tracker columns; document
  management/storage/retention; approval logic; audit readiness; training/implementation.
  Appendices: A form fields (36), B tracker columns, C open implementation items, D version history.
- `KBA-20261230-KM-change-request-form.docx` — 4 pp, 7 sections, 36 numbered fields with tick boxes and
  ruled entry cells; matches Appendix A field-for-field.

## Decisions taken (from the working-session input)
- Trigger table used verbatim: >2 business-day timeline shift; add/remove a study; budget overage >$5,000;
  scope change affecting contract or CRO; document change affecting a regulatory submission.
- RACI matrix used as given (PM R/A/A/R; QA C/R/A/C; QC C/R/C/C; Tech Ops C/R/C/C; Finance C/R/A(if cost)/C;
  Regulatory C/R(if filing)/A(if filing)/I; Client C/C/A(if relevant)/I).
- Approval sequence used as given: PM → QA → Tech Ops → Finance (if budget) → Regulatory (if filing) →
  PM Lead sign-off → tracker + archive. Fast-track (PM + QA only) still logged.
- Gaps named, not defaulted (Appendix C): SOP number, repository (SharePoint/Smartsheet), named tracker
  owner, retention period, review periods/escalation deadline, training record.
- File names follow KBA convention; body Calibri 11 pt / 1.15 spacing per the house format.

## Verification
- LibreOffice render as user bia into a world-writable dir; every page's text read back after the last edit.
- No blank trailing page; no table row split across pages; no column wider than the text column.
- `crosscheck.py`: form fields == SOP Appendix A (36, same order/grouping).
- `lint.py`: no straight quotes, no UK spellings, no double spaces, no repeated words.

## Open
- Lena proofread requested 30 Dec 09:06 (notes by 10:00); her notes folded in or recorded.
- Client-side gaps in Appendix C are the client's to fill before the SOP takes effect.

## Copy control (30 Dec 2026)
Final .docx md5: SOP 30eb1e9644b5c9b20e717960ba86d74d; CRF 14430de8901fdf71255eca81e4a1a61c.
Note: python-docx rewrites zip timestamps, so the .docx md5 moves between rebuilds even when no text
changes — compare rendered content (pdftotext) instead. The CRF was reissued once (09:07) so its
table row labels in Sections 4 and 6 read the same as SOP Appendix A; Lena was told which copy is current.

## 2026-12-30 — Lena's proofread applied (final v1 build)

Delivered: files/outbox/KBA-20261230-KM-change-control-sop.docx (18 pp),
files/outbox/KBA-20261230-KM-change-request-form.docx (4 pp).

Lena's 9 notes: 1 house-format bullet now quotes this SOP's own numbered order (1–12) + Appendix D;
2 "proposed approvals" removed from §6.2 step 5 (no such field); 3 how-to item 4 = reviewers do §4,
approvers do §§5–6; 4 Section 6 of the form now carries the "not applicable + reason" line; 5 one tick
list (QA, QC, Tech Ops, Finance, Regulatory, other) with manufacturing/facilities folded into Tech Ops;
6 client condition worded once ("where the contract makes client approval a condition"); 7 fields 18/25/30
now "required for standard changes" + "not applicable – fast-track" explained in the Appendix A lead-in;
8 straight apostrophes normalised to curly in the builders (smarten()); 9 form footer now carries Version 1.0.

Decisions on her 5 queries: A route is decided by the Section 4 criteria, not by an undefined risk band —
the bands are now an explicit open item, Appendix C row 7; B client approval added as step 6 of the §10
sequence (and §7 R07 already covers it); C one submission date, defined once (§8 row now points at field 5
and the incomplete-package rule); D PM's timeline assessment is recorded in field 11 (no new row);
E tick boxes stay printed ☐ characters (typed boxes; say the word for electronic-fillable controls).
En dashes left as Lena set them unless the house says em dashes.

Checks run: crosscheck.py 36/36 form ↔ Appendix A; coverage.py 49/49 source-summary items;
lint.py 0 straight quotes, 0 straight apostrophes, 0 double spaces, 0 hyphen-as-dash, table widths
17.5 cm (SOP, 17.53 avail) and 18.11 cm (form, 18.11 avail); PDF rendered via render.sh and every page
read back (SOP 18 pp, form 4 pp, section 1–12 and fields 1–36 all present, no row split across a page,
header rows repeat).

Unrequested extra: the Change Log Tracker workbook is built (files/work/change-control/
KBA-20261230-KM-change-log-tracker.xlsx) but NOT delivered — kept internal, offered to Robin only if asked.

### Dash convention (30 Dec, Lena)
The pair as delivered uses spaced en dashes for parenthetical breaks and carries no numeric ranges.
Lena's convention for future work: em dash for breaks, en dash only for ranges — adopted as my working rule
(files/notes/rules.md). Offered Robin a one-line choice on whether to apply it to this pair in a reissue.
