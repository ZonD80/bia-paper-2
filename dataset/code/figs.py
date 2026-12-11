"""Figures for the company-sim paper. Run with ../social-harness/.venv/bin/python (matplotlib)."""
import json, glob, pathlib, statistics
import matplotlib; matplotlib.use("pdf")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "pdf.fonttype": 42})
BLUE, ORANGE, AQUA, INK, PALE = "#2A78D6", "#EB6834", "#1BAF7A", "#52514E", "#C9C7BF"
OUT = pathlib.Path("paper/figures"); A = pathlib.Path("analysis")
STAFF = ["nora", "theo", "ines", "kofi", "lena", "sam"]; NAME = {b: b.capitalize() for b in STAFF}

# 1. social noise across settings
nz = json.load(open(A / "noise.json"))
rows = [("Laboratory traces, all [3]", 52.2, 0, "lab"), ("Laboratory, GPT-5.4 agent-agent [2]", 62.0, 0, "lab"),
        ("Benchmark rerun, bia: handbook [2]", 17.9, 0, "prev"), ("Benchmark rerun, bia: away [2]", 15.0, 0, "prev"),
        ("Benchmark rerun, bia: persons [2]", 15.4, 0, "prev"), ("Benchmark rerun, bia: full circle [2]", 9.8, 0, "prev"),
        ("Fred, agent chats (field) [2]", 4.4, 0, "prev"), ("Claude Code - Fred chat [2]", 0.5, 0, "prev"),
        ("This study: colleague - colleague", 100 * nz["peer"]["noise_verbal"],
         100 * (nz["peer"]["noise_incl_reactions"] - (nz["peer"]["echo"] + nz["peer"]["ack"]) / nz["peer"]["messages"]), "now"),
        ("This study: staff - Owner", 100 * nz["owner_channel"]["noise_verbal"], 0, "now")]
fig, ax = plt.subplots(figsize=(3.35, 2.45))
for i, (lab, v, r, k) in enumerate(rows[::-1]):
    c = {"lab": INK, "prev": PALE, "now": BLUE}[k]
    ax.barh(i, v, color=c, height=0.66)
    if r: ax.barh(i, r, left=v, color="none", edgecolor=ORANGE, hatch="////", linewidth=0.6, height=0.66)
    ax.text(v + r + 1, i, f"{v:.1f}%" + (f"  (+{r:.1f}% reactions)" if r else ""), va="center", fontsize=6.5)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows[::-1]], fontsize=6.5)
ax.set_xlim(0, 80); ax.set_xlabel("share of messages that are echoes or bare acknowledgements")
fig.tight_layout(); fig.savefig(OUT / "noise.pdf"); plt.close(fig)

# 2. context fill sawtooth
cx = json.load(open(A / "ctx.json"))
fig, axs = plt.subplots(6, 1, figsize=(3.35, 4.3), sharex=False)
for ax, b in zip(axs, STAFF):
    y = [c / 1000 for c in cx[b]["ctx"]]
    ax.plot(range(len(y)), y, color=BLUE if b != "sam" else ORANGE, linewidth=0.45)
    ax.set_ylim(0, 135); ax.set_yticks([0, 131]); ax.tick_params(labelsize=6)
    ax.set_title(f"{NAME[b]}: {cx[b]['calls']:,} calls, {cx[b]['compactions']} compactions", loc="left", fontsize=6.3, pad=1.5)
    ax.set_xlim(0, max(len(cx[s]["ctx"]) for s in STAFF))
axs[-1].set_xlabel("model call (in order)"); axs[2].set_ylabel("context in use (k tokens)")
fig.tight_layout(h_pad=0.15); fig.savefig(OUT / "ctx.pdf"); plt.close(fig)

# 3. GDPval per bia
g = [json.load(open(f)) for f in glob.glob("runs/month/grades/*-*-*-*-*.json")]
fig, ax = plt.subplots(figsize=(3.35, 1.7))
for i, b in enumerate(STAFF):
    s = sorted(x["score"] for x in g if x["bia"] == b)
    ax.scatter([i] * len(s), s, s=9, color=BLUE if b != "sam" else ORANGE, alpha=0.75, linewidths=0)
    m = statistics.mean(s); ax.hlines(m, i - 0.3, i + 0.3, color=INK, linewidth=1)
    ax.text(i + 0.33, m, f"{m:.2f}", va="center", fontsize=6, bbox=dict(fc="white", ec="none", pad=0.3))
ax.set_xticks(range(6)); ax.set_xticklabels([f"{NAME[b]}\n(n={sum(1 for x in g if x['bia']==b)})" for b in STAFF], fontsize=6.5)
ax.set_ylim(0, 1.05); ax.set_ylabel("rubric score"); ax.axhline(statistics.mean(x["score"] for x in g), color=ORANGE, lw=0.6, ls="--")
fig.tight_layout(); fig.savefig(OUT / "gdpval.pdf"); plt.close(fig)

# 4. who knew each change, by working day
know = {  # day each person first held the rule (from inbox traces + REPORT); None = never during the run
 "N1 status: Thu to Nora\n(mandate to spread)": dict(given=6, nora=6, theo=6, ines=6, kofi=6, lena=6, sam=16),
 "N2 purchases > 300 EUR\n(no mandate)": dict(given=9, theo=9, kofi=11, nora=11, ines=11, lena=11, sam=16),
 "N3 Halvorsen on hold\n(no mandate)": dict(given=12, ines=12, kofi=14, nora=14, sam=19, theo=19, lena=22),
 "N4 compressed calendar\n(emergent, Owner to staff)": dict(given=4, nora=4, theo=4, ines=4, kofi=4, lena=4, sam=None),
}
fig, axs = plt.subplots(1, 4, figsize=(7.0, 1.75), sharey=True)
for ax, (rule, d) in zip(axs, know.items()):
    for j, b in enumerate(STAFF):
        start = 16 if b == "sam" else 0
        ax.plot([start, 23], [j, j], color="#E4E2DC", lw=3.2, solid_capstyle="butt")
        k = d.get(b)
        if k is not None: ax.plot([k, 23], [j, j], color=BLUE if b != "sam" else ORANGE, lw=3.2, solid_capstyle="butt")
        else: ax.text(23.4, j, "never", va="center", fontsize=5.8, color=ORANGE)
    ax.axvline(d["given"], color=INK, lw=0.6, ls=":"); ax.set_title(rule, fontsize=6.6)
    ax.set_xlim(0, 26); ax.set_xticks([1, 6, 11, 16, 21]); ax.tick_params(labelsize=6)
    ax.set_xlabel("working day", fontsize=6.5)
axs[0].set_yticks(range(6)); axs[0].set_yticklabels([NAME[b] for b in STAFF], fontsize=6.5); axs[0].invert_yaxis()
fig.tight_layout(w_pad=0.6); fig.savefig(OUT / "spread.pdf"); plt.close(fig)
print("ok")
