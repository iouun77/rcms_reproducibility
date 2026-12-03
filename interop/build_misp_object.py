#!/usr/bin/env python3
"""MISP object template 'rcms-recoverability' (consumer profile: recoverability judgment,
prerequisites, decryptor availability and the key cryptographic determinants), its validation
against the misp-objects JSON schema, and a PyMISP round trip for every record."""
import json, glob, os, sys, uuid
import jsonschema
from pymisp import MISPObject
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, ".."); TPL = os.path.join(HERE, "misp", "templates")
schema = {f["path"]: f for f in json.load(open(os.path.join(ROOT, "rcms_schema_v1.0.json")))["fields"]}
def enum(p): return schema[p]["allowed_values"].split("|")
# MISP attribute name -> (RCMS field, misp-attribute type, multiple)
MAP = {
 "sha256": ("sample.hash.sha256", "sha256", False),
 "family": ("family.name", "text", False),
 "assessment-class": ("recovery.assessment.class", "text", False),
 "method-class": ("recovery.method.class", "text", False),
 "required-conditions": ("recovery.method.required_conditions", "text", False),
 "required-artifacts": ("recovery.method.required_artifacts", "text", True),
 "keyspace-exponent": ("recovery.keyspace.exponent", "text", False),
 "bruteforce-feasibility": ("recovery.bruteforce.feasibility", "text", False),
 "evidence-completeness": ("recovery.assessment.evidence_completeness", "text", False),
 "confidence": ("recovery.assessment.confidence", "text", False),
 "decryptor-public-present": ("decryptor.public.present", "text", False),
 "decryptor-public-reference": ("decryptor.public.reference", "text", False),
 "symmetric-algorithm": ("crypto.symmetric.algorithm", "text", True),
 "key-scope": ("crypto.key.scope", "text", False),
 "iv-method": ("crypto.iv.method", "text", False),
 "rng-seed-source": ("crypto.random_number_generator.seed_source", "text", False),
 "encryption-extent": ("crypto.encryption.extent", "text", True),
 "rcms-record-id": ("meta.record.id", "text", False),
}
attrs = {}
for name, (p, t, mult) in MAP.items():
    a = {"description": f"RCMS {p}", "misp-attribute": t, "ui-priority": 1}
    if schema[p]["data_type"] == "enum": a["values_list"] = enum(p)
    if mult: a["multiple"] = True
    if t == "text": a["disable_correlation"] = name not in ("family",)
    attrs[name] = a
tpl = {"name": "rcms-recoverability", "meta-category": "misc", "version": 1,
       "uuid": str(uuid.uuid5(uuid.UUID("6f1e2b1c-6a51-4c43-9a8e-0b1d7c4f5a10"), "rcms-recoverability")),
       "description": "Conditional recoverability judgment of a ransomware sample recorded with RCMS 1.0 (consumer profile): method, prerequisites, keyspace, decryptor availability and key cryptographic determinants. Full = theoretical recoverability under the recorded prerequisites, not demonstrated decryption.",
       "attributes": attrs, "required": ["sha256", "assessment-class", "method-class"]}
os.makedirs(os.path.join(TPL, "rcms-recoverability"), exist_ok=True)
json.dump(tpl, open(os.path.join(TPL, "rcms-recoverability", "definition.json"), "w"), indent=2, sort_keys=True)
jsonschema.validate(tpl, json.load(open(os.path.join(HERE, "misp", "schema_objects_misp-objects.json"))))
def values(v, mult):
    if mult:
        try:
            x = json.loads(v) if isinstance(v, str) else v
            if isinstance(x, list): return [json.dumps(i, ensure_ascii=False) if isinstance(i, (dict, list)) else str(i) for i in x]
        except Exception: pass
    return [v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)]
out = {"records": 0, "objects_valid": 0, "attributes": 0, "roundtrip_identical": 0}
os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
for jf in sorted(glob.glob(os.path.join(ROOT, "records_24", "*.json"))):
    r = json.load(open(jf))["fields"]; out["records"] += 1
    o = MISPObject("rcms-recoverability", misp_objects_path_custom=TPL, standalone=True)
    sent = {}
    for name, (p, t, mult) in MAP.items():
        for v in values(r.get(p), mult):
            if v in (None, ""): continue
            o.add_attribute(name, value=v); sent.setdefault(name, []).append(v); out["attributes"] += 1
    js = o.to_json()
    back = MISPObject("rcms-recoverability", misp_objects_path_custom=TPL, standalone=True); back.from_json(js)
    got = {}
    for a in back.attributes: got.setdefault(a.object_relation, []).append(a.value)
    out["objects_valid"] += int(all(k in got for k in tpl["required"]))
    out["roundtrip_identical"] += int({k: sorted(v) for k, v in got.items()} == {k: sorted(v) for k, v in sent.items()})
    open(os.path.join(HERE, "out", os.path.basename(jf).split("_")[0] + "_rcms_misp_object.json"), "w").write(js)
print(json.dumps({"template_valid_against_misp_objects_schema": True, **out}))
json.dump(out, open(os.path.join(HERE, "out", "misp_report.json"), "w"), indent=1)
