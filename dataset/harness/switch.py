#!/usr/bin/env python3
"""A learning Ethernet switch for QEMU `-netdev stream` clients on one unix socket
(frames: 4-byte big-endian length + Ethernet frame). The company LAN of the simulation.

  switch.py <socket-path>
"""
import os, socket, struct, sys, threading

path = sys.argv[1]
if os.path.exists(path):
    os.remove(path)
srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
srv.bind(path)
srv.listen(16)
ports, macs, lock, wl = [], {}, threading.Lock(), {}


def send(c, frame):
    try:
        with wl[c]:  # frames from several ports must not interleave on one socket
            c.sendall(struct.pack(">I", len(frame)) + frame)
    except (OSError, KeyError):
        pass


def port(c):
    buf = b""
    with lock:
        ports.append(c)
        wl[c] = threading.Lock()
    try:
        while True:
            d = c.recv(65536)
            if not d:
                break
            buf += d
            while len(buf) >= 4:
                n = struct.unpack(">I", buf[:4])[0]
                if len(buf) < 4 + n:
                    break
                frame, buf = buf[4:4 + n], buf[4 + n:]
                dst, src = frame[0:6], frame[6:12]
                with lock:
                    macs[src] = c
                    out = macs.get(dst) if not dst[0] & 1 else None
                    targets = [out] if out is not None and out is not c else [p for p in ports if p is not c]
                for t in targets:
                    send(t, frame)
    except OSError:
        pass
    with lock:
        ports.remove(c)
        for m in [m for m, p in macs.items() if p is c]:
            del macs[m]
    c.close()


print(f"switch on {path}", flush=True)
while True:
    c, _ = srv.accept()
    threading.Thread(target=port, args=(c,), daemon=True).start()
