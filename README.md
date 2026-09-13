# Beyond Individual Components — Reproducible Artifact

Reproducible CP-SAT and Yosys/ABC framework for studying security–cost interactions between 4-bit S-boxes and linear layers in lightweight SPN ciphers.

This repository is the artifact for:

> **Beyond Individual Components: A Multi-Dimensional Security–Cost Study of S-box and Linear-Layer Combinations in Lightweight SPN Ciphers**
> Ali Huseynli, Yadigar Imamverdiyev, Jalal Alizadeh, Vafali Soltanmuradov
> APPLEPIES 2026 (Springer, Lecture Notes in Electrical Engineering)

Lightweight block ciphers are usually designed by picking individually strong components: an S-box with low differential uniformity and high nonlinearity, and a linear layer with a good branch number or low area. The security and cost of the resulting cipher, however, emerge from how those two **interact**. This artifact fixes a common 64-bit SPN skeleton and evaluates every S-box × linear-layer pairing under identical security and hardware-cost conditions.

The guiding question:

> Do individually good S-boxes and linear layers always combine into security–cost efficient SPN designs?

The answer is no. Some pairings are strong in one cryptanalytic dimension and trivial in the other; some are cost-effective only under specific standard-cell libraries.

## What the artifact covers

A controlled factorial study of **7 S-boxes × 4 linear layers = 28 combinations** over a fixed 64-bit, 16-nibble SPN skeleton:

- **S-boxes:** PRESENT, GIFT, SKINNY, Piccolo, Midori, RECTANGLE, and a deliberately weak control (differential uniformity 16).
- **Linear layers:** identity (control), nibble rotation, `present_P` (the PRESENT bit permutation), and a near-MDS nibble-mixing layer (branch number 4).
- **Security dimension:** minimum differential and linear active S-boxes, computed to **proven optimality** with CP-SAT for r ≤ 8.
- **Cost dimension:** gate equivalents (GE) from Yosys/ABC synthesis across Nangate45, sky130 and ASAP7, with NAND2 normalization.

## Main features

**Exact S-box property computation**
- differential distribution table (DDT)
- Walsh / linear approximation table (LAT)
- differential uniformity, nonlinearity, algebraic degree

**CP-SAT security evaluation**
- minimum differential active S-boxes
- minimum linear active S-boxes
- DDT/LAT zero entries encoded as forbidden-transition clauses; optimality proven for the evaluated rounds

**RTL generation**
- one Verilog round module per S-box × linear-layer combination
- functional round-trip checking against the Python reference implementation (Icarus Verilog)

**Hardware-cost evaluation**
- generic Yosys cell-count proxy (technology-independent)
- standard-cell synthesis with Nangate45, sky130 and ASAP7
- GE = mapped area / NAND2 area, reference extracted automatically per library

## Key results

Active S-boxes at r = 8, differential / linear:

| S-box | identity | present_P | near-MDS |
|---|---|---|---|
| PRESENT | 8 / 8 | **16 / 8** | 16 / 16 |
| GIFT | 8 / 8 | **12 / 12** | 16 / 16 |
| SKINNY, Piccolo, Midori, RECTANGLE, weak control | 8 / 8 | 8 / 8 | 16 / 16 |

Nibble rotation matches the identity column.

Four observations follow:

1. **Diffusion is component-specific.** The PRESENT bit permutation raises active counts only for PRESENT (differentially) and GIFT (both dimensions). For every other S-box — including RECTANGLE, whose own design targets bit-permutation diffusion — the trivial one-active-S-box-per-round trail survives.
2. **False security.** PRESENT × `present_P` reaches 16 differential active S-boxes but only 8 linear ones: the permutation that forces differential spreading preserves single-bit linear trails. A single-dimension evaluation would badly overstate its security.
3. **near-MDS is robust.** It yields 16 / 16 for every S-box; its branch number dominates the S-box structure.
4. **Activity must be weighted.** The weak control shows the same nonzero counts but 0 bits of security per active S-box, so the count is necessary, not sufficient.

On cost, the S-box dominates the round: mean GE across the three libraries orders PRESENT (388) > GIFT (348) > SKINNY ≈ Piccolo (293) > Midori (206) ≫ weak control (56). Permutations are wiring-only and effectively free; only near-MDS adds logic, at roughly 230–290 GE. The **ranking is library-dependent**: the PRESENT–GIFT gap compresses from 64 GE (Nangate45) and 48 GE (sky130) to 8 GE (ASAP7).

Ranking pairings by GE × R_sec, where R_sec is the number of rounds needed for 64-bit security in **both** dimensions (lower is better):

| Pairing | R_sec (diff / lin) | R_sec | GE | GE × R_sec |
|---|---|---|---|---|
| Midori × present_P | 32 / 32 | 32 | 206 | **6586** |
| Midori × near-MDS | 15 / 15 | 15 | 452 | 6715 |
| GIFT × present_P | 22 / **17** | 22 | 348 | 7740 |
| Piccolo × near-MDS | 15 / 15 | 15 | 541 | 8036 |
| SKINNY × near-MDS | 15 / 15 | 15 | 542 | 8060 |
| PRESENT × near-MDS | 15 / 15 | 15 | 648 | 9633 |
| RECTANGLE × near-MDS | 15 / 15 | 15 | 670 | 9951 |
| PRESENT × present_P | **16** / **32** | 32 | 388 | 12416 |
| RECTANGLE × present_P | 32 / 32 | 32 | 403 | 12886 |
| weak control × any | ∞ | ∞ | — | dead |

GIFT × `present_P` is the only permutation pairing that resonates in both cryptanalytic dimensions: it secures the cipher in 22 rounds with zero diffusion area.

## Anti-pattern taxonomy

The joint view exposes four recurring failure modes, all reproducible with the scripts here:

- **Diffusion bottleneck** — an optimal S-box paired with a permutation that fails to spread its activity (SKINNY, Piccolo, Midori, RECTANGLE with `present_P` all need ≈32 rounds). Cheap Midori tolerates it; expensive RECTANGLE pays twice.
- **Over-engineered diffusion** — paying for near-MDS where a free permutation suffices; GIFT × near-MDS costs far more than GIFT × `present_P` for a small round reduction.
- **Structural resonance, and its fragility** — a co-resonant S-box and permutation give security far above either alone, but resonance can be dimension-specific (see *false security* above), so it must be verified in every dimension.
- **Library inversion** — PRESENT costs more than RECTANGLE on Nangate45 (395 vs 373 GE) yet less on sky130 (421 vs 459) and ASAP7 (348 vs 376). An area-based choice can invert when retargeted.

## Repository structure

```text
.
├── spn_framework.py              # SPN skeleton, S-boxes, linear layers, exact properties
├── milp_differential_cpsat.py    # CP-SAT differential active-S-box analysis
├── milp_linear_cpsat.py          # CP-SAT linear active-S-box analysis
├── gen_rtl.py                    # Verilog RTL generator and functional checker
├── synth/run_synth.py            # Yosys/ABC synthesis driver
├── requirements.txt              # Python dependencies
├── rtl/                          # Generated Verilog files
├── libs/                         # Local standard-cell .lib files (not redistributed)
├── results/
│   ├── security/                 # Active-S-box CSV outputs
│   └── cost/                     # Area and GE CSV outputs
├── LICENSE
└── README.md
```

## Requirements

Python 3.9 or newer.

```bash
pip install -r requirements.txt
```

The CP-SAT analysis alone needs only:

```bash
pip install ortools
```

RTL checking and synthesis additionally require Icarus Verilog, Yosys and ABC:

```bash
sudo apt update
sudo apt install yosys iverilog
```

## Quick start

**1. Check the SPN framework**

```bash
python3 spn_framework.py
```

Expected output: `ALL ROUND-TRIPS PASS` — encryption and decryption are consistent for every configured S-box × linear-layer combination.

**2. Differential active-S-box analysis**

```bash
python3 milp_differential_cpsat.py
```

**3. Linear active-S-box analysis**

```bash
python3 milp_linear_cpsat.py
```

Both write CSV files to `results/security/`.

**4. Generate Verilog RTL**

```bash
python3 gen_rtl.py
```

Creates `rtl/` with one Verilog file per combination and checks each against the Python reference.

**5. Generic synthesis (quick cost proxy)**

```bash
python3 synth/run_synth.py --generic
```

**6. Standard-cell synthesis**

Place the Liberty files under `libs/`:

```text
libs/nangate45.lib
libs/sky130.lib
libs/asap7.lib
```

Then set the paths and NAND2 reference areas in the `LIBRARIES` dictionary in `run_synth.py`:

```python
LIBRARIES = {
    "nangate45": {"lib": "libs/nangate45.lib", "nand2": 0.798},
    "sky130":    {"lib": "libs/sky130.lib",    "nand2": 3.7536},
    "asap7":     {"lib": "libs/asap7.lib",     "nand2": 0.08748},
}
```

and run:

```bash
python3 synth/run_synth.py
```

Results are written to `results/cost/area_ge.csv`.

## Notes on third-party libraries

`libs/` holds standard-cell Liberty files that are **not** redistributed here. Obtain them from their original sources:

- Nangate Open Cell Library 45 nm — Silvaco
- SkyWater Open Source PDK (sky130) — https://github.com/google/skywater-pdk
- ASAP7 — Arizona State University

Check each license before redistributing anything derived from them.

## Scope and limitations

- Active-S-box counts bound single-trail probabilities and do not capture differential clustering or linear-hull effects, so R_sec is an optimistic single-trail estimate. It is validated against the known five-round PRESENT bound (1, 2, 4, 6, 10).
- Counts are proven optimal only for r ≤ 8; R_sec beyond that is extrapolated from the proven per-round rate — exact for the trivial one-per-round pairings, approximate otherwise.
- The single 64-bit, 16-cell skeleton makes the contribution the *comparative* landscape, not a deployable cipher. Absolute round counts and GE do not transfer to other block sizes.
- GE covers round logic only (no key schedule, registers or control) and depends on the Yosys+ABC flow.

## Citation

```bibtex
@inproceedings{huseynli2026beyond,
  author    = {Ali Huseynli and Yadigar Imamverdiyev and Jalal Alizadeh and Vafali Soltanmuradov},
  title     = {Beyond Individual Components: A Multi-Dimensional Security--Cost
               Study of S-box and Linear-Layer Combinations in Lightweight SPN Ciphers},
  booktitle = {Applications in Electronics Pervading Industry, Environment and Society
               (APPLEPIES 2026)},
  series    = {Lecture Notes in Electrical Engineering},
  publisher = {Springer},
  year      = {2026}
}
```

## License

The code in this repository is released under the MIT License (see `LICENSE`). Third-party standard-cell libraries are not covered by it — check their own terms.