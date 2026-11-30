"""Generate the custom footprints of phase L1 into board.pretty/ (USB-C 24P has its own gen_usbc24.py).

Every number in SPEC is read from the cited datasheet drawing (TI land patterns were measured from the PDF vector
data with pymupdf, see README.md); everything else is derived. Run:  python3 gen_footprints.py
Conventions (same as rv1106-linux-board L1, D-99): mm, KiCad axes (x right, y down), rotation 0 = drawing top view.
Copper 1:1 with the mask opening (pad mask margin 0, board default 0); SMD pads carry F.Paste 1:1 unless SPEC gives
a stencil; exposed pads with a TI stencil get no paste on the pad and separate paste-only apertures. Silk 0.15 mm,
kept >= 0.15 mm from copper; pin-1 = filled silk dot; F.Fab body; F.CrtYd = bbox(copper, body) + 0.25 mm.
Edge parts (connector, switch, LED): origin = centre of the front (mating / actuator / emitting) face, -y = into the board.
"""
from pathlib import Path

LIB = Path(__file__).resolve().parent / "board.pretty"


# ------------------------------------------------------------------------------------------------ helpers
def qfn_ring(n_side, pitch, span, pad_len, pad_w, counts=None):
    """Perimeter pads of a quad no-lead package, counter-clockwise from pin 1 at the top of the left side.
    counts = (left, bottom, right, top) pin counts (default all n_side); span = (x, y) pad-centre to pad-centre."""
    counts = counts or (n_side,) * 4
    sx, sy = span
    pads, n = [], 1
    L, B, R, T = counts
    for i in range(L):                                   # left, top -> bottom
        pads.append((str(n), -sx / 2, -(L - 1) * pitch / 2 + i * pitch, pad_len, pad_w)); n += 1
    for i in range(B):                                   # bottom, left -> right
        pads.append((str(n), -(B - 1) * pitch / 2 + i * pitch, sy / 2, pad_w, pad_len)); n += 1
    for i in range(R):                                   # right, bottom -> top
        pads.append((str(n), sx / 2, (R - 1) * pitch / 2 - i * pitch, pad_len, pad_w)); n += 1
    for i in range(T):                                   # top, right -> left
        pads.append((str(n), (T - 1) * pitch / 2 - i * pitch, -sy / 2, pad_w, pad_len)); n += 1
    return pads


def grid(xs, ys, w, h):
    return [(x, y, w, h) for y in ys for x in xs]


class FP:
    def __init__(self, name, descr, tags, attr="smd"):
        self.name, self.descr, self.tags, self.attr = name, descr, tags, attr
        self.pads, self.lines, self.fab, self.extra = [], [], [], []
        self.body = None
        self.dots = []

    # pads: kind smd/thru/npth/paste
    def smd(self, num, x, y, w, h, paste=True, shape="roundrect", rr=0.25):
        self.pads.append(dict(num=num, kind="smd", x=x, y=y, w=w, h=h, paste=paste, shape=shape, rr=rr))

    def paste(self, x, y, w, h):
        self.pads.append(dict(num="", kind="paste", x=x, y=y, w=w, h=h, paste=True, shape="roundrect", rr=0.1))

    def thru(self, num, x, y, w, h, dw, dh):
        self.pads.append(dict(num=num, kind="thru", x=x, y=y, w=w, h=h, dw=dw, dh=dh, shape="oval"))

    def npth(self, x, y, d):
        self.pads.append(dict(num="", kind="npth", x=x, y=y, w=d, h=d, dw=d, dh=d, shape="circle"))

    def copper(self):
        return [p for p in self.pads if p["kind"] in ("smd", "thru", "npth")]

    # -------------------------------------------------------------------------------------------- silk
    def silk_rect(self, x0, y0, x1, y1, clear=0.15 + 0.075, open_edges=()):
        """Silk rectangle (body outline grown to x0..x1, y0..y1); segments are cut where they come within `clear`
        (0.15 gap + half the 0.15 line) of any copper or hole. open_edges: subset of 'NESW' not drawn."""
        edges = {"N": ((x0, y0), (x1, y0)), "E": ((x1, y0), (x1, y1)), "S": ((x0, y1), (x1, y1)), "W": ((x0, y0), (x0, y1))}
        for k, (a, b) in edges.items():
            if k not in open_edges:
                self._clip_seg(a, b, clear)

    def _clip_seg(self, a, b, clear):
        horiz = abs(a[1] - b[1]) < 1e-9
        lo, hi = (min(a[0], b[0]), max(a[0], b[0])) if horiz else (min(a[1], b[1]), max(a[1], b[1]))
        c = a[1] if horiz else a[0]
        cuts = []
        for p in self.copper():
            hw, hh = p["w"] / 2 + clear, p["h"] / 2 + clear
            if horiz and abs(c - p["y"]) < hh:
                cuts.append((p["x"] - hw, p["x"] + hw))
            if not horiz and abs(c - p["x"]) < hw:
                cuts.append((p["y"] - hh, p["y"] + hh))
        segs, cur = [], lo
        for s, e in sorted(cuts):
            if s > cur:
                segs.append((cur, min(s, hi)))
            cur = max(cur, e)
        if cur < hi:
            segs.append((cur, hi))
        for s, e in segs:
            if e - s >= 0.2:
                self.lines.append(((s, c), (e, c)) if horiz else ((c, s), (c, e)))

    def dot(self, x, y, r=0.1):
        self.dots.append((x, y))
        self.extra.append(f'  (fp_circle (center {x:.3f} {y:.3f}) (end {x + r:.3f} {y:.3f}) (stroke (width 0.2) (type solid)) (fill solid) (layer "F.SilkS"))')

    # -------------------------------------------------------------------------------------------- output
    def write(self, body, height, ref_y=None, edge_line=None, keepout_note=""):
        bx0, by0, bx1, by1 = body
        cu = self.copper()
        xs = [p["x"] - p["w"] / 2 for p in cu] + [p["x"] + p["w"] / 2 for p in cu] + [bx0, bx1]
        ys = [p["y"] - p["h"] / 2 for p in cu] + [p["y"] + p["h"] / 2 for p in cu] + [by0, by1]
        cx0, cy0, cx1, cy1 = min(xs) - 0.25, min(ys) - 0.25, max(xs) + 0.25, max(ys) + 0.25
        for (dx, dy) in self.dots:
            cx0, cy0, cx1, cy1 = min(cx0, dx - 0.25), min(cy0, dy - 0.25), max(cx1, dx + 0.25), max(cy1, dy + 0.25)
        for (a, b) in self.lines:
            cx0, cy0 = min(cx0, a[0] - 0.1, b[0] - 0.1), min(cy0, a[1] - 0.1, b[1] - 0.1)
            cx1, cy1 = max(cx1, a[0] + 0.1, b[0] + 0.1), max(cy1, a[1] + 0.1, b[1] + 0.1)
        r = lambda v: round(v * 100) / 100   # courtyard on a 0.01 grid
        cx0, cy0 = r(cx0 - 0.004), r(cy0 - 0.004)
        cx1, cy1 = r(cx1 + 0.004), r(cy1 + 0.004)
        ry = ref_y if ref_y is not None else cy0 - 0.8
        L = [f'(footprint "{self.name}" (version 20221018) (generator gen_footprints)',
             f'  (layer "F.Cu") (descr "{self.descr}") (tags "{self.tags}") (attr {self.attr})',
             f'  (property "Height" "{height}")',
             f'  (fp_text reference "REF**" (at 0 {ry:.2f}) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
             f'  (fp_text value "{self.name}" (at 0 {cy1 + 0.8:.2f}) (layer "F.Fab") (effects (font (size 0.5 0.5) (thickness 0.08))))',
             f'  (fp_text user "${{REFERENCE}}" (at 0 {(by0 + by1) / 2:.2f}) (layer "F.Fab") (effects (font (size 0.5 0.5) (thickness 0.08))))',
             f'  (fp_rect (start {bx0:.3f} {by0:.3f}) (end {bx1:.3f} {by1:.3f}) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))',
             f'  (fp_rect (start {cx0:.2f} {cy0:.2f}) (end {cx1:.2f} {cy1:.2f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))']
        if edge_line is not None:
            L.append(f'  (fp_line (start {bx0 - 1:.3f} {edge_line:.3f}) (end {bx1 + 1:.3f} {edge_line:.3f}) (stroke (width 0.1) (type dash)) (layer "Dwgs.User"))')
            L.append(f'  (fp_text user "PCB EDGE" (at {bx1 + 1:.2f} {edge_line - 0.4:.2f}) (layer "Dwgs.User") (effects (font (size 0.5 0.5) (thickness 0.08)) (justify right)))')
        for (a, b) in self.lines:
            L.append(f'  (fp_line (start {a[0]:.3f} {a[1]:.3f}) (end {b[0]:.3f} {b[1]:.3f}) (stroke (width 0.15) (type solid)) (layer "F.SilkS"))')
        L += self.extra
        for p in self.pads:
            at = f'(at {p["x"]:.4f} {p["y"]:.4f})'
            size = f'(size {p["w"]:.4f} {p["h"]:.4f})'
            if p["kind"] == "smd":
                lay = '"F.Cu" "F.Paste" "F.Mask"' if p["paste"] else '"F.Cu" "F.Mask"'
                shp = f'roundrect (roundrect_rratio {p["rr"]})' if p["shape"] == "roundrect" else p["shape"]
                L.append(f'  (pad "{p["num"]}" smd {shp} {at} {size} (layers {lay}))')
            elif p["kind"] == "paste":
                L.append(f'  (pad "" smd roundrect (roundrect_rratio {p["rr"]}) {at} {size} (layers "F.Paste"))')
            elif p["kind"] == "thru":
                L.append(f'  (pad "{p["num"]}" thru_hole oval {at} {size} (drill oval {p["dw"]:.4f} {p["dh"]:.4f}) (layers "*.Cu" "*.Mask"))')
            else:
                L.append(f'  (pad "" np_thru_hole circle {at} {size} (drill {p["dw"]:.4f}) (layers "*.Cu" "*.Mask"))')
        L.append(")")
        (LIB / f"{self.name}.kicad_mod").write_text("\n".join(L) + "\n")
        return self.name


# ------------------------------------------------------------------------------------------------ footprints
SPEC = {}


def tps65988_rsh():
    """TI RSH0056E (TPS65988DH): SLVSDB5 p.79-81, drawings 4223928/B. 0.4 pitch, pads 0.7 x 0.2 centred on a 6.7 x 6.7
    square; pin pairs 1+2, 3+4, 11+12, 13+14 share one lead -> two prongs joined by a 0.2 bar at the inner end (TI's
    solder-mask-defined opening, 0.7 x 0.6); 3 exposed pads, NSMD."""
    f = FP("TI_RSH0056E_VQFN-56_7x7mm_P0.4mm_3EP", "TI RSH0056E VQFN-56 7x7 0.4 mm, 3 exposed pads (TPS65988DH); SLVSDB5 4223928/B",
           "TPS65988 RSH0056E VQFN")
    for num, x, y, w, h in qfn_ring(14, 0.4, (6.7, 6.7), 0.7, 0.2):
        f.smd(num, x, y, w, h)
    for a in (1, 3, 11, 13):                  # bar joining prongs a and a+1 at the inner end (x -3.2 .. -3.0)
        y = -2.6 + 0.4 * (a - 1) + 0.2
        f.smd(str(a), -3.1, y, 0.2, 0.6, shape="rect")
    f.smd("57", -1.875, -1.45, 1.75, 2.6, paste=False, shape="rect")    # DRAIN2
    f.smd("58", -1.875, 1.475, 1.75, 2.55, paste=False, shape="rect")   # DRAIN1
    f.smd("59", 1.05, 0.0, 3.4, 5.5, paste=False, shape="rect")         # GND
    for x, y, w, h in grid([-1.875], [-2.125, -0.775], 1.47, 1.15) + grid([-1.875], [0.8, 2.15], 1.47, 1.15):
        f.paste(x, y, w, h)                                               # 57/58: 75 %
    for x, y, w, h in grid([0.215, 1.885], [-1.98, -0.66, 0.66, 1.98], 1.47, 1.12):
        f.paste(x, y, w, h)                                               # 59: 70 %
    f.silk_rect(-3.6, -3.6, 3.6, 3.6)
    f.dot(-3.95, -3.3)
    return f.write((-3.5, -3.5, 3.5, 3.5), 1.0)


def hd3ss215_rtq():
    """TI RTQ0056B (HD3SS215I): SLAS971E p.33-35, 4219130/C. 8x8, 0.5 pitch, pads 0.6 x 0.24 on a 7.8 square,
    EP 4.5 x 5.2 (not 5.6 x 5.6 as the stock QFN-56 8x8), stencil 12 x 1.26 x 1.07 = 69 %."""
    f = FP("TI_RTQ0056B_VQFN-56_8x8mm_P0.5mm_EP4.5x5.2mm", "TI RTQ0056B VQFN-56 8x8 0.5 mm EP 4.5x5.2 (HD3SS215); SLAS971E 4219130/C",
           "HD3SS215 RTQ0056B VQFN")
    for num, x, y, w, h in qfn_ring(14, 0.5, (7.8, 7.8), 0.6, 0.24):
        f.smd(num, x, y, w, h)
    f.smd("57", 0, 0, 4.5, 5.2, paste=False, shape="rect")
    for x, y, w, h in grid([-1.46, 0, 1.46], [-1.905, -0.635, 0.635, 1.905], 1.26, 1.07):
        f.paste(x, y, w, h)
    f.silk_rect(-4.1, -4.1, 4.1, 4.1)
    f.dot(-4.5, -4.5)
    return f.write((-4.0, -4.0, 4.0, 4.0), 1.0)


def tmuxhs4446_ret():
    """TI RET0040A (TMUXHS4446): SLASF51 p.24-26, 4229203/A. 3 x 6 body, 0.4 pitch; 14 pins on the long sides
    (x +/-1.475), 6 on the short sides (y +/-2.975); pads 0.45 x 0.2; EP 1.7 x 4.5; stencil 4 x 1.55 x 0.94 = 76 %."""
    f = FP("TI_RET0040A_WQFN-40_3x6mm_P0.4mm_EP1.7x4.5mm", "TI RET0040A WQFN-40 3x6 0.4 mm EP 1.7x4.5 (TMUXHS4446); SLASF51 4229203/A",
           "TMUXHS4446 RET0040A WQFN")
    for num, x, y, w, h in qfn_ring(0, 0.4, (2.95, 5.95), 0.45, 0.2, counts=(14, 6, 14, 6)):
        f.smd(num, x, y, w, h)
    f.smd("41", 0, 0, 1.7, 4.5, paste=False, shape="rect")
    for y in (-1.71, -0.57, 0.57, 1.71):
        f.paste(0, y, 1.55, 0.94)
    f.silk_rect(-1.6, -3.1, 1.6, 3.1)
    f.dot(-1.95, -3.0)
    return f.write((-1.5, -3.0, 1.5, 3.0), 0.8)


def tpd8s300_ruk():
    """TI RUK0020B (TPD8S300): SLVSDD6B p.32-34, 4222676/A. 3x3, 0.4 pitch, pads 0.6 x 0.2 on a 2.8 square, EP 1.7,
    stencil 4 x 0.75 x 0.75 = 78 %."""
    f = FP("TI_RUK0020B_WQFN-20_3x3mm_P0.4mm_EP1.7x1.7mm", "TI RUK0020B WQFN-20 3x3 0.4 mm EP 1.7 (TPD8S300); SLVSDD6B 4222676/A",
           "TPD8S300 RUK0020B WQFN")
    for num, x, y, w, h in qfn_ring(5, 0.4, (2.8, 2.8), 0.6, 0.2):
        f.smd(num, x, y, w, h)
    f.smd("21", 0, 0, 1.7, 1.7, paste=False, shape="rect")
    for x, y, w, h in grid([-0.47, 0.47], [-0.47, 0.47], 0.75, 0.75):
        f.paste(x, y, w, h)
    f.silk_rect(-1.6, -1.6, 1.6, 1.6)
    f.dot(-1.95, -1.25)
    return f.write((-1.5, -1.5, 1.5, 1.5), 0.8)


def tpd4e05u06_dqa():
    """TI DQA0010A (TPD4E05U06): SLVSBO7O p.28-30, 4220328/A. 1.0 x 2.5 body, two rows 0.835 apart, pitch 0.5;
    pads 0.565 x 0.2, GND pins 3/8 0.565 x 0.4; flow-through: pin 10 faces pin 1. Stencil: GND 0.565 x 0.36."""
    f = FP("TI_DQA0010A_USON-10_1x2.5mm_P0.5mm", "TI DQA0010A USON-10 1.0x2.5 0.5 mm (TPD4E05U06); SLVSBO7O 4220328/A",
           "TPD4E05U06 DQA0010A USON")
    for i in range(5):
        y = -1.0 + 0.5 * i
        h = 0.4 if i == 2 else 0.2
        f.smd(str(i + 1), -0.4175, y, 0.565, h, paste=(i != 2))
        f.smd(str(10 - i), 0.4175, y, 0.565, h, paste=(i != 2))
        if i == 2:
            f.paste(-0.4175, 0, 0.565, 0.36)
            f.paste(0.4175, 0, 0.565, 0.36)
    f.silk_rect(-0.75, -1.4, 0.75, 1.4, open_edges="EW")
    f.dot(-1.0, -1.35)
    return f.write((-0.5, -1.25, 0.5, 1.25), 0.55)


def dp_molex_47272():
    """Molex 47272-0001 DisplayPort receptacle, SD-47272-001 rev D sheet 1 'Recommended PCB layout' (t = 1.6).
    Origin = centre of the connector front face (the shell centreline = Ø1.40 peg); the PCB edge is 1.02 behind it
    (peg 4.30 behind the front, 3.28 in front of the PCB edge... i.e. 10.96 - 7.68 from the edge).
    20 SMD tails 0.28 x 2.40 at 0.50, pin 12 on the centreline, pin 1 at +5.50 (right, seen from the top with the
    mating face down); tails start 1.40 behind the rear shell-slot row. Shell slots 0.60 wide, land 1.20; front pair
    1.10 between arc centres (hole 1.70 long), 0.90 behind the peg; rear pair 1.60 (hole 2.20), 7.68 behind the peg;
    16.50 apart. Body 16.90 x 14.88, 6.50 shell / 6.65 flange above the PCB."""
    f = FP("DisplayPort_Molex_47272-0001", "Molex 47272-0001 DisplayPort receptacle R/A SMT, SD-47272-001 rev D; origin = front face centre",
           "DisplayPort Molex 47272", attr="smd")
    peg_y = -4.30
    rear_y = peg_y - 7.68
    front_y = peg_y - 0.90
    tail_y = rear_y - 1.40 - 1.20
    for n in range(1, 21):
        f.smd(str(n), (12 - n) * 0.5, tail_y, 0.28, 2.40, rr=0.1)
    for s in (-1, 1):
        f.thru("SH", s * 8.25, front_y, 1.20, 1.10 + 1.20, 0.60, 1.10 + 0.60)
        f.thru("SH", s * 8.25, rear_y, 1.20, 1.60 + 1.20, 0.60, 1.60 + 0.60)
    f.npth(0, peg_y, 1.40)
    f.silk_rect(-8.55, -14.88, 8.55, -1.12, open_edges="S")
    f.dot(5.5, tail_y - 1.6)
    return f.write((-8.45, -14.88, 8.45, 0.0), 6.65, ref_y=-17.0, edge_line=-1.02)


def sw_alps_skrtlae010():
    """ALPS SKRTLAE010 (LCSC C110293) side-push SMD tact switch, SKRT series sheet 'Dimensions' + 'Land Dimensions'
    (cross-checked with the JLC EasyEDA footprint and 3D model). Origin = centre of the body front face (actuator
    side), -y into the board. Terminals 1/2/3 0.75 / 0.60 / 0.75 x 1.80 on 3.2 overall; 1 and 3 are internally common
    (circuit diagram), so both carry number "1"; bracket pads MP 1.3 x 0.9 on 5.0 / 2.4, reaching 0.30 in front of
    the body; guide-boss holes Ø0.9 4.25 apart; ALPS 'prohibited area of copper tracks' 2.0 x 1.2 between the bracket
    pads (F.Cu keep-out). Body 4.5 x 2.56 x 3.3, actuator Ø2 at 1.7 above the PCB, 0.84 proud, travel 0.2."""
    f = FP("SW_ALPS_SKRTLAE010_SidePush", "ALPS SKRTLAE010 side-push tact switch (C110293); origin = body front face centre",
           "switch tactile side-push ALPS SKRT")
    ty = -0.30 - 0.90 - 0.90          # pad field 3.3: bracket row 0.9 at the front (to +0.30), terminals 1.8 at the back
    # ALPS draws pads 1/3 0.75 wide and the bracket pads 0.9 tall; copper then sits 0.075 / 0.15 from the Ø0.9 boss
    # holes. To meet the board's 0.25 hole clearance: pads 1/3 narrowed to 0.565 (inner edge kept at 0.85; outer leads 0.65
    # wide) and bracket pads trimmed to 0.78 on the hole side (front edge kept at +0.30).
    f.smd("1", -1.1325, ty, 0.565, 1.80, shape="rect")
    f.smd("2", 0.0, ty, 0.60, 1.80, shape="rect")
    f.smd("1", 1.1325, ty, 0.565, 1.80, shape="rect")
    for sx in (-1, 1):
        f.smd("MP", sx * 1.85, -0.09, 1.30, 0.78, shape="rect")
        f.npth(sx * 2.125, -1.20, 0.9)
    f.silk_rect(-2.35, -2.56, 2.35, 0.0, open_edges="S")
    f.extra.append('  (fp_rect (start -1 0) (end 1 0.84) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))')
    f.extra.append('  (zone (net 0) (net_name "") (layer "F.Cu") (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.25)'
                   ' (keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) (footprints allowed))'
                   ' (fill (thermal_gap 0.5) (thermal_bridge_width 0.5))'
                   ' (polygon (pts (xy -1 -0.9) (xy 1 -0.9) (xy 1 0.3) (xy -1 0.3))))')
    return f.write((-2.25, -2.56, 2.25, 0.84), 3.35, ref_y=-4.4)


def led_rohm_sml_a12():
    """ROHM SML-A12WTT86 (JLC C47126704) side-view LED, SML-A1x series data sheet Rev.013 (2020.01) p.1 'Dimensions'
    and 'Recommended solder pattern [Sn plated electrode type]' (the 2013 Rev.C sheet shows only the larger 'Others' pattern; the JLC
    EasyEDA footprint uses the same pattern): pads 0.6 (along the LED) x 0.8, 0.9 apart, 2.1 overall. Body block
    1.6 x 0.68 with the lens 0.47 in front (1.15 deep), t = 0.55. Origin = centre of the lens (emitting) face, -y into
    the board; pads centred on the body block. Pad 1 = cathode at +x (ROHM index / EasyEDA pin 1 turned to our lens-forward view)."""
    f = FP("LED_ROHM_SML-A12_SideView_1.6x1.15mm", "ROHM SML-A12 side-view LED 1.6x1.15 t0.55 (C47126704); origin = emitting face centre; pad 1 = K",
           "LED side-view ROHM SML-A12")
    cy = -0.47 - 0.34
    # cathode at +x: ROHM index and JLC pin 1 are at -x with the lens facing -y (their view); our lens faces +y
    # (origin on the lens face), i.e. their view turned 180 deg (found by the round-1 verifier)
    f.smd("1", 0.75, cy, 0.60, 0.80, shape="rect")
    f.smd("2", -0.75, cy, 0.60, 0.80, shape="rect")
    f.silk_rect(-1.0, -1.5, 1.0, -1.5, open_edges="ESW")
    f.dot(1.4, -1.55)
    f.extra.append('  (fp_rect (start -0.6 -0.47) (end 0.6 0) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))')
    return f.write((-0.8, -1.15, 0.8, -0.47), 0.55, ref_y=-2.3)


ALL = [tps65988_rsh, hd3ss215_rtq, tmuxhs4446_ret, tpd8s300_ruk, tpd4e05u06_dqa, dp_molex_47272, sw_alps_skrtlae010,
       led_rohm_sml_a12]

if __name__ == "__main__":
    for g in ALL:
        print("wrote", g())
