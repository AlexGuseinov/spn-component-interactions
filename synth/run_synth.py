"""
run_synth.py  --  Phase 4 (cost axis: area / gate equivalents)
==============================================================
Drives Yosys over every generated round (rtl/round_<sbox>_<linear>.v) and
every standard-cell library, extracts chip area, and converts to gate
equivalents (GE = area / NAND2_area). The NAND2 cell area is read
AUTOMATICALLY from each .lib (smallest cell whose name contains 'nand2'),
so you do not need to fill it in. Writes results/cost/area_ge.csv.

Run:
    python3 gen_rtl.py        # once, creates rtl/
    python3 run_synth.py      # full GE sweep across the libraries below
    python3 run_synth.py --generic    # library-free relative cell counts
"""

import os, re, csv, sys, subprocess

RTL_DIR = "rtl"
OUT = "results/cost"

# Point these at the files you copied into libs/.  nand2=None -> auto-detect.
LIBRARIES = {
    "nangate45": {"lib": "libs/nangate45.lib", "nand2": None},
    "sky130":    {"lib": "libs/sky130.lib",    "nand2": None},
    "asap7":     {"lib": "libs/asap7.lib",     "nand2": None},
}

# ---------------------------------------------------------------------
def nand2_area(lib_path):
    """Smallest-area cell whose name contains 'nand2' (the unit NAND2)."""
    try:
        txt = open(lib_path, errors="ignore").read()
    except OSError:
        return None, None
    best, bestname = None, None
    for ch in re.split(r"\bcell\s*\(", txt)[1:]:
        m = re.match(r'\s*"?([^)"\s]+)"?\s*\)', ch)
        if not m or not re.search(r"nand2", m.group(1), re.I):
            continue
        am = re.search(r"\barea\s*:\s*([\d.]+)", ch)
        if am:
            a = float(am.group(1))
            if best is None or a < best:
                best, bestname = a, m.group(1)
    return best, bestname

def list_rounds():
    out = []
    for fn in sorted(os.listdir(RTL_DIR)):
        if fn.startswith("round_") and fn.endswith(".v"):
            top = fn[:-2]
            _, sb, ln = top.split("_", 2)
            out.append((sb, ln, top, os.path.join(RTL_DIR, fn)))
    return out

def _yosys(cmd):
    return subprocess.run(["yosys", "-p", cmd], capture_output=True, text=True)

def area_with_lib(rtl_path, top, lib):
    cmd = (f"read_verilog {rtl_path}; synth -top {top}; flatten; "
           f"abc -liberty {lib}; stat -liberty {lib}")
    r = _yosys(cmd)
    m = re.search(r"Chip area for (?:top )?module.*?:\s*([\d.]+)", r.stdout)
    return float(m.group(1)) if m else None

def generic_cells(rtl_path, top):
    r = _yosys(f"read_verilog {rtl_path}; synth -top {top} -flatten; "
               f"abc -g AND,XOR; stat")
    m = re.search(r"Number of cells:\s*(\d+)", r.stdout)
    return int(m.group(1)) if m else None

# ---------------------------------------------------------------------
def run_generic():
    os.makedirs(OUT, exist_ok=True)
    rounds = list_rounds()
    path = os.path.join(OUT, "generic_cells.csv")
    print(f"{'sbox':9}{'linear':12}{'generic_cells':>14}")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sbox", "linear", "generic_cells"])
        for sb, ln, top, p in rounds:
            c = generic_cells(p, top)
            w.writerow([sb, ln, c]); print(f"{sb:9}{ln:12}{c:>14}")
    print(f"\nSaved -> {path}")

def run_full():
    os.makedirs(OUT, exist_ok=True)
    rounds = list_rounds()
    path = os.path.join(OUT, "area_ge.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sbox", "linear", "library", "area", "nand2", "ge"])
        for name, cfg in LIBRARIES.items():
            lib = cfg["lib"]
            if not os.path.exists(lib):
                print(f"[skip] '{name}': file not found ({lib})")
                continue
            nand2 = cfg["nand2"]
            if nand2 is None:
                nand2, cell = nand2_area(lib)
                print(f"[{name}] auto NAND2 = {nand2} (cell {cell})")
            if not nand2:
                print(f"[warn] '{name}': could not find NAND2 area -> GE blank")
            for sb, ln, top, rtl in rounds:
                area = area_with_lib(rtl, top, lib)
                ge = round(area / nand2, 1) if (area and nand2) else None
                w.writerow([sb, ln, name, area, nand2, ge])
                f.flush()
                print(f"{sb:8} x {ln:11} [{name:9}] area={area} GE={ge}")
    print(f"\nSaved -> {path}")

def main():
    run_generic() if "--generic" in sys.argv else run_full()

if __name__ == "__main__":
    main()