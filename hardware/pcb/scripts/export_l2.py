#!/usr/bin/env python3
"""Export the placed board for the L2 review page: out/l2_data.json (parts with courtyard, pads, block, role).
    $PY hardware/pcb/scripts/export_l2.py   then   python3 hardware/pcb/scripts/make_review.py
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boardlib as bl  # noqa: E402

import pcbnew  # noqa: E402

board = pcbnew.LoadBoard(bl.BOARD_FILE)
parts = bl.parts()
P, CPARTS = bl.case_model()
with open(os.path.join(bl.OUT, "placement_l2.csv"), newline="") as fh:
    pl = {r["ref"]: r for r in csv.DictReader(fh)}
with open(os.path.join(bl.OUT, "deviations.csv"), newline="") as fh:
    dev = list(csv.DictReader(fh))
with open(os.path.join(bl.OUT, "check_placement.txt")) as fh:
    checks = [l.rstrip("\n") for l in fh]
out = []
for fp in board.GetFootprints():
    ref = fp.GetReference()
    bb = bl.courtyard_bbox(fp)
    pads = []
    for p in fp.Pads():
        b = p.GetBoundingBox()
        x0, y1 = bl.to_board(b.GetOrigin())
        x1, y0 = bl.to_board(b.GetEnd())
        pads.append([round(x0, 3), round(y0, 3), round(x1, 3), round(y1, 3)])
    x, y = bl.to_board(fp.GetPosition())
    r = parts.get(ref, {})
    out.append(dict(ref=ref, value=r.get("value", fp.GetValue()), block=r.get("block", "mech"), role=r.get("role", ""),
                    kind=pl.get(ref, {}).get("kind", "mech"), x=round(x, 3), y=round(y, 3),
                    rot=round(fp.GetOrientationDegrees(), 1), bbox=[round(v, 3) for v in bb] if bb else None,
                    pads=pads, dnp=r.get("dnp", ""), fp=str(fp.GetFPID().GetLibItemName()),
                    how=pl.get(ref, {}).get("how", "")))
data = dict(board=[P["board_w"], P["board_d"], P["board_r"]],
            holes=[[P["hole_inset"], P["hole_inset"]], [P["board_w"] - P["hole_inset"], P["hole_inset"]],
                   [P["hole_inset"], P["board_d"] - P["hole_inset"]], [P["board_w"] - P["hole_inset"], P["board_d"] - P["hole_inset"]]],
            keepout=P["keepout_d"], parts=out, deviations=dev, checks=checks, case=dict(max_part_h=P["max_part_h"]))
with open(os.path.join(bl.OUT, "l2_data.json"), "w") as fh:
    json.dump(data, fh)
print("wrote out/l2_data.json: %d footprints" % len(out))
