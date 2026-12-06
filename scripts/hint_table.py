"""N=500 retrieval-hint table from result files only: with (Meko) vs with_hint (Meko + generic search hint) vs
with_hint_neutral (same hint, example words that match no task) vs doc.

    venv/bin/python scripts/hint_table.py > results/retrieval_hint_table.md
"""
import glob, json, collections

def rows(paths, cond):
    return [r for p in paths for l in open(p) if l.strip() for r in [json.loads(l)]
            if r["condition"] == cond and not r.get("infra_error") and r.get("notes") != "ERROR"]

base = sorted(glob.glob("results/*_claude_code_meko_n500.jsonl"))       # with + doc, 3 repeats (two files)
hint = sorted(glob.glob("results/*_claude_code_meko-hint_n500.jsonl"))  # with_hint, 3 repeats
neutral = sorted(glob.glob("results/*_claude_code_meko-hintneutral_n500.jsonl"))  # with_hint_neutral, 3 repeats
conds = [("doc", base), ("with", base), ("with_hint", hint), ("with_hint_neutral", neutral)]
print("| condition | pass | tokens_in | tokens_in / run | tokens_out | cost $ | cost / run $ | turns | Meko calls | Meko calls / run | runs where fact was returned |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for cond, paths in conds:
    xs = rows(paths, cond)
    if not xs:
        continue
    k = len(xs)
    cost = sum(x.get("cost_usd") or 0 for x in xs)
    mc = sum(x.get("meko_tool_calls", 0) for x in xs)
    found = "n/a" if cond == "doc" else f"{sum(bool(x['memory_ids_used']) for x in xs)}/{k}"
    print(f"| {cond} | {sum(x['passed'] for x in xs)}/{k} | {sum(x['tokens_in'] for x in xs):,} | "
          f"{sum(x['tokens_in'] for x in xs) / k:,.0f} | {sum(x['tokens_out'] for x in xs):,} | {cost:.3f} | "
          f"{cost / k:.4f} | {sum(x['llm_calls'] for x in xs)} | {mc} | {mc / k:.1f} | {found} |")
print("\nPer task (pass / runs, and runs where the task's fact came back from Meko):\n")
print("| task | doc pass | with pass | with fact returned | with_hint pass | with_hint fact returned | with_hint_neutral pass | with_hint_neutral fact returned |")
print("|---|---|---|---|---|---|---|---|")
by = {c: collections.defaultdict(list) for c, _ in conds}
for cond, paths in conds:
    for x in rows(paths, cond):
        by[cond][x["task"]].append(x)
for t in sorted(set(by["with"]) | set(by["with_hint"]) | set(by["with_hint_neutral"]) | set(by["doc"])):
    cell = lambda c: f"{sum(x['passed'] for x in by[c][t])}/{len(by[c][t])}" if by[c][t] else "-"
    fr = lambda c: f"{sum(bool(x['memory_ids_used']) for x in by[c][t])}/{len(by[c][t])}" if by[c][t] else "-"
    print(f"| {t} | {cell('doc')} | {cell('with')} | {fr('with')} | {cell('with_hint')} | {fr('with_hint')} | {cell('with_hint_neutral')} | {fr('with_hint_neutral')} |")
print("\nSources: " + ", ".join(p.split("/")[-1] for p in base + hint + neutral))
