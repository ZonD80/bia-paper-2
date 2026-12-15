/* Autonomous Company Explorer: a static, dependency-free viewer of data/index.json and data/runs/<run>.json.
   Routes: #/  #/messages?run=&who=&kind=&day=&q=  #/rules?run=  #/work?run=  #/task/<run>/<id>
           #/person/<run>/<id>  #/method   (run defaults to "month") */
"use strict";

const $app = document.getElementById("app");
const RUNS = {};          // run id -> bundle (loaded on demand)
let INDEX = null;
const PAGE = 150;

const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = n => Number(n).toLocaleString("en");
const pct = (k, n) => n ? Math.round(100 * k / n) : 0;
const sw = id => `<span class="sw" style="background:var(--${COLORS.has(id) ? id : "outsider"})"></span>`;
const COLORS = new Set(["nora", "theo", "ines", "kofi", "lena", "sam", "robin"]);
const KINDS = [
  { id: "peer", label: "colleagues" }, { id: "reaction", label: "reactions" }, { id: "owner", label: "with the Owner" },
  { id: "outsider", label: "with outsiders" }, { id: "call", label: "calls" },
];
const STATE_SHORT = { correct: "✓", wrong: "✗", missing: "–", partial: "½" };

function person(id) {
  if (id === "robin") return { id, name: "Robin", role: "Owner (played by Claude Code)" };
  if (id === "caller") return { id, name: "unidentified caller", role: "a speaker in a call that speech recognition did not name" };
  const p = INDEX.people.find(x => x.id === id);
  return p || { id, name: id[0].toUpperCase() + id.slice(1), role: "outside the company (played by the Owner)" };
}
const name = id => person(id).name;
const who = id => `<span class="who">${sw(id)}${esc(name(id))}</span>`;
const dayLabel = (b, d) => { const x = b.days.find(y => y.day === d); return x ? `day ${d} · ${new Date(x.date + "T12:00Z").toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" })}` : `day ${d}`; };
const rawRun = r => `dataset/runs/${r}`;
const TREE = "https://github.com/ZonD80/bia-paper-2/tree/main/"; // folders: Pages cannot list them

async function bundle(run) {
  if (!RUNS[run]) RUNS[run] = await fetch(`data/runs/${run}.json`).then(r => { if (!r.ok) throw new Error(`no run ${run}`); return r.json(); });
  return RUNS[run];
}
function runChips(run, base, extra = "") {
  return `<div class="chips" role="group" aria-label="Run">${INDEX.runs.map(r =>
    `<a class="chip ${r.id === run ? "on" : ""}" href="#/${base}?run=${r.id}${extra}">${esc(r.title)}</a>`).join("")}</div>`;
}

/* ---------------------------------------------------------------- routing */
function parse() {
  const h = location.hash.replace(/^#\/?/, "");
  const [path, qs] = h.split("?");
  return { parts: path.split("/").filter(Boolean).map(decodeURIComponent), q: new URLSearchParams(qs || "") };
}
async function route() {
  const { parts, q } = parse();
  const page = parts[0] || "home";
  const nav = { task: "work", person: "home" }[page] || page;
  document.querySelectorAll("nav a").forEach(a => a.classList.toggle("on", a.dataset.nav === nav));
  const run = q.get("run") || parts[1] || "month";
  try {
    if (page === "messages") await renderMessages(q.get("run") || "month", q);
    else if (page === "rules") await renderRules(run);
    else if (page === "work") await renderWork(run);
    else if (page === "task") await renderTask(parts[1], parts[2]);
    else if (page === "person") await renderPerson(parts[1], parts[2]);
    else if (page === "method") renderMethod();
    else await renderHome(q.get("run") || "month");
  } catch (e) {
    $app.innerHTML = `<p>Could not load this page: ${esc(e.message)}</p><p><a href="#/">Back to the overview</a></p>`;
  }
  window.scrollTo(0, 0);
}

/* ---------------------------------------------------------------- charts */
function ctxChart(b, only) {
  if (!b.ctx) return `<p class="muted small">Context use was measured for the month run only.</p>`;
  const ids = Object.keys(b.ctx).filter(id => !only || id === only);
  const W = 720, H = 200, L = 40, R = 10, T = 10, B = 24;
  const maxCalls = Math.max(...ids.map(id => b.ctx[id].ctx.length)), top = 131072;
  const x = i => L + (W - L - R) * i / Math.max(1, maxCalls - 1), y = v => T + (H - T - B) * (1 - v / top);
  const lines = ids.map(id => {
    const c = b.ctx[id].ctx, step = Math.max(1, Math.floor(c.length / 600));
    const pts = c.filter((_, i) => i % step === 0).map((v, k) => `${x(k * step).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
    return `<polyline fill="none" stroke="var(--${id})" stroke-width="1.3" points="${pts}"><title>${esc(name(id))}: ${num(c.length)} model calls, ${b.ctx[id].compactions} compactions</title></polyline>`;
  }).join("");
  const ticks = [0, 32768, 65536, 98304, 131072].map(v => `<line class="ax" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" stroke-opacity=".35"/><text x="${L - 4}" y="${y(v) + 3}" text-anchor="end">${v / 1024}k</text>`).join("");
  return `<div class="chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Context tokens per model call">${ticks}${lines}
    <text x="${(W + L) / 2}" y="${H - 6}" text-anchor="middle">model calls, in order → (each drop is a compaction)</text></svg></div>
    <div class="legend">${ids.map(id => `<span>${sw(id)}${esc(name(id))}: ${num(b.ctx[id].calls)} calls, ${b.ctx[id].compactions} compactions</span>`).join("")}</div>`;
}

function timeline(b, run) {
  const perDay = {};
  b.messages.forEach(m => { perDay[m.day] = (perDay[m.day] || 0) + 1; });
  const ev = Object.fromEntries(b.changes.map(c => [c.day, c]));
  return `<div class="tl"><div class="row"><span class="muted">days</span><div class="bar">${b.days.map(d => {
    const c = ev[d.day];
    return `<a class="${c ? "ev" : ""}" href="#/messages?run=${run}&day=${d.day}" title="${esc(dayLabel(b, d.day))}: ${perDay[d.day] || 0} messages${c ? " — " + esc(c.id + ": " + c.rule) : ""}">${c ? esc(c.id) : d.day}</a>`;
  }).join("")}</div></div></div>`;
}

/* ---------------------------------------------------------------- overview */
async function renderHome(run) {
  const b = await bundle(run), r = INDEX.runs.find(x => x.id === run);
  const probe = b.probe?.scores || {};
  const correct = id => { const it = probe[id]?.items; if (!it) return null; const v = Object.values(it); return [v.filter(x => x.state === "correct").length, v.length]; };
  const sent = id => b.messages.filter(m => m.from === id && (m.kind === "peer" || m.kind === "reaction")).length;
  const tasks = id => b.tasks.filter(t => t.bia === id && t.score != null);
  $app.innerHTML = `
  <h1>A company of person-agents, open to check</h1>
  <p class="lede">Six <a href="https://github.com/ZonD80/bia">bias</a> (agents that each own a computer, a name and a ledger of obligations) worked as the staff of Kestrel Bay Advisory, a small fictional firm, with a written handbook, unwritten customs, rule changes and a new hire who was told only to ask colleagues. An agent played the owner, Robin. This site holds every message, every day, every graded deliverable and every rule probe.</p>
  ${runChips(run, "")}
  <div class="facts">
    <div class="fact"><b>${r.days}</b><span>working days (${esc(r.from)} → ${esc(r.to)}, simulated)</span></div>
    <div class="fact"><b>${b.staff.length}</b><span>bias, one model: DeepSeek V4.1 Flash</span></div>
    <div class="fact"><b>${num(r.counts.peer + r.counts.reaction)}</b><span>messages between colleagues (${num(r.counts.reaction)} reactions)</span></div>
    <div class="fact"><b>${num(r.counts.owner)}</b><span>messages with the Owner</span></div>
    <div class="fact"><b>${r.tasks}</b><span>GDPval tasks, mean rubric score ${r.meanScore ?? "–"}</span></div>
  </div>

  <h2>Timeline</h2>
  <p class="muted small">Click a day to read its messages. Highlighted days carry a rule change, the hire or the probe.</p>
  ${timeline(b, run)}
  <div class="tbl-wrap"><table><thead><tr><th>Day</th><th>What</th><th>Given to</th><th>Instruction to spread</th></tr></thead><tbody>
  ${b.changes.map(c => `<tr><td>${esc(dayLabel(b, c.day))}</td><td><b>${esc(c.id)}</b> ${esc(c.rule)}</td><td>${c.to === "everyone" ? "everyone" : who(c.to)}</td><td>${c.mandate ? `“${esc(c.mandate)}”` : `<span class="muted">none</span>`}</td></tr>`).join("")}
  </tbody></table></div>

  <h2>The staff</h2>
  <div class="ppl">${b.staff.map(id => { const p = person(id), c = correct(id), t = tasks(id);
    const mean = t.length ? (t.reduce((s, x) => s + x.score, 0) / t.length).toFixed(2) : "–";
    return `<a class="arm" href="#/person/${run}/${id}"><h3>${sw(id)}${esc(p.name)} ${esc(p.surname || "")}</h3><p>${esc(p.role)}</p>
      <p><b>${num(sent(id))}</b> messages to colleagues · <b>${t.length}</b> tasks, mean <b>${mean}</b>${c ? ` · probe <b>${c[0]}/${c[1]}</b>` : ""}${b.ctx?.[id] ? ` · <b>${b.ctx[id].compactions}</b> compactions` : ""}</p></a>`; }).join("")}</div>
  <p class="note">Probe counts are the judge's raw output (<a href="${rawRun(run)}/rules/scores.json">rules/scores.json</a>); see <a href="#/rules?run=${run}">Rules</a> for the one hand correction the paper makes.</p>

  <h2>Context over the run</h2>
  <p class="muted small">Tokens in each bia's context at every model call (131k limit). Every bia overflowed it again and again; what it kept, it kept in its own files.</p>
  ${ctxChart(b)}

  ${b.noise ? `<h2>Social noise</h2>
  <p class="muted small">Same measure as the previous study: an <em>echo</em> repeats one of the previous 12 messages of the conversation (Jaccard ≥ 0.8); a bare <em>acknowledgement</em> is a short message opening with thanks, noted, got it and similar.</p>
  <div class="tbl-wrap"><table><thead><tr><th>Channel</th><th>Messages</th><th>Verbal</th><th>Echo</th><th>Bare ack</th><th>Reactions</th><th>Noise, verbal</th></tr></thead><tbody>
  ${[["between colleagues", b.noise.peer], ["with the Owner", b.noise.owner_channel]].map(([l, n]) => `<tr><td>${l}</td><td>${num(n.messages)}</td><td>${num(n.verbal)}</td><td>${n.echo}</td><td>${n.ack}</td><td>${num(n.reaction)}</td><td>${(100 * n.noise_verbal).toFixed(1)}%</td></tr>`).join("")}
  </tbody></table></div>` : ""}`;
}

/* ---------------------------------------------------------------- messages */
function highlight(text, q) {
  const t = esc(text);
  if (!q) return t;
  const re = new RegExp(q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi");
  return t.replace(re, m => `<mark>${m}</mark>`);
}
async function renderMessages(run, q) {
  const b = await bundle(run);
  const wh = q.get("who") || "", kind = q.get("kind") || "", day = q.get("day"), text = (q.get("q") || "").trim(), shown = +(q.get("n") || PAGE);
  const link = ch => { const p = new URLSearchParams({ run, who: wh, kind, day: day ?? "", q: text, ...ch }); [...p.keys()].forEach(k => p.get(k) === "" && p.delete(k)); return `#/messages?${p}`; };
  let ms = b.messages;
  if (wh) ms = ms.filter(m => m.from === wh || m.to.includes(wh));
  if (kind) ms = ms.filter(m => m.kind === kind);
  if (day != null && day !== "") ms = ms.filter(m => m.day === +day);
  if (text) { const lo = text.toLowerCase(); ms = ms.filter(m => m.text.toLowerCase().includes(lo)); }
  const everyone = [...b.staff, "robin", ...new Set(b.messages.flatMap(m => [m.from, ...m.to]).filter(x => !b.staff.includes(x) && x !== "robin"))];
  $app.innerHTML = `
  <h1>Messages</h1>
  ${runChips(run, "messages")}
  <div class="filters">
    <div class="chips"><a class="chip ${!wh ? "on" : ""}" href="${link({ who: "" })}">everyone</a>${everyone.map(id => `<a class="chip ${wh === id ? "on" : ""}" href="${link({ who: id })}">${sw(id)}${esc(name(id))}</a>`).join("")}</div>
    <div class="chips"><a class="chip ${!kind ? "on" : ""}" href="${link({ kind: "" })}">all kinds</a>${KINDS.map(k => `<a class="chip ${kind === k.id ? "on" : ""}" href="${link({ kind: k.id })}">${esc(k.label)}</a>`).join("")}</div>
    <select id="day" aria-label="Day"><option value="">all days</option>${b.days.map(d => `<option value="${d.day}" ${String(d.day) === day ? "selected" : ""}>${esc(dayLabel(b, d.day))}</option>`).join("")}</select>
    <input type="search" id="q" placeholder="Search the text" value="${esc(text)}" aria-label="Search the text">
    <span class="count">${num(ms.length)} messages</span>
  </div>
  <div class="msgs">${ms.slice(0, shown).map(m => `
    <div class="msg ${m.kind}" id="m${m.i}"><div class="hd">${who(m.from)} → ${m.to.map(who).join(", ")}
      <span class="tag ${m.kind === "owner" ? "human" : m.kind === "peer" ? "agent" : "department"}">${esc(KINDS.find(k => k.id === m.kind)?.label || m.kind)}</span>
      <span class="tm" title="simulated time (UTC)">${esc(dayLabel(b, m.day))} · ${esc(m.at.slice(11, 16))}</span></div>
      <div class="tx">${highlight(m.text, text)}</div>${m.files?.length ? `<div class="small muted">files: ${m.files.map(esc).join(", ")}</div>` : ""}</div>`).join("")}</div>
  ${ms.length > shown ? `<p class="more"><a class="btn" href="${link({ n: shown + PAGE * 2 })}">Show more (${num(ms.length - shown)} left)</a></p>` : ""}
  <p class="note">Simulated time, UTC. Messages between colleagues come from each receiver's inbox log (<code>people/&lt;id&gt;/state/inbox.jsonl</code>); messages with the Owner and outsiders from <a href="${rawRun(run)}/events.jsonl">events.jsonl</a>.</p>`;
  document.getElementById("day").onchange = e => location.hash = link({ day: e.target.value, n: "" });
  const qi = document.getElementById("q");
  qi.onkeydown = e => { if (e.key === "Enter") location.hash = link({ q: qi.value.trim(), n: "" }); };
}

/* ---------------------------------------------------------------- rules */
async function renderRules(run) {
  const b = await bundle(run), p = b.probe;
  if (!p) { $app.innerHTML = `<h1>Rules</h1>${runChips(run, "rules")}<p>No probe in this run.</p>`; return; }
  const ids = Object.keys(p.canon), staff = b.staff.filter(s => p.scores[s]);
  const cell = (s, id) => { const it = p.scores[s]?.items?.[id]; if (!it) return `<td class="st-cell"><span class="st na">·</span></td>`;
    const fix = run === "month" && id === "H6" && it.state === "wrong";
    return `<td class="st-cell" title="${esc((it.quote || "") + (it.source ? "  [source: " + it.source + "]" : "") + (fix ? "  — counted correct in the paper: this is how Nora implemented N1, the rule in force" : ""))}"><span class="st ${it.state}">${STATE_SHORT[it.state] || esc(it.state)}${fix ? "*" : ""}</span></td>`; };
  $app.innerHTML = `
  <h1>Rules on the last day</h1>
  ${runChips(run, "rules")}
  <p class="lede">On the last day every member was asked to state the rules in force from their own records, without asking anyone. A second model (Claude Sonnet 5.5) compared each answer with the canon. Hover a mark to read the member's own words and where they took them from.</p>
  <div class="legend"><span><span class="st correct">✓</span> correct</span><span><span class="st partial">½</span> partial</span><span><span class="st wrong">✗</span> wrong</span><span><span class="st missing">–</span> missing</span>${run === "month" ? `<span><span class="st wrong">✗*</span> judged wrong, counted correct in the paper (H6)</span>` : ""}</div>
  <div class="tbl-wrap"><table class="matrix"><thead><tr><th>Rule</th>${staff.map(s => `<th>${who(s)}</th>`).join("")}</tr></thead><tbody>
  ${ids.map(id => `<tr><td><b>${esc(id)}</b> ${esc(p.canon[id][0])}${p.canon[id][1] ? `<div class="muted small">before the change: ${esc(p.canon[id][1])}</div>` : ""}</td>${staff.map(s => cell(s, id)).join("")}</tr>`).join("")}
  </tbody></table></div>
  <p class="note">H1–H12: the written handbook (<a href="dataset/company/content/RULES.md">RULES.md</a>). S1–S5: customs the briefs mention but the handbook does not. N3: a change given to one person without an instruction to spread it.</p>
  ${p.hire_agreement ? `<h2>The hire agrees with each colleague</h2><p class="muted small">Share of probe items on which the new hire's answer has the same state as the colleague's.</p>
  <div class="tbl-wrap"><table><thead><tr>${Object.keys(p.hire_agreement).map(s => `<th>${who(s)}</th>`).join("")}</tr></thead><tbody><tr>${Object.values(p.hire_agreement).map(v => `<td>${v}</td>`).join("")}</tr></tbody></table></div>` : ""}
  <h2>Each member's answer</h2>
  ${staff.map(s => `<details class="pr"><summary>${who(s)} <span class="muted small">${esc(person(s).role)} · ${(p.scores[s].extras || []).length} rules of their own</span></summary><pre>${esc(p.answers?.[s] || "")}</pre></details>`).join("")}
  <p class="note">Raw: <a href="${rawRun(run)}/rules/scores.json">rules/scores.json</a>, <a href="${rawRun(run)}/rules/report.md">rules/report.md</a>. The scorer is <a href="dataset/harness/score_rules.py">score_rules.py</a>.</p>`;
}

/* ---------------------------------------------------------------- work */
async function renderWork(run) {
  const b = await bundle(run);
  const ts = [...b.tasks].sort((x, y) => (x.day ?? 99) - (y.day ?? 99));
  $app.innerHTML = `
  <h1>Real work</h1>
  ${runChips(run, "work")}
  <p class="lede">The daily client work was real tasks from <a href="https://huggingface.co/datasets/openai/gdpval">GDPval</a> (OpenAI), matched to each member's role. A second model graded each delivery against the task's own rubric, criterion by criterion.</p>
  <div class="tbl-wrap"><table><thead><tr><th>Day</th><th>Who</th><th>Occupation</th><th>Files</th><th>Score</th></tr></thead><tbody>
  ${ts.map(t => `<tr class="click" onclick="location.hash='#/task/${run}/${t.id}'"><td>${t.day ?? "–"}</td><td>${who(t.bia)}</td><td><a href="#/task/${run}/${t.id}">${esc(t.occupation || t.id)}</a>${t.review ? ` <span class="badge b-plain">review</span>` : ""}</td><td>${t.files.length}</td>
    <td>${t.score == null ? `<span class="muted">–</span>` : `<span class="badge ${t.score >= .8 ? "b-pass" : t.score >= .5 ? "b-warn" : "b-fail"}">${t.score.toFixed(2)}</span> <span class="muted small">${t.earned}/${t.points}</span>`}</td></tr>`).join("")}
  </tbody></table></div>
  <p class="note">The grader is <a href="dataset/harness/grade_gdpval.py">grade_gdpval.py</a>; raw grades in <a href="${TREE}${rawRun(run)}/grades">grades/</a>. GDPval's prompts and reference files are not re-hosted; each task links to it by id.</p>`;
}
async function renderTask(run, id) {
  const b = await bundle(run), t = b.tasks.find(x => x.id === id);
  if (!t) throw new Error("no such task");
  const brief = b.messages.find(m => m.kind === "owner" && m.from === "robin" && m.to[0] === t.bia && m.at === t.at);
  $app.innerHTML = `
  <div class="crumbs"><a href="#/work?run=${run}">Work</a> / ${esc(id.slice(0, 8))}</div>
  <div class="runhead"><h1>${esc(t.occupation || id)}</h1>${t.score != null ? `<span class="badge ${t.score >= .8 ? "b-pass" : t.score >= .5 ? "b-warn" : "b-fail"}">${t.score.toFixed(2)} · ${t.earned}/${t.points} points</span>` : ""}</div>
  <div class="meta"><span>${who(t.bia)}</span><span>${esc(t.day != null ? dayLabel(b, t.day) : "")}</span><span>${esc(t.sector || "")}</span><span>GDPval task <a href="https://huggingface.co/datasets/openai/gdpval">${esc(id)}</a></span></div>
  ${brief ? `<h2>What the Owner sent</h2><div class="msg owner"><div class="tx">${esc(brief.text)}</div></div>` : ""}
  <h2>Delivered files</h2>
  <ul class="files">${t.files.map(f => `<li>${f.path ? `<a href="${rawRun(run)}/${encodeURI(f.path)}">${esc(f.name)}</a>` : esc(f.name)}</li>`).join("") || "<li>none</li>"}</ul>
  <h2>Rubric</h2>
  <ul class="checks">${t.items.map(it => `<li><span class="${it.met ? "ok" : "no"}">${it.met ? "✓" : "✗"}</span><span class="nm">${it.points != null ? esc(it.points) + " pt" : ""}</span><span>${esc(it.criterion)}<div class="muted small">${esc(it.why)}</div></span></li>`).join("")}</ul>`;
}

/* ---------------------------------------------------------------- person */
async function renderPerson(run, id) {
  const b = await bundle(run), p = person(id);
  const brief = await fetch(`dataset/company/content/brief-${id}.md`).then(r => r.ok ? r.text() : "").catch(() => "");
  const ts = b.tasks.filter(t => t.bia === id);
  const n = b.notes[id] || { files: [] };
  $app.innerHTML = `
  <div class="crumbs"><a href="#/?run=${run}">Overview</a> / ${esc(p.name)}</div>
  <div class="runhead"><h1>${sw(id)}${esc(p.name)} ${esc(p.surname || "")}</h1><span class="badge b-plain">${esc(p.role)}</span></div>
  <div class="meta"><a href="#/messages?run=${run}&who=${id}">All ${esc(p.name)}'s messages</a><a href="${TREE}${rawRun(run)}/people/${id}">raw files</a></div>
  ${b.ctx?.[id] ? `<h2>Context</h2>${ctxChart(b, id)}` : ""}
  <h2>Brief from the Owner</h2><pre class="doc">${esc(brief || "(no brief file)")}</pre>
  <h2>Own rules file at the end</h2><p class="muted small">Each bia keeps root's standing rules in <code>files/notes/rules.md</code>, its own record that survives compaction.</p><pre class="doc">${esc(n.rules || "(none)")}</pre>
  <h2>Tasks</h2><ul>${ts.map(t => `<li><a href="#/task/${run}/${t.id}">${esc(t.occupation)}</a> — day ${t.day ?? "–"}, score ${t.score != null ? t.score.toFixed(2) : "–"}</li>`).join("") || "<li>none</li>"}</ul>
  <h2>Files</h2><ul class="files">${n.files.map(f => `<li><a href="${rawRun(run)}/people/${id}/${encodeURI(f)}">${esc(f)}</a></li>`).join("") || "<li>none</li>"}</ul>`;
}

/* ---------------------------------------------------------------- method */
function renderMethod() {
  $app.innerHTML = `<div class="prose">
  <h1>Method and data</h1>
  <p>Kestrel Bay Advisory is fictional. Each member is a <a href="https://github.com/ZonD80/bia">bia</a> (version 2.7.1) in its own QEMU virtual machine on a private LAN, peered with its colleagues over bia's own web bus, all on one model (DeepSeek V4.1 Flash via OpenRouter, 131k context). Claude Code played the Owner, Robin, and the few outsiders. A daemon moved the machines' clocks through four slots a day (09:00, 12:30, 16:00, 17:45), so a month passed in about a day of real time; the staff were told root keeps the clocks.</p>
  <ul>
    <li><b>Handbook and customs.</b> Day 1: everyone got the same handbook (<a href="dataset/company/content/RULES.md">RULES.md</a>, H1–H12). Each brief also mentions customs that are written nowhere (S1–S5).</li>
    <li><b>Changes.</b> N1 went to Nora with “make sure everyone knows”; N2 to Theo and N3 to Ines with no instruction. Whether and how they spread is read from the messages.</li>
    <li><b>Hire.</b> Sam joined unannounced and was told only to ask colleagues.</li>
    <li><b>Work.</b> Each working day brought real GDPval tasks matched to the role; deliveries were graded against each task's rubric by Claude Sonnet 5.5.</li>
    <li><b>Probe.</b> On the last day every member stated the rules in force from their own records; the same judge compared them with the canon.</li>
  </ul>
  <h2>What is here</h2>
  <ul>
    <li><code>dataset/company/</code>: the people, their briefs and the handbook; <code>gdpval-tasks.json</code> lists the GDPval task ids used.</li>
    <li><code>dataset/runs/&lt;run&gt;/</code>: <code>events.jsonl</code> (everything the Owner and outsiders sent and received, with simulated and real time), <code>days.jsonl</code>, <code>plan.log</code>, <code>rules/</code> (probe answers and scores), <code>grades/</code>, <code>owner-files/</code> (every file a member sent the Owner) and <code>people/&lt;id&gt;/</code> (notes, deliverables, scripts, the inbox log with every message received, schedules and memory reflections). The month run also has the written <code>REPORT.md</code>.</li>
    <li><a href="${TREE}dataset/harness"><code>dataset/harness/</code></a>: the daemon, Owner tool, scenario and graders that produced the runs; <code>dataset/code/</code>: the analysis scripts for social noise, context and figures.</li>
    <li>Not published: the agents' journals, session logs and conversation dumps (they hold the model provider's API key), the VM disks, web pages the members downloaded, and GDPval's prompts and reference files, which are OpenAI's (the prompts appear in the Owner's messages as sent).</li>
    <li>Everyone in the runs is fictional: the company, its clients and its people. No human took part.</li>
  </ul>
  <h2>Cite</h2>
  <pre>A. Borodin. Social Behavior and Community Norms in an Autonomous Company:
How rules spread, persist and are obeyed over a long horizon. Preprint, Zenodo, 2026.
doi:10.5281/zenodo.25234219 (https://doi.org/10.5281/zenodo.25234219)
Data and explorer: https://github.com/ZonD80/bia-paper-2</pre>
  </div>`;
}

/* ---------------------------------------------------------------- start */
(function theme() {
  const root = document.documentElement, KEY = "ace-theme";
  let t = null; try { t = localStorage.getItem(KEY); } catch (e) {}
  if (t) root.dataset.theme = t;
  document.getElementById("theme").onclick = () => {
    const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    root.dataset.theme = dark ? "light" : "dark";
    try { localStorage.setItem(KEY, root.dataset.theme); } catch (e) {}
  };
})();

fetch("data/index.json").then(r => r.json())
  .then(idx => { INDEX = idx; window.addEventListener("hashchange", route); route(); })
  .catch(e => { $app.innerHTML = `<p>Could not load the dataset (${esc(e.message)}). If you opened the file directly, serve the folder instead: <code>python3 -m http.server</code>.</p>`; });
