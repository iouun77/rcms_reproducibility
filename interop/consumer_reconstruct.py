#!/usr/bin/env python3
"""Independent STIX consumer. Uses ONLY the bundles, the published extension-definition and
its JSON Schema (no RCMS code or schema file) to rebuild RCMS records, then
(1) compares every reconstructed cell with the original record and
(2) recomputes the judgment chain on the reconstructed records with the published rule engine.
"""
import json, glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
extdef = json.load(open(os.path.join(HERE, "stix", "extension-definition.json")))
xs = json.load(open(os.path.join(HERE, "stix", "rcms-extension-schema.json")))
groups = [g for g in xs["properties"] if g not in ("extension_type", "rcms_version")]
def rebuild(bundle):
    ma = next(o for o in bundle["objects"] if o["type"] == "malware-analysis" and extdef["id"] in o.get("extensions", {}))
    ext = ma["extensions"][extdef["id"]]; rec = {}
    for g in groups:
        for p, v in ext.get(g, {}).items(): rec[p.replace("__", ".")] = v       # naming rule from the extension-definition
    return rec
def norm(v):
    if isinstance(v, str):
        try:
            x = json.loads(v)
            if isinstance(x, (list, dict)): v = x
        except Exception: return v
    if isinstance(v, list): return [norm(json.dumps(i) if isinstance(i, (dict, list)) else i) if not isinstance(i, str) else (json.loads(i) if i[:1] in "{[" else i) for i in v]
    return v
sys.path.insert(0, os.path.join(HERE, "..", "scripts")); from evaluate_rules import judge
cells = same = 0; jsame = 0; n = 0; diffs = []
for bf in sorted(glob.glob(os.path.join(OUT, "*_rcms_stix21.json"))):
    sid = os.path.basename(bf).split("_")[0]; rec = rebuild(json.load(open(bf)))
    orig = json.load(open(glob.glob(os.path.join(HERE, "..", "records_24", f"{sid}_*.json"))[0]))["fields"]; n += 1
    for k, v in orig.items():
        cells += 1
        if norm(rec.get(k)) == norm(v): same += 1
        else: diffs.append((sid, k, v, rec.get(k)))
    a = judge({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in rec.items()})[:2]
    b = (orig["recovery.method.class"], orig["recovery.assessment.class"])
    jsame += a == b
    if a != b: diffs.append((sid, "JUDGMENT", b, a))
res = {"records": n, "cells": cells, "cells_identical": same, "judgments_reproduced": jsame}
print(json.dumps(res)); [print(" ", d) for d in diffs[:10]]
json.dump({**res, "differences": diffs}, open(os.path.join(OUT, "reconstruction_report.json"), "w"), indent=1, ensure_ascii=False)
