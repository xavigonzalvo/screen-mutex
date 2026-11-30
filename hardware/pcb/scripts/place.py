#!/usr/bin/env python3
"""Layout phase L2, step 2: place every part of hardware/pcb/screen-mutex-reva.kicad_pcb (run build_board.py first).

    $PY hardware/pcb/scripts/place.py          # writes the board + out/placement_l2.csv

How positions are decided:
  * KEY parts (in the approved floorplan, hardware/floorplan/out/placement.csv) go to their floorplan centre and
    rotation. Edge parts are placed so their front face sits where the case model puts it (rear: 70 + overhang,
    front: -overhang; switches: body 0.75 inside the edge; LEDs: emitting face on the edge). Rotation overrides are
    listed in ROT with the reason; every difference from the floorplan is written to out/deviations.csv.
  * All other parts: a target point = the pad(s) named in the schematic's place_near field, else the pads of the
    already-placed parts they share a small net with (<= 12 nodes, not GND), else the centre of their block's key
    parts. legalize() then searches the nearest free spot (spiral, 0.1 mm steps): courtyard inside the board
    (0.3 mm from the edge), clear of other courtyards (0.05 mm), clear of the Ø7 mounting-hole keep-outs.
"""
import csv
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boardlib as bl  # noqa: E402

import pcbnew  # noqa: E402

GAP = 0.05
EDGE_CLEAR = 0.3

# floorplan ref -> board ref (floorplan group markers R1/TP1 are not parts)
FLOOR_ALIAS = {"TP2": "J7"}
SKIP_FLOOR = {"R1", "TP1"}
# KiCad rotation where it differs from the floorplan rot_deg (reason)
ROT = {
    "U6": (90, "RET0040A is 3 x 6 with the long sides = pins 1-14 / 21-34: +90 turns the connector side (21-34) to the "
               "rear and the DP side (1-14) to the front, CONF/DP0 west, AUX east = floorplan sides"),
    "U7": (90, "as U6"),
    "U4": (270, "TPD8S300 rot 0 has the connector side (C_CC/C_SBU, pins 1-5) west: -90 puts it north toward J2 and the "
               "system side (CC/SBU 11-15) south, as the floorplan sides (L2 verifier)"),
    "U5": (270, "as U4"),
    "U11": (90, "USB2512B rot 0 has upstream (30/31) and XTAL (32/33) north and downstream (1-4) west: +90 turns upstream "
                "west toward U10 and downstream south toward J5/J6, as the floorplan sides (L2 verifier)"),
    "D3": (270, "lane-1 ESD turned 270: its P/N order then matches J2's TX1/RX1 pins (P east); the unavoidable lane-1 "
                "P/N swap is made between the ESD and the TMUX (L3)"),
    "D5": (270, "as D3, Mac B"),
    "D4": (90, "flow-through USON-10: pin pairs 1/10, 2/9, 4/7, 5/6 face each other, so the lanes run straight "
               "through north-south with the long side east-west"),
    "D6": (90, "as D4"),
    "J7": (90, "1x8 header: pins run east from pin 1 (floorplan draws the header 20.3 x 2.5 east-west)"),
}
# KEY-part positions that differ from the floorplan (board mm), with the reason (found when placing real footprints)
# L3: high-speed lane corridors (board mm x0, y0, x1, y1) where the legalizer may not put free parts (decoupling caps
# go to the package corners/ends instead; the L2/L4 GND and L5 power planes feed them)
CORRIDORS = {
    "Mac A front end (TMUX north side to J2)": (32.5, 54.7, 43.5, 62.6),
    "Mac B front end (TMUX north side to J3)": (52.5, 54.7, 63.5, 62.6),
    "U6 DP side": (34.5, 49.3, 41.5, 51.3), "U7 DP side": (54.5, 49.3, 61.5, 51.3),
    "U6 west end (ML0)": (33.0, 51.3, 34.8, 54.7), "U6 east end (AUX)": (41.2, 51.3, 43.0, 54.7),
    "U7 west end (ML0)": (53.0, 51.3, 54.8, 54.7), "U7 east end (AUX)": (61.2, 51.3, 63.0, 54.7),
    "U8 port C (east)": (72.7, 39.0, 75.5, 48.0), "U8 port A (south)": (64.3, 36.8, 72.7, 39.3),
    "U8 port B (west)": (61.8, 39.3, 64.3, 47.7), "U8 AUX/HPD (north)": (64.3, 47.7, 72.7, 49.5),
    "DP out channel west of J4": (68.0, 48.0, 74.2, 56.0),
}
# L3: parts fixed in a lane (board x, y, rot, reason)
FIXED = {
    "C142": (70.0, 50.5, 90, "AUX+ AC cap in the AUX lane (AUX runs north on the west side of the DP channel, P east)"),
    "C143": (69.0, 50.5, 90, "AUX- AC cap, next to C142"),
}
POS = {
    "U16": (14.0, 60.0, "real J1 (HRO) courtyard reaches y 62.1; USBLC6 moved 1.0 mm toward the board centre"),
    "U15": (21.0, 40.0, "RP2040 QSPI pins 51-56 are on the rear side (y 37.4): flash moved behind U14, west of the IOVDD/USB_VDD caps "
                        "(the floorplan had it in front, a ~10 mm detour)"),
    "Y1": (23.6, 28.0, "12 MHz crystal next to XIN/XOUT (pins 20/21 at y 30.6): 2.6 mm instead of 7.3 mm "
                       "(RP2040 hardware design guide: crystal close to the pins)"),
    "D3": (42.1, 60.8, "lane-1 ESD (CTX1/CRX1) on the east side, where J2's TX1/RX1 pins and U6's lane-1 pins are; "
                       "east-west so each lane runs straight through a pad pair (L2 verifier: lanes crossed with the "
                       "floorplan sides); 0.5 mm further out to clear the TPD8S300"),
    "D4": (33.9, 60.8, "lane-2 ESD (CTX2/CRX2) on the west side, same reason as D3"),
    "D5": (62.1, 60.8, "as D3, Mac B"),
    "D6": (53.9, 60.8, "as D4, Mac B"),
}
# local y of the front (mating / actuator / emitting) face in the footprint, +y pointing out of the board
FACE_FY = {"USB_C_24P_SHOUHAN_TYPE-C-24P-QT": 0.0, "DisplayPort_Molex_47272-0001": 0.0,
           "SW_ALPS_SKRTLAE010_SidePush": 0.0, "LED_ROHM_SML-A12_SideView_1.6x1.15mm": 0.0,
           "USB_A_AF90_WJDG_RightAngle_THT": 7.1}
CASE_NAME = {"D1": "LED A", "SW1": "Button A", "D2": "LED B", "SW2": "Button B", "J5": "USB-A kbd",
             "J6": "USB-A mouse", "J1": "USB-C power/service", "J2": "USB-C Mac A", "J3": "USB-C Mac B",
             "J4": "DisplayPort"}

board = pcbnew.LoadBoard(bl.BOARD_FILE)
FP = {fp.GetReference(): fp for fp in board.GetFootprints()}
PARTS = bl.parts()
FLOOR = bl.floorplan()
CASEP, CASEPARTS = bl.case_model()
CASE = {c["name"]: c for c in CASEPARTS}
HOLES = [(CASEP["hole_inset"], CASEP["hole_inset"]), (CASEP["board_w"] - CASEP["hole_inset"], CASEP["hole_inset"]),
         (CASEP["hole_inset"], CASEP["board_d"] - CASEP["hole_inset"]),
         (CASEP["board_w"] - CASEP["hole_inset"], CASEP["board_d"] - CASEP["hole_inset"])]
_, NETS = bl.read_netlist()
NETNODES = {name: nodes for _c, name, nodes in NETS}
REFNETS = {}
for name, nodes in NETNODES.items():
    for r, p in nodes:
        REFNETS.setdefault(r, set()).add(name)
PLACED = {}   # ref -> courtyard bbox (board mm)
INFO = {}     # ref -> dict(kind, target, note)


def fp_name(ref):
    return FP[ref].GetFPID().GetLibItemName().wx_str() if hasattr(FP[ref].GetFPID().GetLibItemName(), "wx_str") \
        else str(FP[ref].GetFPID().GetLibItemName())


def face_fy(ref):
    n = fp_name(ref)
    if n in FACE_FY:
        return FACE_FY[n]
    # stock connector: front = the F.Fab outline's max y at rotation 0
    ys = []
    for g in FP[ref].GraphicalItems():
        if g.GetLayer() == pcbnew.F_Fab and g.GetClass() in ("PCB_SHAPE", "FP_SHAPE"):
            for pt in (g.GetStart(), g.GetEnd()):
                ys.append(pcbnew.ToMM(pt.y - FP[ref].GetPosition().y))
    return max(ys)


def place(ref, x, y, rot):
    fp = FP[ref]
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(bl.to_page(x, y))
    bb = bl.courtyard_bbox(fp)
    if bb:
        PLACED[ref] = bb
    return fp


def overlaps(bb, skip=None):
    for r, o in PLACED.items():
        if r == skip:
            continue
        if bb[0] < o[2] + GAP and bb[2] > o[0] - GAP and bb[1] < o[3] + GAP and bb[3] > o[1] - GAP:
            return r
    return None


def in_corridor(bb):
    for x0, y0, x1, y1 in CORRIDORS.values():
        if bb[0] < x1 and bb[2] > x0 and bb[1] < y1 and bb[3] > y0:
            return True
    return False


def in_board(bb):
    return bb[0] >= EDGE_CLEAR and bb[1] >= EDGE_CLEAR and bb[2] <= bl.BOARD_W - EDGE_CLEAR and bb[3] <= bl.BOARD_D - EDGE_CLEAR


def clear_of_holes(bb):
    for hx, hy in HOLES:
        dx = max(bb[0] - hx, 0, hx - bb[2]); dy = max(bb[1] - hy, 0, hy - bb[3])
        if math.hypot(dx, dy) < CASEP["keepout_d"] / 2 + 0.05:
            return False
    return True


_BBOFF = {}   # (ref, rot) -> courtyard bbox relative to the footprint position (computed once)


def _bboff(ref, rot):
    k = (ref, rot)
    if k not in _BBOFF:
        place(ref, 0.0, 0.0, rot)
        bb = PLACED.pop(ref)
        _BBOFF[k] = bb
    return _BBOFF[k]


def legalize(ref, x, y, rots=(0, 90, 180, 270), radius=20.0, step=0.1):
    """Spiral search; the courtyard is moved arithmetically (offsets cached per rotation), the footprint is placed
    once at the result (same result as placing it at every candidate, much faster)."""
    PLACED.pop(ref, None)
    offs = {rot: _bboff(ref, rot) for rot in rots}
    r = 0.0
    while r <= radius + 1e-9:
        n = max(1, int(round(2 * math.pi * r / step))) if r > 0 else 1
        for i in range(n):
            a = 2 * math.pi * i / n
            cx, cy = x + r * math.cos(a), y + r * math.sin(a)
            for rot in rots:
                o = offs[rot]
                bb = (o[0] + cx, o[1] + cy, o[2] + cx, o[3] + cy)
                if in_board(bb) and clear_of_holes(bb) and not overlaps(bb, ref) and not in_corridor(bb):
                    place(ref, cx, cy, rot)
                    return cx, cy, rot, r
        r += step
    raise RuntimeError("no free spot for %s near (%.1f, %.1f)" % (ref, x, y))


def padxy(ref, num):
    out = [bl.to_board(p.GetPosition()) for p in FP[ref].Pads() if p.GetNumber() == str(num)]
    if not out:
        raise KeyError("%s.%s" % (ref, num))
    return out


def centre(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


# ------------------------------------------------------------------------------------------------ key parts
dev_rows = []
for fref, row in FLOOR.items():
    if fref in SKIP_FLOOR:
        continue
    ref = FLOOR_ALIAS.get(fref, fref)
    if ref not in FP:
        continue
    fx, fy, frot = float(row["x_mm"]), float(row["y_mm"]), float(row["rot_deg"])
    rot, why = ROT.get(ref, (frot, ""))
    x, y = fx, fy
    note = why
    if ref in CASE_NAME:
        c = CASE[CASE_NAME[ref]]
        fyl = face_fy(ref)
        if c["edge"] == "rear":
            rot = 180
            y = CASEP["board_d"] + c.get("overhang", 0.0) - fyl
        elif c["kind"] == "button":
            rot = 0
            y = (CASEP["act_len"] - CASEP["act_tip_overhang"]) + fyl
        elif c["kind"] == "led":
            rot = 0
            y = CASEP["led_face_y"] + fyl
        else:
            rot = 0
            y = -c.get("overhang", 0.0) + fyl
        note = "edge part: front face at the case-model position (footprint origin = face%s)" % (
            "" if fyl == 0 else ", face %.2f from origin" % fyl)
    if ref in POS:
        x, y, note = POS[ref][0], POS[ref][1], POS[ref][2]
    if ref == "Y2":   # west of U11's XTALIN/XTALOUT after U11's +90 turn
        px = [bl.to_board(q.GetPosition()) for q in FP["U11"].Pads() if q.GetNumber() in ("32", "33")]
        x, y = round(sum(a for a, b in px) / 2 - 3.6, 2), round(sum(b for a, b in px) / 2 - 0.25, 2)
        note = "24 MHz crystal 3.6 mm west of USB2512B XTALIN/XTALOUT (pins 33/32) after U11's +90 turn (was 7.3 mm)"
    if ref == "J7":   # pin 1 at the west end of the floorplan's header rectangle
        x = fx - 7 * 2.54 / 2
    place(ref, x, y, rot)
    FP[ref].SetLocked(True)
    INFO[ref] = dict(kind="key", target=(fx, fy), note=note)
    if abs(x - fx) > 1e-6 or abs(y - fy) > 1e-6 or (rot - frot) % 360:
        dev_rows.append([ref, fx, fy, frot, round(x, 3), round(y, 3), rot, note])

dev_rows += [["TP1", "", "", "", "", "", "", "floorplan group marker (SWD pads): the schematic has separate test pads (SWCLK/SWDIO/RUN etc.), placed next to their nets"],
             ["TP2", "", "", "", "", "", "", "floorplan name of the Pico debug header = J7 in the schematic (row above)"],
             ["R1", "", "", "", "", "", "", "floorplan group marker (AUX caps, bias, HPD parts): the individual parts are placed next to J4/U8 by the legalizer"]]

for ref, (x, y, rot, why) in FIXED.items():
    if ref in FP:
        place(ref, x, y, rot)
        FP[ref].SetLocked(True)
        INFO[ref] = dict(kind="fixed", target=(x, y), note="fixed (L3 lane): " + why, how="fixed")

# ------------------------------------------------------------------------------------------------ the rest
BLOCK_KEYS = {}
for ref, info in INFO.items():
    blk = PARTS.get(ref, {}).get("block")
    if blk:
        BLOCK_KEYS.setdefault(blk, []).append(INFO[ref]["target"])
BIG = {"GND"}


def target_of(ref):
    p = PARTS[ref]
    pn = (p.get("place_near") or "").strip()
    if pn:
        toks = pn.replace(",", " ").split()
        r2 = toks[0]
        if r2 in FP and r2 in INFO:
            pins = []
            rest = toks[1:]
            if rest and rest[0] in ("pin", "pins") and len(rest) > 1:
                pins = rest[1].split("/")
            elif rest and re.fullmatch(r"[A-Z]?\d+", rest[0]):
                pins = [rest[0]]
            try:
                if pins:
                    return centre([q for pn_ in pins for q in padxy(r2, pn_)]), "pin " + pn
            except KeyError:
                pass
            shared = REFNETS.get(ref, set()) & REFNETS.get(r2, set()) - BIG
            pts = [bl.to_board(pd.GetPosition()) for pd in FP[r2].Pads() if pd.GetNetname() in shared]
            if pts:
                return centre(pts), "nets shared with " + r2
            return bl.to_board(FP[r2].GetPosition()), "ref " + r2
    pts = []
    for net in REFNETS.get(ref, set()) - BIG:
        nodes = NETNODES[net]
        if len(nodes) > 12:
            continue
        for r2, pin in nodes:
            if r2 != ref and r2 in INFO:
                pts += padxy(r2, pin)
    if pts:
        # pull-ups, straps, series parts: sit at the end with the fewest pins (the strap / leaf side), not halfway
        ends = {}
        for net in REFNETS.get(ref, set()) - BIG:
            if len(NETNODES[net]) <= 12:
                for r2, pin in NETNODES[net]:
                    if r2 != ref and r2 in INFO and not r2.startswith("TP"):
                        ends.setdefault(r2, []).extend(padxy(r2, pin))
        if len(ends) > 1:
            leaf = min(ends, key=lambda r2: (len(list(FP[r2].Pads())), r2))
            return centre(ends[leaf]), "small nets (leaf " + leaf + ")"
        return centre(pts), "small nets"
    blk = PARTS[ref]["block"]
    return centre(BLOCK_KEYS.get(blk, [(50, 35)])), "block " + blk


rest = [r for r in FP if r in PARTS and r not in INFO]
# order: explicit pin targets first (decoupling), then other place_near, then by net size
def prio(ref):
    pn = PARTS[ref].get("place_near") or ""
    return (0 if " pin" in pn or re.search(r"\s[A-Z]?\d+$", pn) else 1 if pn else 2,
            min([len(NETNODES[n]) for n in REFNETS.get(ref, ()) if n not in BIG] or [99]), ref)


rest.sort(key=prio)
for _pass in range(2):           # second pass: parts whose target came from 'small nets' / 'block' get re-targeted
    for ref in rest:
        if _pass == 1 and INFO[ref]["how"] in ("pin", "nets"):
            continue
        (tx, ty), how = target_of(ref)
        x, y, rot, dist = legalize(ref, tx, ty)
        INFO[ref] = dict(kind="free", target=(tx, ty), how=how.split()[0], note=how, dist=dist)
for ref in rest:
    INFO[ref]["kind"] = "free"

# mechanical parts (holes, fiducials) are already at their spots: add their courtyards for the record
for ref, fp in FP.items():
    if ref not in PARTS and ref not in PLACED:
        bb = bl.courtyard_bbox(fp)
        if bb:
            PLACED[ref] = bb

# reference text that hangs over the board edge goes onto the part (silk is tidied after routing)
for ref, fp in FP.items():
    t = fp.Reference()
    b = t.GetBoundingBox()
    (x0, y1), (x1, y0) = bl.to_board(b.GetOrigin()), bl.to_board(b.GetEnd())
    if t.IsVisible() and (x0 < 0.2 or y0 < 0.2 or x1 > bl.BOARD_W - 0.2 or y1 > bl.BOARD_D - 0.2) and ref in PARTS \
            and ref not in CASE_NAME:
        fx, fy = bl.to_board(fp.GetPosition())
        dx, dy = (50 - fx), (35 - fy)
        n = math.hypot(dx, dy) or 1.0
        for k in range(0, 40):            # walk toward the board centre in 0.1 mm steps until the text is inside
            t.SetPosition(bl.to_page(fx + dx / n * 0.1 * k, fy + dy / n * 0.1 * k))
            b = t.GetBoundingBox()
            (x0, y1), (x1, y0) = bl.to_board(b.GetOrigin()), bl.to_board(b.GetEnd())
            if x0 >= 0.3 and y0 >= 0.3 and x1 <= bl.BOARD_W - 0.3 and y1 <= bl.BOARD_D - 0.3:
                break
pcbnew.SaveBoard(bl.BOARD_FILE, board)
os.makedirs(bl.OUT, exist_ok=True)
with open(os.path.join(bl.OUT, "placement_l2.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["ref", "value", "block", "kind", "x_mm", "y_mm", "rot", "target_x", "target_y", "moved_mm", "how"])
    for ref in sorted(INFO, key=lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0))):
        fp = FP[ref]
        x, y = bl.to_board(fp.GetPosition())
        i = INFO[ref]
        w.writerow([ref, PARTS[ref]["value"], PARTS[ref]["block"], i["kind"], round(x, 3), round(y, 3),
                    round(fp.GetOrientationDegrees(), 1), round(i["target"][0], 3), round(i["target"][1], 3),
                    round(i.get("dist", 0.0), 2), i["note"]])
with open(os.path.join(bl.OUT, "deviations.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["ref", "floor_x", "floor_y", "floor_rot", "x_mm", "y_mm", "rot", "reason"])
    w.writerows(dev_rows)
far = sorted(((INFO[r].get("dist", 0), r) for r in rest), reverse=True)[:8]
print("placed %d key + %d other parts; %d floorplan deviations; largest moves from target: %s"
      % (sum(i["kind"] == "key" for i in INFO.values()), len(rest), len(dev_rows),
         ", ".join("%s %.1f" % (r, d) for d, r in far)))
