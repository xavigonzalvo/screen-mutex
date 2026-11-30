#!/usr/bin/env python3
"""Layout phase L2, step 1: build hardware/pcb/screen-mutex-reva.kicad_pcb from the netlist (parts unplaced).

    PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
    $PY hardware/pcb/scripts/build_board.py      # then place.py, then check_placement.py

  * parses schematic/out/board.net with our own s-expression parser;
  * loads each footprint (KiCad stock library or hardware/footprints/board.pretty), sets reference, value and the
    LCSC / MPN / Block fields; DNP parts are marked DNP + excluded from BOM/CPL, test pads excluded from BOM/CPL;
  * creates every net and assigns every netlist pad (fails if a netlist pad is missing from its footprint);
  * 6 copper layers, JLC06161H-3313 stackup and impedance net classes (stackup.py, L3), JLC 6-layer minimum rules;
  * Edge.Cuts = the case model's PCB (100 x 70, R 2.0 corners, read from mechanical/case/kvm_case.py);
  * 4 x M3 NPTH (MountingHole_3.2mm_M3) at the case holes + Ø7 copper/part keep-out rule areas;
  * 3 fiducials (Fiducial_1mm_Mask2mm) for JLC assembly;
  * aux/grid origin at the board's front-left corner (board (0, 0)).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boardlib as bl  # noqa: E402
import stackup as su  # noqa: E402

import pcbnew  # noqa: E402

MM = pcbnew.FromMM

# JLC 6-layer capabilities (jlcpcb.com/capabilities): track/space 0.09/0.09 (3.5 mil) on 6 layers, via 0.15 drill /
# 0.25 pad allowed but we keep 0.2/0.4 as the default class, hole-to-hole 0.5 (different nets), copper-to-edge 0.3.
RULES = dict(min_clearance=0.10, min_track_width=0.10, min_via_diameter=0.40, min_via_annular_width=0.10,
             min_through_hole_diameter=0.20, min_hole_to_hole=0.25, min_copper_edge_clearance=0.30)
FIELDS = ("LCSC", "MPN", "Block")
# Custom DRC rules: only for land patterns taken 1:1 from a manufacturer drawing (each rule names its source)
DRU = """(version 1)

# SHOU HAN TYPE-C 24P QT datasheet p6 layout (J2, J3): plastic posts 0.17 mm from the shell slots and B12, and the
# L-shaped rear shell slot drawn as two overlapping slots (KiCad reports annular 0 where the drills overlap).
(rule "USB-C 24P datasheet land pattern: hole clearance"
  (condition "(A.memberOfFootprint('J2') && B.memberOfFootprint('J2')) || (A.memberOfFootprint('J3') && B.memberOfFootprint('J3'))")
  (constraint hole_clearance (min 0.15mm)))
(rule "USB-C 24P L-shaped shell slots"
  (condition "A.Type == 'Pad' && A.Pad_Type == 'Through-hole' && (A.memberOfFootprint('J2') || A.memberOfFootprint('J3'))")
  (constraint annular_width (min 0mm)))
"""
FIDUCIALS = [("FID1", 2.0, 9.5), ("FID2", 98.0, 9.5), ("FID3", 2.0, 60.5)]


def seg(board, layer, x0, y0, x1, y1, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(bl.to_page(x0, y0)); s.SetEnd(bl.to_page(x1, y1))
    s.SetLayer(layer); s.SetWidth(MM(w))
    board.Add(s)


def arc(board, layer, cx, cy, sx, sy, ex, ey, w=0.1):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    mx = cx + math.cos(math.atan2((sy + ey) / 2 - cy, (sx + ex) / 2 - cx)) * math.hypot(sx - cx, sy - cy)
    my = cy + math.sin(math.atan2((sy + ey) / 2 - cy, (sx + ex) / 2 - cx)) * math.hypot(sx - cx, sy - cy)
    s.SetArcGeometry(bl.to_page(sx, sy), bl.to_page(mx, my), bl.to_page(ex, ey))
    s.SetLayer(layer); s.SetWidth(MM(w))
    board.Add(s)


def text(board, layer, s, x, y, size=1.0, thick=0.15):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetPosition(bl.to_page(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(thick))
    board.Add(t)


def outline(board, w, d, r):
    L = pcbnew.Edge_Cuts
    seg(board, L, r, 0, w - r, 0); seg(board, L, w, r, w, d - r)
    seg(board, L, w - r, d, r, d); seg(board, L, 0, d - r, 0, r)
    arc(board, L, w - r, r, w - r, 0, w, r)
    arc(board, L, w - r, d - r, w, d - r, w - r, d)
    arc(board, L, r, d - r, r, d, 0, d - r)
    arc(board, L, r, r, 0, r, r, 0)


def keepout_circle(board, cx, cy, r, name):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True); z.SetZoneName(name)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)   # the hole itself is a footprint; parts: check P6
    ls = pcbnew.LSET()
    for lyr in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu):
        ls.AddLayer(lyr)
    z.SetLayerSet(ls)
    o = z.Outline(); o.NewOutline()
    for i in range(48):
        a = 2 * math.pi * i / 48
        p = bl.to_page(cx + r * math.cos(a), cy + r * math.sin(a))
        o.Append(p.x, p.y)
    board.Add(z)


def mech(board, ref, fpid, x, y, value):
    fp = bl.load_footprint(fpid)
    fp.SetReference(ref); fp.SetValue(value)
    fp.SetPosition(bl.to_page(x, y))
    fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_BOARD_ONLY)
    if not fpid.startswith("Fiducial"):
        fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    fp.SetLocked(True)
    fp.Reference().SetVisible(False)
    board.Add(fp)
    return fp


def add_stackup(path):
    """JLC06161H-3313 stackup into the saved board's setup block (pcbnew has no simple API for it); idempotent."""
    import re
    with open(path, encoding="utf-8") as fh:
        s = fh.read()
    s = re.sub(r"\n\t\t\(stackup\n.*?\n\t\t\)\n", "\n", s, flags=re.S)
    s = s.replace("\t(setup\n", "\t(setup\n" + su.STACKUP, 1)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(s)


def write_project():
    pro = {"meta": {"filename": bl.PROJECT + ".kicad_pro", "version": 1},
           "board": {"design_settings": {"rules": RULES,
                                         "track_widths": [0.0, 0.10, 0.15, 0.20, 0.30, 0.50, 0.80],
                                         "via_dimensions": [{"diameter": 0.0, "drill": 0.0},
                                                            {"diameter": 0.4, "drill": 0.2},
                                                            {"diameter": 0.6, "drill": 0.3}],
                                         "rule_severities": {"missing_courtyard": "error", "courtyards_overlap": "error",
                                                             "malformed_courtyard": "error"}}},
           "net_settings": su.project_classes()}
    with open(bl.PRO_FILE, "w", encoding="utf-8") as fh:
        json.dump(pro, fh, indent=2); fh.write("\n")
    with open(bl.PRO_FILE.replace(".kicad_pro", ".kicad_dru"), "w", encoding="utf-8") as fh:
        fh.write(DRU + "\n# Impedance classes (stackup.py, JLC06161H-3313, L3)\n" + su.dru_rules())
    with open(os.path.join(bl.PCB_DIR, "fp-lib-table"), "w", encoding="utf-8") as fh:
        fh.write('(fp_lib_table\n  (version 7)\n  (lib (name "board")(type "KiCad")(uri "${KIPRJMOD}/../footprints/board.pretty")(options "")(descr "screen-mutex custom footprints"))\n)\n')


def main():
    comps, nets = bl.read_netlist()
    P, _ = bl.case_model()
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(6)
    for lname, nice in su.LAYER_NAMES.items():
        board.SetLayerName(board.GetLayerID(lname), nice)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(MM(P["board_t"]))
    ds.m_MinClearance = MM(RULES["min_clearance"])
    ds.m_TrackMinWidth = MM(RULES["min_track_width"])
    ds.m_ViasMinSize = MM(RULES["min_via_diameter"])
    ds.m_ViasMinAnnularWidth = MM(RULES["min_via_annular_width"])
    ds.m_MinThroughDrill = MM(RULES["min_through_hole_diameter"])
    ds.m_HoleToHoleMin = MM(RULES["min_hole_to_hole"])
    ds.m_CopperEdgeClearance = MM(RULES["min_copper_edge_clearance"])
    ds.SetAuxOrigin(bl.to_page(0, 0)); ds.SetGridOrigin(bl.to_page(0, 0))

    netinfo = {}
    for code, name, _nodes in nets:
        ni = pcbnew.NETINFO_ITEM(board, name, code)
        board.Add(ni); netinfo[name] = ni
    pinnet = {(ref, pin): name for _c, name, nodes in nets for ref, pin in nodes}

    missing = []
    for ref, c in comps.items():
        fp = bl.load_footprint(c["footprint"])
        fp.SetReference(ref); fp.SetValue(c["value"])
        for f in FIELDS:
            if c["fields"].get(f):
                fp.SetField(f, c["fields"][f])
        for fld in fp.GetFields():
            if fld.GetName() in FIELDS:
                fld.SetVisible(False)
        if c["fields"].get("DNP") == "yes":
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_DNP | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        if ref.startswith("TP"):
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        fp.SetPosition(bl.to_page(-20, 35))
        names = {}
        for pad in fp.Pads():
            names.setdefault(pad.GetNumber(), []).append(pad)
        for (r, pin), net in pinnet.items():
            if r != ref:
                continue
            if pin not in names:
                missing.append("%s.%s" % (ref, pin)); continue
            for pad in names[pin]:
                pad.SetNet(netinfo[net])
        board.Add(fp)
    if missing:
        sys.exit("netlist pads missing from footprints: " + " ".join(missing))

    outline(board, P["board_w"], P["board_d"], P["board_r"])
    hi = P["hole_inset"]
    for i, (x, y) in enumerate(((hi, hi), (P["board_w"] - hi, hi), (hi, P["board_d"] - hi), (P["board_w"] - hi, P["board_d"] - hi))):
        mech(board, "H%d" % (i + 1), "MountingHole:MountingHole_3.2mm_M3", x, y, "M3 NPTH")
        keepout_circle(board, x, y, P["keepout_d"] / 2, "KEEPOUT_H%d" % (i + 1))
    for ref, x, y in FIDUCIALS:
        mech(board, ref, "Fiducial:Fiducial_1mm_Mask2mm", x, y, "Fiducial")
    text(board, pcbnew.Cmts_User, "screen-mutex rev A - board (0,0) = front-left corner, front edge at the bottom", 50, -4, 1.0)

    os.makedirs(bl.PCB_DIR, exist_ok=True)
    write_project()
    pcbnew.SaveBoard(bl.BOARD_FILE, board)
    add_stackup(bl.BOARD_FILE)
    b2 = pcbnew.LoadBoard(bl.BOARD_FILE)
    nfp = len(list(b2.GetFootprints()))
    print("board: %s" % bl.BOARD_FILE)
    print("footprints %d (%d netlist + %d mechanical), nets %d, copper layers %d, thickness %.2f mm"
          % (nfp, len(comps), nfp - len(comps), b2.GetNetCount() - 1, b2.GetCopperLayerCount(),
             pcbnew.ToMM(b2.GetDesignSettings().GetBoardThickness())))


if __name__ == "__main__":
    main()
