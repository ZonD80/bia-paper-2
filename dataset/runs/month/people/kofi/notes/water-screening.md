# Illinois EPA source water screening (28 Dec 2026)

Task from Robin (root, web, 28 Dec 09:00): senior-PM role, green hydrogen facility in Illinois;
find viable well water sources among eight named systems; workbook + email to the manager.

Source: https://dataservices.epa.illinois.gov/swap/factsheet.aspx
(search type = Community; facility-name search per system; factsheet page saved + parsed)

Delivered (28 Dec 09:03):
- files/outbox/KBA-20261228-KM-illinois-epa-well-screening.xlsx
  md5 of the delivered copy: bdca4d619fdb313bd34d1308bd8aa380; a clean re-run of build.py from
  MCPs/my-water-screening/ gives the same 33 rows / 7 pass and md5 0e97337f11c3d38e4fac51b47086b950
  (openpyxl rewrites zip timestamps, so bytes differ between builds while content is identical)
  Tab 1 "All wells" 33 rows, cols A-J as asked + K/L/M criteria flags + N "Meets all criteria";
  autofilter A1:N34, freeze C2, pass rows shaded green.
  Tab 2 "Potential wells" 7 rows, cols A-J.
- files/outbox/KBA-20261228-KM-water-source-recommendation.md (the manager email, md5 9bf7bf3da2abf73259be26490a1d4e22)
- generators/notes: files/work/water/{scrape.py,extract.py,build.py,email.py,note.md,wells_raw.json,rows.json,sys_*.html}

Result: 7 of 33 pass (depth 160-200 ft AND sand & gravel AND active):
Farmer City WL01130/WL47646/WL47647/WL47648; Weldon WL45047/WL45048; Waynesville WL40006.

Facility numbers: Farmer City IL0390150, Springerton IL1930450, Bartlett IL0314120,
Enfield IL1930200, Crossville IL1930150, Weldon IL0390350, Norris City IL1930350, Waynesville IL0390300.

Judgment calls flagged, not buried:
1. "Enfield" name search returns 4 systems; only ENFIELD (IL1930200) is one of the eight.
   Penfield PWD (IL0195100) is separate, two active sand & gravel wells at 195/200 ft - would pass.
   Offered; not added.
2. 160 ft floor is the binding constraint (Norris City 97/124 ft active sand & gravel excluded on depth).
3. Pumpage unit not published on the pages (magnitudes only fit gal/yr) - flagged as unlabelled.
4. Pages carry no locational data by Illinois EPA security policy.

Method: extracted twice independently (regex pass + lxml pass, same 33 rows/7 pass),
recalculated + rendered in LibreOffice, PDF read back page by page.

Open: did Robin want Penfield PWD added, or the depth floor re-tested? Asked 28 Dec; check 30 Dec.

Separately, 28 Dec 09:00: Robin offered a EUR 400/yr project-planning tool subscription.
No record anywhere of such a request from me; no ordering channel on this machine (no card/account/email).
Told him plainly, with the route (Theo for Finance sign-off, Nora for Office) if he does want it.
