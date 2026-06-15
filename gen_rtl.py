"""
gen_rtl.py  --  Phase 4 (RTL generation for the cost axis)
==========================================================
Emits self-contained synthesizable Verilog for the COMBINATIONAL round
function (S-box layer -> linear layer) of every (S-box, linear-layer)
combination. Synthesizing each round gives the area (-> gate equivalents)
attributable to the component pairing; key-add and the state register are
constant across combinations and omitted to isolate the components.

Bit convention matches spn_framework: x[63:0], nibble i = x[63-4*i -: 4]
(nibble 0 = MSB). Each generated round is functionally verified against the
Python reference with Icarus Verilog (iverilog) if available.

Outputs:  rtl/round_<sbox>_<linear>.v   (one self-contained file each)
"""

import os, subprocess, random
from spn_framework import (SBOXES, LINEAR_LAYERS, to_nibbles, from_nibbles)

BLOCK, CELLS = 64, 16
PRESENT_P = [(16 * i) % 63 if i != 63 else 63 for i in range(64)]

# ---------------------------------------------------------------------
# Python reference: one round without key (S-box layer then linear layer)
# ---------------------------------------------------------------------
def round_ref(x, sbox_name, linear_name):
    sb = SBOXES[sbox_name]
    s = from_nibbles([sb[n] for n in to_nibbles(x)])
    lin, _ = LINEAR_LAYERS[linear_name]
    return lin(s)

# ---------------------------------------------------------------------
# Verilog emitters
# ---------------------------------------------------------------------
def emit_sbox(sbox_name):
    sb = SBOXES[sbox_name]
    lines = [f"module sbox_{sbox_name}(input [3:0] a, output reg [3:0] b);",
             "  always @(*) case(a)"]
    for x in range(16):
        lines.append(f"    4'h{x:X}: b = 4'h{sb[x]:X};")
    lines += ["    default: b = 4'h0;", "  endcase", "endmodule"]
    return "\n".join(lines)

def nibble_sel(sig, i):           # Verilog part-select for nibble i (MSB-first)
    return f"{sig}[{63 - 4*i} -: 4]"

def emit_linear(linear_name, src="s", dst="y"):
    """Return Verilog statements mapping src -> dst for the linear layer."""
    L = []
    if linear_name == "identity":
        L.append(f"  assign {dst} = {src};")
    elif linear_name == "nibrot":
        # out nibble i = in nibble (i+1)%16   (matches spn_framework L_nibrot)
        for i in range(CELLS):
            L.append(f"  assign {nibble_sel(dst,i)} = {nibble_sel(src,(i+1)%CELLS)};")
    elif linear_name == "present_P":
        # position p <-> verilog bit (63-p);  out_bit(P[i]) = in_bit(i)
        for i in range(64):
            L.append(f"  assign {dst}[{63 - PRESENT_P[i]}] = {src}[{63 - i}];")
    elif linear_name == "near_mds":
        # out(col,row) = XOR_{k!=row} in(col,k);  nibble n = col + 4*row
        for col in range(4):
            for row in range(4):
                outn = col + 4 * row
                ins = [col + 4 * k for k in range(4) if k != row]
                expr = " ^ ".join(nibble_sel(src, n) for n in ins)
                L.append(f"  assign {nibble_sel(dst,outn)} = {expr};")
    else:
        raise ValueError(linear_name)
    return "\n".join(L)

def emit_round(sbox_name, linear_name):
    top = f"round_{sbox_name}_{linear_name}"
    out = [emit_sbox(sbox_name), "",
           f"module {top}(input [63:0] x, output [63:0] y);",
           "  wire [63:0] s;"]
    for i in range(CELLS):
        out.append(f"  sbox_{sbox_name} u{i}(.a({nibble_sel('x',i)}), "
                   f".b({nibble_sel('s',i)}));")
    out.append(emit_linear(linear_name, "s", "y"))
    out.append("endmodule")
    return top, "\n".join(out)

# ---------------------------------------------------------------------
# Generate all + verify with iverilog
# ---------------------------------------------------------------------
def generate(out_dir="rtl"):
    os.makedirs(out_dir, exist_ok=True)
    files = []
    for sb in SBOXES:
        for ln in LINEAR_LAYERS:
            top, code = emit_round(sb, ln)
            path = os.path.join(out_dir, f"{top}.v")
            with open(path, "w") as f:
                f.write(code + "\n")
            files.append((sb, ln, top, path))
    return files

def have_iverilog():
    from shutil import which
    return which("iverilog") is not None and which("vvp") is not None

def verify(sb, ln, top, path, n=64):
    """Compile round + a testbench with reference vectors; return True if OK."""
    random.seed(7)
    vecs = [(random.getrandbits(64),) for _ in range(n)]
    tb = [f'`include "{os.path.basename(path)}"',
          "module tb; reg [63:0] x; wire [63:0] y; integer errors=0;",
          f"  {top} dut(.x(x), .y(y));", "  initial begin"]
    for (xv,) in vecs:
        exp = round_ref(xv, sb, ln)
        tb.append(f"    x = 64'h{xv:016X}; #1;")
        tb.append(f"    if (y !== 64'h{exp:016X}) errors = errors + 1;")
    tb += ['    if (errors==0) $display("PASS"); else $display("FAIL %0d", errors);',
           "    $finish; end", "endmodule"]
    d = os.path.dirname(path)
    tbpath = os.path.join(d, f"tb_{top}.v")
    with open(tbpath, "w") as f:
        f.write("\n".join(tb) + "\n")
    exe = os.path.join(d, f"sim_{top}")
    try:
        subprocess.run(["iverilog", "-o", exe, "-I", d, tbpath],
                       check=True, capture_output=True)
        r = subprocess.run(["vvp", exe], check=True, capture_output=True, text=True)
        ok = "PASS" in r.stdout
    finally:
        for p in (tbpath, exe):
            if os.path.exists(p):
                os.remove(p)
    return ok

def main():
    files = generate()
    print(f"Generated {len(files)} round Verilog files in rtl/")
    if not have_iverilog():
        print("iverilog not found -> skipping functional verification.")
        return
    print("Functional verification against Python reference:")
    allok = True
    for sb, ln, top, path in files:
        ok = verify(sb, ln, top, path)
        allok &= ok
        print(f"  {sb:8} x {ln:11} : {'PASS' if ok else 'FAIL'}")
    print("ALL RTL VERIFIED" if allok else "SOME RTL FAILED")

if __name__ == "__main__":
    main()
