# RCMS v1.0 Reproducibility Package (v1.0.0)

Repository: https://github.com/iouun77/rcms_reproducibility  
This release matches the revised manuscript. It includes the held-out blind validation (Round 1 pilot and Round 2 confirmatory, with the two annotations, the sealed reference outcomes and the scoring output) and the Linux ELF record (S25, RansomEXX). A Zenodo DOI is minted from the v1.0.0 tag and inserted in the manuscript before submission.

## Reproduce
```
cd scripts
python3 validate_records.py   # type/enum/required/gate: 2592 cells checked, 0 violations
python3 test_rules.py         # 56/56 unit tests (Eq. 9 counterexamples, keyspace 0, Undetermined/Not-Analyzed propagation)
python3 evaluate_rules.py     # weakness -> method -> prerequisites -> assessment from observation fields: 24 records, 0 differences
python3 compute_coverage.py   # OC 72.8 / DC 78.5 / UR 21.5 / GIR 3.4 / C_analysis 98.1; layer fill rates 81.6/53.1/86.5/92.1
python3 plot_figures.py       # Table 11 fill-rate columns (table11_fill_rates.csv) and Fig. 4 (matplotlib)
python3 plot_fig2_fig3.py      # regenerates Fig. 2 (judgment chains) and Fig. 3 (carrying an RCMS record)
python3 threshold_sensitivity.py  # judgments over 102 (T1,T2,T3) combinations -> experiments/threshold_sensitivity.json
```
Expected outputs: `scripts/expected_results.json`. Judgment distribution: Full 4 / Partial 3 / Infeasible 14 / Undetermined 3.

## Contents
- rcms_schema_v1.0.json : 108-field schema (types, allowed values, tier, gate, derives_from)
- derivation_rules.json : method / prerequisite / assessment rules
- records_24/ : 24 design-corpus records (JSON)
- records_linux/ : S25 Linux ELF record (RansomEXX; reviewer request on ELF / per-platform builds)
- validation_results.csv : per-sample method / bruteforce / assessment
- scripts/ : validation, rule tests, end-to-end judgment evaluator, coverage computation, figure generation, STIX bundle builder
- interop/ : STIX 2.1 extension-definition, 24 STIX bundles, independent consumer, MISP object template and galaxy mapping (see interop/README.md)
- benchmarks/ : per-candidate cost of a 32-bit seed search (C, OpenSSL): 1.54e6 candidates/s per CPU core
- evidence/ : code-level evidence (S24 Babuk disassembly excerpts; Supplementary Table S3)
- validation_study/ : blind validation protocol, guideline, blank answer sheet and the scoring plan fixed before scoring (annotations, sealed reference outcomes and results after unblinding)
- experiments/ : schema validity, rule soundness and fill-rate results
No malware binaries or decryption tools are included.

## Corpus construction notes
- Removed the earlier annotation-agreement study (kappa_study/); it is replaced by the human blind validation study in validation_study/.
- Identification fields corrected from the binaries: MD5 filled for S4-S8; import hash filled for S7, S8, S9, S12 (None: no import table), S19-S23; S14 import hash corrected (the previous value belonged to another file). Coverage and fill-rate values changed accordingly (OC 72.0 -> 72.5, DC 77.8 -> 78.3, UR 20.8 -> 20.6, L1 75.8 -> 77.8). Judgments are unchanged.
- Added evidence/S24_disassembly_excerpts.txt: S24 is an early Babuk build (compiled 2020-12-30, ".__NIST_K571__") that derives its keys once per run (NIST K-571 ECDH, SHA-256) and encrypts all files with double ChaCha20 under a fixed nonce and counter.

- Single judgment algorithm (Eq. 9): Full whenever some indicated path has all prerequisites Confirmed, recording the highest-priority such path; otherwise Partial with the highest-priority indicated path. evaluate_rules.py now derives the weakness indicators from the L3 observations (Table VI) instead of reading them from the records.
- Table VI key_reuse rule corrected to keystream reuse: a shared file key AND a fixed/absent nonce (previously a per-victim key alone triggered it, contradicting S7 and S12).
- Memory-Key is read only from the memory-residue observation in evidence.artifacts; recovery.method.required_artifacts is a judgment field (lookup by method.class). |O| 87, |J| 21; dependency graph acyclic.
- Keyspace 0 is excluded before thresholds; with no indicated path, an Undetermined keyspace gives Undetermined (Kleene), and Immediate or Conditional gives Keyspace-Reduced.
- Record corrections: S4 -> Undetermined (composite seed, key scope not established, as its summary states); S15 -> Undetermined (RC4 key length not established); S6 weakness indicators -> Undetermined (nonce not established); S24 keyspace 0 / bruteforce No (as S2); S9 performer; evidence.artifacts filled for S10-S23 (direct static analysis) and ransom_note.template.id Not-Analyzed for S11-S23. Every cell now holds a value or a state, so DC + UR = 100%.

- S16 relabeled Medusa -> MedusaLocker: its XOR-encrypted JSON configuration (resource SETTINGS/101, key PUTINHUILO1337) gives extension .pomoch43, note How_to_back_files.html, intermittent encryption 750,016/250,048 B, network-share option; the L2/L3 fields taken from the configuration were corrected. S4 compile timestamp recorded from the PE header (2020-03-31).

## Blind validation and cross-platform record
- Held-out blind validation (validation_study/): Round 1 is a pilot (V01-V13, guideline v1); Round 2 is the confirmatory study (ten held-out samples W01-W10, 5 recoverable / 5 not, two independent analysts, guideline v2 frozen before annotation, sealed external reference outcomes). Pooled categorical kappa 0.70 (substantial; field-qualified pooled kappa, per-field median 0.59); assessment class agreed 10/10; negative-reference agreement 5/5 on the not-recoverable stratum (no positive recovery verdict there).
- Linux ELF record added (records_linux/S25_RansomEXX_Linux.json): answers the reviewer request on ELF samples and per-platform builds. getrandom-seeded CTR-DRBG key wrapped with RSA-4096; the srand(time) call seeds only an ID string, not the key, so the rules return Infeasible - the cryptographically correct judgment.
- S17 (Akira) record: assessment revised Infeasible -> Partial (Weak-RNG) after static re-analysis located the time-seeded key RNG; the weakness.predictable_seed.detected field was then aligned to the frozen rule (seed_source=SystemTime -> Yes). Published rules reproduce 24/24 with 0 differences; judgment distribution is Full 4 / Partial 3 / Infeasible 14 / Undetermined 3.

## Definitions
- Full = theoretical recoverability under the recorded prerequisites, not demonstrated decryption.
- Infeasible = no known recovery path within the observed scope, not mathematical impossibility.

## Semantics notes
- `crypto.known_plaintext.availability` records candidate presence only and is not an input to `recovery.assessment.class`. For Key-Reuse/Static-IV, `required_conditions.candidate_verifiable = Confirmed` means a concrete verification oracle is identified.
- Thresholds T1 = 40, T2 = 56, T3 = 64 bits. `recovery.keyspace.exponent = 0` means "no exhaustive-search target".
- Method priority Hardcoded-Key > Key-Reuse > Weak-RNG > Memory-Key > Static-IV, applied first among paths whose prerequisites hold (Eq. 9); if none holds, the highest-priority indicated path is recorded and the assessment is Partial.
- Judgment rules follow Kleene three-valued logic; Not-Analyzed takes precedence over Undetermined.
- External consistency is reported only over samples with an independently published cryptographic recovery result; decryptors based on leaked or seized keys are outside RCMS scope.
