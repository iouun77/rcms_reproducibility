#!/usr/bin/env python3
"""Score the RCMS blind validation study as fixed in SCORING_PLAN.md (2026-11-24).
usage: python3 score_validation.py A1_batch1.xlsx,A1_batch2.xlsx A2_batch1.xlsx,A2_batch2.xlsx selection_and_labels.csv evaluate_rules.py [--dry-run]
--practice runs the pipeline on the unscored practice sample P00 only.
--dry-run parses and normalises both sheets and reports field groups and parse problems only;
it computes no agreement statistic and reads no reference outcome."""
import sys, re, json, csv, random, importlib.util, collections
import openpyxl

SAMPLES = [f"V{i:02d}" for i in range(1, 14)]          # Amendment 1: V01-V13
BATCH1 = [f"V{i:02d}" for i in range(1, 11)]
STATES = ("None", "Undetermined", "Not-Analyzed")
EXCLUDED = {"recovery.method.required_artifacts"}
COND = ["keystream_reuse_confirmed", "candidate_verifiable", "seed_observable", "file_encryption_key_verified"]
SEED = 20261124; B = 2000

def is_field(x): return isinstance(x, str) and re.match(r"^[a-z_]+(\.[a-z_0-9]+)+$", x)

def group(allowed):
    a = str(allowed or "")
    if a.startswith("json-array of"): return "cat_list"
    if "int(" in a: return "int"
    head = a.split("|")[0]
    if head in ("free-text", "json-array", "LIST", "email/tox/telegram", "crypto_function[]") or head.startswith("e.g."): return "free"
    return "cat"

def opts(allowed): return [o.strip() for o in str(allowed).replace("json-array of", "").split("|")]

def canon_token(t, allowed):
    t = str(t).strip().strip('"').strip("'")
    for o in opts(allowed) + list(STATES):
        if t.lower() == o.lower(): return o
    return t

def as_list(v):
    s = str(v).strip()
    if s.startswith("["):
        try: x = json.loads(s); return [str(i) for i in x] if isinstance(x, list) else [s]
        except Exception: pass
    return [p.strip() for p in s.split(",") if p.strip()]

def norm(v, allowed, g):
    if v is None or str(v).strip() == "": return "<blank>"
    if g == "cat": return canon_token(v, allowed)
    if g == "cat_list":
        items = sorted(set(canon_token(x, allowed) for x in as_list(v)))
        if items in ([], ["None"]): return "None"
        if items in (["Undetermined"], ["Not-Analyzed"]): return items[0]
        return "[" + ",".join(items) + "]"
    if g == "int":
        s = str(v).strip()
        return str(int(float(s))) if re.fullmatch(r"\d+(\.0+)?", s) else canon_token(s, allowed)
    return str(v).strip()

def load(paths, samples=None):
    """paths: one answer sheet, or several separated by commas (batch 1, batch 2)."""
    wbs = [openpyxl.load_workbook(p) for p in str(paths).split(",")]; out = {}; groups = {}
    for s in (samples or SAMPLES):
        ws = next(wb[s] for wb in wbs if s in wb.sheetnames); rec = {}
        for i in range(1, ws.max_row + 1):
            f = ws.cell(i, 1).value
            if not is_field(f) or f in EXCLUDED: continue
            g = group(ws.cell(i, 3).value); groups[f] = g
            rec[f] = norm(ws.cell(i, 4).value, ws.cell(i, 3).value, g)
        out[s] = rec
    return out, groups

def kappa(pairs):
    n = len(pairs)
    if n == 0: return None
    po = sum(a == b for a, b in pairs) / n
    ca = collections.Counter(a for a, _ in pairs); cb = collections.Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return None if pe == 1 else (po - pe) / (1 - pe)

def pairs_for(A1, A2, fields, samples):
    return [(f + "=" + A1[s][f], f + "=" + A2[s][f]) for s in samples for f in fields]

def boot(stat, samples):
    rng = random.Random(SEED); vals = []
    for _ in range(B):
        rs = [rng.choice(samples) for _ in samples]
        v = stat(rs)
        if v is not None: vals.append(v)
    vals.sort()
    return (vals[int(0.025 * len(vals))], vals[int(0.975 * len(vals)) - 1]) if vals else (None, None)

def layer(f):
    if f.startswith(("sample.", "ransom_note.", "payment.")): return "L1"
    if f.startswith(("target.", "impact.")): return "L2"
    if f.startswith("crypto."): return "L3"
    return "L4"

def to_record(rec):
    f = {k: v for k, v in rec.items() if not k.startswith("cond.")}
    for k in ("crypto.symmetric.algorithm", "crypto.asymmetric.algorithm", "crypto.encryption.extent"):
        v = f.get(k)
        if v and v.startswith("["): f[k] = json.dumps(v[1:-1].split(","))
    conds = {c: {"status": rec.get("cond." + c, "Undetermined")} for c in COND}
    conds["no_reboot_heap_intact"] = {"status": "Undetermined"}
    f["recovery.method.required_conditions"] = json.dumps(conds)
    f["crypto.known_plaintext.availability"] = "Yes" if rec.get("cond.known_plaintext.candidate_observed") == "Yes" else "Undetermined"
    ks = rec.get("crypto.symmetric.key_size")
    f["recovery.keyspace.exponent"] = ks if ks not in ("<blank>",) else "Undetermined"
    return f

def main():
    a1p, a2p, labp, evp = sys.argv[1:5]; dry = "--dry-run" in sys.argv
    if "--practice" in sys.argv:   # pipeline check on the unscored practice sample P00 only
        spec = importlib.util.spec_from_file_location("ev", evp); ev = importlib.util.module_from_spec(spec); spec.loader.exec_module(ev)
        for n, pth in (("A1", a1p), ("A2", a2p)):
            R, _ = load(pth, ["P00"]); print(n, "P00 ->", ev.judge(to_record(R["P00"]))[:2])
        return
    A1, g1 = load(a1p); A2, g2 = load(a2p)
    assert g1 == g2, "answer sheets differ in fields"
    G = collections.defaultdict(list)
    for f, g in g1.items(): G[g].append(f)
    print("field groups:", {k: len(v) for k, v in G.items()}, "(total", len(g1), ")")
    blanks = [(n, s, f) for n, R in (("A1", A1), ("A2", A2)) for s in SAMPLES for f in R[s] if R[s][f] == "<blank>"]
    print("blank values:", len(blanks))
    if dry:
        print("dry run: no statistics computed, no reference outcome read"); return
    cat = G["cat"] + G["cat_list"]
    res = {}
    k = kappa(pairs_for(A1, A2, cat, SAMPLES))
    res["kappa_pooled"] = {"value": k, "ci95": boot(lambda ss: kappa(pairs_for(A1, A2, cat, ss)), SAMPLES), "pairs": len(cat) * len(SAMPLES)}
    p = pairs_for(A1, A2, cat, SAMPLES); res["percent_agreement"] = sum(a == b for a, b in p) / len(p)
    res["kappa_by_layer"] = {}
    for L in ("L1", "L2", "L3", "L4"):
        fl = [f for f in cat if layer(f) == L]
        if fl: res["kappa_by_layer"][L] = {"fields": len(fl), "value": kappa(pairs_for(A1, A2, fl, SAMPLES)),
                                           "ci95": boot(lambda ss, fl=fl: kappa(pairs_for(A1, A2, fl, ss)), SAMPLES)}
    per = {f: kappa([(A1[s][f], A2[s][f]) for s in SAMPLES]) for f in cat}
    defined = sorted(v for v in per.values() if v is not None)
    res["per_field_kappa_median"] = defined[len(defined) // 2] if defined else None
    res["per_field_kappa_undefined"] = sorted(f for f, v in per.items() if v is None)
    res["integer_exact_agreement"] = sum(A1[s][f] == A2[s][f] for s in SAMPLES for f in G["int"]) / (len(G["int"]) * len(SAMPLES))
    spec = importlib.util.spec_from_file_location("ev", evp); ev = importlib.util.module_from_spec(spec); spec.loader.exec_module(ev)
    J = {n: {s: ev.judge(to_record(R[s]))[:2] for s in SAMPLES} for n, R in (("A1", A1), ("A2", A2))}
    ref = {}
    for row in csv.DictReader(open(labp, encoding="utf-8-sig")):
        if row["code"] in SAMPLES: ref[row["code"]] = row["public_recovery_result"].lower().startswith("path exists")
    res["judgments"] = {s: {"A1": J["A1"][s], "A2": J["A2"][s], "reference_path": ref[s]} for s in SAMPLES}
    res["assessment_agreement_A1_A2"] = sum(J["A1"][s][1] == J["A2"][s][1] for s in SAMPLES) / len(SAMPLES)
    res["assessment_kappa_A1_A2"] = kappa([(J["A1"][s][1], J["A2"][s][1]) for s in SAMPLES])
    for n in ("A1", "A2"):
        dec = [s for s in SAMPLES if J[n][s][1] not in ("Undetermined", "Not-Analyzed")]
        hit = lambda s: (J[n][s][1] in ("Full", "Partial")) == ref[s]
        res[f"path_agreement_{n}"] = {"all": sum(hit(s) for s in SAMPLES) / len(SAMPLES),
                                      "decided": (sum(hit(s) for s in dec) / len(dec)) if dec else None, "n_decided": len(dec)}
    b1 = [s for s in BATCH1]
    res["secondary_batch1_only"] = {"kappa_pooled": kappa(pairs_for(A1, A2, cat, b1)),
                                    "path_agreement_A1": sum((J["A1"][s][1] in ("Full", "Partial")) == ref[s] for s in b1) / len(b1),
                                    "path_agreement_A2": sum((J["A2"][s][1] in ("Full", "Partial")) == ref[s] for s in b1) / len(b1)}
    print(json.dumps(res, indent=1, ensure_ascii=False))

if __name__ == "__main__": main()
