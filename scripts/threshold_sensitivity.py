#!/usr/bin/env python3
"""Sensitivity of the judgments to the search thresholds T1, T2, T3 (Section IV-B):
recompute bruteforce.feasibility, seed.feasibility and assessment.class for every record
over a grid of thresholds and count how many records change relative to (40, 56, 64)."""
import json, glob, os, itertools, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import evaluate_rules as E
recs = {os.path.basename(p).split("_")[0]: json.load(open(p))["fields"] for p in glob.glob("../records_24/*.json")}
def run(T1, T2, T3):
    E.T1, E.T2, E.T3 = T1, T2, T3
    # Use the canonical seed_feasibility() (predictability AND observability AND 0 < k <= T2,
    # reserved k = 0 excluded), not a local reimplementation (R9-03). It reads the module
    # thresholds set just above, so the sensitivity sweep and the engine stay consistent.
    return {s: (E.bruteforce(f.get("recovery.keyspace.exponent")), E.seed_feasibility(f), E.judge(f)[1]) for s, f in recs.items()}
base = run(40, 56, 64); rows = []
for T1, T2, T3 in itertools.product([24, 32, 36, 40, 44, 48], [48, 56, 64], [56, 64, 80, 96, 128, 160]):
    if not T1 <= T2 <= T3: continue
    r = run(T1, T2, T3)
    rows.append({"T1": T1, "T2": T2, "T3": T3,
                 "bruteforce_changed": sum(r[s][0] != base[s][0] for s in recs),
                 "seed_feasibility_changed": sum(r[s][1] != base[s][1] for s in recs),
                 "assessment_changed": sum(r[s][2] != base[s][2] for s in recs),
                 "changed_samples": ",".join(sorted({s for s in recs if r[s] != base[s]}, key=lambda x: int(x[1:])))})
E.T1, E.T2, E.T3 = 40, 56, 64
json.dump(rows, open("../experiments/threshold_sensitivity.json", "w"), indent=1)
stable = [x for x in rows if x["assessment_changed"] == 0]
print(f"grid points {len(rows)}; assessment unchanged at {len(stable)}; max assessment changes {max(x['assessment_changed'] for x in rows)}")
for x in rows:
    if x["bruteforce_changed"] or x["seed_feasibility_changed"] or x["assessment_changed"]: print(x)
