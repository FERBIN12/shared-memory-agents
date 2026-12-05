"""Three-way table for Claude Code: WITHOUT vs WITH Meko vs DOC (all facts pasted in the prompt), from result files only.

    venv/bin/python scripts/compare3.py results/<without+with run>.jsonl results/<doc run>.jsonl > results/claude_code_doc_1205.md
"""
import collections, json, sys

rows = [json.loads(l) for f in sys.argv[1:] for l in open(f) if l.strip()]
rows = [r for r in rows if not (r.get("infra_error") or r.get("notes") == "ERROR")]
conds = [c for c in ("without", "with", "doc") if any(r["condition"] == c for r in rows)]
label = {"without": "WITHOUT (no shared memory)", "with": "WITH Meko (MCP search)", "doc": "DOC (all 10 facts in prompt)"}
by = collections.defaultdict(lambda: collections.defaultdict(list))
for r in rows:
    by[r["task"]][r["condition"]].append(r)


def tot(xs):
    n = len(xs)
    return {"n": n, "pass": sum(x["passed"] for x in xs), "tin": sum(x["tokens_in"] for x in xs),
            "tout": sum(x["tokens_out"] for x in xs), "cost": sum(x.get("cost_usd") or 0 for x in xs),
            "calls": sum(x["llm_calls"] for x in xs), "meko": sum(x.get("meko_tool_calls", 0) for x in xs)}


print("# Claude Code (claude-haiku-5-5): WITHOUT vs WITH Meko vs DOC baseline, 10 tasks x 3 repeats\n")
print("Sources: " + ", ".join(f.split("/")[-1] for f in sys.argv[1:]) + ". Pass = hidden check passes.\n")
print("| condition | pass | tokens_in total | tokens_in / run | tokens_out | cost $ | LLM calls (turns) | Meko tool calls |")
print("|---|---|---|---|---|---|---|---|")
for c in conds:
    t = tot([r for r in rows if r["condition"] == c])
    print(f"| {label[c]} | {t['pass']}/{t['n']} | {t['tin']:,} | {t['tin'] / t['n']:,.0f} | {t['tout']:,} | "
          f"{t['cost']:.3f} | {t['calls']} | {t['meko']} |")
print("\n| task | " + " | ".join(f"{c} pass" for c in conds) + " | " + " | ".join(f"{c} cost $ (mean)" for c in conds) + " |")
print("|---" * (1 + 2 * len(conds)) + "|")
for k in sorted(by):
    p = [f"{sum(x['passed'] for x in by[k][c])}/{len(by[k][c])}" for c in conds]
    m = [f"{sum(x.get('cost_usd') or 0 for x in by[k][c]) / max(1, len(by[k][c])):.4f}" for c in conds]
    print(f"| {k} | " + " | ".join(p + m) + " |")
