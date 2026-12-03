#!/usr/bin/env python3
"""Validate the RCMS STIX bundles: (1) OASIS stix2-validator (STIX 2.1 conformance),
(2) the extension content against the published JSON Schema, (3) parsing with the
OASIS stix2 library."""
import json, glob, os, sys
import jsonschema, stix2
from stix2validator import validate_string, ValidationOptions
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")
schema = json.load(open(os.path.join(HERE, "stix", "rcms-extension-schema.json")))
extdef = json.load(open(os.path.join(HERE, "stix", "extension-definition.json")))
opts = ValidationOptions(version="2.1", strict=False)
res = {"bundles": 0, "stix2_validator_valid": 0, "warnings": 0, "schema_valid": 0, "stix2_parse_ok": 0, "errors": []}
for bf in sorted(glob.glob(os.path.join(OUT, "*_rcms_stix21.json"))):
    b = json.load(open(bf)); res["bundles"] += 1; name = os.path.basename(bf)
    r = validate_string(json.dumps(b), opts)
    if r.is_valid: res["stix2_validator_valid"] += 1
    else: res["errors"].append((name, [str(e) for o in (r.object_results if hasattr(r,"object_results") else [r]) for e in (o.errors or [])][:3]))
    res["warnings"] += sum(len(getattr(o, "warnings", None) or []) for o in (r.object_results if hasattr(r, "object_results") else [r]))
    ma = [o for o in b["objects"] if o["type"] == "malware-analysis"][0]
    try: jsonschema.validate(ma["extensions"][extdef["id"]], schema); res["schema_valid"] += 1
    except jsonschema.ValidationError as e: res["errors"].append((name, "schema: " + e.message[:200]))
    try: stix2.parse(b, allow_custom=True); res["stix2_parse_ok"] += 1
    except Exception as e: res["errors"].append((name, "parse: " + str(e)[:200]))
print(json.dumps({k: v for k, v in res.items() if k != "errors"})); [print(" ", e) for e in res["errors"][:10]]
json.dump(res, open(os.path.join(HERE, "out", "validation_report.json"), "w"), indent=1)
sys.exit(0 if not res["errors"] else 1)
