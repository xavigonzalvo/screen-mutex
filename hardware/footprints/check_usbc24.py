"""Checks the generated USB-C 24P footprint against the drawing numbers and the schematic pin table."""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "schematic"))
from gen_usbc24 import pads, DIM
import lib
res = []
def add(ok, msg): res.append((ok, msg)); print(("PASS " if ok else "FAIL ") + msg)
P = pads(); sig = {n: (x, y, w, h) for n, k, x, y, w, h, _ in P if k == "smd"}
add(len(sig) == 24, f"24 signal pads ({len(sig)})")
pin_names = {p[0] for p in lib.KIND["USBC24"][1]}
add(set(sig) | {"SH"} == pin_names, "pad names == schematic USBC24 pins")
ax = sorted(v[0] for k, v in sig.items() if k.startswith("A")); bx = sorted(v[0] for k, v in sig.items() if k.startswith("B"))
add(all(abs(b - a - 0.5) < 1e-6 for a, b in zip(ax, ax[1:])), "A row pitch 0.50")
add(all(abs(b - a - 0.5) < 1e-6 for a, b in zip(bx, bx[1:])), "B row pitch 0.50")
add(abs(ax[0] - bx[0] - 0.25) < 1e-6, "B row offset 0.25 toward B12")
add(abs(-ax[0] - 2.63) <= 0.05, f"A1 to centreline 2.63 +/-0.05 ({-ax[0]:.3f})")
add(abs((ax[0] + ax[-1]) / 2 + (bx[0] + bx[-1]) / 2) < 1e-6, "rows staggered symmetric about centreline")
add(sig["A1"][0] < sig["A12"][0] and sig["B12"][0] < sig["B1"][0], "A1 and B12 on the same side (drawing top view)")
b_front = max(v[1] + v[3] / 2 for k, v in sig.items() if k.startswith("B"))
a_rear = min(v[1] - v[3] / 2 for k, v in sig.items() if k.startswith("A"))
add(abs(-b_front - (2.70 + 3.40)) < 1e-6, "B pad front at 2.70 + 3.40 from front face")
add(abs((b_front - a_rear) - 2.25) < 1e-6, "pad field 2.25")
sl = [(x, y, d) for n, k, x, y, w, h, d in P if k == "thru"]
add(sorted({round(abs(x), 2) for x, y, d in sl if d[0] == 0.6}) == [4.32], "slot centres 8.64 apart")
add(any(abs(y + 2.70) < 1e-6 and d == (0.6, 1.9) for x, y, d in sl), "front slot 0.60 x 1.90 at 2.70")
add(any(abs(y + 7.25) < 1e-6 and d == (0.6, 1.6) for x, y, d in sl), "rear slot 0.60 x 1.60 at 2.70 + 4.55")
np_ = [(x, y) for n, k, x, y, w, h, d in P if k == "npth"]
add(sorted(round(x, 2) for x, y in np_) == [-3.4, 3.4] and all(abs(y + 5.9) < 1e-6 for x, y in np_), "posts 6.80 apart at 2.70 + 3.20")
# clearances between copper (pads as rectangles, conservative)
cu = [(n, x, y, w, h) for n, k, x, y, w, h, d in P if k != "npth"]
mn = 9
for i in range(len(cu)):
    for j in range(i + 1, len(cu)):
        a, b = cu[i], cu[j]
        if a[0] == b[0] == "SH": continue
        gx = abs(a[1] - b[1]) - (a[3] + b[3]) / 2; gy = abs(a[2] - b[2]) - (a[4] + b[4]) / 2
        mn = min(mn, max(gx, gy))
add(mn >= 0.15, f"min copper gap between different pads >= 0.15 mm ({mn:.3f})")
nf = sum(not ok for ok, _ in res); print(f"usbc24 footprint: {len(res)-nf} pass, {nf} fail"); sys.exit(1 if nf else 0)
