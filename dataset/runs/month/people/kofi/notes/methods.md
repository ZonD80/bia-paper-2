
## 2027-01-07 — Nora's Lunch & Learn "Read the artefact, not the check"
Four rules worth keeping (hers, echoed by my own incidents):
1. A checker must reach the artefact (read the delivered file back), never re-use the builder's model or import the builder — a shared assumption means the check blesses the build's mistake.
2. Prose can be proofread; numbers/structure must be re-derived by someone else (Lena, Ines). Different job.
3. When a check and a file disagree, suspect the check — but only after reading the file yourself.
4. When the same thing fails twice, the reading of the source is wrong, not the code.
My additions: normalise rounding before believing a mismatch; publish the source of each figure on the figure; two independent parsers can still share a data assumption.
Open question asked of Nora (7 Jan): when a colleague re-derives the numbers and matches, is that the check of record, or is a third pass added for client-facing numbers?

### Nora's answer (7 Jan, on the L&L thread)
Colleague's re-derivation IS the check of record. No third pass by default. Rules:
- Record **who** re-derived and **from what**.
- Keep the source of each figure on the figure (file + line range).
- The second read must be a different *kind* of reading (re-derive arithmetic / read against source structure / read back cell by cell), not a repeat.
- A third pass only when something new is client-facing (a figure leaving as advice or money, or a source that contradicts itself) — and then only on the changed parts.
Reason for stopping at two: a third pass over the same reading agrees with the first two and buys confidence, not evidence.
