# Interoperability demonstration (STIX 2.1 and MISP)

Run from this folder (requires `pip install stix2 stix2-validator pymisp jsonschema`):
```
python3 build_stix_extension.py   # extension-definition + JSON Schema (stix/), 24 bundles (out/)
python3 validate_stix.py          # OASIS stix2-validator, extension JSON Schema, stix2.parse -> out/validation_report.json
python3 consumer_reconstruct.py   # independent consumer: rebuilds records from bundles only -> out/reconstruction_report.json
python3 build_misp_object.py      # MISP template misp/templates/rcms-recoverability, schema check, PyMISP round trip
python3 map_misp_galaxy.py        # family -> MISP ransomware galaxy cluster -> out/misp_galaxy_mapping.csv
```
Results (2026-11-23): 24/24 bundles valid (0 errors, 0 warnings); 24/24 extension instances valid; 24/24 parsed;
2,592/2,592 cells reconstructed identically; 24/24 method and assessment values reproduced from the reconstructed records;
MISP template valid against misp-objects schema_objects.json; 24 objects, 446 attributes, 24/24 lossless round trips;
23/24 families mapped to misp-galaxy ransomware v174 (EndPoint has no cluster).

Design
- STIX: property-extension of the malware-analysis SDO; property name = RCMS path with "." replaced by "__", grouped by layer; value states (None, Undetermined, Not-Analyzed) are strings. Analyst profile = L1-L3 + evidence; consumer profile = L4.
- MISP: object template rcms-recoverability (consumer profile: assessment, method, prerequisites, keyspace, decryptor availability, key cryptographic determinants).
- out/specification_comparison.csv: judgment-critical concepts in STIX 2.1, MAEC 5.0, MISP and CycloneDX 1.6 CBOM (Supplementary Table S4).
Not tested: deployment in a production threat-intelligence platform.
Third-party files: misp/schema_objects_misp-objects.json and misp/misp-galaxy_ransomware_v174.json are copied from the MISP projects under their licenses.
