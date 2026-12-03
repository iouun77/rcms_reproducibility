#!/usr/bin/env python3
"""Write the per-sample layer fill rates of Table 11 (table11_fill_rates.csv) and regenerate Fig. 4 (mean fill rate per layer)
from records_24 using the Equation (15) fill rate of compute_coverage.py. Requires matplotlib."""
import json, glob, os, statistics, sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else HERE
exec(open(os.path.join(HERE, "compute_coverage.py")).read().split("rows=[classify")[0])
recs = sorted(glob.glob(os.path.join(ROOT, "records_24", "S*.json")), key=lambda p: int(os.path.basename(p).split("_")[0][1:]))
ids, fams, fills, judg = [], [], [], []
for p in recs:
    r = json.load(open(p)); ids.append(r["_meta"]["sample_id"]); fams.append(r["_meta"]["family"])
    fills.append(classify(r)["fill"]); judg.append(r["fields"]["recovery.assessment.class"])
cols = {"L1": "#9ecae1", "L2": "#6baed6", "L3": "#3182bd", "L4": "#08519c"}
plt.rcParams.update({"font.family": "Liberation Serif", "pdf.fonttype": 42})
# Per-sample layer fill rates (Table 11, columns L1-L4); the former per-sample figure was merged into Table 11.
with open(os.path.join(OUT, "table11_fill_rates.csv"), "w") as fh:
    fh.write("sample_id,family,L1,L2,L3,L4,assessment.class\n")
    for i, f, fl, j in zip(ids, fams, fills, judg):
        fh.write(f"{i},{f}," + ",".join(str(round(fl[L] * 100)) for L in ("L1", "L2", "L3", "L4")) + f",{j}\n")
fig, ax = plt.subplots(figsize=(3.6, 2.8), dpi=300); plt.rcParams.update({"font.size": 8})
means = [statistics.mean(f[L] for f in fills) * 100 for L in ("L1", "L2", "L3", "L4")]
sds = [statistics.stdev(f[L] for f in fills) * 100 for L in ("L1", "L2", "L3", "L4")]
ax.bar(range(4), means, yerr=sds, capsize=3, color=[cols[L] for L in cols], width=0.6)
for i, m in enumerate(means): ax.text(i, m + sds[i] + 1.5, f"{m:.1f}%", ha="center", fontsize=8)
ax.set_xticks(range(4)); ax.set_xticklabels(["L1\nIdentification", "L2\nBehavioral", "L3\nCryptographic", "L4\nRecoverability"], fontsize=7.5)
ax.set_ylabel("Mean fill rate (%)", fontsize=8); ax.set_ylim(0, 115); ax.tick_params(labelsize=7.5)
ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False); fig.tight_layout()
fig.savefig(os.path.join(OUT, "Fig4_fillrate_per_layer.png")); fig.savefig(os.path.join(OUT, "Fig4_fillrate_per_layer.pdf")); plt.close(fig)
print("means", [round(m, 1) for m in means])
