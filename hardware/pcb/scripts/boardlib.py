"""Shared helpers for the layout scripts (build_board.py, place.py, check_placement.py). Pattern from
github.com/xavigonzalvo/rv1106-linux-board design/pcb/scripts/boardlib.py.

Run with KiCad's bundled Python (pcbnew lives there):
    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 <script>

Coordinates: "board mm" = the floorplan / case frame: origin = PCB front-left corner, x along the front edge,
y toward the rear edge (y = 70), angles counter-clockwise. On the KiCad page the board is drawn rear edge up (as the
floorplan page shows it): page = (ORIGIN_X + x, ORIGIN_Y + 70 - y). A counter-clockwise rotation in the floorplan is
counter-clockwise on the KiCad screen too, so floorplan rot_deg = KiCad orientation.
"""
import ast
import csv
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PCB_DIR = os.path.normpath(os.path.join(HERE, ".."))
HW = os.path.normpath(os.path.join(PCB_DIR, ".."))
ROOT = os.path.normpath(os.path.join(HW, ".."))
NETLIST = os.path.join(HW, "schematic", "out", "board.net")
PARTS_CSV = os.path.join(HW, "schematic", "out", "parts.csv")
FLOOR_CSV = os.path.join(HW, "floorplan", "out", "placement.csv")
CASE_PY = os.path.join(ROOT, "mechanical", "case", "kvm_case.py")
CASE_DXF = os.path.join(ROOT, "mechanical", "case", "out", "kvm_pcb_outline.dxf")
BOARD_PRETTY = os.path.join(HW, "footprints", "board.pretty")
KICAD_APP = "/Applications/KiCad/KiCad.app"
STOCK_FP = os.environ.get("KICAD_FP", KICAD_APP + "/Contents/SharedSupport/footprints")
KICAD_CLI = KICAD_APP + "/Contents/MacOS/kicad-cli"
PROJECT = "screen-mutex-reva"
BOARD_FILE = os.environ.get("PCB_BOARD") or os.path.join(PCB_DIR, PROJECT + ".kicad_pcb")
PRO_FILE = os.path.join(PCB_DIR, PROJECT + ".kicad_pro")
OUT = os.path.join(PCB_DIR, "out")

ORIGIN = (50.0, 50.0)
BOARD_W, BOARD_D = 100.0, 70.0


# ------------------------------------------------------------------------------------------------- s-expressions
_TOKEN = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)


def parse_sexpr(text):
    stack, cur, pos = [], [], 0
    while pos < len(text):
        m = _TOKEN.match(text, pos)
        if not m:
            if text[pos:].strip() == "":
                break
            raise ValueError("s-expr syntax error at %d" % pos)
        pos = m.end()
        lp, rp, q, atom = m.groups()
        if lp:
            stack.append(cur); cur = []
        elif rp:
            done = cur; cur = stack.pop(); cur.append(done)
        elif q is not None:
            cur.append(q.replace('\\"', '"'))
        elif atom is not None:
            cur.append(atom)
    return cur[0] if len(cur) == 1 else cur


def _child(node, key):
    for c in node[1:]:
        if isinstance(c, list) and c and c[0] == key:
            return c
    return None


def _children(node, key):
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == key]


def read_netlist(path=NETLIST):
    """(components {ref: {value, footprint, fields}}, nets [(code, name, [(ref, pin)])])"""
    with open(path, encoding="utf-8") as fh:
        tree = parse_sexpr(fh.read())
    comps = {}
    for comp in _children(_child(tree, "components"), "comp"):
        ref = _child(comp, "ref")[1]
        val = _child(comp, "value")
        fpn = _child(comp, "footprint")
        fields = {}
        fl = _child(comp, "fields")
        if fl:
            for fld in _children(fl, "field"):
                name = _child(fld, "name")[1]
                vals = [x for x in fld[1:] if isinstance(x, str)]
                fields[name] = vals[0] if vals else ""
        comps[ref] = dict(value=val[1] if val and len(val) > 1 else "", footprint=fpn[1] if fpn else "", fields=fields)
    nets = []
    for net in _children(_child(tree, "nets"), "net"):
        code = int(_child(net, "code")[1])
        name = _child(net, "name")[1]
        nodes = [(_child(nd, "ref")[1], _child(nd, "pin")[1]) for nd in _children(net, "node")]
        nets.append((code, name, nodes))
    return comps, nets


def parts():
    with open(PARTS_CSV, newline="", encoding="utf-8") as fh:
        return {r["ref"]: r for r in csv.DictReader(fh)}


def floorplan():
    with open(FLOOR_CSV, newline="", encoding="utf-8") as fh:
        return {r["ref"]: r for r in csv.DictReader(fh)}


def case_model():
    """(P dict, PARTS list) of mechanical/case/kvm_case.py, read with ast (no cadquery needed)."""
    tree = ast.parse(open(CASE_PY, encoding="utf-8").read())
    P, PARTS = None, None
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "P":
            P = eval(compile(ast.Expression(node.value), "kvm_case.py", "eval"), {"__builtins__": {}, "dict": dict})
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "PARTS":
            PARTS = eval(compile(ast.Expression(node.value), "kvm_case.py", "eval"), {"__builtins__": {}, "dict": dict})
    return P, PARTS


# ------------------------------------------------------------------------------------------------- pcbnew glue
def pcbnew():
    import pcbnew as _p
    return _p


def to_page(x, y):
    p = pcbnew()
    return p.VECTOR2I(p.FromMM(ORIGIN[0] + x), p.FromMM(ORIGIN[1] + BOARD_D - y))


def to_board(v):
    p = pcbnew()
    return (p.ToMM(v.x) - ORIGIN[0], ORIGIN[1] + BOARD_D - p.ToMM(v.y))


def load_footprint(fpid):
    p = pcbnew()
    lib, name = fpid.split(":", 1)
    libdir = BOARD_PRETTY if lib == "board" else os.path.join(STOCK_FP, lib + ".pretty")
    fp = p.FootprintLoad(libdir, name)
    if fp is None:
        raise RuntimeError("footprint not found: %s (%s)" % (fpid, libdir))
    fp.SetFPID(p.LIB_ID(lib, name))
    return fp


def courtyard_bbox(fp):
    """F.CrtYd polygon bbox in board mm (x0, y0, x1, y1), or None."""
    p = pcbnew()
    c = fp.GetCourtyard(p.F_CrtYd)
    if c.OutlineCount() == 0:
        return None
    xs, ys = [], []
    for k in range(c.OutlineCount()):
        o = c.Outline(k)
        for i in range(o.PointCount()):
            x, y = to_board(o.CPoint(i))
            xs.append(x); ys.append(y)
    return (min(xs), min(ys), max(xs), max(ys))


def height_of(fp):
    """'Height' property of our generated footprints (mm), else None."""
    try:
        v = fp.GetFieldText("Height") if fp.HasFieldByName("Height") else ""
    except Exception:
        v = ""
    try:
        return float(v)
    except ValueError:
        return None
