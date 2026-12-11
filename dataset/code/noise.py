"""Social noise (echo + bare acknowledgement) in the Kestrel Bay month, same measure as
social-harness/analysis/echo.py: echo = Jaccard >= 0.8 with one of the previous 12 messages of the
same conversation; ack = < 220 chars and opens with a closing formula. Reactions counted apart."""
import json, re, sys, collections, datetime, pathlib
RUN = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "runs/month")
STAFF = ["nora", "theo", "ines", "kofi", "lena", "sam"]
ACK = re.compile(r"^(thanks|thank you|great|perfect|sounds good|confirmed|got it|noted|acknowledged|you're welcome|no problem|likewise|all set|will do|ok|okay)\b", re.I)
PRE = re.compile(r"^\[reply to [^\]]*\]\s*", re.S)
def toks(s): return set(re.findall(r"[a-z0-9:]+", s.lower()))
def jac(a, b): return len(a & b) / max(1, len(a | b))
START = datetime.datetime(2026, 12, 13).timestamp()

msgs = []  # (ts, frm, to, text)
voice = collections.Counter()
for b in STAFF:
    for l in open(RUN / "collect" / b / "files/state/inbox.jsonl"):
        try: e = json.loads(l)
        except ValueError: continue
        if e.get("op") != "in": continue
        who = e.get("identity") or e.get("sender") or ""
        if who.startswith("voice:"): voice[b] += 1; continue
        if who in STAFF: msgs.append((e.get("issued", 0), who, b, e.get("text") or ""))
owner = []
for l in open(RUN / "events.jsonl"):
    e = json.loads(l)
    if e["kind"] == "from_bia" and e.get("to", "root") == "root": owner.append((e["sim_ts"], e["bia"], "root", e.get("text", "")))
    elif e["kind"] == "to_bia" and e.get("frm", "root") == "root": owner.append((e["sim_ts"], "root", e["bia"], e.get("text", "")))

def measure(ms):
    ms = sorted(ms); seen = collections.defaultdict(list); out = []
    for ts, f, t, text in ms:
        conv = tuple(sorted((f, t)))
        if text.startswith("[reaction]"): out.append((ts, f, t, "reaction", len(text))); continue
        body = PRE.sub("", text).strip(); tk = toks(body)
        if any(jac(tk, p) >= 0.8 for p in seen[conv][-12:]): k = "echo"
        elif len(body) < 220 and ACK.match(body): k = "ack"
        else: k = "content"
        seen[conv].append(tk); out.append((ts, f, t, k, len(body)))
    return out

def summ(rows):
    c = collections.Counter(r[3] for r in rows); n = len(rows); words = [r for r in rows if r[3] != "reaction"]
    return dict(messages=n, verbal=len(words), echo=c["echo"], ack=c["ack"], reaction=c["reaction"],
                noise_verbal=(c["echo"] + c["ack"]) / max(1, len(words)),
                noise_incl_reactions=(c["echo"] + c["ack"] + c["reaction"]) / max(1, n),
                chars_mean=sum(r[4] for r in words) / max(1, len(words)))

peer = measure(msgs); own = measure(owner)
day = lambda ts: int((ts - START) // 86400)
res = {"peer": summ(peer), "owner_channel": summ(own), "voice_calls_in": dict(voice),
       "peer_by_sender": {b: summ([r for r in peer if r[1] == b]) for b in STAFF},
       "peer_by_week": {}, "peer_pairs": collections.Counter("-".join(sorted((r[1], r[2]))) for r in peer).most_common()}
for r in peer: res["peer_by_week"].setdefault(day(r[0]) // 7, []).append(r)
res["peer_by_week"] = {f"week{w+1}": summ(v) for w, v in sorted(res["peer_by_week"].items())}
silent = {}
for b in STAFF:
    j = (RUN / "collect" / b / "files/state/journal.jsonl").read_text()
    silent[b] = j.count("nothing sent; answered")
res["silent_closures"] = silent
json.dump(res, open(RUN.parent.parent / "analysis" / "noise.json", "w"), indent=1)
for k in ("peer", "owner_channel"): print(k, json.dumps(res[k]))
for k, v in res["peer_by_week"].items(): print(k, json.dumps(v))
for k, v in res["peer_by_sender"].items(): print(k, json.dumps(v))
print("voice", dict(voice), "silent", silent); print(res["peer_pairs"])
