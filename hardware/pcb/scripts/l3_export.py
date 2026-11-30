#!/usr/bin/env python3
"""Layout phase L3, step 1 (KiCad Python): export the placed board's geometry for the router (out/l3/geom.json).
    $PY hardware/pcb/scripts/l3_export.py
Board mm (boardlib: origin front-left, y toward the rear). Exported: board size/corner radius, mounting-hole keep-outs,
every pad (ref, number, net, net class, centre, copper polygon, copper layers, drill), footprint keep-out zones,
existing tracks/vias (none before L3), and each net's class (stackup.py patterns).
"""
import fnmatch
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boardlib as bl  # noqa: E402
import stackup as su  # noqa: E402

import pcbnew  # noqa: E402

LAYERS = {pcbnew.F_Cu: "F.Cu", pcbnew.In1_Cu: "In1.Cu", pcbnew.In2_Cu: "In2.Cu", pcbnew.In3_Cu: "In3.Cu",
          pcbnew.In4_Cu: "In4.Cu", pcbnew.B_Cu: "B.Cu"}


def net_class(name):
    for cname, c in su.CLASSES.items():
        if any(fnmatch.fnmatchcase(name, p) for p in c["patterns"]):
            return cname
    return "Default"


def poly_of(shape_set):
    out = []
    for k in range(shape_set.OutlineCount()):
        o = shape_set.Outline(k)
        out.append([list(map(lambda v: round(v, 4), bl.to_board(o.CPoint(i)))) for i in range(o.PointCount())])
    return out


def main():
    board = pcbnew.LoadBoard(bl.BOARD_FILE)
    P, _ = bl.case_model()
    pads = []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for pad in fp.Pads():
            layers = [n for lid, n in LAYERS.items() if pad.IsOnLayer(lid)]
            sps = pcbnew.SHAPE_POLY_SET()
            lid = pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
            pad.TransformShapeToPolygon(sps, lid, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
            x, y = bl.to_board(pad.GetPosition())
            drill = pcbnew.ToMM(max(pad.GetDrillSize().x, pad.GetDrillSize().y)) if pad.GetDrillSize().x > 0 else 0.0
            net = pad.GetNetname()
            pads.append(dict(ref=ref, num=pad.GetNumber(), net=net, cls=net_class(net) if net else "", x=round(x, 4),
                             y=round(y, 4), poly=poly_of(sps), layers=layers, drill=round(drill, 4),
                             npth=pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH,
                             fp_x=round(bl.to_board(fp.GetPosition())[0], 4), fp_y=round(bl.to_board(fp.GetPosition())[1], 4),
                             fp_rot=round(fp.GetOrientationDegrees(), 2)))
    keepouts = []
    for fp in board.GetFootprints():
        for z in fp.Zones():
            if z.GetIsRuleArea() and z.GetDoNotAllowTracks():
                keepouts.append(dict(ref=fp.GetReference(), layers=[LAYERS[l] for l in LAYERS if z.IsOnLayer(l)],
                                     poly=poly_of(z.Outline())))
    nets = {}
    for name in board.GetNetsByName().keys():
        n = str(name)
        if n:
            nets[n] = net_class(n)
    hi = P["hole_inset"]
    holes = [[hi, hi], [P["board_w"] - hi, hi], [hi, P["board_d"] - hi], [P["board_w"] - hi, P["board_d"] - hi]]
    tracks = []
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            x, y = bl.to_board(t.GetPosition())
            tracks.append(dict(kind="via", net=t.GetNetname(), x=x, y=y, d=pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu))))
        else:
            (x0, y0), (x1, y1) = bl.to_board(t.GetStart()), bl.to_board(t.GetEnd())
            tracks.append(dict(kind="track", net=t.GetNetname(), layer=LAYERS.get(t.GetLayer(), "?"), x0=x0, y0=y0,
                               x1=x1, y1=y1, w=pcbnew.ToMM(t.GetWidth())))
    out = dict(board=[P["board_w"], P["board_d"], P["board_r"]], holes=holes, keepout_d=P["keepout_d"], pads=pads,
               keepouts=keepouts, nets=nets, tracks=tracks)
    os.makedirs(os.path.join(bl.OUT, "l3"), exist_ok=True)
    with open(os.path.join(bl.OUT, "l3", "geom.json"), "w") as fh:
        json.dump(out, fh)
    print("geom: %d pads, %d keep-outs, %d nets, %d tracks/vias" % (len(pads), len(keepouts), len(nets), len(tracks)))


if __name__ == "__main__":
    main()
