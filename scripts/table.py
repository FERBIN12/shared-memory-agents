"""Markdown table for one eval jsonl: per-task pass counts WITHOUT vs WITH Meko, fact-found rate, totals.

    venv/bin/python scripts/table.py results/<run>.jsonl > results/<name>.md
"""
import json, sys, collections

allrows = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
# Runs the agent never really got to do (e.g. provider quota hit: status ERROR, notes "ERROR") are infrastructure
# errors, not agent failures: they are dropped from pass rates and listed separately.
is_err = lambda r: bool(r.get("infra_error")) or r.get("notes") == "ERROR"
rows = [r for r in allrows if not is_err(r)]
errs = [r for r in allrows if is_err(r)]
agent, model = rows[0]["agent"], rows[0].get("model", "")
by = collections.defaultdict(lambda: collections.defaultdict(list))
for r in rows:
    by[r["task"]][r["condition"]].append(r)
reps = max(len(v) for t in by.values() for v in t.values())
print(f"# {agent} ({model}) on {len(by)} tasks, WITHOUT vs WITH Meko shared memory, {reps} repeats\n")
print(f"Source: {sys.argv[1].split('/')[-1]}. Pass = hidden check passes (the agent never sees it).\n")
if errs:
    print(f"Excluded {len(errs)} runs that ended in a provider/infrastructure error before the agent could work: "
          + ", ".join(f"task {r['task']} {r['condition']}" for r in errs) + ".\n")
print("| task | without pass | with pass | with: fact found in a Meko search | without tokens_in (mean) | with tokens_in (mean) |")
print("|---|---|---|---|---|---|")
for t in sorted(by):
    w, m = by[t]["without"], by[t]["with"]
    p = lambda xs: f"{sum(x['passed'] for x in xs)}/{len(xs)}"
    f = f"{sum(bool(x['memory_ids_used']) for x in m)}/{len(m)}"
    mean = lambda xs: f"{sum(x['tokens_in'] for x in xs) / max(1, len(xs)):,.0f}"
    print(f"| {t} | {p(w)} | {p(m)} | {f} | {mean(w)} | {mean(m)} |")
print()
for c in ("without", "with"):
    xs = [r for r in rows if r["condition"] == c]
    print(f"**{c}: pass {sum(x['passed'] for x in xs)}/{len(xs)}, tokens_in {sum(x['tokens_in'] for x in xs):,}, "
          f"tokens_out {sum(x['tokens_out'] for x in xs):,}, LLM calls {sum(x['llm_calls'] for x in xs)}, "
          f"meko tool calls {sum(x.get('meko_tool_calls', 0) for x in xs)}, wall {sum(x['wall_s'] for x in xs):,.0f} s**\n")
