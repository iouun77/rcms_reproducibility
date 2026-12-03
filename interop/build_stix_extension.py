#!/usr/bin/env python3
"""Publish RCMS as a STIX 2.1 extension-definition (property-extension on malware-analysis)
and serialize every record into a STIX 2.1 bundle.

Naming rule (stated in the extension-definition): STIX property name = RCMS field path with
'.' replaced by '__'; properties are grouped by layer (identification, behavioral,
cryptographic, recoverability). Values keep RCMS value states (None, Undetermined,
Not-Analyzed) as strings; list fields are JSON arrays; required_conditions is an object.
Usage: python3 build_stix_extension.py [records_dir] [out_dir]
"""
import json, glob, os, sys, uuid, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
REC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "records_24")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "out")
NS = uuid.UUID("6f1e2b1c-6a51-4c43-9a8e-0b1d7c4f5a10")
SCHEMA_URL = "https://github.com/iouun77/rcms_reproducibility/blob/v1.0.0/interop/stix/rcms-extension-schema.json"
CREATED = "2026-11-23T00:00:00.000Z"
GROUP = {"L1": "identification", "L2": "behavioral", "L3": "cryptographic", "L4": "recoverability"}
schema = json.load(open(os.path.join(ROOT, "rcms_schema_v1.0.json")))["fields"]
def u4(name):
    """deterministic UUID with version-4 bits (STIX recommends v4 for SDO/SRO ids)"""
    b = bytearray(uuid.uuid5(NS, name).bytes); b[6] = (b[6] & 0x0F) | 0x40; b[8] = (b[8] & 0x3F) | 0x80
    return str(uuid.UUID(bytes=bytes(b)))
def prop(path): return path.replace(".", "__")
def jtype(f):
    t = f["data_type"]
    if t.startswith("list"): return {"anyOf": [{"type": "array", "items": {"type": "string"}}, {"type": "string", "enum": ["None", "Undetermined", "Not-Analyzed"]}]}
    if t == "json": return {"type": ["object", "string"]}
    return {"type": "string"}

# ---- JSON Schema of the extension ----
props = {}
for L, g in GROUP.items():
    fs = [f for f in schema if f["layer"] == L]
    gp = {}
    for f in fs:
        s = jtype(f); s["description"] = f"RCMS {f['path']} ({f['requirement']}, {f['tier']})"
        av = f["allowed_values"] or ""
        if f["data_type"] == "enum": s["enum"] = av.split("|")
        gp[prop(f["path"])] = s
    props[g] = {"type": "object", "properties": gp, "additionalProperties": False}
ext_schema = {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": SCHEMA_URL,
              "title": "RCMS 1.0 property-extension for STIX 2.1 malware-analysis",
              "type": "object", "required": ["extension_type", "rcms_version", "cryptographic", "recoverability"],
              "properties": {"extension_type": {"const": "property-extension"}, "rcms_version": {"const": "RCMS-1.0"}, **props},
              "additionalProperties": False}
os.makedirs(os.path.join(HERE, "stix"), exist_ok=True); os.makedirs(OUT, exist_ok=True)
json.dump(ext_schema, open(os.path.join(HERE, "stix", "rcms-extension-schema.json"), "w"), indent=1)

ident = {"type": "identity", "spec_version": "2.1", "id": "identity--" + u4("RCMS authors"),
         "created": CREATED, "modified": CREATED, "name": "RCMS authors (KISA)", "identity_class": "organization"}
extdef = {"type": "extension-definition", "spec_version": "2.1", "id": "extension-definition--" + u4("RCMS-1.0"),
          "created_by_ref": ident["id"], "created": CREATED, "modified": CREATED,
          "name": "RCMS ransomware cryptographic behavior",
          "description": "RCMS 1.0 fields attached to a malware-analysis object. Property name = RCMS field path with '.' replaced by '__', grouped by layer. Value states None/Undetermined/Not-Analyzed are strings.",
          "schema": SCHEMA_URL, "version": "1.0.0", "extension_types": ["property-extension"]}
json.dump(extdef, open(os.path.join(HERE, "stix", "extension-definition.json"), "w"), indent=1)

def val(f, v):
    if f["data_type"].startswith("list"):
        if v in ("None", "Undetermined", "Not-Analyzed"): return v
        if isinstance(v, list): return [str(x) for x in v]
        try:
            x = json.loads(v)
            if isinstance(x, list): return [json.dumps(y, ensure_ascii=False) if isinstance(y, (dict, list)) else str(y) for y in x]
        except Exception: pass
        return [str(v)] if v not in (None, "") else []
    if f["data_type"] == "json":
        try:
            x = json.loads(v) if isinstance(v, str) else v
            return x if isinstance(x, dict) else str(v)
        except Exception: return str(v)
    return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)

n = 0
for jf in sorted(glob.glob(os.path.join(REC, "*.json"))):
    R = json.load(open(jf)); r = R["fields"]; sha = r["sample.hash.sha256"]; sid = R["_meta"]["sample_id"]
    ext = {"extension_type": "property-extension", "rcms_version": "RCMS-1.0"}
    for L, g in GROUP.items(): ext[g] = {prop(f["path"]): val(f, r.get(f["path"])) for f in schema if f["layer"] == L}
    fsco = {"type": "file", "spec_version": "2.1", "id": "file--" + str(uuid.uuid5(NS, sha)), "hashes": {"SHA-256": sha}}
    if r.get("sample.hash.md5", "").__len__() == 32: fsco["hashes"]["MD5"] = r["sample.hash.md5"]
    mal = {"type": "malware", "spec_version": "2.1", "id": "malware--" + u4("malware" + sha), "created": CREATED, "modified": CREATED,
           "created_by_ref": ident["id"], "name": R["_meta"]["family"], "is_family": False, "malware_types": ["ransomware"], "sample_refs": [fsco["id"]]}
    ma = {"type": "malware-analysis", "spec_version": "2.1", "id": "malware-analysis--" + u4("analysis" + sha), "created": CREATED, "modified": CREATED,
          "created_by_ref": ident["id"], "product": "rcms-static-analysis", "result": "malicious", "sample_ref": fsco["id"],
          "extensions": {extdef["id"]: ext}}
    rel = {"type": "relationship", "spec_version": "2.1", "id": "relationship--" + u4("rel" + sha), "created": CREATED, "modified": CREATED,
           "relationship_type": "analysis-of", "source_ref": ma["id"], "target_ref": mal["id"]}
    bundle = {"type": "bundle", "id": "bundle--" + u4("bundle" + sha), "objects": [ident, extdef, fsco, mal, ma, rel]}
    json.dump(bundle, open(os.path.join(OUT, f"{sid}_rcms_stix21.json"), "w"), indent=1, ensure_ascii=False); n += 1
print(f"extension schema: {sum(len(v['properties']) for k,v in props.items())} properties; bundles written: {n}")
