#!/usr/bin/env python3
"""Unit tests for the judgment chain (evaluate_rules.py), including the counterexamples
requested in review: a higher-priority path whose prerequisites fail while a lower-priority
path is feasible, keyspace 0 before thresholds, and Undetermined / Not-Analyzed propagation."""
import sys, json
sys.path.insert(0, ".")
from evaluate_rules import (judge, bruteforce, prereq, w_key_reuse, w_weak_rng,
                            w_predictable_seed, w_static_iv, w_hardcoded_key, w_memory)

def conds(d): return {"recovery.method.required_conditions": json.dumps({k: {"status": v} for k, v in d.items()})}
C = "Confirmed"; NC = "Not-Confirmed"; UD = "Undetermined"
CSPRNG = {"crypto.random_number_generator.source": "CSPRNG-WinAPI", "crypto.random_number_generator.seed_source": "OS-Managed",
          "crypto.random_number_generator.algorithm": '["Platform-CSPRNG"]', "crypto.key.storage_location": "Header",
          "crypto.key.scope": "Per-File", "crypto.key.reuse": "No", "crypto.iv.method": "Random-CSPRNG",
          "crypto.symmetric.block_mode": "CTR", "recovery.keyspace.exponent": "256"}
def rec(**kw): r = dict(CSPRNG); r.update(kw); return r
tests = []
def T(name, got, exp): tests.append((name, got, exp))

# brute-force thresholds; reserved 0 is excluded before any threshold comparison
for k, e in ((0, "No"), (1, "Immediate"), (40, "Immediate"), (41, "Conditional"), (64, "Conditional"), (65, "No")):
    T(f"keyspace={k}", bruteforce(str(k)), e)
T("keyspace Undetermined", bruteforce("Undetermined"), "Undetermined")
T("keyspace Not-Analyzed", bruteforce("Not-Analyzed"), "Not-Analyzed")

# weakness indicators from observations (Table VI)
T("reused key (Yes) + per-victim + reused IV -> key_reuse Yes", w_key_reuse(rec(**{"crypto.key.reuse": "Yes", "crypto.key.scope": "Per-Victim", "crypto.iv.method": "Reused"})), "Yes")
T("per-victim key + random IV -> key_reuse No", w_key_reuse(rec(**{"crypto.key.scope": "Per-Victim"})), "No")
T("reused key (Yes) + per-victim + IV Undetermined -> key_reuse Undetermined", w_key_reuse(rec(**{"crypto.key.reuse": "Yes", "crypto.key.scope": "Per-Victim", "crypto.iv.method": "Undetermined"})), "Undetermined")
T("reused key (Yes) + per-victim stream, no nonce -> key_reuse Yes", w_key_reuse(rec(**{"crypto.key.reuse": "Yes", "crypto.key.scope": "Per-Victim", "crypto.iv.method": "None", "crypto.symmetric.block_mode": "XOR-Stream"})), "Yes")
T("per-file key + static IV -> key_reuse No, static_iv Yes", (w_key_reuse(rec(**{"crypto.iv.method": "Static"})), w_static_iv(rec(**{"crypto.iv.method": "Static"}))), ("No", "Yes"))
T("time-based source + TickCount seed -> weak_rng Yes", w_weak_rng(rec(**{"crypto.random_number_generator.source": "Time-Based", "crypto.random_number_generator.seed_source": "TickCount"})), "Yes")
T("composite seed -> predictable_seed Undetermined", w_predictable_seed(rec(**{"crypto.random_number_generator.seed_source": "Composite"})), "Undetermined")
T("hardcoded storage -> hardcoded_key Yes", w_hardcoded_key(rec(**{"crypto.key.storage_location": "Hardcoded"})), "Yes")
T("memory evidence read only from evidence.artifacts", w_memory(rec(**{"recovery.method.required_artifacts": '["process memory"]'})), "No")
T("memory residue observed -> Memory-Key indicator", w_memory(rec(**{"evidence.artifacts": '["RSA primes remain in process heap"]'})), "Yes")

# prerequisites as K3 conjunction
T("prereq all Confirmed -> Yes", prereq(conds({"keystream_reuse_confirmed": C, "candidate_verifiable": C}), "Key-Reuse"), "Yes")
T("prereq one Not-Confirmed -> No", prereq(conds({"keystream_reuse_confirmed": C, "candidate_verifiable": NC}), "Key-Reuse"), "No")
T("prereq one Undetermined -> Undetermined", prereq(conds({"keystream_reuse_confirmed": C, "candidate_verifiable": UD}), "Key-Reuse"), "Undetermined")

# Eq. (9): higher-priority path unavailable, lower-priority path feasible -> Full via the lower path
hk_kr = rec(**{"crypto.key.storage_location": "Hardcoded", "crypto.key.reuse": "Yes", "crypto.key.scope": "Per-Victim", "crypto.iv.method": "Reused"})
T("Hardcoded unmet + Key-Reuse met -> Key-Reuse/Full",
  judge({**hk_kr, **conds({"file_encryption_key_verified": NC, "keystream_reuse_confirmed": C, "candidate_verifiable": C})})[:2], ("Key-Reuse", "Full"))
T("Hardcoded met + Key-Reuse met -> Hardcoded-Key/Full (priority among feasible)",
  judge({**hk_kr, **conds({"file_encryption_key_verified": C, "keystream_reuse_confirmed": C, "candidate_verifiable": C})})[:2], ("Hardcoded-Key", "Full"))
T("both unmet -> highest indicated path, Partial",
  judge({**hk_kr, **conds({"file_encryption_key_verified": NC, "keystream_reuse_confirmed": UD, "candidate_verifiable": C})})[:2], ("Hardcoded-Key", "Partial"))
T("no conditions recorded -> Partial", judge(rec(**{"crypto.key.storage_location": "Hardcoded"}))[:2], ("Hardcoded-Key", "Partial"))

# Undetermined / Not-Analyzed propagation
T("confirmed path + other indicator Undetermined -> path decides",
  judge({**rec(**{"crypto.random_number_generator.source": "Time-Based", "crypto.random_number_generator.seed_source": "SystemTime", "crypto.iv.method": "Undetermined"}), **conds({"seed_observable": C, "candidate_verifiable": C})})[:2], ("Weak-RNG", "Full"))
T("no confirmed path, one Undetermined -> Undetermined", judge(rec(**{"crypto.iv.method": "Undetermined"}))[:2], ("Undetermined", "Undetermined"))
T("no confirmed path, Undetermined and Not-Analyzed -> Not-Analyzed",
  judge(rec(**{"crypto.iv.method": "Undetermined", "crypto.random_number_generator.source": "Not-Analyzed"}))[:2], ("Not-Analyzed", "Not-Analyzed"))
T("no indicator, keyspace Undetermined -> Undetermined", judge(rec(**{"recovery.keyspace.exponent": "Undetermined"}))[:2], ("None", "Undetermined"))
T("no indicator, keyspace 48 -> Keyspace-Reduced", judge(rec(**{"recovery.keyspace.exponent": "48"}))[:2], ("None", "Keyspace-Reduced"))
T("no indicator, keyspace 0 -> Infeasible (0 is not a search target)", judge(rec(**{"recovery.keyspace.exponent": "0"}))[:2], ("None", "Infeasible"))
T("no indicator, keyspace 256 -> Infeasible", judge(rec())[:2], ("None", "Infeasible"))

# --- P0 counterexamples (cryptographic-correctness hardening, 2026-12) ---
from evaluate_rules import seed_feasibility

# P0-01: keystream reuse is mode-aware. A reused key + fixed/reused IV is two-time-pad
# keystream reuse ONLY in stream / stream-equivalent modes, never in CBC/ECB/XTS.
T("P0-01 CBC + reused key + reused IV -> key_reuse No (block mode, not two-time pad)",
  w_key_reuse(rec(**{"crypto.symmetric.block_mode": "CBC", "crypto.key.scope": "Per-Victim",
                     "crypto.key.reuse": "Yes", "crypto.iv.method": "Reused"})), "No")
T("P0-01 ECB + reused key + static IV -> key_reuse No (ECB determinism is not keystream reuse)",
  w_key_reuse(rec(**{"crypto.symmetric.block_mode": "ECB", "crypto.key.scope": "Global-Hardcoded",
                     "crypto.key.reuse": "Yes", "crypto.iv.method": "Static"})), "No")
T("P0-01 CTR + reused key + reused IV -> key_reuse Yes (stream mode, genuine two-time pad)",
  w_key_reuse(rec(**{"crypto.symmetric.block_mode": "CTR", "crypto.key.scope": "Per-Victim",
                     "crypto.key.reuse": "Yes", "crypto.iv.method": "Reused"})), "Yes")
T("P0-01 GCM + reused key + reused nonce -> key_reuse Yes (GCM is CTR-based)",
  w_key_reuse(rec(**{"crypto.symmetric.block_mode": "GCM", "crypto.key.scope": "Per-Victim",
                     "crypto.key.reuse": "Yes", "crypto.iv.method": "Reused"})), "Yes")
T("P0-01 CBC + reused key + derived IV -> key_reuse No (block mode short-circuits)",
  w_key_reuse(rec(**{"crypto.symmetric.block_mode": "CBC", "crypto.key.scope": "Per-Victim",
                     "crypto.key.reuse": "Yes", "crypto.iv.method": "Derived"})), "No")

# P0-02: memory indicator is a K3 read, not a boolean substring test.
T("P0-02 negated memory evidence -> memory No ('no key material found in memory')",
  w_memory(rec(**{"evidence.artifacts": '["No key material found in memory after CryptDestroyKey"]'})), "No")
T("P0-02 affirmative key-in-heap -> memory Yes",
  w_memory(rec(**{"evidence.artifacts": '["RSA primes remain in process heap"]'})), "Yes")
T("P0-02 memory mentioned without key context -> memory Undetermined",
  w_memory(rec(**{"evidence.artifacts": '["memory dump captured; contents not analysed"]'})), "Undetermined")
T("P0-02 no memory evidence -> memory No", w_memory(rec()), "No")
T("P0-02 zeroized key in memory -> memory No",
  w_memory(rec(**{"evidence.artifacts": '["key buffer zeroized in heap before exit"]'})), "No")

# P0-03: Static-IV -> Full now requires a verifiable candidate, not keystream_reuse_confirmed alone.
siv = rec(**{"crypto.symmetric.block_mode": "CTR", "crypto.iv.method": "Static",
             "crypto.key.scope": "Per-File", "crypto.key.reuse": "No"})   # static_iv Yes, key_reuse No
T("P0-03 Static-IV + keystream_reuse_confirmed only -> Partial (candidate not verifiable)",
  judge({**siv, **conds({"keystream_reuse_confirmed": C})})[:2], ("Static-IV", "Partial"))
T("P0-03 Static-IV + keystream_reuse + candidate_verifiable -> Full",
  judge({**siv, **conds({"keystream_reuse_confirmed": C, "candidate_verifiable": C})})[:2], ("Static-IV", "Full"))

# P0-04: seed feasibility separates predictability (indicator) from observability (prerequisite).
sd = lambda **kw: rec(**{"crypto.random_number_generator.source": "Time-Based",
                         "crypto.random_number_generator.seed_source": "SystemTime", **kw})
T("P0-04 predictable + observable + bounded (k<=T2) -> seed.feasibility Yes",
  seed_feasibility({**sd(**{"recovery.keyspace.exponent": "32"}), **conds({"seed_observable": C})}), "Yes")
T("P0-04 predictable but NOT observable -> seed.feasibility No",
  seed_feasibility({**sd(**{"recovery.keyspace.exponent": "32"}), **conds({"seed_observable": NC})}), "No")
T("P0-04 predictable + observable + unbounded keyspace -> seed.feasibility Undetermined",
  seed_feasibility({**sd(**{"recovery.keyspace.exponent": "Undetermined"}), **conds({"seed_observable": C})}), "Undetermined")
T("P0-04 not predictable -> seed.feasibility No regardless of observability",
  seed_feasibility({**rec(**{"recovery.keyspace.exponent": "32"}), **conds({"seed_observable": C})}), "No")

# --- R8 counterexamples (review-8 cryptographic/consistency hardening, 2026-12) ---
# R8-01: keystream reuse requires a CONFIRMED stream construction and does not confirm an
# identical key from scope alone; unconfirmed mode and reuse/scope conflicts stay Undetermined.
T("R8-01 unconfirmed mode + reused IV -> key_reuse Undetermined (construction not confirmed)",
  w_key_reuse(rec(**{"crypto.symmetric.block_mode": "Undetermined", "crypto.key.reuse": "Yes",
                     "crypto.key.scope": "Per-Victim", "crypto.iv.method": "Reused"})), "Undetermined")
T("R8-01 explicit reuse=No vs shared scope -> key_reuse Undetermined (conflict, not Yes)",
  w_key_reuse(rec(**{"crypto.symmetric.block_mode": "CTR", "crypto.key.reuse": "No",
                     "crypto.key.scope": "Per-Victim", "crypto.iv.method": "Reused"})), "Undetermined")
T("R8-01 shared scope, reuse unknown -> key_reuse Undetermined (scope alone != identical key)",
  w_key_reuse(rec(**{"crypto.symmetric.block_mode": "CTR", "crypto.key.reuse": "Undetermined",
                     "crypto.key.scope": "Per-Victim", "crypto.iv.method": "Reused"})), "Undetermined")
T("R8-01 confirmed stream + reuse=Yes + reused IV -> key_reuse Yes (positive control holds)",
  w_key_reuse(rec(**{"crypto.symmetric.block_mode": "CTR", "crypto.key.reuse": "Yes",
                     "crypto.key.scope": "Per-Victim", "crypto.iv.method": "Reused"})), "Yes")
T("R8-01 absent mode + reuse=No + shared scope -> key_reuse Undetermined",
  w_key_reuse(rec(**{"crypto.symmetric.block_mode": "None", "crypto.key.reuse": "No",
                     "crypto.key.scope": "Per-Victim", "crypto.iv.method": "Static"})), "Undetermined")
# R8-03: the reserved keyspace exponent k = 0 (no exhaustive-search target) is seed-infeasible,
# even when the seed is predictable and observable.
T("R8-03 predictable + observable + k=0 (reserved) -> seed.feasibility No",
  seed_feasibility({**rec(**{"crypto.random_number_generator.source": "Time-Based",
                             "crypto.random_number_generator.seed_source": "SystemTime",
                             "recovery.keyspace.exponent": "0"}), **conds({"seed_observable": C})}), "No")
# R9-01: keystream reuse requires membership in the supported stream-mode set; a named mode
# that is neither a known block mode nor a supported stream mode is withheld, not asserted Yes.
T("R9-01 unsupported named mode + shared key + reused IV -> key_reuse Undetermined",
  w_key_reuse(rec(**{"crypto.symmetric.block_mode": "SomeNewMode", "crypto.key.reuse": "Yes",
                     "crypto.key.scope": "Per-Victim", "crypto.iv.method": "Reused"})), "Undetermined")
T("R9-01 supported stream mode (CTR) + shared key + reused IV -> key_reuse Yes (control)",
  w_key_reuse(rec(**{"crypto.symmetric.block_mode": "CTR", "crypto.key.reuse": "Yes",
                     "crypto.key.scope": "Per-Victim", "crypto.iv.method": "Reused"})), "Yes")

if __name__ == "__main__":
    passed = 0
    for name, got, exp in tests:
        ok = got == exp; passed += ok
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {got} (expected {exp})")
    print(f"\n{passed}/{len(tests)} passed")
    assert passed == len(tests), "Some rule unit tests failed"
