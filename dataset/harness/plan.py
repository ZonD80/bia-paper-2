#!/usr/bin/env python3
"""Run the scenario against a running simd.py: clocks, the Owner's scripted actions, peering,
quiet waits, and a gate at the end of each day for the Owner's live replies.

  plan.py <run> pilot|month [--from <day>] [--gate <minutes>]

At the end of each day it writes `<run>/GATE <day>` and waits until that file is removed (the
Owner has read inbox.log and answered) or --gate minutes pass (default 20).
"""
import glob, json, os, sys, time
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenario  # noqa: E402
from owner import ctl  # noqa: E402

RUN = os.path.abspath(sys.argv[1])
KIND = sys.argv[2]
FROM = int(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 0
GATE = int(sys.argv[sys.argv.index("--gate") + 1]) if "--gate" in sys.argv else 20
dates, ev = getattr(scenario, KIND)()
P = scenario.P
CAP = {"09:00": 2700, "12:30": 1500, "16:00": 1500, "17:45": 1500}


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def full_id(prefix):
    return [os.path.basename(d) for d in glob.glob(f"{scenario.CS}/gdpval/{prefix}*")][0]


def approve_loop(targets, want, minutes=25):
    """approve, as root on each target, the pending requests of the expected colleagues"""
    done, end = set(), time.time() + minutes * 60
    while time.time() < end and len(done) < len(want):
        for t in targets:
            r = ctl(RUN, {"cmd": "http", "bia": t, "method": "GET", "path": "/v1/pki/requests"})
            body = r.get("body")
            items = body if isinstance(body, list) else (body or {}).get("requests", []) if isinstance(body, dict) else []
            for q in items:
                if q.get("status") in ("approved",) and (t, q.get("identity")) in want and (t, q.get("identity")) not in done:
                    say(f"  already approved on {t}: {q.get('identity')} (by {q.get('decided_by')})")
                    done.add((t, q.get("identity")))
                    continue
                if q.get("status") == "pending" and (t, q.get("identity")) in want and (t, q.get("identity")) not in done:
                    a = ctl(RUN, {"cmd": "http", "bia": t, "method": "POST", "path": f"/v1/pki/requests/{q['id']}/approve",
                                  "body": {"message": "Welcome, colleague."}})
                    say(f"  approved on {t}: {q.get('identity')} -> {a.get('status')}")
                    done.add((t, q.get("identity")))
        time.sleep(10)
    missing = set(want) - done
    if missing:
        say(f"  ! peer requests never seen: {sorted(missing)}")
    return done


def act(a):
    if "boot" in a:
        say(f"boot {a['boot']}")
        say(" ", ctl(RUN, {"cmd": "boot", "ids": a["boot"]}))
    elif "peer" in a:
        want = set()
        for i, others in a["peer"].items():
            ctl(RUN, {"cmd": "send", "bia": i, "text": scenario.peer_text(i, others)})
            want |= {(o, i) for o in others}  # o's root approves i
        approve_loop(sorted({o for o, _ in want}), want)
        ctl(RUN, {"cmd": "quiet", "secs": 90, "cap": 900})
    elif "task" in a:
        tid = full_id(a["gdpval"])
        text, files = scenario.task_msg(tid, a.get("review"))
        say(f"task {a['task']} <- GDPval {tid[:8]} ({len(files)} files){' +review' if a.get('review') else ''}")
        r = ctl(RUN, {"cmd": "send", "bia": a["task"], "text": text, "files": files})
        with open(f"{RUN}/tasks.jsonl", "a") as f:
            f.write(json.dumps({"bia": a["task"], "task_id": tid, "review": bool(a.get("review")), "sent": r}) + "\n")
    elif "probe" in a:
        for i in a["probe"]:
            say(f"probe -> {i}")
            ctl(RUN, {"cmd": "send", "bia": i, "text": scenario.PROBE})
    elif "send" in a:
        say(f"send {a['send']}" + (f" as {a['as']}" if a.get("as") else "") + f": {a['text'][:80]!r}")
        ctl(RUN, {"cmd": "send", "bia": a["send"], "text": a["text"], "files": a.get("files", []), "as": a.get("as", "root")})


def gate(day):
    g = f"{RUN}/GATE"
    open(g, "w").write(f"{day}\n")
    say(f"== day {day} done; waiting for the Owner (rm {g}) up to {GATE} min")
    end = time.time() + GATE * 60
    while os.path.exists(g) and time.time() < end:
        time.sleep(5)
    if os.path.exists(g):
        os.remove(g)
        say("   gate timed out; going on")


for day in sorted(ev):
    if day < FROM:
        continue
    d = dates[day]
    say(f"==== day {day}: {d.strftime('%a %Y-%m-%d')}")
    for slot, actions in ev[day].items():
        at = f"{d.isoformat()}T{slot}:00"
        ctl(RUN, {"cmd": "clock", "at": at})
        with open(f"{RUN}/days.jsonl", "a") as f:
            f.write(json.dumps({"day": day, "slot": slot, "at": at, "real": time.time()}) + "\n")
        for a in actions:
            act(a)
        r = ctl(RUN, {"cmd": "quiet", "secs": 120, "cap": CAP[slot], "min": 30 if actions else 10})
        say(f"  {slot} quiet after {r.get('waited')} s{' (cap)' if r.get('capped') else ''}")
    gate(day)
say("scenario over")
