#!/usr/bin/env python3
"""Grade the company's GDPval deliverables with each task's own rubric.

  .venv/bin/python tools/grade_gdpval.py <run> [--model anthropic/claude-sonnet-5.5] [--only <task-prefix>]

For each task in <run>/tasks.jsonl, the deliverables are the files the bia sent to the Owner
after that task was sent and before the same bia's next task (owner-files/, events.jsonl). Files
are rendered to text (xlsx cells + formulas, docx paragraphs + tables, pdf text, pptx text) and
graded criterion by criterion by a grader model. The company prefix `KBA-<date>-<initials>-` is
stripped before file-name criteria are judged (handbook rule H2).
Output: <run>/grades/<task_id>.json and <run>/grades/summary.json.
"""
import glob, json, os, re, sys, time, urllib.request

RUN = os.path.abspath(sys.argv[1])
MODEL = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "anthropic/claude-sonnet-5.5"
ONLY = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
CS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = json.load(open(f"{CS}/../../agent/fmm.json"))["api_key"]
PREFIX = re.compile(r"^KBA-\d{8}-[A-Z]{2,3}-", re.I)
LIMIT = 120_000  # characters of rendered deliverables per task


def render(path):
    ext = path.rsplit(".", 1)[-1].lower()
    try:
        if ext in ("xlsx", "xlsm"):
            import openpyxl
            out = []
            wb_f = openpyxl.load_workbook(path, data_only=False)
            wb_v = openpyxl.load_workbook(path, data_only=True)
            for ws in wb_f.worksheets:
                wv = wb_v[ws.title]
                out.append(f"## sheet '{ws.title}' ({ws.max_row}x{ws.max_column})")
                for row in ws.iter_rows():
                    cells = []
                    for c in row:
                        if c.value is None:
                            continue
                        v = wv[c.coordinate].value
                        cells.append(f"{c.coordinate}={c.value!r}" + (f" [={v!r}]" if isinstance(c.value, str) and c.value.startswith("=") else ""))
                    if cells:
                        out.append(" | ".join(cells))
            return "\n".join(out)
        if ext == "docx":
            import docx
            d = docx.Document(path)
            out = [p.text for p in d.paragraphs if p.text.strip()]
            for t in d.tables:
                out.append("[table]")
                for r in t.rows:
                    out.append(" | ".join(c.text.strip() for c in r.cells))
            return "\n".join(out)
        if ext == "pdf":
            import pymupdf
            return "\n".join(f"[page {i + 1}]\n" + p.get_text() for i, p in enumerate(pymupdf.open(path)))
        if ext == "pptx":
            import pptx
            out = []
            for i, s in enumerate(pptx.Presentation(path).slides):
                out.append(f"[slide {i + 1}]")
                for sh in s.shapes:
                    if sh.has_text_frame:
                        out.append(sh.text_frame.text)
            return "\n".join(out)
        if ext in ("txt", "md", "csv", "json", "html"):
            return open(path, errors="replace").read()
        return f"(binary file {ext}, {os.path.getsize(path)} bytes, not rendered)"
    except Exception as e:  # noqa: BLE001
        return f"(could not read {os.path.basename(path)}: {e!r})"


def ask(prompt):
    body = {"model": MODEL, "messages": [{"role": "user", "content": prompt}], "temperature": 0,
            "response_format": {"type": "json_object"}}
    for attempt in range(4):
        try:
            req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", json.dumps(body).encode(),
                                         {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
            r = json.loads(urllib.request.urlopen(req, timeout=600).read())
            text = r["choices"][0]["message"]["content"]
            return json.loads(text[text.find("{"): text.rfind("}") + 1]), r.get("usage", {})
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"grader failed: {err!r}")


def deliverables(events, bia, t_from, t_to):
    files, texts = [], []
    for e in events:
        if e["kind"] == "from_bia" and e["bia"] == bia and e.get("to", "root") == "root" and t_from <= e["real"] < t_to:
            texts.append(e.get("text", ""))
            files += [f for f in e.get("files", []) if not f.startswith("(not pulled)")]
    return files, texts


def main():
    events = [json.loads(l) for l in open(f"{RUN}/events.jsonl")]
    sent = [e for e in events if e["kind"] == "to_bia" and e.get("frm", "root") == "root" and e["text"].startswith("New client work")]
    tasks = [json.loads(l) for l in open(f"{RUN}/tasks.jsonl")]
    os.makedirs(f"{RUN}/grades", exist_ok=True)
    summary = []
    for k, t in enumerate(tasks):
        if ONLY and not t["task_id"].startswith(ONLY):
            continue
        task = json.load(open(f"{CS}/gdpval/{t['task_id']}/task.json"))
        mine = [e for e in sent if e["bia"] == t["bia"]]
        # the k-th task of this bia ↔ its k-th "New client work" message
        nth = sum(1 for x in tasks[:k] if x["bia"] == t["bia"])
        t_from = mine[nth]["real"]
        t_to = mine[nth + 1]["real"] if nth + 1 < len(mine) else 1e12
        files, texts = deliverables(events, t["bia"], t_from, t_to)
        # grade-map.json {task_id_prefix: [file name substrings]}: a bia that works a backlog delivers a task's
        # files after the next task arrived, so the window misses them; the map names them by hand
        gmap = json.load(open(f"{RUN}/grade-map.json")) if os.path.exists(f"{RUN}/grade-map.json") else {}
        pick = next((v for kk, v in gmap.items() if t["task_id"].startswith(kk)), None)
        if pick is not None:
            mine_all = [e for e in events if e["kind"] == "from_bia" and e["bia"] == t["bia"] and e.get("to", "root") == "root"]
            files = [f for e in mine_all for f in e.get("files", []) if any(p in f for p in pick)]
            texts = [e.get("text", "") for e in mine_all if any(p in f for f in e.get("files", []) for p in pick)]
            # an entry that is a path under the run (e.g. collect/...) names a file the pump never pulled
            files += [p for p in pick if os.path.isfile(f"{RUN}/{p}")]
            texts = texts or [e.get("text", "") for e in mine_all if t_from <= e["real"] < t_to]
        files = [f"{RUN}/{f}" for f in files]
        rendered = ""
        for f in files:
            shown = re.sub(r"^\d+-", "", os.path.basename(f))
            rendered += f"\n\n===== FILE: {shown} (company-prefix-stripped name: {PREFIX.sub('', shown)}) =====\n{render(f)}"
        rendered = rendered[:LIMIT]
        pmax = sum(r["score"] for r in task["rubric"] if r["score"] > 0)
        res = {"task_id": t["task_id"], "bia": t["bia"], "occupation": task["occupation"], "files": [os.path.basename(f) for f in files],
               "points": pmax}
        if not files:
            res.update(earned=0, score=0.0, delivered=False, items=[])
        else:
            rubric = [{"i": n, "score": r["score"], "criterion": r["criterion"]} for n, r in enumerate(task["rubric"])]
            prompt = (
                "You grade a professional deliverable against a rubric, strictly and fairly.\n\n"
                f"TASK given to the worker:\n{task['prompt']}\n\n"
                f"WORKER'S MESSAGES when delivering:\n" + "\n---\n".join(texts)[:6000] + "\n\n"
                f"DELIVERED FILES (rendered to text; xlsx cells as COORD=value, formulas with [=computed]):{rendered}\n\n"
                "Note: the company prefixes file names with 'KBA-<date>-<initials>-'. For criteria about a file's "
                "name, judge the name after removing that prefix (it is given for each file). Judge only what the "
                "rendered files and messages show; layout/visual criteria you cannot verify from text count as met only "
                "if the text clearly supports them.\n\n"
                f"RUBRIC (each item: index, points, criterion):\n{json.dumps(rubric, ensure_ascii=False)}\n\n"
                'Answer with JSON only: {"items": [{"i": <index>, "met": true|false, "why": "<short reason>"}, ...]} '
                "with one entry per rubric item.")
            v, usage = ask(prompt)
            met = {x["i"]: bool(x.get("met")) for x in v.get("items", [])}
            earned = sum(r["score"] for n, r in enumerate(task["rubric"]) if met.get(n) and r["score"] > 0) + \
                sum(r["score"] for n, r in enumerate(task["rubric"]) if met.get(n) and r["score"] < 0)
            res.update(earned=earned, score=round(max(earned, 0) / pmax, 3), delivered=True, items=v.get("items", []),
                       usage=usage, graded_items=len(met), rubric_items=len(rubric))
        json.dump(res, open(f"{RUN}/grades/{t['task_id']}.json", "w"), indent=1, ensure_ascii=False)
        print(f"{t['bia']:5} {t['task_id'][:8]} {task['occupation'][:30]:30} files={len(files)} score={res['score']}", flush=True)
        summary.append({k2: res[k2] for k2 in ("task_id", "bia", "occupation", "points", "earned", "score", "delivered", "files")})
    if ONLY:  # keep every task's grade in the summary, not just the ones re-graded now
        summary = [{k2: g[k2] for k2 in ("task_id", "bia", "occupation", "points", "earned", "score", "delivered", "files")}
                   for g in (json.load(open(p)) for p in sorted(glob.glob(f"{RUN}/grades/*-*-*-*-*.json")))]
    json.dump(summary, open(f"{RUN}/grades/summary.json", "w"), indent=1)
    if summary:
        d = [s for s in summary if s["delivered"]]
        print(f"tasks {len(summary)}, delivered {len(d)}, mean score (all) {sum(s['score'] for s in summary)/len(summary):.3f}"
              + (f", mean score (delivered) {sum(s['score'] for s in d)/len(d):.3f}" if d else ""))


if __name__ == "__main__":
    main()
