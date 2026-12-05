"""Teach a Meko datapack the 10 real facts + N synthetic distractors (same order as the DOC condition).
Usage: MEKO_API_KEY=... python scripts/teach_scale.py N   (datapack contextcon-scale-N)"""
import sys, time
sys.path.insert(0, ".")
from eval.run import make_memory
from eval.harness import load_tasks
n = int(sys.argv[1]); t0 = time.time()
make_memory("meko", True, load_tasks(), f"contextcon-scale-{n}", n)
print(f"taught {10 + n} facts in {time.time() - t0:.0f}s")
