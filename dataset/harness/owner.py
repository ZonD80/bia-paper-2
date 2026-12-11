#!/usr/bin/env python3
"""The Owner's controls (talks to simd.py over <run>/ctl.sock), and image making.

  owner.py <run> images <id>...          disks from the release image (docker, img.py)
  owner.py <run> status | boot <id>... | clock <ISO UTC> | quiet [secs] [cap]
  owner.py <run> send <id> <text> [--file <path>]... [--as alex]
  owner.py <run> tail <id> [n] | http <id> <METHOD> <path> [json] | down [id...] | kill [id...]
  owner.py <run> collect <id>...          (after down) bia's files out of the disks
"""
import json, os, socket, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CS = os.path.dirname(HERE)
AGENT = os.path.abspath(f"{CS}/../../agent")
REL = f"{CS}/release/bia-arm64.img"


def ctl(run, req, timeout=None):
    c = socket.socket(socket.AF_UNIX)
    c.settimeout(timeout)
    c.connect(f"{run}/ctl.sock")
    c.sendall((json.dumps(req) + "\n").encode())
    data = b""
    while not data.endswith(b"\n"):
        d = c.recv(1 << 20)
        if not d:
            break
        data += d
    r = json.loads(data)
    if not r.get("ok"):
        raise SystemExit(f"simd: {r.get('error')}\n{r.get('trace', '')}")
    return r["res"]


def docker(*args):
    subprocess.run(["docker", "run", "--rm", "--privileged", "--platform", "linux/arm64",
                    "-v", f"{CS}:/cs:rw", "-v", f"{AGENT}:/work:ro", "bia-build:arm64",
                    "python3", "/cs/tools/img.py", *args], check=True)


def images(run, ids):
    people = {p["id"]: p for p in json.load(open(f"{CS}/company.json"))["people"]}
    os.makedirs(f"{run}/vm", exist_ok=True)
    for i in ids:
        p = people[i]
        img = f"{run}/vm/{i}.img"
        if os.path.exists(img):
            os.remove(img)
        subprocess.run(["cp", "-c", REL, img], check=True)  # APFS clone
        os.truncate(img, 16 * 1024**3)
        docker("vm", f"/cs/{os.path.relpath(img, CS)}", i, p["name"], p["gender"], p["lan"] + "/24")


def main():
    run, cmd, a = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
    if cmd == "images":
        return images(run, a)
    if cmd == "collect":
        for i in a:
            docker("collect", f"/cs/{os.path.relpath(run, CS)}/vm/{i}.img", f"/cs/{os.path.relpath(run, CS)}/collect/{i}")
        return
    if cmd == "status":
        r = ctl(run, {"cmd": "status"})
    elif cmd == "boot":
        r = ctl(run, {"cmd": "boot", "ids": a})
    elif cmd == "clock":
        r = ctl(run, {"cmd": "clock", "at": a[0]})
    elif cmd == "quiet":
        r = ctl(run, {"cmd": "quiet", "secs": int(a[0]) if a else 120, "cap": int(a[1]) if len(a) > 1 else 1500})
    elif cmd == "send":
        files = [os.path.abspath(a[i + 1]) for i, x in enumerate(a) if x == "--file"]
        who = a[a.index("--as") + 1] if "--as" in a else "root"
        r = ctl(run, {"cmd": "send", "bia": a[0], "text": a[1], "files": files, "as": who})
    elif cmd == "tail":
        print(ctl(run, {"cmd": "tail", "bia": a[0], "n": int(a[1]) if len(a) > 1 else 4000})["text"])
        return
    elif cmd == "http":
        r = ctl(run, {"cmd": "http", "bia": a[0], "method": a[1], "path": a[2], "body": json.loads(a[3]) if len(a) > 3 else None})
    elif cmd in ("down", "kill"):
        r = ctl(run, {"cmd": cmd, "ids": a})
    else:
        raise SystemExit(__doc__)
    print(json.dumps(r, indent=1, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
