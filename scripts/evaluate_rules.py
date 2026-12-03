import os
#!/usr/bin/env python3
"""End-to-end judgment chain from OBSERVATION fields (RCMS v1.0 rules, revised 2026-11).

observations (L3 crypto.*, required_conditions, memory evidence)
  -> weakness indicators W_i            (Table VI, Kleene K3)
  -> exploitability E_i = W_i AND P_i   (Eq. 8; P_i from required_conditions)
  -> method.class, assessment.class     (Eq. 9: Full iff some path has E_i = True;
                                          the recorded method is the highest-priority
                                          such path; if none, the highest-priority
                                          indicated path gives Partial)
  -> bruteforce.feasibility             (keyspace 0 excluded before thresholds)
No weakness, method or assessment field recorded in a record is read as an input.
Run: python3 evaluate_chain.py [records_dir]   (default ../records_24)
"""
import json, glob, os, sys

T, F, U, NA = "Yes", "No", "Undetermined", "Not-Analyzed"
PRIORITY = ["Hardcoded-Key", "Key-Reuse", "Weak-RNG", "Memory-Key", "Static-IV"]
PREREQ = {"Hardcoded-Key": ["file_encryption_key_verified"],
          "Key-Reuse": ["keystream_reuse_confirmed", "candidate_verifiable"],
          # Static-IV -> Full needs a *verifiable usable keystream*, not merely the
          # observation of a repeated nonce (P0-03): keystream_reuse_confirmed alone is
          # insufficient without a candidate/crib to validate the recovered plaintext.
          "Static-IV": ["keystream_reuse_confirmed", "candidate_verifiable"],
          "Weak-RNG": ["seed_observable", "candidate_verifiable"],
          "Memory-Key": ["no_reboot_heap_intact"]}
T1, T2, T3 = 40, 56, 64

# Cipher-mode taxonomy for keystream-reuse reasoning (P0-01).
# Stream / stream-equivalent modes reuse a keystream position when (key, nonce) repeats,
# yielding a two-time pad (recovery-usable). GCM is CTR-based, so nonce reuse is keystream
# reuse there too. Block modes (CBC/ECB/XTS) do NOT produce two-time-pad keystream reuse;
# a reused key or fixed IV there is a distinct, weaker weakness (static-IV / determinism).
STREAM_MODES = ("XOR-Stream", "CTR", "OFB", "CFB", "GCM", "ChaCha20", "Salsa20", "Stream")
BLOCK_MODES  = ("CBC", "ECB", "XTS")

def unk(v): return v in (U, NA, None, "")
def k3_or(*vs):
    if T in vs: return T
    if NA in vs: return NA
    if U in vs: return U
    return F
def k3_and(*vs):
    if F in vs: return F
    if NA in vs: return NA
    if U in vs: return U
    return T
def state(v):                      # map an unknown observation to its K3 state
    return NA if v == NA else U

def lst(v):
    if isinstance(v, list): return v
    try:
        x = json.loads(v) if isinstance(v, str) and v.startswith("[") else v
    except Exception:
        x = v
    return x if isinstance(x, list) else [x]

# ---- Table VI: weakness indicators from observations ----
def w_predictable_seed(f):
    s = f.get("crypto.random_number_generator.seed_source")
    if s in ("SystemTime", "TickCount", "ProcessId", "ThreadId"): return T
    if unk(s) or s == "Composite": return state(s)     # composite: components not shown predictable
    return F

def w_weak_rng(f):
    alg = lst(f.get("crypto.random_number_generator.algorithm"))
    src = f.get("crypto.random_number_generator.source")
    if any(a in ("MT19937", "LCG", "Xorshift") for a in alg): return T
    if src in ("Libc-Rand", "Custom-PRNG", "Time-Based"): return w_predictable_seed(f)
    if unk(src): return state(src)
    return F

def w_hardcoded_key(f):
    loc, scope = f.get("crypto.key.storage_location"), f.get("crypto.key.scope")
    if loc == "Hardcoded" or scope == "Global-Hardcoded": return T
    if unk(loc) and unk(scope): return state(scope)
    return F

def w_static_iv(f):
    iv = f.get("crypto.iv.method")
    if iv in ("Static", "Reused"): return T
    if unk(iv): return state(iv)
    return F

def w_key_reuse(f):
    """Keystream reuse (two-time pad), mode-aware and evidence-scoped (P0-01, R8-01).
    Yes requires (a) a CONFIRMED stream / stream-equivalent construction, (b) evidence of a
    shared key, and (c) a repeated or absent keystream position. Block modes (CBC/ECB/XTS)
    are No -- a reused key or fixed IV there is a separate, weaker weakness, not a two-time
    pad. An UNCONFIRMED cipher mode is left Undetermined rather than asserted. A shared key
    SCOPE alone does not confirm an identical key: an explicit crypto.key.reuse = No that
    conflicts with a shared scope is a conflict (Undetermined), and scope without a reuse
    determination is likewise Undetermined, never Yes. The exploitable data range is further
    bounded by the Key-Reuse / Static-IV prerequisites (keystream_reuse_confirmed,
    candidate_verifiable), so a Yes here is limited to the evidenced scope, not every file."""
    reuse, scope = f.get("crypto.key.reuse"), f.get("crypto.key.scope")
    iv, mode = f.get("crypto.iv.method"), f.get("crypto.symmetric.block_mode")
    SHARED = ("Per-Victim", "Per-Campaign", "Global-Hardcoded")
    if mode in BLOCK_MODES: return F                      # block mode: no two-time-pad reuse
    # (1) is the key shared? A shared SCOPE alone does not confirm an identical key.
    if reuse == T: shared = T
    elif reuse == F: shared = U if scope in SHARED else F # explicit No vs shared scope -> conflict (U)
    else: shared = U if scope in SHARED else (state(scope) if unk(scope) else F)
    if shared == F: return F                              # no shared key -> no keystream reuse (mode irrelevant)
    # (2) shared key is possible; keystream reuse needs a CONFIRMED supported stream construction.
    # An unconfirmed mode, or any named mode not in the supported stream set, is withheld (R9-01).
    if mode not in STREAM_MODES: return U
    if iv in ("Static", "Reused") or iv == "None": fixed = T   # stream mode + fixed/absent nonce
    elif unk(iv): fixed = state(iv)
    elif iv == "Derived": fixed = U                      # derived IV: uniqueness not shown
    else: fixed = F
    return k3_and(shared, fixed)

def w_memory(f):
    """Memory-Key indicator as a K3 (tri-state) read of recorded evidence -- not a boolean
    substring test (P0-02). Requires AFFIRMATIVE evidence that key material resides in
    process memory/heap. An explicitly negated mention ("no key material found in memory")
    is No; absence of any memory evidence is No (a weakness we did not observe is not
    asserted); a bare memory/heap mention without key-residency context is Undetermined.
    Reads evidence.artifacts only (an observation); required_artifacts is a judgment field."""
    ev = str(f.get("evidence.artifacts") or "").lower()
    if "memory" not in ev and "heap" not in ev: return F
    NEG = ("no key", "not found", "not present", "no material", "no secret", "no residual",
           "not in memory", "not recoverable", "absent", "cleared", "zeroized", "wiped", "scrubbed")
    if any(n in ev for n in NEG): return F               # negated memory evidence -> No
    KEY = ("key", "material", "secret", "prime", "credential", "keystream")
    if any(k in ev for k in KEY): return T               # affirmative key-in-memory -> Yes
    return U                                             # memory mentioned, no key context -> Undetermined

def seed_feasibility(f):
    """Derive recovery.seed.feasibility (P0-04), keeping seed *predictability* (an indicator,
    w_predictable_seed) strictly distinct from seed *observability* (a prerequisite,
    recovery.method.required_conditions.seed_observable). A seed is enumerable (Feasible)
    only when it is BOTH predictable AND observable AND its candidate space is bounded below
    the exploitation threshold (k <= T2); predictability alone never yields Feasible."""
    p = w_predictable_seed(f)
    s = conditions(f).get("seed_observable")
    obs = T if s == "Confirmed" else F if s == "Not-Confirmed" else U if s == "Undetermined" else None
    if p == F: return F                                  # not predictable -> not seed-feasible
    if p == U:                                           # predictability unknown
        return F if obs is None else U
    # p == T (predictable source)
    if obs == F: return F                                # predictable but not observable -> No
    if obs in (U, None): return U                        # observability unknown -> Undetermined
    ks = f.get("recovery.keyspace.exponent")             # observable: is the seed space bounded?
    if unk(ks) or ks == "None": return U
    k = int(ks)
    if k == 0: return F                                  # reserved: no exhaustive-search target (R8-03)
    return T if k <= T2 else F

def indicators(f):
    return {"Hardcoded-Key": w_hardcoded_key(f), "Key-Reuse": w_key_reuse(f),
            "Weak-RNG": k3_or(w_weak_rng(f), w_predictable_seed(f)),
            "Memory-Key": w_memory(f), "Static-IV": w_static_iv(f)}

def conditions(f):
    raw = f.get("recovery.method.required_conditions")
    if unk(raw) or raw == "None": return {}
    try:
        obj = json.loads(str(raw)) if not isinstance(raw, dict) else raw
        return {k: (v.get("status") if isinstance(v, dict) else v) for k, v in obj.items()}
    except Exception:
        return {}

def prereq(f, m):
    c = conditions(f); vals = []
    for k in PREREQ[m]:
        s = c.get(k)
        vals.append(T if s == "Confirmed" else F if s == "Not-Confirmed" else U)
    return k3_and(*vals)

def bruteforce(ks):
    if unk(ks) or ks == "None": return state(ks) if ks in (U, NA) else U
    k = int(ks)
    if k == 0: return "No"            # reserved: no exhaustive-search target (checked first)
    if k <= T1: return "Immediate"
    if k <= T3: return "Conditional"
    return "No"

def judge(f):
    W = indicators(f)
    for m in PRIORITY:                                   # Eq. (9): some path exploitable
        if W[m] == T and prereq(f, m) == T: return m, "Full", W
    for m in PRIORITY:                                   # a path exists, prerequisites unmet/undetermined
        if W[m] == T: return m, "Partial", W
    unknown = [v for v in W.values() if v in (U, NA)]
    if unknown:
        s = NA if NA in unknown else U
        return s, s, W
    bf = bruteforce(f.get("recovery.keyspace.exponent"))
    if bf in ("Immediate", "Conditional"): return "None", "Keyspace-Reduced", W
    if bf in (U, NA): return "None", bf, W
    return "None", "Infeasible", W

if __name__ == "__main__":
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "records_24")
    WF = {"Hardcoded-Key": "weakness.hardcoded_key.detected", "Key-Reuse": "weakness.key_reuse.detected",
          "Static-IV": "weakness.static_iv.detected"}
    n = mism = 0
    for jf in sorted(glob.glob(os.path.join(d, "*.json"))):
        f = json.load(open(jf))["fields"]; sid = os.path.basename(jf).split("_")[0]; n += 1
        m, a, W = judge(f); diffs = []
        for k, p in WF.items():
            if W[k] != f.get(p): diffs.append(f"{p} derived={W[k]} recorded={f.get(p)}")
        for p, fn in (("weakness.weak_rng.detected", w_weak_rng), ("weakness.predictable_seed.detected", w_predictable_seed)):
            if fn(f) != f.get(p): diffs.append(f"{p} derived={fn(f)} recorded={f.get(p)}")
        if m != f.get("recovery.method.class"): diffs.append(f"method derived={m} recorded={f.get('recovery.method.class')}")
        bf = bruteforce(f.get("recovery.keyspace.exponent"))
        if bf != f.get("recovery.bruteforce.feasibility"): diffs.append(f"bruteforce derived={bf} recorded={f.get('recovery.bruteforce.feasibility')}")
        sfe = seed_feasibility(f)                          # P0-04: seed.feasibility now in the reproduction comparison
        if sfe != f.get("recovery.seed.feasibility"): diffs.append(f"seed.feasibility derived={sfe} recorded={f.get('recovery.seed.feasibility')}")
        if a != f.get("recovery.assessment.class"): diffs.append(f"ASSESSMENT derived={a} recorded={f.get('recovery.assessment.class')}")
        if diffs: mism += 1; print(sid, "; ".join(diffs))
    print(f"\n{n} records, {mism} with differences")
    sys.exit(1 if (mism or n == 0) else 0)
