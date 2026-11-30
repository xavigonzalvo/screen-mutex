#!/usr/bin/env python3
"""Gate L2 check (placement). Exit 0 = all pass.

    $PY hardware/pcb/scripts/check_placement.py [--mutate]

  P1  every netlist part is on the board, top side, courtyard inside the outline (edge parts may cross only their
      own edge, by the case-model overhang)
  P2  KiCad DRC (kicad-cli): 0 courtyard overlaps, 0 missing/malformed courtyards, 0 footprint-in-keep-out,
      0 items outside the board other than the edge parts' faces
  P3  every floorplan key part at its floorplan position/rotation, or the difference is recorded in
      out/deviations.csv with a reason (and it is exactly what place.py would produce)
  P4  edge parts: front face where the case model puts it (rear 70 + overhang, front -overhang, switch body 0.75 in,
      LED face 0.2 in), x = case x
  P5  heights: footprints with a Height property <= case max_part_h (edge) / 5.0 mm (inside)
  P6  courtyards clear of the Ø7 mounting-hole keep-outs
  P7  parts with a pin target in the schematic (place_near '<ref> pin N'): part centre within 4.0 mm of that pad
--mutate: copies the board, breaks it one way per check, re-runs, and shows each check FAILs.
"""
import csv
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boardlib as bl  # noqa: E402

import pcbnew  # noqa: E402

PIN_DIST = 4.0
# L3: parts whose IC sits inside a high-speed lane corridor (place.py CORRIDORS) are kept out of the lanes; they reach
# their pin over a short trace and the L2 GND / L5 3V3 planes. Limit per part (mm) and reason.
PIN_DIST_ALLOW = {r: (6.5, "TPD8S300 in the Mac-port lane area (L3 corridors)") for r in ("C109", "C110", "C121", "C122")}
PIN_DIST_ALLOW.update({r: (5.0, "TPD8S300 FLT pull-up, lane area (L3 corridors)") for r in ("R110", "R115")})
PIN_DIST_ALLOW["C131"] = (5.5, "TPS65988 VIN_3V3 bulk between the two lane areas (L3 corridors)")
INSIDE_MAX_H = 5.0
EDGE_REFS = {"D1": "LED A", "SW1": "Button A", "D2": "LED B", "SW2": "Button B", "J5": "USB-A kbd", "J6": "USB-A mouse",
             "J1": "USB-C power/service", "J2": "USB-C Mac A", "J3": "USB-C Mac B", "J4": "DisplayPort"}
FACE_FY = {"USB_C_24P_SHOUHAN_TYPE-C-24P-QT": 0.0, "DisplayPort_Molex_47272-0001": 0.0,
           "SW_ALPS_SKRTLAE010_SidePush": 0.0, "LED_ROHM_SML-A12_SideView_1.6x1.15mm": 0.0,
           "USB_A_AF90_WJDG_RightAngle_THT": 7.1}


def drc(board_file):
    out = tempfile.mktemp(suffix=".json")
    subprocess.run([bl.KICAD_CLI, "pcb", "drc", "--format", "json", "--severity-all", "--units", "mm", "-o", out,
                    board_file], check=False, capture_output=True)
    with open(out) as fh:
        return json.load(fh)


def run(board_file):
    res = []

    def add(code, ok, msg):
        res.append((code, bool(ok), msg))

    board = pcbnew.LoadBoard(board_file)
    FP = {fp.GetReference(): fp for fp in board.GetFootprints()}
    parts = bl.parts()
    floor = bl.floorplan()
    P, CPARTS = bl.case_model()
    CASE = {c["name"]: c for c in CPARTS}
    holes = [(P["hole_inset"], P["hole_inset"]), (P["board_w"] - P["hole_inset"], P["hole_inset"]),
             (P["hole_inset"], P["board_d"] - P["hole_inset"]), (P["board_w"] - P["hole_inset"], P["board_d"] - P["hole_inset"])]

    # P1
    missing = [r for r in parts if r not in FP]
    add("P1", not missing, f"all {len(parts)} netlist parts on the board (missing {missing or '-'})")
    bottom = [r for r in parts if r in FP and FP[r].IsFlipped()]
    add("P1", not bottom, f"all parts on the top side (bottom: {bottom or '-'})")
    outside = []
    for r in parts:
        if r not in FP:
            continue
        bb = bl.courtyard_bbox(FP[r])
        if not bb:
            outside.append(r + "(no courtyard)"); continue
        x0, y0, x1, y1 = bb
        if r in EDGE_REFS:
            c = CASE[EDGE_REFS[r]]
            if c["edge"] == "rear":
                y1 = min(y1, P["board_d"])
            else:
                y0 = max(y0, 0.0)
        if x0 < 0 or y0 < 0 or x1 > P["board_w"] or y1 > P["board_d"]:
            outside.append(r)
    add("P1", not outside, f"courtyards inside the board outline (edge parts: except their own edge): {outside or 'all'}")

    # P2
    rep = drc(board_file)
    viol = rep.get("violations", [])
    by = {}
    for v in viol:
        by.setdefault(v["type"], []).append(v)
    for t in ("courtyards_overlap", "missing_courtyard", "malformed_courtyard", "items_not_allowed"):
        items = by.get(t, [])
        det = "; ".join(" / ".join(i.get("description", "") for i in v.get("items", []))[:90] for v in items[:4])
        add("P2", not items, f"DRC {t}: {len(items)} {det}")
    edge_ok = {"J1", "J2", "J3", "J4", "J5", "J6", "SW1", "SW2", "D1", "D2"}
    cu_edge = by.get("copper_edge_clearance", [])
    add("P2", not cu_edge, f"DRC copper_edge_clearance: {len(cu_edge)} " + "; ".join(
        " / ".join(i.get("description", "")[:40] for i in v.get("items", [])) for v in cu_edge[:3]))
    for t in ("hole_clearance", "annular_width"):
        add("P2", not by.get(t), f"DRC {t} (footprint land patterns): {len(by.get(t, []))}")
    oob = []
    for v in by.get("silk_edge_clearance", []):
        refs = set(re.findall(r"\b([A-Z]+\d+)\b", " ".join(i.get("description", "") for i in v.get("items", []))))
        if not refs or not refs <= edge_ok:
            oob.append(v)
    add("P2", not oob, f"DRC silk-to-edge only at the edge connectors' faces ({len(oob)} other)")
    add("P2", True, "DRC summary (info): " + ", ".join(f"{k} {len(v)}" for k, v in sorted(by.items())))

    # P3
    with open(os.path.join(bl.OUT, "deviations.csv"), newline="") as fh:
        dev = {r["ref"]: r for r in csv.DictReader(fh)}
    alias = {"TP2": "J7"}
    for fref, row in floor.items():
        if fref in ("R1", "TP1"):
            continue
        ref = alias.get(fref, fref)
        if ref not in FP:
            add("P3", False, f"{fref}: floorplan part missing"); continue
        x, y = bl.to_board(FP[ref].GetPosition())
        rot = FP[ref].GetOrientationDegrees() % 360
        fx, fy, frot = float(row["x_mm"]), float(row["y_mm"]), float(row["rot_deg"]) % 360
        at_floor = abs(x - fx) < 0.01 and abs(y - fy) < 0.01 and abs((rot - frot + 180) % 360 - 180) < 0.01
        d = dev.get(ref)
        at_dev = d is not None and abs(x - float(d["x_mm"])) < 0.01 and abs(y - float(d["y_mm"])) < 0.01 and \
            abs((rot - float(d["rot"]) % 360 + 180) % 360 - 180) < 0.01 and d["reason"].strip()
        add("P3", at_floor or at_dev, f"{ref}: at ({x:.2f}, {y:.2f}) rot {rot:.0f}; floorplan ({fx}, {fy}) rot {frot:.0f}"
            + (f"; recorded deviation: {d['reason'][:70]}" if (d and not at_floor) else ""))

    # P4
    for ref, cname in EDGE_REFS.items():
        c = CASE[cname]
        fp = FP[ref]
        x, y = bl.to_board(fp.GetPosition())
        n = str(fp.GetFPID().GetLibItemName())
        fyl = FACE_FY.get(n)
        if fyl is None:   # stock connector: front face = max y of its F.Fab outline in the library (unrotated)
            lib = bl.load_footprint(str(fp.GetFPID().GetLibNickname()) + ":" + n)
            fyl = max(pcbnew.ToMM(pt.y - lib.GetPosition().y) for g in lib.GraphicalItems()
                      if g.GetLayer() == pcbnew.F_Fab and g.GetClass() == "PCB_SHAPE" for pt in (g.GetStart(), g.GetEnd()))
        rot = fp.GetOrientationDegrees() % 360
        face = y + fyl if abs(rot - 180) < 1 else y - fyl
        if c["edge"] == "rear":
            want, wrot = P["board_d"] + c["overhang"], 180
        elif c["kind"] == "button":
            want, wrot = P["act_len"] - P["act_tip_overhang"], 0
        elif c["kind"] == "led":
            want, wrot = P["led_face_y"], 0
        else:
            want, wrot = -c["overhang"], 0
        ok = abs(face - want) < 0.01 and abs(x - c["x"]) < 0.01 and abs(rot - wrot) < 0.5
        add("P4", ok, f"{ref} ({cname}): face y {face:.3f} (case {want:.3f}), x {x:.2f} (case {c['x']}), rot {rot:.0f} (want {wrot})")

    # P5
    for ref, fp in FP.items():
        h = bl.height_of(fp)
        if h is None:
            continue
        lim = P["max_part_h"] if ref in EDGE_REFS else INSIDE_MAX_H
        add("P5", h <= lim + 1e-6, f"{ref}: height {h} <= {lim}")

    # P6
    bad = []
    for ref in parts:
        if ref not in FP:
            continue
        bb = bl.courtyard_bbox(FP[ref])
        if bb is None:          # no top courtyard (flipped part): P1 reports it
            continue
        for hx, hy in holes:
            dx = max(bb[0] - hx, 0, hx - bb[2]); dy = max(bb[1] - hy, 0, hy - bb[3])
            if math.hypot(dx, dy) < P["keepout_d"] / 2 - 1e-6:
                bad.append(f"{ref}@({hx},{hy})")
    add("P6", not bad, f"courtyards clear of the Ø{P['keepout_d']} hole keep-outs: {bad or 'all'}")

    # P7
    nfar = 0
    with open(os.path.join(bl.OUT, "placement_l2.csv"), newline="") as fh:
        fixed = {r["ref"] for r in csv.DictReader(fh) if r["kind"] == "fixed"}
    for ref, r in parts.items():
        if ref in fixed:          # parts fixed in a high-speed lane (place.py FIXED): judged by the routing checks
            continue
        pn = (r.get("place_near") or "").split()
        if len(pn) >= 3 and pn[1] in ("pin", "pins") and pn[0] in FP and ref in FP:
            pins = pn[2].split("/")
            pads = [p for p in FP[pn[0]].Pads() if p.GetNumber() in pins]
            if not pads:
                continue
            cx, cy = bl.to_board(FP[ref].GetPosition())
            d = min(math.hypot(cx - bl.to_board(p.GetPosition())[0], cy - bl.to_board(p.GetPosition())[1]) for p in pads)
            lim, why = PIN_DIST_ALLOW.get(ref, (PIN_DIST, ""))
            if d > lim:
                nfar += 1
            add("P7", d <= lim, f"{ref} ({r['role'][:40]}): {d:.2f} mm from {pn[0]} pin {pn[2]}" + (f" (limit {lim}: {why})" if why else ""))
    return res


def report(res, path=None):
    nf = sum(not ok for _, ok, _ in res)
    lines = [("PASS " if ok else "FAIL ") + c + "  " + m for c, ok, m in res]
    lines.append(f"check_placement: {len(res) - nf} pass, {nf} fail")
    if path:
        with open(path, "w") as fh:
            fh.write("\n".join(lines) + "\n")
    return nf, lines


MUTATIONS = [("P1", "delete R101"), ("P1", "flip C103"), ("P2", "U17 onto R105"), ("P3", "move U1 0.5 east"),
             ("P4", "move J2 0.3 into the board"), ("P6", "C110 into hole H1 keep-out"), ("P7", "move a decoupling cap 6 mm")]


def apply_mutation(i, out_file):
    b = pcbnew.LoadBoard(bl.BOARD_FILE)
    FP = {f.GetReference(): f for f in b.GetFootprints()}
    caps = [r for r, row in bl.parts().items() if " pin" in (row.get("place_near") or "")]
    if i == 0:
        b.Remove(FP["R101"])
    elif i == 1:
        FP["C103"].Flip(FP["C103"].GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    elif i == 2:
        FP["R105"].SetPosition(FP["U17"].GetPosition())
    elif i == 3:
        p = FP["U1"].GetPosition(); FP["U1"].SetPosition(pcbnew.VECTOR2I(p.x + pcbnew.FromMM(0.5), p.y))
    elif i == 4:
        p = FP["J2"].GetPosition(); FP["J2"].SetPosition(pcbnew.VECTOR2I(p.x, p.y + pcbnew.FromMM(0.3)))
    elif i == 5:
        FP["C110"].SetPosition(bl.to_page(6.0, 6.0))
    elif i == 6:
        p = FP[caps[0]].GetPosition(); FP[caps[0]].SetPosition(pcbnew.VECTOR2I(p.x + pcbnew.FromMM(6.0), p.y))
    pcbnew.SaveBoard(out_file, b)
    shutil.copy(bl.PRO_FILE, out_file.replace(".kicad_pcb", ".kicad_pro"))
    shutil.copy(bl.PRO_FILE.replace(".kicad_pro", ".kicad_dru"), out_file.replace(".kicad_pcb", ".kicad_dru"))


def mutate():
    """each mutation in a fresh process (pcbnew does not reload a second board cleanly in one process)"""
    ok_all = True
    for i, (code, what) in enumerate(MUTATIONS):
        d = tempfile.mkdtemp()
        f = os.path.join(d, "m.kicad_pcb")
        subprocess.run([sys.executable, os.path.abspath(__file__), "--apply", str(i), f], capture_output=True)
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--board", f], capture_output=True, text=True)
        hit = any(l.startswith("FAIL " + code) for l in r.stdout.splitlines())
        ok_all &= hit
        print(f"mutation {code} ({what}): {'detected (FAIL as expected)' if hit else 'NOT DETECTED'}")
    return ok_all


if __name__ == "__main__":
    if "--apply" in sys.argv:
        i = sys.argv.index("--apply"); apply_mutation(int(sys.argv[i + 1]), sys.argv[i + 2]); sys.exit(0)
    if "--board" in sys.argv:
        res = run(sys.argv[sys.argv.index("--board") + 1])
        print("\n".join(report(res)[1])); sys.exit(0)
    res = run(bl.BOARD_FILE)
    nf, lines = report(res, os.path.join(bl.OUT, "check_placement.txt"))
    for l in lines:
        if l.startswith("FAIL") or l.startswith("check_"):
            print(l)
    ok_mut = mutate() if "--mutate" in sys.argv else True
    sys.exit(1 if nf or not ok_mut else 0)
