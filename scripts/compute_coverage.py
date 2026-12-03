#!/usr/bin/env python3
"""Compute the coverage measures of the paper exactly as defined (equation numbers of the CSI manuscript):
  Eq.(12) OC = |Obs| / |A|            Eq.(13) DC = (|Obs| + |None_a|) / |A|
  unresolved share 1 - DC = (|U| + |NA|) / |A|;  gate share (|F| - |A|) / |F|   (reported in the text)
  Eq.(14) C_analysis = (|F| - |F_NA|) / |F|
  Eq.(15) fill-rate(F_layer) = (|Confirmed| + |None|) / (|F_layer| - |Not-Analyzed|)   [gate-entailed None counted as None]
A = applicable fields = F minus fields deactivated by a gate (same four gate parents as validate_records.py).
Averages are reported over the 24 records; per-sample counts are written to ../experiments/coverage_counts.csv.
"""
import json, glob, os, re, statistics
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,"..")
schema=json.load(open(os.path.join(ROOT,"rcms_schema_v1.0.json")))["fields"]
paths=[f["path"] for f in schema]; layer={f["path"]:f["layer"] for f in schema}
# gate relations: a field is gated by '<prefix>.present' / '<prefix>.included' when that gate is No/None
# gate parents (identical to validate_records.py)
GATES={"crypto.kdf.present":"crypto.kdf.","crypto.asymmetric.algorithm":"crypto.asymmetric.","ransom_note.present":"ransom_note.","payment.victim_id.present":"payment.victim_id."}
STATES=("None","Undetermined","Not-Analyzed")
def is_absent(v): return v in ("No","None",None,"")
def classify(rec):
    f=rec["fields"]; inactive=set()
    for g,pre in GATES.items():
        if is_absent(f.get(g)):
            for p in paths:
                if p!=g and p.startswith(pre): inactive.add(p)
    A=[p for p in paths if p not in inactive]
    obs=[p for p in A if f.get(p) not in STATES and f.get(p) not in (None,"")]
    none_a=[p for p in A if f.get(p)=="None"]           # analysis-confirmed absence (gate-entailed None are in `inactive`, not in A)
    und=[p for p in A if f.get(p)=="Undetermined"]; na=[p for p in A if f.get(p)=="Not-Analyzed"]
    F=len(paths); nA=len(A)
    oc=len(obs)/nA; dc=(len(obs)+len(none_a))/nA; ur=(len(und)+len(na))/nA; gir=(F-nA)/F
    ca=(F-sum(1 for p in paths if f.get(p)=="Not-Analyzed"))/F
    fr={}
    for L in ("L1","L2","L3","L4"):
        FL=[p for p in paths if layer[p]==L]; conf=[p for p in FL if f.get(p) not in STATES and f.get(p) not in (None,"")]
        nn=[p for p in FL if f.get(p)=="None"]; nan=[p for p in FL if f.get(p)=="Not-Analyzed"]
        fr[L]=(len(conf)+len(nn))/(len(FL)-len(nan))
    return dict(OC=oc,DC=dc,UR=ur,GIR=gir,C_analysis=ca,fill=fr,n=dict(F=F,A=nA,Obs=len(obs),None_a=len(none_a),U=len(und),NA=len(na),gated=F-nA))
files=sorted(glob.glob(os.path.join(ROOT,"records_24","S*.json")), key=lambda x:int(re.search(r"S(\d+)_",os.path.basename(x)).group(1)))
rows=[classify(json.load(open(j))) for j in files]
import csv
with open(os.path.join(ROOT,"experiments","coverage_counts.csv"),"w",newline="") as fh:
    w=csv.writer(fh); w.writerow(["record","F","A_applicable","Obs","None_a","Undetermined","Not_Analyzed","gated","OC","DC","unresolved","C_analysis","fill_L1","fill_L2","fill_L3","fill_L4"])
    for j,r in zip(files,rows):
        n=r["n"]; w.writerow([os.path.basename(j)[:-5],n["F"],n["A"],n["Obs"],n["None_a"],n["U"],n["NA"],n["gated"],f"{r['OC']:.4f}",f"{r['DC']:.4f}",f"{r['UR']:.4f}",f"{r['C_analysis']:.4f}"]+[f"{r['fill'][L]:.4f}" for L in ("L1","L2","L3","L4")])
mean=lambda k: statistics.mean(r[k] for r in rows)*100
print(f"OC {mean('OC'):.1f}%  DC {mean('DC'):.1f}%  UR {mean('UR'):.1f}%  GIR {mean('GIR'):.1f}%  C_analysis {mean('C_analysis'):.1f}%  (N={len(rows)})")
for L in ("L1","L2","L3","L4"): print(f"  fill-rate {L}: {statistics.mean(r['fill'][L] for r in rows)*100:.1f}%")
