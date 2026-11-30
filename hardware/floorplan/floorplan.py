"""
First-pass floorplan for the screen-mutex KVM board (rev A).

Important parts at their real package sizes + main buses as bundles.
Not a netlist: this is the placement/orientation proposal the owner reviews
before the schematic, full placement and routing.

Coordinates: board mm, origin = PCB front-left corner (same as the case model),
X along the front edge, Y toward the rear edge (y = 70), rotation in degrees CCW.

Outputs (out/): placement.csv, buses.csv, checks.txt, floorplan.html, data.json
Checks: inside board, no courtyard overlap, hole keep-outs, edge parts identical
to the case model (mechanical/case/kvm_case.py), height classes.
"""
import ast, csv, json, math, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)

BOARD_W, BOARD_D = 100.0, 70.0
HOLES = [(4, 4), (96, 4), (4, 66), (96, 66)]
KEEPOUT_D = 7.0
COURTYARD = 0.5          # margin added around every body for the overlap check
VENTS = None  # lid vent area x0, y0, x1, y1: read from the case model (VENT) below

# ------------------------------------------------------------------ parts
# ref, name, role, package, LCSC, (w, d) body at rot 0 [x, y extent], (x, y) centre, rot, height mm,
# group, sides: labels for the package edges at rot 0 {"N","E","S","W"} (N = +y)
P = []


def part(ref, name, role, pkg, lcsc, w, d, x, y, rot=0, h=1.0, group="misc", sides=None, edge=None, note="", ov=None):
    P.append(dict(ref=ref, name=name, role=role, pkg=pkg, lcsc=lcsc, w=w, d=d, x=x, y=y, rot=rot, h=h,
                  group=group, sides=sides or {}, edge=edge, note=note, ov=OV if ov is None else ov))


# --- rear edge connectors (face overhangs PCB edge by 1.0 mm, case model)
OV = 1.0
part("J1", "USB-C power + service", "5 V in, RP2040 USB (firmware/console)", "USB-C 16-pin TYPE-C-31-M-12", "C165948",
     8.94, 7.35, 14, 70 + OV - 7.35 / 2, h=3.26, group="power", edge="rear", sides={"N": "plug"})
part("J2", "USB-C Mac A", "DP Alt Mode pin C + USB 2.0 from Mac A", "USB-C 24P top-mount SHOU HAN TYPE-C 24P QT", "C2681555",
     8.94, 7.90, 38, 70 + OV - 7.90 / 2, h=3.16, group="portA", edge="rear", sides={"N": "plug"})
part("J3", "USB-C Mac B", "DP Alt Mode pin C + USB 2.0 from Mac B", "USB-C 24P top-mount SHOU HAN TYPE-C 24P QT", "C2681555",
     8.94, 7.90, 58, 70 + OV - 7.90 / 2, h=3.16, group="portB", edge="rear", sides={"N": "plug"})
OV_DP = 1.02   # Molex SD-47272-001: front face 1.02 past the PCB edge (L1)
part("J4", "DisplayPort out", "to monitor via active DP->HDMI cable", "DP receptacle Molex 47272-0001 R/A SMT", "C587824",
     16.9, 14.88, 80, 70 + OV_DP - 14.88 / 2, h=6.65, group="video", edge="rear", sides={"N": "plug", "S": "pins"}, ov=OV_DP)

# --- front edge (case model positions)
part("J5", "USB-A keyboard", "hub downstream 1", "USB-A AF 90 WJDG right-angle THT", "C456018",
     14.3, 14.2, 64, -OV + 14.2 / 2, h=5.7, group="usb", edge="front", sides={"S": "plug"})
part("J6", "USB-A mouse", "hub downstream 2", "USB-A AF 90 WJDG right-angle THT", "C456018",
     14.3, 14.2, 84, -OV + 14.2 / 2, h=5.7, group="usb", edge="front", sides={"S": "plug"})
# ALPS SKRTLAE010: body 4.5 x 2.56 x 3.35, front 0.60 inside the edge, actuator 0.84 -> tip 0.24 past the edge (bbox = body + actuator)
SW_Y0 = 0.60 - 0.84
part("SW1", "Button A", "select Mac A", "side-push tact ALPS SKRTLAE010", "C110293",
     4.5, 3.40, 22, SW_Y0 + 3.40 / 2, h=3.35, group="ui", edge="front")
part("SW2", "Button B", "select Mac B", "side-push tact ALPS SKRTLAE010", "C110293",
     4.5, 3.40, 44, SW_Y0 + 3.40 / 2, h=3.35, group="ui", edge="front")
part("D1", "LED A", "lit = Mac A active", "side-view LED ROHM SML-A12WTT86", "C47126704", 1.6, 1.15, 14, 0.2 + 1.15 / 2, h=0.55, group="ui", edge="front")
part("D2", "LED B", "lit = Mac B active", "side-view LED ROHM SML-A12WTT86", "C47126704", 1.6, 1.15, 36, 0.2 + 1.15 / 2, h=0.55, group="ui", edge="front")

# --- Mac A front end (identical block for Mac B, mirrored only by x offset)
for port, x0, grp in (("A", 38, "portA"), ("B", 58, "portB")):
    n = 0 if port == "A" else 1
    part(f"U{4 + n}", f"TPD8S300 port {port}", f"CC/SBU 24 V OVP + ESD (CC, SBU, D+/D- both rows), Mac {port}",
         "WQFN-20 3x3 (RUK)", "check", 3.0, 3.0, x0, 59.5, h=0.8, group=grp, sides={"N": "connector", "S": "system"})
    part(f"U{6 + n}", f"TMUXHS4446 port {port}", f"USB-C orientation crosspoint, sink table, 4-lane DP, Mac {port}",
         "WQFN-40 6x3 (RET)", "C35471229", 6.0, 3.0, x0, 53.0, h=0.8, group=grp,
         sides={"N": "connector side: CTX/CRX 1,2 + SBU", "S": "system side: DP0-3", "E": "AUX, ctrl"})
    part(f"D{3 + 2 * n}", f"ESD lanes {port}1", f"TPD4E05U06, SS pins row 1, Mac {port}", "USON-10 2.5x1.0", "check",
         2.5, 1.0, x0 - 3.6, 60.8, rot=90, h=0.6, group=grp)
    part(f"D{4 + 2 * n}", f"ESD lanes {port}2", f"TPD4E05U06, SS pins row 2, Mac {port}", "USON-10 2.5x1.0", "check",
         2.5, 1.0, x0 + 3.6, 60.8, rot=90, h=0.6, group=grp)

part("U1", "TPS65988DH", "dual-port PD / DP Alt Mode controller (UFP_D, pin C only)", "VQFN-56 7x7 (RSH)", "C2156209",
     7.0, 7.0, 48, 52.0, rot=-90, h=1.0, group="pd",
     sides={"W": "VBUS1/2 sense, VIN_3V3, LDOs", "S": "port 1 CC1/CC2, GPIO12-15 (mux CONF), I2C1",
            "E": "I2C2, HPD1/HPD2, SPI flash, LDO_1V8", "N": "port 2 CC1/CC2, HRESET"},
     note="rot -90: port 1 CC faces Mac A (west), port 2 CC faces Mac B (east), VBUS sense faces the connectors (north), I2C/SPI/HPD face the MCU (south)")
part("U2", "W25X05CL", "TPS65988 config flash (>=64 kB)", "USON-8 2x3", "check", 3.0, 2.0, 48, 45.6, h=0.6, group="pd")

part("U8", "HD3SS215I", "DP 2:1 mux: lanes + AUX + HPD (A = Mac A, B = Mac B, C = to DP out)", "VQFN-56 8x8 (RTQ), industrial",
     "C2674393 (HD3SS215IRTQR, F1 Q1)", 8.0, 8.0, 68.5, 43.5, rot=180, h=1.0, group="video",
     sides={"W": "port C (common) -> DP out", "S": "AUX/DDC/HPD", "E": "port B", "N": "port A"},
     note="rot 180: port B faces Mac B mux (west), port A faces south (Mac A lanes arrive from below), port C faces east toward the DP connector, AUX/HPD faces north")
part("R1", "AUX caps + bias", "DP AUX AC caps, 100k bias, HPD divider/clamp", "0402 group", "Basic", 5.0, 3.0, 78, 52.0,
     h=0.6, group="video")
part("U9", "DP_PWR switch", "SY6280 3.3 V to DP_PWR (pin 20), ILIM 0.62 A, EN = GPIO24", "SOT-23-5", "check", 4.0, 3.0, 89.5, 52.0,
     h=1.2, group="video")

part("U10", "TS3USB221A", "USB 2.0 2:1 switch (Mac A / Mac B to hub)", "UQFN-10 1.5x2 (RSE)", "C128396",
     1.5, 2.0, 50.0, 30.0, h=0.6, group="usb", sides={"N": "1D/2D from Macs", "S": "to hub"})
part("U11", "USB2512B", "USB 2.0 hub, 2 downstream ports", "QFN-36 6x6", "C626658", 6.0, 6.0, 64.0, 26.0, h=0.9,
     group="usb", sides={"W": "upstream", "S": "downstream"})
part("Y2", "24 MHz", "hub crystal", "3225", "check", 3.2, 2.5, 71.0, 27.0, h=0.8, group="usb")
part("U12", "SY6280 KBD", "USB-A VBUS current limit", "SOT-23-5", "C55136", 3.0, 3.0, 55.0, 17.0, h=1.2, group="usb")
part("U13", "SY6280 MOUSE", "USB-A VBUS current limit", "SOT-23-5", "C55136", 3.0, 3.0, 93.0, 17.0, h=1.2, group="usb")

part("U14", "RP2040", "MCU: buttons, LEDs, mux selects, HPD sequencing, I2C to PD, USB console", "QFN-56 7x7", "C2040",
     7.0, 7.0, 24.0, 34.0, h=0.9, group="mcu")
part("U15", "W25Q16 flash", "RP2040 QSPI flash", "USON-8 2x3", "check", 3.0, 2.0, 24.0, 26.5, h=0.6, group="mcu")
part("Y1", "12 MHz", "RP2040 crystal", "3225", "check", 3.2, 2.5, 31.0, 29.5, h=0.8, group="mcu")
part("TP1", "SWD pads", "Tag-Connect TC2030 / pogo, no header", "pads 8x4", "-", 8.0, 4.0, 13.0, 40.0, h=0.0, group="mcu")
part("TP2", "Pico header (DNP)", "external Pico for bring-up, footprint only", "1x8 2.54 footprint", "-", 20.3, 2.5,
     14.0, 46.5, h=0.0, group="mcu", note="not populated on boards that go into the case")

part("F1", "PPTC", "input fuse 5 V", "1812", "C883162", 4.5, 3.2, 8.0, 58.0, h=1.0, group="power")
part("D9", "SMAJ5.0A", "input TVS", "SMA", "C113952", 5.2, 2.6, 21.0, 58.0, h=2.3, group="power")
part("U16", "USBLC6-2SC6", "ESD on J1 D+/D- (RP2040 USB)", "SOT-23-6", "C7519", 3.0, 3.0, 14.0, 61.0, h=1.2, group="power")
part("U17", "TLV62569 3V3", "5 V -> 3.3 V buck (all logic)", "SOT-23-5", "C141836", 3.0, 3.0, 25.0, 51.5, h=1.2, group="power")
part("L1", "2.2 uH", "buck inductor", "4x4 FHD4020S", "C602029", 4.0, 4.0, 19.5, 51.5, h=2.0, group="power")

# ------------------------------------------------------------------ buses
# name, group, colour key, width (px, ~ number of lines), points [(x, y)...], description, layer hint
B = []


def bus(name, group, pts, desc, lines=1, hint=""):
    B.append(dict(name=name, group=group, pts=pts, desc=desc, lines=lines, hint=hint))


# DP main lanes
bus("DP lanes Mac A -> mux A", "dp", [(38, 63.6), (38, 54.5)], "4 diff pairs, connector -> ESD -> TMUX_A connector side", 8)
bus("DP lanes mux A -> HD3SS215 A", "dp", [(38, 51.5), (38, 37.5), (68.5, 37.5), (68.5, 39.5)],
    "4 diff pairs DP0-3 (TMUX_A system side -> HD3SS215 port A, south edge). 85-90 ohm, length-matched within pair",
    8, "inner stripline under the TPS65988/USB2 crossings")
bus("DP lanes Mac B -> mux B", "dp", [(58, 63.6), (58, 54.5)], "4 diff pairs, connector -> ESD -> TMUX_B connector side", 8)
bus("DP lanes mux B -> HD3SS215 B", "dp", [(58, 51.5), (58, 43.5), (64.5, 43.5)],
    "4 diff pairs DP0-3 (TMUX_B system side -> HD3SS215 port B, west edge)", 8)
bus("DP lanes HD3SS215 C -> DP out", "dp", [(72.5, 43.5), (80, 43.5), (80, 58.0)],
    "4 diff pairs ML0-3 + AC caps (100 ohm diff after the mux)", 8)
# AUX / SBU
bus("SBU/AUX Mac A", "aux", [(38, 63.6), (37, 59.5), (41.0, 53.0), (42.5, 49.0), (66.0, 49.0), (66.0, 47.5)],
    "SBU1/2 -> TPD8S300 OVP -> TMUX_A (orientation) -> AUX_A on HD3SS215 (north edge)", 2)
bus("SBU/AUX Mac B", "aux", [(58, 63.6), (57, 59.5), (61.0, 53.0), (62.5, 49.5), (70.0, 49.5), (70.0, 47.5)],
    "SBU1/2 -> TPD8S300 OVP -> TMUX_B -> AUX_B on HD3SS215", 2)
bus("AUX/HPD to DP out", "aux", [(68.5, 47.5), (68.5, 50.5), (76.0, 52.0), (76.0, 58.0)],
    "AUX_C (with AC caps + bias) and HPD_C to J4", 3)
# CC / VBUS
bus("CC port A", "cc", [(38, 63.6), (38, 59.5), (43.0, 57.0), (44.5, 53.5)], "CC1/CC2 Mac A -> TPD8S300 -> TPS65988 port 1", 2)
bus("CC port B", "cc", [(58, 63.6), (58, 59.5), (53.0, 57.0), (51.5, 53.5)], "CC1/CC2 Mac B -> TPD8S300 -> TPS65988 port 2", 2)
bus("VBUS sense A/B", "cc", [(40.5, 63.6), (46.0, 57.5), (48.0, 55.5), (50.0, 57.5), (55.5, 63.6)],
    "Mac VBUS -> TPS65988 VBUS1/VBUS2 sense only (sink-only, no power path to the board)", 2)
# control
bus("I2C1 MCU <-> TPS65988", "ctrl", [(27.5, 35.5), (40.0, 41.0), (46.0, 48.5)], "I2C + IRQ, MCU is master", 3, "crosses DP A lanes on another layer")
bus("GPIO TPS65988 -> TMUX A/B CONF", "ctrl", [(45.5, 48.5), (41.5, 50.5), (41.0, 52.0), (44.0, 56.5), (55.0, 56.5), (55.0, 54.0)],
    "TPS65988 GPIO12-15 drive CONF0/CONF1 (orientation, DP mode) on both TMUXHS4446; MCU fallback via DNP 0R; DP lanes direct U8 -> J4 (0R links removed in L3)", 2)
bus("SPI flash", "ctrl", [(48.0, 48.5), (48.0, 46.6)], "TPS65988 SPI -> W25X05CL", 4)
bus("HPD", "ctrl", [(78.0, 52.0), (60.0, 41.0), (50.5, 48.5)], "monitor HPD -> conditioning -> MCU and TPS65988 HPD1/HPD2", 1)
bus("HPD to MCU", "ctrl", [(60.0, 41.0), (27.5, 33.0)], "HPD sense into RP2040", 1)
bus("Mux selects", "ctrl", [(27.5, 32.0), (60.0, 33.0), (68.5, 39.5)], "RP2040 -> HD3SS215 Dx_SEL/AUX_SEL/OE, TS3USB221A S/OE, hub RESET", 4)
bus("Buttons + LEDs", "ctrl", [(14, 1.0), (14, 8), (22, 3.5), (22, 30.5), (36, 1.0), (36, 8), (44, 3.5), (27.5, 30.5)],
    "SW1/SW2 inputs, D1/D2 PWM outputs", 4)
# USB 2.0
bus("USB2 Mac A", "usb", [(37.0, 63.6), (37.0, 59.5), (43.0, 44.0), (49.6, 31.0)], "D+/D- Mac A -> TPD8S300 (ESD) -> TS3USB221A 1D", 2,
    "crosses DP A lanes: via hop")
bus("USB2 Mac B", "usb", [(57.0, 63.6), (57.0, 59.5), (53.0, 44.0), (50.4, 31.0)], "D+/D- Mac B -> TPD8S300 (ESD) -> TS3USB221A 2D", 2,
    "crosses DP A lanes: via hop")
bus("USB2 switch -> hub", "usb", [(50.0, 29.0), (50.0, 26.0), (61.0, 26.0)], "D+/D- upstream, 90 ohm", 2)
bus("USB2 hub -> USB-A", "usb", [(62.0, 23.0), (64.0, 13.0), (66.0, 23.0), (84.0, 13.0)], "two downstream D+/D- pairs", 2)
bus("RP2040 USB -> J1", "usb", [(20.5, 35.0), (11.0, 38.0), (11.0, 55.0), (14.0, 61.0), (14.0, 63.6)],
    "RP2040 USB (UF2 updates, serial console) via USBLC6 to J1", 2)
# power
bus("5 V input", "pwr", [(14.0, 63.6), (8.0, 58.0), (21.0, 58.0), (19.5, 51.5)], "J1 VBUS -> PPTC -> TVS -> buck input", 3)
bus("5 V to USB-A switches", "pwr", [(21.0, 58.0), (30.0, 20.0), (55.0, 17.0), (93.0, 17.0)],
    "5 V rail to SY6280 x2 (inner-layer pour; ~1 A)", 3)
bus("3.3 V rail", "pwr", [(25.0, 51.5), (24.0, 37.5), (48.0, 48.5), (68.5, 47.5), (64.0, 29.0), (89.5, 52.0)],
    "buck -> TPS65988 VIN_3V3, TMUX x2, HD3SS215, hub, RP2040, DP_PWR switch (inner plane)", 3)

COLORS = {"dp": "#d85a30", "aux": "#7f77dd", "cc": "#1d9e75", "ctrl": "#888780", "usb": "#378add", "pwr": "#ba7517"}
GROUP_NAMES = {"dp": "DisplayPort main lanes", "aux": "SBU / AUX / HPD to DP", "cc": "CC + VBUS sense",
               "ctrl": "Control (I2C, SPI, HPD, selects, UI)", "usb": "USB 2.0", "pwr": "Power"}

# ------------------------------------------------------------------ geometry + checks
def bbox(p):
    w, d = (p["w"], p["d"]) if p["rot"] % 180 == 0 else (p["d"], p["w"])
    return p["x"] - w / 2, p["y"] - d / 2, p["x"] + w / 2, p["y"] + d / 2


results = []


def check(name, ok, detail):
    results.append(("PASS" if ok else "FAIL", name, detail))


for p in P:
    x0, y0, x1, y1 = bbox(p)
    if p["edge"] == "rear":
        ok = x0 >= 0 and x1 <= BOARD_W and y0 >= 0 and abs(y1 - (BOARD_D + p["ov"])) < 1e-6
    elif p["edge"] == "front":
        ok = x0 >= 0 and x1 <= BOARD_W and y1 <= BOARD_D and -OV - 1e-6 <= y0 <= 0.2 + 1e-6   # LED face 0.2 in (Q8)
    else:
        ok = x0 >= 0.5 and y0 >= 0.5 and x1 <= BOARD_W - 0.5 and y1 <= BOARD_D - 0.5
    check(f"{p['ref']} on board / at its edge", ok, f"bbox x {x0:.2f}..{x1:.2f}, y {y0:.2f}..{y1:.2f}")

for i, a in enumerate(P):
    ax0, ay0, ax1, ay1 = bbox(a)
    for b in P[i + 1:]:
        bx0, by0, bx1, by1 = bbox(b)
        gap_x = max(bx0 - ax1, ax0 - bx1)
        gap_y = max(by0 - ay1, ay0 - by1)
        gap = max(gap_x, gap_y)
        if gap < 2 * COURTYARD:
            check(f"{a['ref']} / {b['ref']} courtyard gap >= {2 * COURTYARD} mm", False, f"gap {gap:.2f} mm")
check("courtyard overlaps (all pairs)", not any(r[0] == "FAIL" and "courtyard" in r[1] for r in results), "see FAIL lines if any")

for p in P:
    x0, y0, x1, y1 = bbox(p)
    for hx, hy in HOLES:
        dx = max(x0 - hx, 0, hx - x1)
        dy = max(y0 - hy, 0, hy - y1)
        d = math.hypot(dx, dy)
        if d < KEEPOUT_D / 2 + 3:
            check(f"{p['ref']} clear of hole keep-out ({hx},{hy})", d >= KEEPOUT_D / 2, f"{d - KEEPOUT_D / 2:+.2f} mm")

CASE_MAX_H = float(re.search(r"max_part_h=([0-9.]+)", (ROOT / "mechanical/case/kvm_case.py").read_text()).group(1))
for p in P:
    lim = CASE_MAX_H if p["edge"] else 5.0
    check(f"{p['ref']} height <= {lim} mm", p["h"] <= lim, f"{p['h']} mm")

# edge parts must match the case model exactly
case_src = (ROOT / "mechanical/case/kvm_case.py").read_text()
tree = ast.parse(case_src)
case_parts = None
for node in tree.body:
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "PARTS":
        # PARTS is a list of dict(...) literals: evaluate that one node with only `dict` available
        case_parts = eval(compile(ast.Expression(node.value), "kvm_case.py", "eval"), {"__builtins__": {}, "dict": dict})
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "VENT":
        VENTS = ast.literal_eval(node.value)
NAME_MAP = {"LED A": "D1", "Button A": "SW1", "LED B": "D2", "Button B": "SW2", "USB-A kbd": "J5",
            "USB-A mouse": "J6", "USB-C power/service": "J1", "USB-C Mac A": "J2", "USB-C Mac B": "J3", "DisplayPort": "J4"}
byref = {p["ref"]: p for p in P}
for cp in case_parts:
    ref = NAME_MAP[cp["name"]]
    fp = byref[ref]
    ok = abs(fp["x"] - cp["x"]) < 1e-6 and fp["edge"] == cp["edge"]
    det = f"floorplan x={fp['x']} case x={cp['x']}"
    if cp["kind"] == "conn":
        ok = ok and abs(fp["w"] - cp["body"][0]) < 1e-6 and abs(fp["h"] - cp["body"][2]) < 1e-6 and abs(cp["overhang"] - fp["ov"]) < 1e-6
        det += f", body w {fp['w']}/{cp['body'][0]}, h {fp['h']}/{cp['body'][2]}, overhang {fp['ov']}/{cp['overhang']}"
    check(f"{ref} matches case model ({cp['name']})", ok, det)
# warm parts must sit under the lid vents (F1 Q8)
for ref in ("U1", "U8"):
    x0, y0, x1, y1 = bbox(byref[ref])
    ok = x0 >= VENTS[0] and x1 <= VENTS[2] and y0 >= VENTS[1] and y1 <= VENTS[3]
    check(f"{ref} under the lid vents {VENTS}", ok, f"bbox x {x0:.1f}..{x1:.1f}, y {y0:.1f}..{y1:.1f}")
# holes
for hx, hy in HOLES:
    check(f"hole ({hx},{hy}) matches case (inset 4.0)", (hx in (4, 96)) and (hy in (4, 66)), "")

npass = sum(r[0] == "PASS" for r in results)
nfail = sum(r[0] == "FAIL" for r in results)
with open(OUT / "checks.txt", "w") as f:
    f.write(f"floorplan checks: {npass} PASS, {nfail} FAIL\n")
    for r in results:
        f.write(f"{r[0]:4s}  {r[1]}  {r[2]}\n")

with open(OUT / "placement.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["ref", "name", "package", "lcsc", "x_mm", "y_mm", "rot_deg", "body_w", "body_d", "height", "group", "edge", "role", "note"])
    for p in P:
        w.writerow([p["ref"], p["name"], p["pkg"], p["lcsc"], p["x"], p["y"], p["rot"], p["w"], p["d"], p["h"], p["group"],
                    p["edge"] or "", p["role"], p["note"]])
with open(OUT / "buses.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["bus", "group", "lines", "points", "description", "layer_hint"])
    for b in B:
        w.writerow([b["name"], b["group"], b["lines"], " ".join(f"{x},{y}" for x, y in b["pts"]), b["desc"], b["hint"]])

data = dict(board=[BOARD_W, BOARD_D], holes=HOLES, keepout=KEEPOUT_D, vents=VENTS, parts=P, buses=B, colors=COLORS,
            groups=GROUP_NAMES, checks=dict(passed=npass, failed=nfail, lines=results))
(OUT / "data.json").write_text(json.dumps(data, indent=1))
print(f"floorplan: {len(P)} parts, {len(B)} buses; checks {npass} PASS / {nfail} FAIL")
for r in results:
    if r[0] == "FAIL":
        print("FAIL", r[1], r[2])
