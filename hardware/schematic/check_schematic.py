"""Gate S1 self-check. Parses out/board.net (KiCad netlist) with its own parser, independent of SKiDL.

Checks
  C1  every hand-written expected connection (ref_connections.csv) is in the netlist
  C2  no net with a single node (except copper-only islands listed in SINGLE_OK)
  C3  every IC supply pin net has at least one capacitor to GND within the same net
  C4  every floorplan key part (hardware/floorplan placement.csv) exists with a matching role family
  C5  every floorplan main bus is carried by nets between its parts (BUS_NETS table)
  C6  identical port blocks: every MACA_* net has a MACB_* twin with the same node pattern
  C7  power nets: no net named like a rail touches only passives (each rail has a source)
Run with --mutate to prove each check can fail (it edits a copy of the netlist in memory).
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
NET = HERE / "out/board.net"


def sexpr(text):
    """Minimal S-expression reader for KiCad netlists: returns nested lists of strings."""
    toks = re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()]+', text)
    stack, cur = [], []
    for t in toks:
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done, cur = cur, stack.pop()
            cur.append(done)
        else:
            cur.append(t[1:-1] if t.startswith('"') else t)
    return cur[0]


def find(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def parse(text):
    root = sexpr(text)
    comps, nets = {}, defaultdict(set)
    for c in find(find(root, "components")[0], "comp"):
        comps[find(c, "ref")[0][1]] = find(c, "value")[0][1]
    for n in find(find(root, "nets")[0], "net"):
        name = find(n, "name")[0][1].lstrip("/")
        for nd in find(n, "node"):
            nets[name].add((find(nd, "ref")[0][1], find(nd, "pin")[0][1]))
    return comps, dict(nets)


SINGLE_OK = {"PD_DRAIN1", "PD_DRAIN2"}  # TPS65988 DRAIN copper islands (multiple pads of U1 only)
SUPPLY = {  # IC ref: supply nets that need a capacitor
    "U1": ["VCC_3V3", "PD_LDO_3V3", "PD_LDO_1V8", "VBUS_MACA", "VBUS_MACB"],
    "U2": ["PD_LDO_3V3"], "U4": ["VCC_3V3", "MACA_TPD_VBIAS"], "U5": ["VCC_3V3", "MACB_TPD_VBIAS"],
    "U6": ["VCC_3V3"], "U7": ["VCC_3V3"], "U8": ["VCC_3V3"], "U10": ["VCC_3V3"],
    "U11": ["VCC_3V3", "HUB_CRFILT", "HUB_PLLFILT"], "U9": ["VCC_3V3"], "U12": ["VBUS_5V", "VBUS_KBD"], "U13": ["VBUS_5V", "VBUS_MOUSE"],
    "U14": ["VCC_3V3", "RP_1V1"], "U15": ["VCC_3V3"], "U17": ["VBUS_5V"], "L1": ["VCC_3V3"],
}
FLOOR_REF_KIND = {  # floorplan ref -> expected netlist value prefix
    "U1": "TPS65988", "U2": "W25X20CL", "U9": "SY6280", "U4": "TPD8S300", "U5": "TPD8S300", "U6": "TMUXHS4446", "U7": "TMUXHS4446",
    "D3": "TPD4E05U06", "D4": "TPD4E05U06", "D5": "TPD4E05U06", "D6": "TPD4E05U06", "U8": "HD3SS215",
    "U10": "TS3USB221A", "U11": "USB2512B", "Y2": "24MHz", "U12": "SY6280", "U13": "SY6280", "U14": "RP2040",
    "U15": "W25Q16JV", "Y1": "12MHz", "F1": "PPTC", "D9": "SMAJ5.0A", "U16": "USBLC6", "U17": "TLV62569",
    "L1": "2.2uH", "J1": "USB-C 16P", "J2": "USB-C 24P", "J3": "USB-C 24P", "J4": "DP receptacle", "J5": "USB-A",
    "J6": "USB-A", "SW1": "Tact", "SW2": "Tact", "D1": "LED", "D2": "LED",
}
# floorplan bus -> list of (net regex, refs that must all be on at least one matching net)
BUS_NETS = {
    "DP lanes Mac A -> mux A": [(r"MACA_C[TR]X[12]_[PN]", {"J2", "U6"})],
    "DP lanes mux A -> HD3SS215 A": [(r"MACA_ML[0-3]_[PN]", {"U6", "U8"})],
    "DP lanes Mac B -> mux B": [(r"MACB_C[TR]X[12]_[PN]", {"J3", "U7"})],
    "DP lanes mux B -> HD3SS215 B": [(r"MACB_ML[0-3]_[PN]", {"U7", "U8"})],
    "DP lanes HD3SS215 C -> DP out": [(r"DP_ML[0-3]_[PN]", {"U8"}), (r"DPJ_ML[0-3]_[PN]", {"J4"})],
    "SBU/AUX Mac A": [(r"MACA_C_SBU[12]", {"J2", "U4"}), (r"MACA_SBU[12]", {"U4", "U6"}), (r"MACA_AUX_[PN]", {"U6", "U8"})],
    "SBU/AUX Mac B": [(r"MACB_C_SBU[12]", {"J3", "U5"}), (r"MACB_SBU[12]", {"U5", "U7"}), (r"MACB_AUX_[PN]", {"U7", "U8"})],
    "AUX/HPD to DP out": [(r"DP_AUX_[PN]", {"J4"}), (r"DP_HPD", {"U8", "J4"})],
    "CC port A": [(r"MACA_C_CC[12]", {"J2", "U4"}), (r"MACA_CC[12]", {"U4", "U1"})],
    "CC port B": [(r"MACB_C_CC[12]", {"J3", "U5"}), (r"MACB_CC[12]", {"U5", "U1"})],
    "VBUS sense A/B": [(r"VBUS_MACA", {"J2", "U1"}), (r"VBUS_MACB", {"J3", "U1"})],
    "I2C1 MCU <-> TPS65988": [(r"PD_S(CL|DA)", {"U14", "U1"}), (r"PD_IRQ_N", {"U14", "U1"})],
    "I2C3 TPS65988 -> TMUX A/B": [(r"MACA_MUX_(DP|FLIP)", {"U6"}), (r"MACB_MUX_(DP|FLIP)", {"U7"})],
    "SPI flash": [(r"PD_SPI_(CS|CLK|PICO|POCI)", {"U1", "U2"})],
    "HPD": [(r"MACA_HPD", {"U8", "U1"}), (r"MACB_HPD", {"U8", "U1"})],
    "HPD to MCU": [(r"MCU_HPD_SENSE", {"U14"})],
    "Mux selects": [(r"DP_(SEL|AUX_SEL|OE)", {"U14", "U8"}), (r"USB_(SEL|OE_N)", {"U14", "U10"}),
                    (r"HUB_(RESET_N|VBUS_DET)", {"U14", "U11"})],
    "Buttons + LEDs": [(r"BTN_A_N", {"U14", "SW1"}), (r"BTN_B_N", {"U14", "SW2"}), (r"LED_A_A", {"D1"}), (r"LED_B_A", {"D2"})],
    "USB2 Mac A": [(r"MACA_USB_D[PM]", {"J2", "U4", "U10"})],
    "USB2 Mac B": [(r"MACB_USB_D[PM]", {"J3", "U5", "U10"})],
    "USB2 switch -> hub": [(r"HUB_UP_D[PM]", {"U10", "U11"})],
    "USB2 hub -> USB-A": [(r"KBD_D[PM]", {"U11", "J5"}), (r"MOUSE_D[PM]", {"U11", "J6"})],
    "RP2040 USB -> J1": [(r"J1_D[PM]", {"J1", "U16"}), (r"RP_USB_D[PM]", {"U14"})],
    "5 V input": [(r"VBUS_IN", {"J1", "F1"}), (r"VBUS_5V", {"F1", "D9", "U17"})],
    "5 V to USB-A switches": [(r"VBUS_5V", {"U12", "U13"})],
    "3.3 V rail": [(r"VCC_3V3", {"L1", "U1", "U6", "U7", "U8", "U11", "U14"})],
}
RAILS = {"VBUS_5V": {"F1"}, "VCC_3V3": {"L1"}, "PD_LDO_3V3": {"U1"}, "PD_LDO_1V8": {"U1"}, "RP_1V1": {"U14"},
         "VBUS_KBD": {"U12"}, "VBUS_MOUSE": {"U13"}, "DP_PWR": {"U9"}}


def run(comps, nets, verbose=False):
    res = []
    add = lambda c, ok, d: res.append((c, ok, d))
    node_net = {}
    for n, nodes in nets.items():
        for nd in nodes:
            node_net[nd] = n
    with open(HERE / "ref_connections.csv") as f:
        for r in csv.DictReader(f):
            got = node_net.get((r["ref"], r["pin"]))
            exp = None if r["net"] == "__NC__" else r["net"]
            add("C1", got == exp, f"{r['ref']}.{r['pin']} = {r['net']} (got {got}) [{r['source']}]")
    for n, nodes in nets.items():
        if len({ref for ref, _ in nodes}) < 2 and n not in SINGLE_OK:
            add("C2", False, f"net {n} has a single part: {sorted(nodes)}")
    add("C2", True, "single-node nets checked")
    caps = {ref for ref, v in comps.items() if ref.startswith("C")}
    for u, rails in SUPPLY.items():
        for rail in rails:
            nodes = nets.get(rail, set())
            on_u = any(ref == u for ref, _ in nodes)
            has_c = any(ref in caps and (ref, "1") in nodes and ((ref, "2") in nets.get("GND", set())) for ref, _ in nodes) or \
                any(ref in caps and (ref, "2") in nodes and ((ref, "1") in nets.get("GND", set())) for ref, _ in nodes)
            add("C3", on_u and has_c, f"{u} supply {rail}: on net {on_u}, cap to GND {has_c}")
    for ref, kind in FLOOR_REF_KIND.items():
        add("C4", comps.get(ref, "").startswith(kind), f"{ref} = {kind} (netlist value {comps.get(ref)})")
    floor = HERE.parent / "floorplan/out/placement.csv"
    if floor.exists():
        with open(floor) as f:
            frefs = {r["ref"] for r in csv.DictReader(f)}
        missing = sorted(r for r in frefs if r not in comps and r not in ("R1", "TP1", "TP2"))
        add("C4", not missing, f"floorplan refs present in netlist (R1/U9/TP1/TP2 are groups): missing {missing}")
    for bus, rules in BUS_NETS.items():
        for rx, refs in rules:
            matched = [n for n in nets if re.fullmatch(rx, n)]
            ok = bool(matched) and all(refs <= {ref for ref, _ in nets[n]} for n in matched)
            add("C5", ok, f"bus '{bus}': {rx} -> {len(matched)} nets each touching {sorted(refs)}")
    for n in nets:
        if n.startswith("MACA_"):
            twin = "MACB_" + n[5:]
            pa = sorted((r.replace("J2", "J").replace("U4", "T").replace("U6", "M").replace("D3", "E1").replace("D4", "E2"), p)
                        for r, p in nets[n] if r in ("J2", "U4", "U6", "D3", "D4"))
            pb = sorted((r.replace("J3", "J").replace("U5", "T").replace("U7", "M").replace("D5", "E1").replace("D6", "E2"), p)
                        for r, p in nets.get(twin, set()) if r in ("J3", "U5", "U7", "D5", "D6"))
            add("C6", twin in nets and pa == pb, f"{n} twin {twin} same port-block pins")
    for rail, src in RAILS.items():
        refs = {r for r, _ in nets.get(rail, set())}
        add("C7", src <= refs, f"rail {rail} sourced by {sorted(src)}")
    return res


def main():
    text = NET.read_text()
    comps, nets = parse(text)
    res = run(comps, nets)
    fails = [r for r in res if not r[1]]
    out = [f"check_schematic: {len(comps)} parts, {len(nets)} nets; {len(res) - len(fails)} pass, {len(fails)} fail"]
    out += [f"FAIL {c} {d}" for c, ok, d in fails]
    if "--mutate" in sys.argv:
        muts = {
            "C1 swap DP lane pins": lambda c, n: n["MACA_ML0_P"].discard(("U8", "54")) or n["MACA_ML0_N"].add(("U8", "54")),
            "C2 single-node net": lambda c, n: n.__setitem__("ORPHAN", {("U14", "99")}),
            "C3 remove HD3SS215 caps": lambda c, n: [n["VCC_3V3"].discard(x) for x in list(n["VCC_3V3"]) if x[0].startswith("C")],
            "C4 wrong part at U8": lambda c, n: c.__setitem__("U8", "TS3USB221A"),
            "C5 cut HPD B": lambda c, n: n["MACB_HPD"].discard(("U1", "31")),
            "C6 port B differs": lambda c, n: n["MACB_CTX1_P"].discard(("U7", "28")),
            "C7 3V3 without source": lambda c, n: n["VCC_3V3"].discard(("L1", "2")),
        }
        for name, mut in muts.items():
            c2, n2 = dict(comps), {k: set(v) for k, v in nets.items()}
            mut(c2, n2)
            r2 = run(c2, n2)
            cid = name.split()[0]
            failed = any(c == cid and not ok for c, ok, _ in r2)
            out.append(f"mutation '{name}': {'detected (FAIL as expected)' if failed else 'NOT DETECTED'}")
    (HERE / "out/check.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
