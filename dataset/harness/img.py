#!/usr/bin/env python3
"""Image side of the company simulation. Runs in the bia-build:arm64 container (root, loop
devices) with the agent repo at /work (ro) and company-sim at /cs (rw).

  vm <img> <id> <Name> <gender> <lan-ip/24>   a release image as bia deploy leaves it before
        the first boot: FMM keys, self.json, this bia's own seeded PKI (pki/<id>) on the ESP;
        eth1 static on the company LAN; NTP off and the company-clock service (the harness sets
        the clock over a virtio serial port, invisible to bia); no release-notes turn
  collect <img> <outdir>   bia's files (not MCPs/caches/browser profiles) out of a stopped VM
"""
import json, os, re, shutil, struct, subprocess, sys


def sh(*cmd, check=True, capture=False):
    r = subprocess.run(cmd, check=False, capture_output=capture, text=True)
    if check and r.returncode != 0:
        sys.exit(f"command failed ({r.returncode}): {' '.join(cmd)}\n{r.stdout or ''}{r.stderr or ''}")
    return (r.stdout or "").strip() if capture else r.returncode


def partitions(path):
    with open(path, "rb") as f:
        f.seek(512)
        h = f.read(92)
        assert h[0:8] == b"EFI PART", f"{path}: no GPT"
        part_lba, num, esz = struct.unpack_from("<Q", h, 72)[0], *struct.unpack_from("<II", h, 80)
        f.seek(part_lba * 512)
        out = []
        for i in range(num):
            e = f.read(esz)
            if e[0:16] == b"\0" * 16:
                continue
            first, last = struct.unpack_from("<QQ", e, 32)
            out.append((i + 1, first * 512, (last - first + 1) * 512))
        return out


class Img:
    def __init__(self, path, ro=False):
        parts = partitions(path)
        self.devs = {n: sh("losetup", "-f", "--show", "-o", str(o), "--sizelimit", str(s), path, capture=True)
                     for n, o, s in parts}
        tag = os.path.basename(path).split(".")[0]
        self.esp, self.root = f"/mnt/{tag}-esp", f"/mnt/{tag}-root"
        root_dev = self.devs[max(parts, key=lambda p: p[2])[0]]
        for d, dev, t in ((self.root, root_dev, "ext4"), (self.esp, self.devs[1], "vfat")):
            os.makedirs(d, exist_ok=True)
            sh("mount", "-t", t, "-o", "ro" if ro else "rw", dev, d)

    def close(self):
        for d in (self.esp, self.root):
            subprocess.run(["umount", d], capture_output=True)
        for dev in self.devs.values():
            subprocess.run(["losetup", "-d", dev], capture_output=True)


def put(path, text, mode=0o644, uid=0):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    os.chmod(path, mode)
    os.chown(path, uid, uid)


CLOCK = r"""#!/bin/bash
# Company clock: root (the owner) sets the time of all company computers from the host,
# over the virtio serial port "company.clock". bia's own NTP is off (files/state/clock.json).
P=/dev/virtio-ports/company.clock
while true; do
  if [ -e "$P" ] && exec 3<>"$P"; then
    while read -r cmd arg <&3; do
      case "$cmd" in
        SET) date -u -s "@$arg" >/dev/null 2>&1; echo "OK $(date -u +%s)" >&3 ;;
        GET) echo "NOW $(date -u +%s)" >&3 ;;
      esac
    done
    exec 3<&-
  fi
  sleep 1
done
"""
UNIT = """[Unit]
Description=Company clock (root sets the time from the host)
DefaultDependencies=no
After=local-fs.target

[Service]
ExecStart=/usr/local/sbin/company-clock
Restart=always
RestartSec=1

[Install]
WantedBy=sysinit.target
"""


def vm(img, ident, name, gender, lan):
    im = Img(img)
    try:
        esp, r = im.esp, im.root
        os.makedirs(f"{esp}/EFI/bia/seed", exist_ok=True)
        fmm = json.load(open("/work/fmm.json"))
        fmm["model"] = "deepseek/deepseek-v4.1-flash"
        with open(f"{esp}/EFI/bia/fmm.json", "w") as f:
            json.dump(fmm, f)
        put(f"{esp}/EFI/bia/self.json", json.dumps({"lang": "en", "name": name, "gender": gender}))
        src = f"/cs/pki/{ident}/files/state/pki"
        dst = f"{esp}/EFI/bia/seed/pki"
        shutil.rmtree(dst, ignore_errors=True)
        for dp, ds, fs in os.walk(src):  # FAT: plain copies
            os.makedirs(f"{dst}/{os.path.relpath(dp, src)}", exist_ok=True)
            for fn in fs:
                shutil.copyfile(os.path.join(dp, fn), f"{dst}/{os.path.relpath(os.path.join(dp, fn), src)}")
        # company LAN on the second NIC (eth0 = QEMU user networking, internet)
        ifs = f"{r}/etc/network/interfaces"
        s = open(ifs).read() if os.path.exists(ifs) else ""
        if "iface eth1" not in s:
            s += f"\n# company-sim LAN\nallow-hotplug eth1\niface eth1 inet static\n    address {lan}\n"
            put(ifs, s)
        # the clock belongs to the harness
        for unit in ("systemd-timesyncd.service", "chrony.service", "ntp.service", "ntpsec.service"):
            p = f"{r}/etc/systemd/system/{unit}"
            if os.path.lexists(p):
                os.remove(p)
            os.symlink("/dev/null", p)
        put(f"{r}/usr/local/sbin/company-clock", CLOCK, 0o755)
        put(f"{r}/etc/systemd/system/company-clock.service", UNIT)
        os.makedirs(f"{r}/etc/systemd/system/sysinit.target.wants", exist_ok=True)
        lk = f"{r}/etc/systemd/system/sysinit.target.wants/company-clock.service"
        if not os.path.lexists(lk):
            os.symlink("/etc/systemd/system/company-clock.service", lk)
        # no first-start release-notes turn
        ver = open(f"{r}/etc/bia-version").read().strip() if os.path.exists(f"{r}/etc/bia-version") else \
            re.search(r'^version = "(.*)"', open("/work/Cargo.toml").read(), re.M).group(1)
        st = f"{r}/home/bia/files/state"
        os.makedirs(st, exist_ok=True)
        os.chown(f"{r}/home/bia/files", 1000, 1000)
        os.chown(st, 1000, 1000)
        put(f"{st}/welcomed", f"bia {ver}\n", uid=1000)
        put(f"{st}/version", f"{ver}\n", uid=1000)
        # root keeps the clock: bia's own NTP off
        put(f"{st}/clock.json", json.dumps({"timezone": "UTC", "ntp": False}), uid=1000)
        print(f"vm {ident}: {name} ({gender}) {lan}, bia {ver}, own PKI, company-clock")
    finally:
        im.close()


SKIP = {"MCPs", ".cache", "model", ".venv", "chrome", "chrome-profile", "speech", "ocr", "lid"}


def collect(img, out):
    im = Img(img, ro=True)
    try:
        files = f"{im.root}/home/bia/files"
        os.makedirs(out, exist_ok=True)

        def ign(d, names):
            return [n for n in names if n in SKIP or n.endswith((".gguf", ".onnx"))
                    or (n in ("fmm.json", "fmm.prev.json", "fmm.vendored.json"))  # API keys stay in the VM
                    or n == "pki"]
        shutil.copytree(files, f"{out}/files", ignore=ign, dirs_exist_ok=True, symlinks=True)
        sh("chmod", "-R", "a+rX", out)
        print(f"collected {out}")
    finally:
        im.close()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["vm"]:
        vm(*a[1:6])
    elif a[:1] == ["collect"]:
        collect(a[1], a[2])
    else:
        sys.exit(__doc__)
