#!/usr/bin/env python3
"""Map the family labels of the RCMS records to clusters of the MISP ransomware galaxy
(misp-galaxy clusters/ransomware.json, version recorded in the output)."""
import json, glob, os, csv, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
g = json.load(open(os.path.join(HERE, "misp", "misp-galaxy_ransomware_v174.json")))
def key(s): return re.sub(r"(ransomware|ransomsware|ransom)$", "", re.sub(r"[^a-z0-9]", "", s.lower()))
idx = {}
for c in g["values"]:
    for n in [c["value"]] + c.get("meta", {}).get("synonyms", []): idx.setdefault(key(n), []).append(c)
rows = []
for jf in sorted(glob.glob(os.path.join(ROOT, "records_24", "*.json")), key=lambda p: int(os.path.basename(p).split("_")[0][1:])):
    R = json.load(open(jf)); fam = R["_meta"]["family"]; hits = idx.get(key(fam), [])
    exact = [c for c in hits if key(c["value"]) == key(fam)]
    pick = (exact or hits)[:1]
    rows.append({"sample_id": R["_meta"]["sample_id"], "rcms_family": fam,
                 "galaxy_cluster": pick[0]["value"] if pick else "", "cluster_uuid": pick[0]["uuid"] if pick else "",
                 "match": "value" if exact else ("synonym" if hits else "none"),
                 "cluster_has_decryptor_info": ("yes" if pick and any(k in json.dumps(pick[0].get("meta", {})).lower() for k in ("decrypt",)) else "no")})
with open(os.path.join(HERE, "out", "misp_galaxy_mapping.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
m = sum(r["match"] != "none" for r in rows)
print(json.dumps({"galaxy_version": g.get("version"), "families": len(rows), "mapped": m, "unmapped": [r["rcms_family"] for r in rows if r["match"] == "none"]}))
