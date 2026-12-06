"""Distractor scaling table from result files only (N=0 uses repeat 0 of the original 10x3 runs).

    venv/bin/python scripts/scaling_table.py > results/scaling_1205.md
"""
import glob, json

def rows(path):
    return [json.loads(l) for l in open(path) if l.strip()]

def pick(path, cond, rep0=False):
    paths = path if isinstance(path, (list, tuple)) else [path]
    return [r for p in paths for r in rows(p) if r["condition"] == cond and (not rep0 or r["repeat"] == 0)
            and not r.get("infra_error") and r.get("notes") != "ERROR"]

def name(path):
    paths = path if isinstance(path, (list, tuple)) else [path]
    return " + ".join(p.split("/")[-1] for p in paths)

runs = {0: ("results/20261205_092515_claude_code_meko.jsonl", "results/20261205_152156_claude_code_doc.jsonl")}
for n in (100, 500):
    f = sorted(glob.glob(f"results/*_claude_code_meko_n{n}.jsonl"))
    if f:
        runs[n] = (f, f)
print("# Distractor scaling test: DOC (all notes pasted) vs Meko search, Claude Code claude-haiku-5-5\n")
print("N = number of SYNTHETIC distractor team facts added to the 10 real ones (fixtures/distractors.json). "
      "DOC pastes 10+N shuffled facts into the prompt; WITH uses a separate Meko datapack (contextcon-scale-N) "
      "taught the same 10+N facts. 10 tasks x 1 repeat per cell, except N=500: 10 tasks x 3 repeats (two files pooled) (N=0 is repeat 0 of the earlier 10x3 runs). "
      "Numbers are sums over the 10 runs, from the jsonl files only.\n")
print("| N | condition | pass | tokens_in | tokens_in / run | tokens_out | cost $ | turns | Meko calls | source |")
print("|---|---|---|---|---|---|---|---|---|---|")
for n, (pm, pd) in sorted(runs.items()):
    for cond, path in (("doc", pd), ("with", pm)):
        xs = pick(path, cond, rep0=(n == 0))
        if not xs:
            continue
        k = len(xs)
        print(f"| {n} | {cond} | {sum(x['passed'] for x in xs)}/{k} | {sum(x['tokens_in'] for x in xs):,} | "
              f"{sum(x['tokens_in'] for x in xs) / k:,.0f} | {sum(x['tokens_out'] for x in xs):,} | "
              f"{sum(x.get('cost_usd') or 0 for x in xs):.3f} | {sum(x['llm_calls'] for x in xs)} | "
              f"{sum(x.get('meko_tool_calls', 0) for x in xs)} | {name(path)} |")
print("\nFailed runs (task, N, condition):")
for n, (pm, pd) in sorted(runs.items()):
    for cond, path in (("doc", pd), ("with", pm)):
        for x in pick(path, cond, rep0=(n == 0)):
            if not x["passed"]:
                print(f"- N={n} {cond} task {x['task']}: " + x["check_tail"].strip().splitlines()[-1][:160] if x["check_tail"].strip() else f"- N={n} {cond} task {x['task']}")
