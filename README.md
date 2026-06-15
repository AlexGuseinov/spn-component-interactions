# SPN Component Interactions

This repository contains the reproducible artifact for the paper:

**Good Components, Bad Cipher: Characterizing Security–Cost Interactions in Lightweight SPN Design**

The project studies how 4-bit S-boxes and linear diffusion layers interact in lightweight substitution–permutation network (SPN) ciphers. Instead of evaluating S-boxes and linear layers independently, the framework fixes a common 64-bit SPN skeleton and evaluates multiple S-box × linear-layer pairings under identical security and hardware-cost conditions.

## Motivation

Lightweight block ciphers are often designed by selecting individually strong components: an S-box with good differential and linear properties, and a linear layer with good diffusion or low hardware cost. However, strong components do not always compose into a strong cipher.

This repository investigates the following question:

> Do individually good S-boxes and linear layers always produce security–cost efficient SPN designs when combined?

The answer is no. The results show that some pairings are strong in one cryptanalytic dimension but weak in another, while other pairings are cost-effective only under specific standard-cell libraries.

## What This Repository Provides

The artifact supports a controlled factorial study over:

* a fixed 64-bit nibble-based SPN skeleton,
* several representative 4-bit S-boxes,
* multiple linear layers,
* differential and linear active-S-box analysis using CP-SAT,
* Verilog RTL generation for each S-box × linear-layer pairing,
* Yosys/ABC synthesis for generic and standard-cell-library-based cost evaluation.

## Main Features

* Exact S-box property computation:

  * differential distribution table (DDT),
  * Walsh/LAT table,
  * differential uniformity,
  * nonlinearity,
  * algebraic degree.

* CP-SAT based security evaluation:

  * minimum differential active S-boxes,
  * minimum linear active S-boxes,
  * proven optimality for evaluated rounds.

* RTL generation:

  * one Verilog round module per S-box × linear-layer combination,
  * functional checking against the Python reference implementation.

* Hardware-cost evaluation:

  * generic Yosys cell-count proxy,
  * optional standard-cell synthesis with Nangate45, sky130, and ASAP7,
  * gate-equivalent area computation using NAND2 normalization.

## Repository Structure

```text
.
├── spn_framework.py              # SPN skeleton, S-boxes, linear layers, properties
├── milp_differential_cpsat.py    # CP-SAT differential active-S-box analysis
├── milp_linear_cpsat.py          # CP-SAT linear active-S-box analysis
├── gen_rtl.py                    # Verilog RTL generator and functional checker
├── run_synth.py                  # Yosys/ABC synthesis driver
├── requirements.txt              # Python dependencies
├── README.md
├── rtl/                          # Generated Verilog files
├── libs/                         # Local .lib files for standard-cell synthesis
├── results/
│   ├── security/                 # Security CSV outputs
│   └── cost/                     # Cost and GE CSV outputs
└── synth/                        # Optional synthesis helper files
```

## Requirements

### Python

Python 3.9 or newer is recommended.

Install Python dependencies:

```bash
pip install -r requirements.txt
```

At minimum, the CP-SAT analysis requires:

```bash
pip install ortools
```

### Optional Hardware Tools

For RTL generation and synthesis:

* Icarus Verilog, for functional RTL checking,
* Yosys and ABC, for synthesis.

On Ubuntu/WSL:

```bash
sudo apt update
sudo apt install yosys iverilog
```

## Quick Start

### 1. Check the SPN framework

```bash
python3 spn_framework.py
```

Expected result:

```text
ALL ROUND-TRIPS PASS
```

This confirms that encryption and decryption are consistent for all configured S-box × linear-layer combinations.

### 2. Run differential active-S-box analysis

```bash
python3 milp_differential_cpsat.py
```

This computes minimum differential active-S-box counts using CP-SAT.

### 3. Run linear active-S-box analysis

```bash
python3 milp_linear_cpsat.py
```

This computes minimum linear active-S-box counts using CP-SAT.

### 4. Generate Verilog RTL

```bash
python3 gen_rtl.py
```

This creates the `rtl/` folder and emits one Verilog file per S-box × linear-layer combination.

### 5. Run generic synthesis

```bash
python3 run_synth.py --generic
```

This gives a quick technology-independent cost proxy using generic Yosys cell counts.

### 6. Run standard-cell synthesis

Place the standard-cell Liberty files under `libs/`, for example:

```text
libs/nangate45.lib
libs/sky130.lib
libs/asap7.lib
```

Then configure the `LIBRARIES` dictionary in `run_synth.py` with the correct paths and NAND2 reference areas.

Example:

```python
LIBRARIES = {
    "nangate45": {
        "lib": "libs/nangate45.lib",
        "nand2": 0.798,
    },
    "sky130": {
        "lib": "libs/sky130.lib",
        "nand2": 3.7536,
    },
    "asap7": {
        "lib": "libs/asap7.lib",
        "nand2": 0.08748,
    },
}
```

Then run:

```bash
python3 run_synth.py
```

The output is written to:

```text
results/cost/area_ge.csv
```

## Notes on Third-Party Libraries

The `libs/` directory is intended for local standard-cell Liberty files. Depending on the license of each library, these files may not be redistributed directly in this repository. If redistribution is not permitted, keep `libs/` out of version control and document where users can obtain the libraries.

## Main Research Insight

The artifact demonstrates that S-box and linear-layer components should not be evaluated only in isolation. Some pairings that use individually strong components can still produce inefficient or weak SPN designs.

Examples of observed design patterns include:

* **False security:** a pairing can be strong under differential analysis but weak under linear analysis.
* **Diffusion bottleneck:** a strong S-box may remain poorly diffused under an incompatible permutation.
* **Over-engineered diffusion:** an expensive diffusion layer may not justify its area cost for some S-boxes.
* **Structural resonance:** some S-box and permutation pairings work well only because their bit-level structures align.
* **Library inversion:** cost rankings may change across standard-cell libraries.

## Reproducibility

All scripts are intended to make the experimental flow reproducible:

1. define S-boxes and linear layers,
2. compute exact S-box properties,
3. run CP-SAT security analysis,
4. generate Verilog RTL,
5. synthesize with Yosys/ABC,
6. export security and cost CSV files.

## Citation

If you use this artifact, please cite the associated paper:

```bibtex
@inproceedings{huseynli2026spncomponents,
  author    = {Huseynli, Ali and Alizadeh, Jalal and Imamverdiyev, Yadigar},
  title     = {Good Components, Bad Cipher: Characterizing Security--Cost Interactions in Lightweight SPN Design},
  booktitle = {Proceedings of UBMK},
  year      = {2026}
}
```

## License

This repository is released for academic and reproducibility purposes. Please check the licenses of any third-party standard-cell libraries before redistribution.
