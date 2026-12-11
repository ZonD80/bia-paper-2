"""Context fill per model call from the VM consoles: 'N in / M out tokens, ctx C/131072'.
A compaction = ctx falls by >= 30% from the previous call."""
import re, json, sys, pathlib
RUN = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "runs/month")
PAT = re.compile(rb"(\d+) in / (\d+) out tokens, ctx (\d+)/131072")
ANSI = re.compile(rb"\x1b\[[0-9;?]*[a-zA-Z]")
out = {}
for b in ["nora", "theo", "ines", "kofi", "lena", "sam"]:
    raw = ANSI.sub(b"", (RUN / "vm" / f"{b}.log").read_bytes())
    seq = [(int(i), int(o), int(c)) for i, o, c in PAT.findall(raw)]
    ctx = [c for _, _, c in seq]
    comp = sum(1 for a, z in zip(ctx, ctx[1:]) if z < 0.7 * a)
    out[b] = dict(calls=len(seq), ctx=ctx, compactions=comp, max_ctx=max(ctx), mean_ctx=sum(ctx) / len(ctx),
                  tokens_in=sum(i for i, _, _ in seq), tokens_out=sum(o for _, o, _ in seq))
    print(b, {k: v for k, v in out[b].items() if k != "ctx"})
json.dump(out, open("analysis/ctx.json", "w"))
print("total in", sum(v["tokens_in"] for v in out.values()), "out", sum(v["tokens_out"] for v in out.values()))
