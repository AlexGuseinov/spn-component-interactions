"""
milp_differential_cpsat.py  --  Phase 3 (CP-SAT backend)
========================================================
Same DDT-exact differential active-S-box model as milp_differential.py, but
built on OR-Tools CP-SAT instead of MILP/CBC.

Why CP-SAT: the S-box DDT constraints are *clauses* ("the difference pattern
must not equal this invalid pattern"), and the linear-layer XORs are parity
constraints -- both native to a SAT-based solver. CP-SAT therefore proves
OPTIMALITY on these instances in seconds, where CBC time-caps and returns
non-minimal (invalid) values. Free, no license needed.

Returned value is the proven MINIMUM number of active S-boxes (or, if the
time limit is hit, the status is reported so capped values are never
mistaken for the true minimum).
"""

import math, csv, os, time
from ortools.sat.python import cp_model
from spn_framework import SBOXES, ddt

BLOCK, CELLS, N = 64, 16, 4

PRESENT_P = [(16 * i) % 63 if i != 63 else 63 for i in range(64)]
NIBROT_P  = [4 * ((i // 4 - 1) % CELLS) + (i % 4) for i in range(64)]
IDENT_P   = list(range(64))

def _bits_msb(v):
    return [(v >> (3 - b)) & 1 for b in range(4)]

def sbox_valid_transitions(sbox_name):
    T = ddt(SBOXES[sbox_name])
    return {(di, do) for di in range(16) for do in range(16) if T[di][do] > 0}

# ---------------------------------------------------------------------
# Linear layers as constraint generators (model, s_vars, xnext_vars)
# ---------------------------------------------------------------------
def add_perm(model, s, xnext, P):
    for i in range(BLOCK):
        model.Add(xnext[P[i]] == s[i])

def add_nearmds(model, s, xnext):
    # out(col,row) = XOR_{k!=row} in(col,k)
    for col in range(4):
        for row in range(4):
            for b in range(N):
                out_v = xnext[4 * (col + 4 * row) + b]
                ins = [s[4 * (col + 4 * k) + b] for k in range(4) if k != row]
                # out = XOR(ins)  <=>  (out.Not(), ins...) XOR to 1
                model.AddBoolXOr([out_v.Not()] + ins)

LINEAR = {
    "identity":  lambda m, s, x: add_perm(m, s, x, IDENT_P),
    "nibrot":    lambda m, s, x: add_perm(m, s, x, NIBROT_P),
    "present_P": lambda m, s, x: add_perm(m, s, x, PRESENT_P),
    "near_mds":  add_nearmds,
}

# ---------------------------------------------------------------------
# Minimum differential active S-boxes (DDT-exact) -- CP-SAT
# ---------------------------------------------------------------------
def min_active(sbox_name, linear_name, rounds, max_seconds=60, workers=8):
    valid = sbox_valid_transitions(sbox_name)
    invalid = [(di, do) for di in range(16) for do in range(16)
               if (di, do) not in valid]
    model = cp_model.CpModel()
    add_lin = LINEAR[linear_name]

    x = [[model.NewBoolVar(f"x{r}_{i}") for i in range(BLOCK)]
         for r in range(rounds + 1)]
    active_all = []
    for r in range(rounds):
        s = [model.NewBoolVar(f"s{r}_{i}") for i in range(BLOCK)]
        for j in range(CELLS):
            ib = [x[r][4 * j + b] for b in range(N)]
            ob = [s[4 * j + b] for b in range(N)]
            a = model.NewBoolVar(f"a{r}_{j}")
            active_all.append(a)
            model.AddMaxEquality(a, ib)            # a = OR(input bits)
            # forbid every invalid (din,dout) pattern  (pure clauses)
            for (di, do) in invalid:
                pin, pout = _bits_msb(di), _bits_msb(do)
                lits = [ib[b].Not() if pin[b] else ib[b] for b in range(4)]
                lits += [ob[b].Not() if pout[b] else ob[b] for b in range(4)]
                model.AddBoolOr(lits)
        add_lin(model, s, x[r + 1])

    model.Add(sum(x[0]) >= 1)                      # non-trivial trail
    model.Minimize(sum(active_all))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max_seconds
    solver.parameters.num_search_workers = workers
    st = solver.Solve(model)
    if st == cp_model.OPTIMAL:
        return int(solver.ObjectiveValue()), True
    if st == cp_model.FEASIBLE:
        return int(solver.ObjectiveValue()), False   # upper bound only
    return None, False

def sbox_pmax_bits(sbox_name):
    du = max(ddt(SBOXES[sbox_name])[di][do]
             for di in range(1, 16) for do in range(16))
    return -math.log2(du / 16.0)

# ---------------------------------------------------------------------
# Full sweep -> CSV
# ---------------------------------------------------------------------
def run_security_sweep(rounds_max=10, max_seconds=60, out="results/security"):
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "active_sboxes_cpsat.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sbox", "linear", "rounds", "min_active", "proven",
                    "pmax_bits", "diff_bound_bits", "solve_s"])
        for sb in SBOXES:
            for ln in LINEAR:
                for r in range(1, rounds_max + 1):
                    t = time.time()
                    v, proven = min_active(sb, ln, r, max_seconds)
                    dt = time.time() - t
                    pmax = sbox_pmax_bits(sb)
                    bound = round(v * pmax, 2) if v is not None else None
                    w.writerow([sb, ln, r, v, proven, round(pmax, 3),
                                bound, round(dt, 1)])
                    f.flush()
                    tag = "OPT" if proven else ("cap" if v is not None else "—")
                    print(f"{sb:8} x {ln:10} r={r:2}: active={v} {tag} ({dt:.1f}s)")
    print(f"\nSaved -> {path}")

def main():
    print("CP-SAT differential active S-box model")
    print("=" * 64)
    print("Validation across linear layers (PRESENT S-box):")
    for ln in LINEAR:
        vals = []
        for r in range(1, 6):
            v, p = min_active("PRESENT", ln, r, max_seconds=30)
            vals.append(f"{v}{'' if p else '?'}")
        print(f"  PRESENT x {ln:10}: " + "  ".join(vals))
    print("\nS-box interaction (present_P, r=3):")
    for sb in SBOXES:
        v, p = min_active(sb, "present_P", 3, max_seconds=30)
        print(f"  {sb:8}: active={v} {'(opt)' if p else '(cap)'}")

if __name__ == "__main__":
    main()