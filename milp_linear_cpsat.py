"""
milp_linear_cpsat.py  --  Phase 3 (linear dimension)
====================================================
Minimum number of LINEAR active S-boxes over r rounds (CP-SAT).

Same machinery as the differential model. Key facts:
  * For our linear layers (bit permutations + the symmetric involutory
    near-MDS), linear MASKS propagate forward through the linear layer with
    the SAME map as differences (permutation matrices are orthogonal;
    near-MDS matrix is symmetric+involutory). So we reuse LINEAR{} unchanged.
  * The ONLY change vs differential: an S-box mask transition (a -> b) is
    valid iff the LAT entry is nonzero, i.e. W[a][b] != 0 (Walsh).
The per-S-box linear potential is the max correlation c = max|W|/16; a trail
with k active S-boxes has correlation <= c^k (bits per active S-box = -log2 c).
"""

import math, csv, os, time
from ortools.sat.python import cp_model
from milp_differential_cpsat import LINEAR, _bits_msb, BLOCK, CELLS, N
from spn_framework import SBOXES, walsh

def lat_valid_transitions(sbox_name):
    W = walsh(SBOXES[sbox_name])
    return {(a, b) for a in range(16) for b in range(16) if W[a][b] != 0}

def min_active_linear(sbox_name, linear_name, rounds, max_seconds=60, workers=8):
    valid = lat_valid_transitions(sbox_name)
    invalid = [(a, b) for a in range(16) for b in range(16) if (a, b) not in valid]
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
            model.AddMaxEquality(a, ib)
            for (ai, bi) in invalid:
                pin, pout = _bits_msb(ai), _bits_msb(bi)
                lits = [ib[b].Not() if pin[b] else ib[b] for b in range(4)]
                lits += [ob[b].Not() if pout[b] else ob[b] for b in range(4)]
                model.AddBoolOr(lits)
        add_lin(model, s, x[r + 1])
    model.Add(sum(x[0]) >= 1)
    model.Minimize(sum(active_all))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max_seconds
    solver.parameters.num_search_workers = workers
    st = solver.Solve(model)
    if st == cp_model.OPTIMAL:
        return int(solver.ObjectiveValue()), True
    if st == cp_model.FEASIBLE:
        return int(solver.ObjectiveValue()), False
    return None, False

def sbox_corr_bits(sbox_name):
    W = walsh(SBOXES[sbox_name])
    lin = max(abs(W[a][b]) for a in range(16) for b in range(1, 16))
    c = lin / 16.0
    return -math.log2(c) if c > 0 else 0.0     # bits per active S-box

def run_linear_sweep(rounds_max=8, max_seconds=60, out="results/security"):
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "active_sboxes_linear_cpsat.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sbox", "linear", "rounds", "min_active", "proven",
                    "corr_bits", "linear_bound_bits", "solve_s"])
        for sb in SBOXES:
            for ln in LINEAR:
                for r in range(1, rounds_max + 1):
                    t = time.time()
                    v, proven = min_active_linear(sb, ln, r, max_seconds)
                    dt = time.time() - t
                    cb = sbox_corr_bits(sb)
                    bound = round(v * cb, 2) if v is not None else None
                    w.writerow([sb, ln, r, v, proven, round(cb, 3),
                                bound, round(dt, 1)])
                    f.flush()
                    tag = "OPT" if proven else ("cap" if v is not None else "—")
                    print(f"{sb:8} x {ln:10} r={r:2}: lin-active={v} {tag} ({dt:.1f}s)")
    print(f"\nSaved -> {path}")

def main():
    print("CP-SAT LINEAR active S-box model")
    print("=" * 64)
    print("Validation across linear layers (PRESENT S-box):")
    for ln in LINEAR:
        vals = []
        for r in range(1, 6):
            v, p = min_active_linear("PRESENT", ln, r, max_seconds=30)
            vals.append(f"{v}{'' if p else '?'}")
        print(f"  PRESENT x {ln:10}: " + "  ".join(vals))
    print("\nLinear S-box interaction (present_P, r=4):")
    for sb in SBOXES:
        v, p = min_active_linear(sb, "present_P", 4, max_seconds=30)
        print(f"  {sb:8}: lin-active={v} {'(opt)' if p else '(cap)'}")

if __name__ == "__main__":
    main()
