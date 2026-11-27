"""Top level: build every block, run SKiDL ERC, write out/board.net + flat listings (parts.csv, nets.csv)."""
import csv
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
os.chdir(OUT)  # SKiDL writes its logs to the cwd

import skidl  # noqa: E402
from skidl import ERC, generate_netlist  # noqa: E402
import blocks  # noqa: E402
from lib import CREATED  # noqa: E402

blocks.power()
blocks.mac_port("A", "J2", "U4", "U6", "D3", "D4")
blocks.mac_port("B", "J3", "U5", "U7", "D5", "D6")
blocks.pd()
blocks.video()
blocks.usb2()
blocks.mcu()

ERC()
generate_netlist(file_=str(OUT / "board.net"))

with open(OUT / "parts.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["ref", "kind", "value", "lcsc", "mpn", "footprint", "block", "role", "place_near", "dnp"])
    for ref, p in sorted(CREATED.items()):
        w.writerow([ref, p.name, p.value, p.fields.get("LCSC", ""), p.fields.get("MPN", ""), p.footprint,
                    p.fields.get("Block", ""), p.fields.get("Role", ""), p.fields.get("place_near", ""),
                    p.fields.get("DNP", "")])
nets = {}
for p in CREATED.values():
    for pin in p.pins:
        for n in pin.nets:
            if n.name and not n.name.startswith("NC") and n.name != "__NOCONNECT":
                nets.setdefault(n.name, []).append(f"{p.ref}.{pin.num}")
with open(OUT / "nets.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["net", "nodes", "count"])
    for n in sorted(nets):
        w.writerow([n, " ".join(sorted(nets[n])), len(nets[n])])
print(f"{len(CREATED)} parts, {len(nets)} nets")
