"""SHOU HAN TYPE-C 24P QT (LCSC C2681555) footprint, from the datasheet drawing
(page 6 'RECOMMENDED P.C.B. LAYOUT', tolerance +/-0.05; images in this folder).
Origin: connector centreline at the front face (plug side). -y goes into the board.
Numbers in DIM are read from the drawing; everything else is derived from them."""
from pathlib import Path

DIM = dict(
    pitch=0.50,           # pad pitch
    a1_x=-2.63,           # A1 centre to centreline ("2.63"); A row offset +0.125 from centre
    row_offset=0.25,      # B row shifted 0.25 toward B12 side ("0.25")
    b_front=6.10,         # front-slot centre (2.70) + 3.40 -> front end of B pads
    field=2.25,           # front of B pads to rear of A pads ("2.25")
    a_len=0.95, b_len=0.85, pad_w=0.30,   # pad lengths: A 0.95 ("0.95"), B by field - gap(0.45)
    npth_d=0.50, npth_x=3.40, npth_y=2.70 + 3.20,   # 2x dia 0.50 posts, 6.80 apart
    slot_x=4.32,          # 8.64 / 2
    fslot_y=2.70, fslot=(0.60, 1.90),
    rslot_y=2.70 + 4.55, rslot=(0.60, 1.60), hook=(1.20, 0.60),
    body=(8.94, 7.90, 3.16),
)
A1X = -2.625  # 2.63 on the drawing is 2.625 rounded (stagger +/-0.125 about the centreline)

def pads():
    d = DIM; out = []
    ay = -(d["b_front"] + d["field"] - d["a_len"] / 2)
    by = -(d["b_front"] + d["b_len"] / 2)
    for i in range(12):
        out.append((f"A{i+1}", "smd", A1X + i * d["pitch"], ay, d["pad_w"], d["a_len"], None))
        out.append((f"B{12-i}", "smd", A1X - d["row_offset"] + i * d["pitch"], by, d["pad_w"], d["b_len"], None))
    for s in (-1, 1):
        fw, fh = d["fslot"]; out.append(("SH", "thru", s * d["slot_x"], -d["fslot_y"], fw + 0.4, fh + 0.4, (fw, fh)))
        rw, rh = d["rslot"]; out.append(("SH", "thru", s * d["slot_x"], -d["rslot_y"], rw + 0.4, rh + 0.4, (rw, rh)))
        hw, hh = d["hook"]; hx = s * (d["slot_x"] - (hw - rw) / 2)
        out.append(("SH", "thru", hx, -d["rslot_y"] + rh / 2 - hh / 2, hw + 0.4, hh + 0.4, (hw, hh)))
        out.append(("", "npth", s * d["npth_x"], -d["npth_y"], d["npth_d"], d["npth_d"], (d["npth_d"], d["npth_d"])))
    return out

def kicad_mod():
    d = DIM; bw, bd, _ = d["body"]; L = []
    L.append('(footprint "USB_C_24P_SHOUHAN_TYPE-C-24P-QT" (version 20221018) (generator gen_usbc24)')
    L.append('  (layer "F.Cu") (descr "SHOU HAN TYPE-C 24P QT, LCSC C2681555, top-mount R/A; datasheet p6") (attr smd)')
    L.append('  (fp_text reference "REF**" (at 0 -9.2) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))')
    L.append('  (fp_text value "USB-C 24P" (at 0 1.2) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))')
    L.append(f'  (fp_rect (start {-bw/2} 0) (end {bw/2} {-bd}) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))')
    L.append(f'  (fp_rect (start {-bw/2-0.25} 0.25) (end {bw/2+0.25} {-(d["b_front"]+d["field"])-0.25}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))')
    L.append(f'  (fp_line (start {-bw/2-0.5} 0) (end {bw/2+0.5} 0) (stroke (width 0.1) (type dash)) (layer "Dwgs.User"))')
    for name, kind, x, y, w, h, drill in pads():
        if kind == "smd":
            L.append(f'  (pad "{name}" smd rect (at {x:.3f} {y:.3f}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask"))')
        elif kind == "thru":
            L.append(f'  (pad "{name}" thru_hole oval (at {x:.3f} {y:.3f}) (size {w:.2f} {h:.2f}) (drill oval {drill[0]} {drill[1]}) (layers "*.Cu" "*.Mask"))')
        else:
            L.append(f'  (pad "" np_thru_hole circle (at {x:.3f} {y:.3f}) (size {w} {h}) (drill {drill[0]}) (layers "*.Cu" "*.Mask"))')
    L.append(")")
    return "\n".join(L) + "\n"

if __name__ == "__main__":
    p = Path(__file__).parent / "board.pretty" / "USB_C_24P_SHOUHAN_TYPE-C-24P-QT.kicad_mod"
    p.write_text(kicad_mod()); print("wrote", p)
