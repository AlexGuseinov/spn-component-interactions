"""
spn_framework.py  --  Phase 1 foundation
========================================
Parameterized 64-bit nibble-based SPN skeleton + component library
(S-boxes x linear layers) + exact S-box cryptographic-property computation.

State = 64 bits = 16 nibbles (4-bit), nibble 0 = most significant.
A "combination" = (S-box, linear layer). The skeleton is held fixed so that
security/cost differences are attributable to the component pairing.

NOTE: the MILP active-S-box / division-property analysis is Phase 3 and is
NOT done here. This file gives the verified building blocks only.
"""

from itertools import product

N = 4            # S-box bit width
CELLS = 16       # number of nibbles
BLOCK = CELLS * N  # 64-bit block

# =====================================================================
# Bit / nibble helpers (state is a Python int, 0 <= state < 2**64)
# =====================================================================
def to_nibbles(state):
    return [(state >> (4 * (CELLS - 1 - i))) & 0xF for i in range(CELLS)]

def from_nibbles(nibs):
    s = 0
    for i, v in enumerate(nibs):
        s |= (v & 0xF) << (4 * (CELLS - 1 - i))
    return s

def get_bit(state, pos):            # pos 0 = MSB (bit 63)
    return (state >> (BLOCK - 1 - pos)) & 1

def set_bit(state, pos, b):
    if b:
        return state | (1 << (BLOCK - 1 - pos))
    return state & ~(1 << (BLOCK - 1 - pos))

# =====================================================================
# Component library : S-BOXES (4-bit, list of 16 outputs)
# =====================================================================
SBOXES = {
    "PRESENT": [0xC,0x5,0x6,0xB,0x9,0x0,0xA,0xD,0x3,0xE,0xF,0x8,0x4,0x7,0x1,0x2],
    "GIFT":    [0x1,0xA,0x4,0xC,0x6,0xF,0x3,0x9,0x2,0xD,0xB,0x7,0x5,0x0,0x8,0xE],
    "SKINNY":  [0xC,0x6,0x9,0x0,0x1,0xA,0x2,0xB,0x3,0x8,0x5,0xD,0x4,0xE,0x7,0xF],
    "PICCOLO": [0xE,0x4,0xB,0x2,0x3,0x8,0x0,0x9,0x1,0xA,0x7,0xF,0x6,0xC,0x5,0xD],
    "MIDORI":  [0xC,0xA,0xD,0x3,0xE,0xB,0xF,0x7,0x8,0x9,0x1,0x5,0x0,0x2,0x4,0x6],
    "RECTANGLE":[0x6,0x5,0xC,0xA,0x1,0xE,0x7,0x9,0xB,0x0,0x3,0xD,0x8,0xF,0x4,0x2],
    # deliberately weak (near-linear) S-box: contrast / anti-pattern demos
    "WEAK":    [0x0,0x1,0x2,0x3,0x4,0x5,0x6,0x7,0x8,0x9,0xA,0xB,0xC,0xD,0xF,0xE],
}

def inv_sbox(sb):
    inv = [0] * 16
    for x, y in enumerate(sb):
        inv[y] = x
    return inv

# =====================================================================
# Component library : LINEAR LAYERS  (each = forward fn on 64-bit int)
# Spanning weak -> strong diffusion.
# =====================================================================
# 1) identity : no diffusion (extreme weak baseline)
def L_identity(state):  return state

# 2) nibble rotation by 1 (permutation, weak diffusion)
def L_nibrot(state):
    nibs = to_nibbles(state)
    return from_nibbles(nibs[1:] + nibs[:1])
def L_nibrot_inv(state):
    nibs = to_nibbles(state)
    return from_nibbles(nibs[-1:] + nibs[:-1])

# 3) PRESENT bit permutation (bit-level diffusion)
#    output bit P(i) receives input bit i; P(i)=16*i mod 63, P(63)=63
PRESENT_P = [(16 * i) % 63 if i != 63 else 63 for i in range(64)]
def L_present(state):
    out = 0
    for i in range(BLOCK):
        out = set_bit(out, PRESENT_P[i], get_bit(state, i))
    return out
PRESENT_P_INV = [0] * 64
for _i in range(64):
    PRESENT_P_INV[PRESENT_P[_i]] = _i
def L_present_inv(state):
    out = 0
    for i in range(BLOCK):
        out = set_bit(out, PRESENT_P_INV[i], get_bit(state, i))
    return out

# 4) near-MDS column mix (MIDORI-style M_ij = 1 iff i!=j; branch no. 4;
#    involutory => inverse is itself). 16 nibbles as 4 columns of 4.
def L_nearmds(state):
    nibs = to_nibbles(state)
    out = nibs[:]
    for col in range(4):
        c = [nibs[col + 4 * r] for r in range(4)]      # 4 nibbles in column
        for r in range(4):
            out[col + 4 * r] = c[(r + 1) % 4] ^ c[(r + 2) % 4] ^ c[(r + 3) % 4]
    return from_nibbles(out)

LINEAR_LAYERS = {
    "identity":  (L_identity, L_identity),
    "nibrot":    (L_nibrot,   L_nibrot_inv),
    "present_P": (L_present,  L_present_inv),
    "near_mds":  (L_nearmds,  L_nearmds),     # involutory
}

# =====================================================================
# Parameterized SPN cipher
# =====================================================================
class SPN:
    def __init__(self, sbox_name, linear_name, rounds=16, master_key=0):
        self.sbox = SBOXES[sbox_name]
        self.sbox_inv = inv_sbox(self.sbox)
        self.lin, self.lin_inv = LINEAR_LAYERS[linear_name]
        self.rounds = rounds
        self.rks = self._key_schedule(master_key)
        self.sbox_name, self.linear_name = sbox_name, linear_name

    def _key_schedule(self, mk):
        # simple LFSR-flavoured schedule (kept minimal to isolate the
        # S-box x linear-layer effect; irrelevant to single-key active
        # S-box counts). Produces rounds+1 64-bit round keys.
        rks, k = [], mk & ((1 << BLOCK) - 1)
        for r in range(self.rounds + 1):
            rks.append(k)
            k = ((k << 13) | (k >> (BLOCK - 13))) & ((1 << BLOCK) - 1)
            k ^= (r + 1)
        return rks

    def _sub(self, state):
        return from_nibbles([self.sbox[n] for n in to_nibbles(state)])

    def _sub_inv(self, state):
        return from_nibbles([self.sbox_inv[n] for n in to_nibbles(state)])

    def encrypt(self, pt):
        s = pt
        for r in range(self.rounds):
            s ^= self.rks[r]
            s = self._sub(s)
            s = self.lin(s)
        s ^= self.rks[self.rounds]
        return s

    def decrypt(self, ct):
        s = ct ^ self.rks[self.rounds]
        for r in range(self.rounds - 1, -1, -1):
            s = self.lin_inv(s)
            s = self._sub_inv(s)
            s ^= self.rks[r]
        return s

# =====================================================================
# Exact S-box cryptographic properties (over the 16 inputs)
# =====================================================================
def ddt(sb):
    T = [[0] * 16 for _ in range(16)]
    for di in range(16):
        for x in range(16):
            T[di][sb[x] ^ sb[x ^ di]] += 1
    return T

def differential_uniformity(sb):
    T = ddt(sb)
    return max(T[di][do] for di in range(1, 16) for do in range(16))

def walsh(sb):
    # W[a][b] = sum_x (-1)^{a.x xor b.S(x)}
    W = [[0] * 16 for _ in range(16)]
    for a in range(16):
        for b in range(16):
            tot = 0
            for x in range(16):
                tot += (-1) ** (bin(a & x).count("1") % 2 ^
                                bin(b & sb[x]).count("1") % 2)
            W[a][b] = tot
    return W

def nonlinearity(sb):
    W = walsh(sb)
    lin = max(abs(W[a][b]) for a in range(16) for b in range(1, 16))
    return 8 - lin // 2            # 2^(n-1) - max|W|/2

def anf_degree_of_coordinate(truth):
    # Moebius transform -> ANF; return algebraic degree
    f = truth[:]
    for i in range(N):
        step = 1 << i
        for j in range(16):
            if j & step:
                f[j] ^= f[j ^ step]
    return max((bin(m).count("1") for m in range(16) if f[m]), default=0)

def algebraic_degree(sb):
    deg = 0
    for bit in range(N):
        truth = [(sb[x] >> bit) & 1 for x in range(16)]
        deg = max(deg, anf_degree_of_coordinate(truth))
    return deg

# =====================================================================
# Linear-layer differential branch number (nibble weight) -- exact only
# for the near-MDS column map (computed over one column, 2^16); for
# permutations it is 1 (identity) or 2 (any non-identity nibble perm).
# =====================================================================
def column_branch_number():
    # branch no. of the MIDORI-style 4x4 M over one GF-free column
    def wt(col):  # number of nonzero nibbles
        return sum(1 for v in col if v)
    best = 99
    for cin in product(range(16), repeat=4):
        if not any(cin):
            continue
        cout = [cin[(r + 1) % 4] ^ cin[(r + 2) % 4] ^ cin[(r + 3) % 4]
                for r in range(4)]
        best = min(best, wt(cin) + wt(cout))
    return best

# =====================================================================
# Self-test / demo
# =====================================================================
def main():
    print("=" * 64)
    print("S-BOX CRYPTOGRAPHIC PROPERTIES (exact)")
    print("=" * 64)
    print(f"{'S-box':10}{'DiffUnif':>10}{'Nonlin':>9}{'AlgDeg':>8}")
    for name, sb in SBOXES.items():
        print(f"{name:10}{differential_uniformity(sb):>10}"
              f"{nonlinearity(sb):>9}{algebraic_degree(sb):>8}")

    print("\n" + "=" * 64)
    print("LINEAR LAYERS")
    print("=" * 64)
    print("identity   : no diffusion (baseline)")
    print("nibrot     : nibble rotation, permutation (branch no. 2)")
    print("present_P  : PRESENT bit permutation (bit-level diffusion)")
    print(f"near_mds   : MIDORI-style column mix, involutory, "
          f"branch no. = {column_branch_number()}")

    print("\n" + "=" * 64)
    print("ENCRYPT/DECRYPT ROUND-TRIP CHECK (all combinations)")
    print("=" * 64)
    import random
    random.seed(1)
    ok = True
    for sname, lname in product(SBOXES, LINEAR_LAYERS):
        c = SPN(sname, lname, rounds=16, master_key=0x0123456789ABCDEF)
        for _ in range(200):
            pt = random.getrandbits(64)
            if c.decrypt(c.encrypt(pt)) != pt:
                print(f"  FAIL: {sname} x {lname}")
                ok = False
                break
    print("  ALL ROUND-TRIPS PASS" if ok else "  SOME FAILED")
    print(f"\nTotal combinations in factorial: "
          f"{len(SBOXES)} S-boxes x {len(LINEAR_LAYERS)} layers = "
          f"{len(SBOXES) * len(LINEAR_LAYERS)}")

if __name__ == "__main__":
    main()
