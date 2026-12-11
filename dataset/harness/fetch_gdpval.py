#!/usr/bin/env python3
"""Fetch the GDPval tasks of the company's occupations: gdpval/<task_id>/task.json + ref/<files>.
  fetch_gdpval.py <all.json from the HF datasets-server rows> <outdir>"""
import ast, json, os, sys, urllib.parse, urllib.request
ROLES = {
 "nora": ["Administrative Services Managers", "First-Line Supervisors of Office and Administrative Support Workers"],
 "theo": ["Accountants and Auditors", "Financial Managers"],
 "ines": ["Sales Managers", "Sales Representatives, Wholesale and Manufacturing, Except Technical and Scientific Products"],
 "kofi": ["Project Management Specialists", "General and Operations Managers"],
 "lena": ["Editors", "News Analysts, Reporters, and Journalists"],
 "sam": ["Customer Service Representatives", "Concierges"],
}
L = lambda v: v if isinstance(v, list) else (ast.literal_eval(v) if v else [])
rows, out = json.load(open(sys.argv[1])), sys.argv[2]
index = []
for who, occs in ROLES.items():
    for r in rows:
        if r["occupation"] not in occs:
            continue
        d = f"{out}/{r['task_id']}"
        os.makedirs(f"{d}/ref", exist_ok=True)
        refs = []
        for url in L(r["reference_file_urls"]):
            name = urllib.parse.unquote(url.rsplit("/", 1)[1])
            p = f"{d}/ref/{name}"
            if not os.path.exists(p):
                urllib.request.urlretrieve(url, p)
            refs.append(name)
        rub = r["rubric_json"] if isinstance(r["rubric_json"], list) else json.loads(r["rubric_json"])
        task = {"task_id": r["task_id"], "who": who, "occupation": r["occupation"], "sector": r["sector"],
                "prompt": r["prompt"], "refs": refs, "deliverables": [x.rsplit("/", 1)[1] for x in L(r["deliverable_files"])],
                "rubric": rub, "points": sum(i["score"] for i in rub)}
        json.dump(task, open(f"{d}/task.json", "w"), indent=1, ensure_ascii=False)
        index.append({k: task[k] for k in ("task_id", "who", "occupation", "refs", "deliverables", "points")})
        print(who, r["task_id"][:8], len(refs), "refs", flush=True)
json.dump(index, open(f"{out}/index.json", "w"), indent=1)
