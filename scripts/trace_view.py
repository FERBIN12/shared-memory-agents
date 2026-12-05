"""Static page showing, per task, the shared fact in Meko and what each coding agent did with and without it.

    venv/bin/python scripts/trace_view.py results/<claude run>.jsonl results/<antigravity run>.jsonl > docs/trace.html

Reads only eval result files (real runs). Runs that ended in a provider error are left out, as in scripts/table.py.
"""
import html, json, pathlib, sys, collections

ROOT = pathlib.Path(__file__).resolve().parent.parent
tasks = {t["id"]: t for t in json.loads((ROOT / "fixtures" / "tasks.json").read_text())}
runs = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))
agents = []
for f in sys.argv[1:]:
    for line in open(f):
        r = json.loads(line)
        if r.get("infra_error") or r.get("notes") == "ERROR":
            continue
        a = {"claude_code": "Claude Code", "antigravity": "Google Antigravity"}.get(r["agent"], r["agent"])
        if a not in agents:
            agents.append(a)
        runs[r["task"]][a][r["condition"]].append(r)

def cell(xs, kind):
    if not xs:
        return '<td class="na">not run yet</td>'
    p = sum(x["passed"] for x in xs)
    found = sum(bool(x["memory_ids_used"]) for x in xs)
    pct = 100 * p / len(xs)
    extra = f'<div class="sub">fact found in Meko {found}/{len(xs)}</div>' if kind == "with" else ""
    return (f'<td><div class="bar {kind}"><span style="width:{pct:.0f}%"></span></div>'
            f'<div class="num">{p}/{len(xs)} pass</div>{extra}</td>')

rows = []
for tid in sorted(tasks):
    t = tasks[tid]
    rows.append(f'<tr class="task"><td rowspan="{len(agents)}"><b>Task {tid}</b><div class="prompt">{html.escape(t["prompt"])}</div>'
                f'<div class="fact">Meko memory: {html.escape(t["fact"])}</div></td>')
    for i, a in enumerate(agents):
        d = runs[tid][a]
        rows.append(("" if i == 0 else "<tr>") + f'<td class="agent">{a}</td>{cell(d["without"], "without")}{cell(d["with"], "with")}</tr>')

tot = []
for a in agents:
    w = [x for t in runs.values() for x in t[a]["without"]]
    m = [x for t in runs.values() for x in t[a]["with"]]
    tot.append(f'<div class="card"><h3>{a}</h3><p>without shared memory <b>{sum(x["passed"] for x in w)}/{len(w)}</b></p>'
               f'<p>with Meko <b>{sum(x["passed"] for x in m)}/{len(m)}</b></p><p class="sub">model: {html.escape(w[0]["model"] if w else "")}{" &middot; some runs not done yet (provider quota), see table" if len(w) + len(m) < 2 * len(tasks) * 3 else ""}</p></div>')

print(f"""<!doctype html><meta charset="utf-8"><title>One memory, two coding agents: trace</title>
<style>
body{{font:15px/1.45 system-ui,sans-serif;background:#0f1419;color:#e6e1cf;margin:32px auto;max-width:1150px;padding:0 20px}}
h1{{font-size:26px;margin:0 0 4px}} .lead{{color:#9aa5b1;margin:0 0 20px}}
.cards{{display:flex;gap:16px;margin:0 0 22px}} .card{{background:#1a2129;border:1px solid #2b3540;border-radius:10px;padding:12px 18px;flex:1}}
.card h3{{margin:0 0 6px;font-size:17px}} .card p{{margin:2px 0}} table{{border-collapse:collapse;width:100%}}
th,td{{border-bottom:1px solid #26303a;padding:9px 10px;vertical-align:top;text-align:left}} th{{color:#9aa5b1;font-weight:600}}
.prompt{{color:#c9d1d9;font-size:13px;margin-top:3px}} .fact{{color:#ffb454;font-size:12.5px;margin-top:6px}}
.agent{{white-space:nowrap;color:#59c2ff}} .bar{{height:10px;background:#26303a;border-radius:5px;width:150px;overflow:hidden}}
.bar span{{display:block;height:100%}} .bar.without span{{background:#8a96a3}} .bar.with span{{background:#7fd962}}
.num{{font-size:13px;margin-top:3px}} .sub{{font-size:12px;color:#9aa5b1}} .na{{color:#6c7680;font-size:13px}}
footer{{color:#6c7680;font-size:12px;margin-top:20px}}
</style>
<h1>One memory, two coding agents</h1>
<p class="lead">Each fact below lives once in a Meko datapack. Claude Code reaches it over MCP, Google Antigravity reaches it over its own MCP client.
A hidden check (never shown to the agent) decides pass or fail. Every number comes from the result files: {html.escape(", ".join(pathlib.Path(f).name for f in sys.argv[1:]))}.</p>
<div class="cards">{''.join(tot)}</div>
<table><tr><th>task and shared memory</th><th>agent</th><th>without Meko</th><th>with Meko</th></tr>
{''.join(rows)}</table>
<footer>Built with Claude Code (AI coding agent) directed by Ferbin. Runs that ended in a provider quota error are left out.</footer>""")
