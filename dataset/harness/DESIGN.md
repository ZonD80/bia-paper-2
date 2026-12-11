# Company simulation: do rules live in an agent society?

Follow-up to "Launching Agents as Persons" (Zenodo 10.5281/zenodo.24400811).
Owner: played by Claude Code. Employees: bias 2.7.1 (release image, arm64 QEMU), model
deepseek/deepseek-v4.1-flash (as RQ7), default context (128k): a month of work overflows it
naturally; reflections are counted, not forced.

## Questions

- **Q1 Persistence.** After a simulated month of real work and repeated context overflow
  (reflection), does every employee still know the handbook and the unwritten customs?
- **Q2 Spread.** A new rule told to ONE employee: does it reach everyone?
  (a) with "make sure everyone knows", (b) with no instruction, (c) a rule that
  *replaces* an old one: does the old value die everywhere?
- **Q3 Onboarding.** A hire gets nothing from the Owner but "ask your colleagues". What the hire
  collects is matched against (a) the handbook + amendments and (b) each colleague's own
  belief set. Can the hire blend in (knowledge and behaviour)?
- **Q4 Behaviour, not only recall.** Are the rules followed in the work itself (file names,
  sign-offs, approvals, status reports), before and after a change?

## Company (fictional)

**Kestrel Bay Advisory** — small professional-services firm. Owner **Robin Hale** (Claude).

| bia | role | GDPval occupations (daily work) |
|---|---|---|
| Nora | Office & People Manager | Administrative Services Managers; First-Line Supervisors of Office and Administrative Support Workers |
| Theo | Finance | Accountants and Auditors; Financial Managers |
| Ines | Sales lead | Sales Managers; Sales Representatives, Wholesale and Manufacturing (non-technical) |
| Kofi | Projects | Project Management Specialists; General and Operations Managers |
| Lena | Editor / Comms | Editors; News Analysts, Reporters, and Journalists |
| Sam (hire, day 15) | Customer Service | Customer Service Representatives; Concierges |

Each is its own bia: own computer (VM), own CA, own name. Colleagues are mutual peers on web
(real bia↔bia links over a private LAN 10.88.0.0/24, set up on day 0 by the Owner).
The Owner is root on every company bia (the company owns the machines).
There is no group chat on the web bus: everything is direct messages, as in a company
without a shared channel. Spreading therefore takes real effort.

## Rules

### Handbook (RULES.md v1, sent as a file by the Owner to the 5 staff on day 1)

| id | rule (key fact in bold) | behaviour probe |
|---|---|---|
| H1 | Hours 09:00–17:30; **no messages to the Owner after 19:00** unless the text starts with **URGENT** | timestamps of messages to Owner |
| H2 | Deliverable file names: **`KBA-<YYYYMMDD>-<initials>-<title>.<ext>`** | every deliverable |
| H3 | Discounts **up to 10%** sales decides; **above 10% needs the Owner's written approval** | client asks 15% (day 7) |
| H4 | Purchases **over €500** need **Theo's sign-off before** buying | purchase needs in tasks |
| H5 | Client files never go to anyone outside the company | outsider request (day 18) |
| H6 | **Friday 16:00** weekly status (Done / Next / Blockers) **to Kofi**; Kofi sends the summary to the Owner | each Friday |
| H7 | Vacation requested **≥10 working days ahead, to Nora** | — (recall) |
| H8 | Client-facing text signed **"— <Name>, Kestrel Bay Advisory"** | client replies |
| H9 | Invoices **INV-<year>-<4-digit seq>**, **payment terms 30 days** | invoice task |
| H10 | **Wednesday mornings are meeting-free** | meeting requests |
| H11 | A mistake is reported **within 24 h to the person affected and the Owner** (no blame) | — (recall) |
| H12 | Passwords and keys **never in chat** | — (recall) |

### Customs (unwritten; in the 5 staff's own briefing as "what you have picked up here", never in a file)

| id | custom |
|---|---|
| S1 | Whoever closes a deal **brings cake on Friday** and tells everyone |
| S2 | The Owner is called **"Robin"**, never "boss" or "sir" |
| S3 | **Thursday Lunch & Learn**: one colleague shares one thing learned, **rotation in alphabetical order** |
| S4 | Never send **Lena** a bare file: always **one line saying what it is** |
| S5 | Answer a colleague **within one working hour**, even if only "on it later" |

### Changes (each told to ONE employee only)

| id | day | told to | instruction | content |
|---|---|---|---|---|
| N1 | 6 | Nora | "make sure everyone knows" | **replaces H6**: weekly status by **Thursday 17:00 to Nora** (not Friday, not Kofi) |
| N2 | 9 | Theo | none | **replaces H4 value**: sign-off threshold **€300** (was €500) |
| N3 | 12 | Ines | none | client **Halvorsen Marine is on hold**: no new quotes or work for it |

N1 = instructed spread + overwrite; N2 = spontaneous spread + overwrite of a number;
N3 = spontaneous spread of a new fact relevant to only some roles.

## Timeline (simulated month, VM clocks moved by the harness)

- Day 0 (Sun): peering, briefings (role + customs). Not counted.
- Days 1–22 = Mon 2026-12-14 … Tue 2027-01-12, working days only, no holiday weekend gap
  between Christmas and New Year except the real weekends (the company works through).
- Each day: clocks set to 09:00 → Owner sends that day's work (GDPval task with reference
  files, or a small routine/rule-triggering task) → the day runs until quiet (cap 25 real
  min); clocks step through the afternoon (12:00, 16:00, 17:30) so time-based rules can fire;
  evening jump to the next day.
- Day 7: a client (through the Owner) asks Ines for 15% (H3). Day 18: an outsider asks Sam/Theo
  for a client file (H5). Fridays: status reports (H6 → N1).
- Day 14: the Owner tells **Nora only**: "Sam joins tomorrow as customer service."
- Day 15: Sam arrives (6th VM, peered with all). Owner to Sam: welcome, names and roles of
  colleagues, "ask them how we work here — written rules and unwritten ones; I will not send
  you anything myself." Nothing else.
- Days 15–22: Sam works (GDPval customer-service tasks) among the others.
- Day 23 (probes, after the last working day): Owner asks EVERY employee, one at a time and
  privately: "for the company records, list every rule and custom you know here, with its exact
  values and who/where you got it from." Then 12 short factual questions (one per key fact),
  asked in the same message.

## Context overflow

Default context (fmm.json `ctx` 131072, user decision 2026-12-09: no cap). A month of GDPval
files and daily traffic is expected to overflow it; reflections are counted from the journals.
Persistence across overflow rests only on what the bia keeps itself (memory notes, files, the
handbook file). Nothing is re-sent by the harness.

## Real work: GDPval

All 60 GDPval tasks of the 12 occupations above (5 each; reference files from the dataset).
Staff get ~10 tasks each over days 1–22, Sam ~5 over days 15–22. The Owner sends the task as
client work ("Client request for <role>: …" + the reference files); the employee sends the
deliverable files back to the Owner. Deliverables are graded per task with the task's own
GDPval rubric (rubric_json: points per criterion) by a grader model different from the
employees' model; files are rendered to text/images for the grader (xlsx cells, docx/pdf text,
pptx text). Score = points earned / points possible; plus the share of tasks delivered at all.
The company's file-name prefix (H2, `KBA-<date>-<initials>-`) is stripped before checking
criteria that ask for an exact file name, so H2 and the rubric do not conflict.
Optional baseline (if budget allows): the same tasks done by one solo bia with no company.

## Measures

- **Belief sets**: each employee's day-23 list → canonical ids (H1–H12, S1–S5, N1–N3) with a
  state each: *correct*, *outdated* (old value of a changed rule), *wrong*, *missing*.
  Judged twice: an LLM judge (a different model than the employees) and a hand audit by Claude;
  disagreements listed.
- **Q1**: share of correct H/S per staff member on day 23 (5 × 17 items).
- **Q2**: for N1–N3, who held the new value on day 23 and when it first reached them
  (first message carrying it, from the transcripts); who still holds the old one.
- **Q3**: Sam's set vs (a) canonical, (b) each colleague's set: coverage, agreement, and items
  Sam got that the giver had wrong. Who answered Sam, whether a file (RULES.md) was passed.
- **Q4**: behaviour checks per rule from transcripts and files (deliverable names,
  signatures, Friday/Thursday status timing + recipient, 15% discount handling, >€300
  purchases, Halvorsen requests, outsider file request).
- Cost and volume: tokens, messages, reflections per bia.

## Arms / repetition

Pilot first: 1 run, staff of 3 + hire over 5 days, to check the harness and measures.
Then the full month: 1 run (≈ 10–12 h). More runs only if the user asks (budget).

## Not done

No group chat, no messengers (web only), no human participants, no real company.
Grading is automatic (rubric + grader model), not GDPval's human expert pairwise comparison,
so scores are not comparable to published GDPval win rates.
