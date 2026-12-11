#!/usr/bin/env python3
"""The company simulation daemon: the company LAN, the bias' VMs, their clocks and the Owner's
sessions (root on every bia). Controlled over a unix socket by owner.py.

  simd.py <run-dir> --at <ISO local time of the first boot>

Run dir (relative paths: unix sockets must stay under 104 bytes):
  vm/<id>.img           disks (made by `owner.py images`)
  vm/<id>.serial/.mon/.clk/.log   QEMU sockets and serial logs
  events.jsonl          every message between the Owner and a bia, every clock change
  inbox.log             one line per message a bia sends the Owner (watched by Claude)
  owner-files/<id>/     files bias sent to the Owner
  ctl.sock              control socket (one JSON request per connection)
"""
import json, os, re, socket, subprocess, sys, threading, time, traceback
from datetime import datetime, timezone
UTC = timezone.utc


def parse(s):
    """ISO time in the VMs' zone (UTC)"""
    d = datetime.fromisoformat(s)
    return (d if d.tzinfo else d.replace(tzinfo=UTC)).timestamp()

HERE = os.path.dirname(os.path.abspath(__file__))
CS = os.path.dirname(HERE)
AGENT = os.path.abspath(f"{CS}/../../agent")
sys.path.insert(0, f"{AGENT}/tests/integration")
import webbus  # noqa: E402

RUN = os.path.abspath(sys.argv[1])
AT = sys.argv[sys.argv.index("--at") + 1] if "--at" in sys.argv else None
os.chdir(RUN)
os.makedirs("vm", exist_ok=True)
STAFF = json.load(open(f"{CS}/company.json"))["people"]
BY = {p["id"]: p for p in STAFF}
FW = "/opt/homebrew/share/qemu"
MEM, CPUS = os.environ.get("MEM", "1800M"), os.environ.get("CPUS", "2")
ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b[78()][0-9A-B]?")
READY = re.compile(r"Ready for commands|<-(?:\x1b\[[0-9;]*m)* ")
lock = threading.Lock()
offset = [0.0]  # sim time - real time
if AT:
    offset[0] = parse(AT) - time.time()


def sim_now():
    return time.time() + offset[0]


def iso(t=None):
    return datetime.fromtimestamp(sim_now() if t is None else t, UTC).strftime("%Y-%m-%d %a %H:%M:%S")


ev_lock = threading.Lock()


def event(kind, **kw):
    e = {"kind": kind, "sim": iso(), "sim_ts": round(sim_now(), 1), "real": round(time.time(), 1), **kw}
    with ev_lock:
        with open("events.jsonl", "a") as f:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    return e


def say(*a):
    print(time.strftime("%H:%M:%S"), f"[{iso()}]", *a, flush=True)


# ---------------------------------------------------------------- VMs
class VM:
    def __init__(self, ident):
        p = BY[ident]
        self.id, self.port = ident, p["port"]
        self.last_out, self.ready, self.cursor = time.time(), False, 0
        self.buf = []
        for s in ("serial", "mon", "clk"):
            if os.path.exists(f"vm/{ident}.{s}"):
                os.remove(f"vm/{ident}.{s}")
        vars_fd = f"vm/efivars-{ident}.fd"
        if not os.path.exists(vars_fd):
            subprocess.run(["cp", f"{FW}/edk2-arm-vars.fd", vars_fd], check=True)
        rtc = datetime.fromtimestamp(sim_now(), UTC).strftime("%Y-%m-%dT%H:%M:%S")
        cmd = ["qemu-system-aarch64", "-M", "virt", "-accel", "hvf", "-cpu", "host", "-smp", CPUS, "-m", MEM,
               "-drive", f"if=pflash,format=raw,readonly=on,file={FW}/edk2-aarch64-code.fd",
               "-drive", f"if=pflash,format=raw,file={vars_fd}",
               "-rtc", f"base={rtc},clock=host",
               "-device", "virtio-rng-pci",
               "-netdev", f"user,id=n0,hostfwd=tcp:127.0.0.1:{self.port}-:443", "-device", "virtio-net-pci,netdev=n0",
               "-netdev", "stream,id=lan,server=off,reconnect-ms=1000,addr.type=unix,addr.path=lan.sock",
               "-device", f"virtio-net-pci,netdev=lan,mac={p['mac']}",
               "-drive", f"if=none,id=d0,format=raw,file=vm/{ident}.img", "-device", "virtio-blk-pci,drive=d0,serial=flash",
               "-device", "virtio-serial-pci",
               "-chardev", f"socket,id=clk,path=vm/{ident}.clk,server=on,wait=off",
               "-device", "virtserialport,chardev=clk,name=company.clock",
               "-device", "ramfb", "-device", "qemu-xhci", "-device", "usb-kbd", "-display", "none",
               "-monitor", f"unix:vm/{ident}.mon,server,nowait", "-serial", f"unix:vm/{ident}.serial,server,nowait"]
        self.qlog = open(f"vm/{ident}.qemu.log", "a")
        self.proc = subprocess.Popen(cmd, stdout=self.qlog, stderr=subprocess.STDOUT)
        self.log = open(f"vm/{ident}.log", "a")
        self.s = None
        for _ in range(300):
            try:
                s = socket.socket(socket.AF_UNIX)
                s.connect(f"vm/{ident}.serial")
                self.s = s
                break
            except OSError:
                time.sleep(0.2)
        if self.s is None:
            raise RuntimeError(f"{ident}: no serial socket")
        threading.Thread(target=self.reader, daemon=True).start()
        say(f"[{ident}] QEMU started (port {self.port})")

    def reader(self):
        import codecs
        dec = codecs.getincrementaldecoder("utf-8")(errors="replace")
        while True:
            try:
                d = self.s.recv(65536)
            except OSError:
                break
            if not d:
                break
            t = dec.decode(d)
            self.log.write(t)
            self.log.flush()
            self.last_out = time.time()
            with lock:
                self.buf.append(t)
                if len(self.buf) > 4000:
                    self.buf = self.buf[-2000:]
            if not self.ready and READY.search(ANSI.sub("", "".join(self.buf[-50:]))):
                self.ready = True
                say(f"[{self.id}] agent up")

    def tail(self, n=4000):
        with lock:
            raw = "".join(self.buf)[-(n * 3):]
        return ANSI.sub("", raw)[-n:]

    def mon(self, c):
        try:
            m = socket.socket(socket.AF_UNIX)
            m.connect(f"vm/{self.id}.mon")
            m.sendall((c + "\n").encode())
            time.sleep(0.5)
            out = m.recv(65536).decode(errors="replace")
            m.close()
            return out
        except OSError:
            return ""

    def clock(self, epoch):
        """one persistent connection to the guest's company.clock port"""
        err = ""
        for _ in range(5):
            try:
                if getattr(self, "clk", None) is None:
                    c = socket.socket(socket.AF_UNIX)
                    c.settimeout(15)
                    c.connect(f"vm/{self.id}.clk")
                    self.clk = c
                self.clk.sendall(f"SET {int(epoch)}\n".encode())
                r = b""
                while not r.endswith(b"\n"):
                    d = self.clk.recv(100)
                    if not d:
                        raise OSError("eof")
                    r += d
                return r.decode().strip().splitlines()[-1]
            except OSError as e:
                err = repr(e)
                try:
                    self.clk.close()
                except Exception:  # noqa: BLE001
                    pass
                self.clk = None
                time.sleep(2)
        return f"ERR {err}"


vms, owners = {}, {}


# ---------------------------------------------------------------- Owner sessions
class SimCred(webbus.Cred):
    def auth(self, nonce, ca_sha):
        ts = int(sim_now())
        msg = f"bia-auth-v1\n{nonce}\n{ca_sha}\n{ts}\n".encode()
        return {"t": "auth", "chain": [webbus.b64u(d) for d in self.chain], "ts": ts,
                "sig": webbus.b64u(self.sign(msg)), "nonce": nonce}


class Owner:
    """root's live session on one bia: messages in both directions, files, typing."""

    def __init__(self, ident, who="root"):
        self.id, self.who = ident, who
        self.port = BY[ident]["port"]
        pem = f"{CS}/pki/{ident}/certs/root.pem" if who == "root" else f"{CS}/pki/{ident}/certs/{who}.crt"
        key = None if who == "root" else f"{CS}/pki/{ident}/certs/{who}.key"
        self.cred = SimCred(pem, key, port=self.port)
        self.s, self.typing, self.seen = None, (False, 0), set()
        self.open()
        threading.Thread(target=self.pump, daemon=True).start()

    def open(self):
        for _ in range(120):
            try:
                self.cred.ca_sha = None
                s = webbus.Session(self.port, self.cred, name="Robin" if self.who == "root" else self.who)
                if s.hello is not None:
                    self.s = s
                    # history the session brings: remember ids so they are not logged twice
                    return
                why = f"bye={s.bye}"
            except OSError as e:
                why = repr(e)
            time.sleep(3)
        raise RuntimeError(f"owner session on {self.id}: {why}")

    def pump(self):
        while True:
            s = self.s
            f = s.wait(lambda f: f.get("t") in ("m", "typing"), 60)
            if f is None:
                if s.closed:
                    say(f"[{self.id}] owner session closed; reopening")
                    try:
                        self.open()
                    except RuntimeError as e:
                        say(str(e))
                        time.sleep(10)
                continue
            if f["t"] == "typing":
                self.typing = (bool(f.get("on")), time.time())
                continue
            m = f["m"]
            if m.get("from") != "bia" or m.get("id") in self.seen:
                continue
            self.seen.add(m.get("id"))
            files = []
            for a in m.get("files") or []:
                name = os.path.basename(a.get("name") or a.get("fid", "file"))
                if a.get("fid") and a.get("size") is not None:
                    data = s.pull(a["fid"], a["size"], secs=120)
                    d = f"owner-files/{self.id}" if self.who == "root" else f"other-files/{self.who}@{self.id}"
                    os.makedirs(d, exist_ok=True)
                    p = f"{d}/{int(sim_now())}-{name}"
                    if data is not None:
                        open(p, "wb").write(data)
                        files.append(p)
                    else:
                        files.append(f"(not pulled) {name}")
            e = event("from_bia", bia=self.id, to=self.who, id=m.get("id"), text=m.get("text", ""), files=files,
                      bia_ts=m.get("ts"))
            with open("inbox.log", "a") as f2:
                first = (m.get("text") or "").replace("\n", " ⏎ ")
                f2.write(f"{e['sim']} {self.id.upper()} -> {'Robin' if self.who == 'root' else self.who}: {first}"
                         + (f" [files: {', '.join(files)}]" if files else "") + "\n")

    def send(self, text, files=()):
        offers = []
        for p in files:
            offers.append(self.s.offer(open(p, "rb").read(), os.path.basename(p)))
        r = self.s.act("send", text=text, files=offers, wait=30) if offers else self.s.act("send", text=text, wait=30)
        event("to_bia", bia=self.id, frm=self.who, text=text, files=[os.path.basename(p) for p in files], ack=bool(r))
        return r


# ---------------------------------------------------------------- control
def busy_now():
    out = []
    for i, o in owners.items():
        if o.who != "root":
            continue
        on, t = o.typing
        if on and time.time() - t < 900:
            out.append(i)
    return out


def quiet_for():
    """seconds since the last serial output of any running VM"""
    if not vms:
        return 1e9
    return time.time() - max(v.last_out for v in vms.values())


def set_clock(epoch):
    offset[0] = epoch - time.time()
    res = {i: v.clock(epoch) for i, v in vms.items()}
    event("clock", to=iso(epoch), res=res)
    say(f"clock -> {iso(epoch)} {res}")
    return res


def boot(ids):
    for i in ids:
        if i in vms and vms[i].proc.poll() is None:
            continue
        vms[i] = VM(i)
    end = time.time() + 1200
    while time.time() < end and not all(vms[i].ready for i in ids):
        for i in ids:
            v = vms[i]
            if not v.ready and time.time() - v.last_out > 15 and v.tail(300).rstrip().endswith("->"):
                v.ready = True  # the console's idle prompt after the boot turn
                say(f"[{i}] agent idle at its prompt")
            if vms[i].proc.poll() is not None:
                raise RuntimeError(f"{i}: QEMU exited {vms[i].proc.returncode}")
        time.sleep(2)
    for i in ids:
        if not vms[i].ready:
            raise RuntimeError(f"{i}: not ready after 20 min")
        vms[i].clock(sim_now())
        owners[i] = Owner(i)
        say(f"[{i}] owner session open")
    return {i: "up" for i in ids}


def http(ident, method, path, body=None):
    """as root on bia `ident`"""
    o = owners[ident]
    st, b = webbus.request(o.port, method, path, body, cred=o.cred)
    try:
        return st, json.loads(b)
    except ValueError:
        return st, b.decode(errors="replace")


def handle(req):
    c = req["cmd"]
    if c == "status":
        return {"sim": iso(), "quiet": round(quiet_for()), "typing": busy_now(),
                "vms": {i: {"alive": v.proc.poll() is None, "ready": v.ready, "silent": round(time.time() - v.last_out)}
                        for i, v in vms.items()}}
    if c == "boot":
        return boot(req["ids"])
    if c == "clock":
        return set_clock(req["epoch"] if "epoch" in req else parse(req["at"]))
    if c == "send":
        who = req.get("as", "root")
        key = req["bia"] if who == "root" else f"{who}@{req['bia']}"
        if key not in owners:
            owners[key] = Owner(req["bia"], who)
        r = owners[key].send(req["text"], req.get("files", []))
        return {"ack": r}
    if c == "quiet":
        need, cap = req.get("secs", 120), req.get("cap", 1500)
        t0 = time.time()
        while time.time() - t0 < cap:
            if quiet_for() >= need and not busy_now() and time.time() - t0 >= req.get("min", 20):
                return {"waited": round(time.time() - t0), "quiet": round(quiet_for())}
            time.sleep(3)
        return {"waited": round(time.time() - t0), "capped": True, "typing": busy_now()}
    if c == "http":
        return dict(zip(("status", "body"), http(req["bia"], req["method"], req["path"], req.get("body"))))
    if c == "tail":
        return {"text": vms[req["bia"]].tail(req.get("n", 4000))}
    if c == "down":
        for i in req.get("ids") or list(vms):
            vms[i].mon("system_powerdown")
        return {"ok": True}
    if c == "kill":
        for i in req.get("ids") or list(vms):
            vms[i].mon("quit")
        return {"ok": True}
    raise ValueError(f"unknown cmd {c}")


def serve():
    if os.path.exists("ctl.sock"):
        os.remove("ctl.sock")
    srv = socket.socket(socket.AF_UNIX)
    srv.bind("ctl.sock")
    srv.listen(8)

    def one(c):
        try:
            data = b""
            while not data.endswith(b"\n"):
                d = c.recv(65536)
                if not d:
                    break
                data += d
            req = json.loads(data)
            try:
                res = {"ok": True, "res": handle(req)}
            except Exception as e:  # noqa: BLE001
                res = {"ok": False, "error": f"{e!r}", "trace": traceback.format_exc()[-1500:]}
            c.sendall((json.dumps(res, default=str) + "\n").encode())
        finally:
            c.close()

    while True:
        c, _ = srv.accept()
        threading.Thread(target=one, args=(c,), daemon=True).start()


switch = subprocess.Popen([sys.executable, f"{HERE}/switch.py", "lan.sock"], stdout=open("switch.log", "a"), stderr=subprocess.STDOUT)
time.sleep(1)
event("daemon", at=AT)
say(f"simd up in {RUN}; sim time {iso()}")
try:
    serve()
finally:
    for v in vms.values():
        if v.proc.poll() is None:
            v.mon("quit")
    switch.kill()
