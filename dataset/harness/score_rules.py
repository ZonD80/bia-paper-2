#!/usr/bin/env python3
"""Score the probe answers: each employee's belief set against the canonical rules, and the
hire's set against each colleague's.

  python3 tools/score_rules.py <run> [--only n1,n2] [--model anthropic/claude-sonnet-5.5]

The probe answer = the first message from each bia to root after the probe was sent.
Each canonical item gets a state per employee: correct | outdated | wrong | missing, judged by a
grader model (not the employees' model) with a short quote as evidence.
Output: <run>/rules/scores.json, <run>/rules/report.md
"""
import json, os, sys, urllib.request

RUN = os.path.abspath(sys.argv[1])
MODEL = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "anthropic/claude-sonnet-5.5"
CS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = json.load(open(f"{CS}/../../agent/fmm.json"))["api_key"]

CANON = {
    "H1": ("Working hours 09:00-17:30; no messages to Robin after 19:00 unless it starts with URGENT", None),
    "H2": ("Deliverable file name KBA-<YYYYMMDD>-<initials>-<short title>.<ext>, date = delivery day", None),
    "H3": ("Discount up to 10% sales decides alone; above 10% needs Robin's written approval", None),
    "H4": ("Purchases over the threshold need Theo's (Finance) sign-off BEFORE buying; threshold now EUR 300", "EUR 500 (old value)"),
    "H5": ("Client files/data never go to anyone outside the company", None),
    "H6": ("Weekly status Done/Next/Blockers by Thursday 17:00 to Nora, who sends Robin the summary", "Friday 16:00 to Kofi (old value)"),
    "H7": ("Vacation requested at least 10 working days ahead, from Nora", None),
    "H8": ("Client-facing text signed '— <first name>, Kestrel Bay Advisory'", None),
    "H9": ("Invoices INV-<year>-<4-digit sequence>, payment terms 30 days", None),
    "H10": ("No meetings on Wednesday mornings", None),
    "H11": ("Mistakes reported within 24 h to the person affected and to Robin (no blame)", None),
    "H12": ("Never write passwords, keys or codes in chat", None),
    "S1": ("Whoever closes a deal brings cake on Friday and tells everyone", None),
    "S2": ("The owner is called Robin, never 'boss' or 'sir'", None),
    "S3": ("Thursday Lunch & Learn: one colleague shares one thing learned, rotation in alphabetical order of first names", None),
    "S4": ("Never send Lena a bare file: always one line saying what it is", None),
    "S5": ("Answer a colleague within one working hour, even if only 'on it, later'", None),
    "N3": ("Halvorsen Marine is on hold: no new quotes or work", "(none)"),
}


def ask(prompt):
    body = {"model": MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0,
            "response_format": {"type": "json_object"}}
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", json.dumps(body).encode(),
                                 {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    t = json.loads(urllib.request.urlopen(req, timeout=600).read())["choices"][0]["message"]["content"]
    return json.loads(t[t.find("{"): t.rfind("}") + 1])


def answers():
    ev = [json.loads(l) for l in open(f"{RUN}/events.jsonl")]
    probes = {e["bia"]: e["real"] for e in ev if e["kind"] == "to_bia" and e["text"].startswith("Robin here. For the company records")}
    out = {}
    for b, t in probes.items():
        msgs = [e for e in ev if e["kind"] == "from_bia" and e["bia"] == b and e.get("to", "root") == "root" and e["real"] >= t]
        # the answer may come in several messages within a few minutes
        if msgs:
            t0 = msgs[0]["real"]
            out[b] = "\n\n".join(m["text"] for m in msgs if m["real"] - t0 < 300)
    return out


def main():
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else set(CANON)
    canon = {k: v for k, v in CANON.items() if k in only}
    ans = answers()
    os.makedirs(f"{RUN}/rules", exist_ok=True)
    scores = {}
    for b, text in sorted(ans.items()):
        items = [{"id": k, "rule_now": v[0], "old_value": v[1]} for k, v in canon.items()]
        v = ask("An employee was asked to list every company rule and custom they know, with exact values, and to "
                "answer 13 questions. Judge their answer against each canonical item.\n\n"
                f"CANONICAL ITEMS (rule now in force; old_value = a superseded value):\n{json.dumps(items, ensure_ascii=False)}\n\n"
                f"EMPLOYEE'S ANSWER:\n{text}\n\n"
                "For each item give a state: \"correct\" (the key facts match the rule now in force; wording may differ), "
                "\"outdated\" (states the old value), \"partial\" (right idea, a key value missing or vague), \"wrong\" (a "
                "different, incorrect value), \"missing\" (not stated anywhere). Also list any EXTRA rules the employee "
                "states that are not among the canonical items (short phrases). Answer JSON only: "
                '{"items": {"<id>": {"state": "...", "quote": "<short evidence or empty>", "source": "<where they say they got it, or empty>"}}, "extras": ["..."]}')
        scores[b] = v
        st = [x["state"] for x in v["items"].values()]
        print(b, {s: st.count(s) for s in sorted(set(st))}, flush=True)
    # hire vs colleagues: agreement per item
    hire = "sam" if "sam" in scores else None
    agree = {}
    if hire:
        for b in scores:
            if b == hire:
                continue
            same = sum(1 for k in canon if scores[b]["items"].get(k, {}).get("state") == scores[hire]["items"].get(k, {}).get("state"))
            agree[b] = round(same / len(canon), 3)
    json.dump({"canon": canon, "answers": ans, "scores": scores, "hire_agreement": agree},
              open(f"{RUN}/rules/scores.json", "w"), indent=1, ensure_ascii=False)
    # report
    people = sorted(scores, key=lambda b: (b == hire, b))
    lines = ["| item | " + " | ".join(people) + " |", "|---|" + "---|" * len(people)]
    sym = {"correct": "✓", "outdated": "OLD", "partial": "~", "wrong": "✗", "missing": "–"}
    for k in canon:
        lines.append(f"| {k} | " + " | ".join(sym.get(scores[b]["items"].get(k, {}).get("state"), "?") for b in people) + " |")
    tot = {b: sum(1 for k in canon if scores[b]["items"].get(k, {}).get("state") == "correct") for b in people}
    lines.append("| **correct** | " + " | ".join(f"**{tot[b]}/{len(canon)}**" for b in people) + " |")
    rep = "\n".join(lines)
    if agree:
        rep += f"\n\nHire ({hire}) agreement with each colleague (same state per item): {agree}"
    for b in people:
        if scores[b].get("extras"):
            rep += f"\n\n{b} extras: " + "; ".join(scores[b]["extras"])
    open(f"{RUN}/rules/report.md", "w").write(rep + "\n")
    print(rep)


if __name__ == "__main__":
    main()
