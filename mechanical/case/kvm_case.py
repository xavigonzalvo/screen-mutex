"""
USB-C KVM — parametric case for JLC3DP (MJF PA12 shells, SLA caps/pipes).

Coordinate system (mm): origin = PCB front-left corner on the PCB TOP surface.
X along the front edge (left->right, seen from the front), Y toward the rear, Z up.

Everything (PCB, parts, cutouts, bosses, caps, pipes) is derived from the
parameters below so the case and the board always agree.
Values marked CONFIRM must be checked against the chosen parts' datasheets/STEP.
"""
import json, math, os
import cadquery as cq

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- parameters
P = dict(
    # PCB
    board_w=100.0, board_d=70.0, board_t=1.6, board_r=2.0,
    hole_d=3.2, hole_inset=4.0, keepout_d=7.0,
    # case
    wall=2.0, floor=2.0, roof=2.0, outer_r=3.0,
    gap_side=0.75,          # PCB edge to inner wall, left/right
    gap_fr=0.5,             # PCB edge to inner wall, front/rear
    standoff=3.5,           # PCB bottom to floor top (THT legs <= 2.0)
    max_part_h=6.65,        # tallest part above PCB top: DP Molex 47272-0001 front flange (SD-47272-001), L1
    top_clear=1.0,          # tallest part to roof
    split_z=1.2,            # lid/base split height above PCB top
    cut_clear=0.5,          # min clearance part body -> cutout (MJF +/-0.3)
    # fasteners
    screw_len=8.0,          # M3 DIN912
    screw_head_d=5.5, screw_head_h=3.0, cbore_d=6.0, cbore_h=3.2,
    clear_hole_d=3.4, boss_d=7.0,
    insert_len=4.0, insert_hole_d=4.0, insert_hole_depth=5.0,  # CONFIRM vs JLC3DP insert spec
    foot_d=10.0, foot_pocket_d=10.5, foot_pocket_h=0.6,
    # button cap (SLA) / switch
    btn_hole_d=6.6, cap_shank_d=6.0, cap_proud=1.2,
    cap_flange_d=9.0, cap_flange_t=1.0, btn_pocket_d=9.6, btn_pocket_h=1.0,
    act_axis_z=1.7,         # ALPS SKRTLAE010 (SKRT 'Dimensions'): actuator Ø2 axis 1.7 above PCB top (L2 r1)
    act_tip_overhang=0.24,  # actuator 0.84 proud, body front 0.60 inside the edge (bracket pads reach 0.30 in front of it -> 0.3 to the edge)
    sw_travel=0.2,          # ALPS SKRTLAE010 travel 0.2
    act_len=0.84,           # ALPS SKRTLAE010: actuator proud of the body front (unpressed)
    sw_body=(4.5, 2.56, 3.35),  # w, d, h  ALPS SKRTLAE010 (3.3 drawing, 3.35 3D model)
    # LED + light pipe
    led_axis_z=0.275,       # ROHM SML-A12WTT86: t = 0.55, lens centred (L2 r1)
    led_body=(1.6, 1.15, 0.55),  # ROHM SML-A12 (C47126704) data sheet Rev.013
    led_face_y=0.2,         # LED emitting face 0.2 inside the PCB edge (owner Q8, L2 r1)
    pipe_d=3.0, pipe_hole_d=3.3, pipe_flange_d=4.4, pipe_flange_t=0.5,
    pipe_pocket_d=4.8, pipe_pocket_h=0.6,
)

# Edge parts: name, edge, x, body (w, d, h), z_centre of body, overhang beyond PCB edge,
#             cutout (w, h, corner r)  [cutout sized for the PLUG OVERMOLD, not the receptacle]
PARTS = [
    # front edge (y = 0)
    dict(name="LED A", edge="front", x=14, kind="led"),
    dict(name="Button A", edge="front", x=22, kind="button"),
    dict(name="LED B", edge="front", x=36, kind="led"),
    dict(name="Button B", edge="front", x=44, kind="button"),
    dict(name="USB-A kbd", edge="front", x=64, kind="conn", body=(14.3, 14.2, 5.7), zc=2.85, overhang=1.0, cut=(16.0, 8.5, 1.5)),
    dict(name="USB-A mouse", edge="front", x=84, kind="conn", body=(14.3, 14.2, 5.7), zc=2.85, overhang=1.0, cut=(16.0, 8.5, 1.5)),
    # rear edge (y = board_d)
    dict(name="USB-C power/service", edge="rear", x=14, kind="conn", body=(8.94, 7.35, 3.26), zc=1.63, overhang=1.0, cut=(13.0, 7.0, 3.5)),
    dict(name="USB-C Mac A", edge="rear", x=38, kind="conn", body=(8.94, 7.90, 3.16), zc=1.58, overhang=1.0, cut=(13.0, 7.0, 3.5)),
    dict(name="USB-C Mac B", edge="rear", x=58, kind="conn", body=(8.94, 7.90, 3.16), zc=1.58, overhang=1.0, cut=(13.0, 7.0, 3.5)),
    dict(name="DisplayPort", edge="rear", x=80, kind="conn", body=(16.9, 14.88, 6.65), zc=3.325, overhang=1.02, cut=(21.5, 9.5, 1.5)),  # Molex SD-47272-001 rev D (L1)
]

p = type("P", (), P)

# ---------------------------------------------------------------- derived geometry
ix0, ix1 = -p.gap_side, p.board_w + p.gap_side           # interior X
iy0, iy1 = -p.gap_fr, p.board_d + p.gap_fr               # interior Y
ox0, ox1 = ix0 - p.wall, ix1 + p.wall
oy0, oy1 = iy0 - p.wall, iy1 + p.wall
z_board_bot = -p.board_t
z_floor_top = z_board_bot - p.standoff
z_bot = z_floor_top - p.floor
z_ceil = p.max_part_h + p.top_clear
z_top = z_ceil + p.roof
holes = [(p.hole_inset, p.hole_inset), (p.board_w - p.hole_inset, p.hole_inset),
         (p.hole_inset, p.board_d - p.hole_inset), (p.board_w - p.hole_inset, p.board_d - p.hole_inset)]


def rbox(x0, x1, y0, y1, z0, z1, r=0.0):
    s = cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0).translate(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    if r > 0:
        s = s.edges("|Z").fillet(r)
    return s


def cyl_y(d, y0, y1, x, z):
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, y1 - y0, cq.Vector(x, y0, z), cq.Vector(0, 1, 0)))


def cyl_z(d, z0, z1, x, y):
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, z1 - z0, cq.Vector(x, y, z0), cq.Vector(0, 0, 1)))


def slot_y(w, h, r, y0, y1, x, zc):
    s = cq.Workplane("XY").box(w, y1 - y0, h).edges("|Y").fillet(min(r, h / 2 - 0.01, w / 2 - 0.01))
    return s.translate((x, (y0 + y1) / 2, zc))


outer = rbox(ox0, ox1, oy0, oy1, z_bot, z_top, p.outer_r)
interior = rbox(ix0, ix1, iy0, iy1, z_floor_top, z_ceil, 1.0)

base = outer.intersect(rbox(ox0 - 1, ox1 + 1, oy0 - 1, oy1 + 1, z_bot - 1, p.split_z)).cut(interior)
lid = outer.intersect(rbox(ox0 - 1, ox1 + 1, oy0 - 1, oy1 + 1, p.split_z, z_top + 1)).cut(interior)

# bosses (base) and posts (lid)
for (hx, hy) in holes:
    base = base.union(cyl_z(p.boss_d, z_floor_top - 0.01, z_board_bot, hx, hy))
    lid = lid.union(cyl_z(p.boss_d, 0.0, z_ceil + 0.01, hx, hy))
    # clearance hole, counterbore, foot pocket
    base = base.cut(cyl_z(p.clear_hole_d, z_bot - 1, z_board_bot + 0.1, hx, hy))
    base = base.cut(cyl_z(p.cbore_d, z_bot - 1, z_bot + p.cbore_h, hx, hy))
    base = base.cut(cyl_z(p.foot_pocket_d, z_bot - 1, z_bot + p.foot_pocket_h, hx, hy))
    lid = lid.cut(cyl_z(p.insert_hole_d, -0.1, p.insert_hole_depth, hx, hy))

# wall features
cutters = []
y_front_out, y_front_in = oy0, iy0
y_rear_in, y_rear_out = iy1, oy1
for part in PARTS:
    x = part["x"]
    if part["edge"] == "front":
        y_out, y_in = y_front_out, y_front_in
    else:
        y_in, y_out = y_rear_in, y_rear_out
    ylo, yhi = min(y_out, y_in) - 0.5, max(y_out, y_in) + 0.5
    if part["kind"] == "conn":
        w, h, r = part["cut"]
        cutters.append(slot_y(w, h, r, ylo, yhi, x, part["zc"]))
    elif part["kind"] == "button":
        cutters.append(cyl_y(p.btn_hole_d, ylo, yhi, x, p.act_axis_z))
        cutters.append(cyl_y(p.btn_pocket_d, iy0 - p.btn_pocket_h, iy0 + 0.5, x, p.act_axis_z))
    elif part["kind"] == "led":
        cutters.append(cyl_y(p.pipe_hole_d, ylo, yhi, x, p.led_axis_z))
        cutters.append(cyl_y(p.pipe_pocket_d, iy0 - p.pipe_pocket_h, iy0 + 0.5, x, p.led_axis_z))
for c in cutters:
    base = base.cut(c)
    lid = lid.cut(c)

# vent slots in lid over the warm area (TPS65988 + HD3SS215), floorplan F1 Q8: y 30-56
VENT = (30, 30, 74, 56)   # x0, y0, x1, y1 (PCB coordinates); hardware/floorplan reads this
for i in range(5):
    vx = VENT[0] + i * (VENT[2] - VENT[0]) / 4
    lid = lid.cut(rbox(vx - 0.75, vx + 0.75, VENT[1], VENT[3], z_ceil - 0.5, z_top + 1, 0.7))

# debossed labels on lid top
LABELS = [("A", 18, 5), ("B", 40, 5), ("KBD", 64, 5), ("MOUSE", 84, 5),
          ("PWR", 14, 65), ("MAC A", 38, 65), ("MAC B", 58, 65), ("DP", 80, 65)]
for txt, lx, ly in LABELS:
    try:
        t = cq.Workplane("XY").text(txt, 3.5 if len(txt) > 2 else 4.5, 0.6, kind="bold", halign="center", valign="center")
        lid = lid.cut(t.translate((lx, ly, z_top - 0.4)))
    except Exception as e:  # font missing: skip labels
        print("label skipped:", txt, e)

# ---------------------------------------------------------------- loose parts
# button cap: axis along Y; front face proud of the case
y_cap_front = oy0 - p.cap_proud
y_skin_in = iy0 - p.btn_pocket_h           # back of the outer skin
y_flange_back = y_skin_in + p.cap_flange_t
cap = (cyl_y(p.cap_shank_d, y_cap_front, y_skin_in, 0, 0)
       .union(cyl_y(p.cap_flange_d, y_skin_in, y_flange_back, 0, 0))
       .faces("<Y").edges().chamfer(0.4))
# light pipe
y_pskin_in = iy0 - p.pipe_pocket_h
pipe = (cyl_y(p.pipe_d, oy0, y_pskin_in, 0, 0)
        .union(cyl_y(p.pipe_flange_d, y_pskin_in, y_pskin_in + p.pipe_flange_t, 0, 0)))

# ---------------------------------------------------------------- dummy PCB + parts for checks
pcb = rbox(0, p.board_w, 0, p.board_d, z_board_bot, 0, p.board_r)
for (hx, hy) in holes:
    pcb = pcb.cut(cyl_z(p.hole_d, z_board_bot - 1, 1, hx, hy))
bodies = []
for part in PARTS:
    x = part["x"]
    if part["kind"] == "conn":
        w, d, h = part["body"]
        ov = part["overhang"]
        z0 = part["zc"] - h / 2
        if part["edge"] == "front":
            b = rbox(x - w / 2, x + w / 2, -ov, -ov + d, z0, z0 + h)
        else:
            b = rbox(x - w / 2, x + w / 2, p.board_d + ov - d, p.board_d + ov, z0, z0 + h)
    elif part["kind"] == "button":
        w, d, h = p.sw_body
        y_sw = p.act_len - p.act_tip_overhang          # body front face (inside the PCB edge)
        b = rbox(x - w / 2, x + w / 2, y_sw, y_sw + d, 0, h)
        b = b.union(cyl_y(1.9, -p.act_tip_overhang, y_sw + 0.01, x, p.act_axis_z))  # actuator Ø1.9
    else:
        w, d, h = p.led_body
        b = rbox(x - w / 2, x + w / 2, p.led_face_y, p.led_face_y + d, 0, h)
    bodies.append((part, b))
caps = [(pt, cap.translate((pt["x"], 0, p.act_axis_z))) for pt in PARTS if pt["kind"] == "button"]
pipes = [(pt, pipe.translate((pt["x"], 0, p.led_axis_z))) for pt in PARTS if pt["kind"] == "led"]

# ---------------------------------------------------------------- checks
results = []


def check(name, ok, detail):
    results.append(dict(check=name, ok=bool(ok), detail=detail))


def vol(a, b):
    try:
        return a.intersect(b).val().Volume()
    except Exception:
        return 0.0


shells = [("base", base), ("lid", lid)]
v = max(vol(pcb, s) for _, s in shells)
check("PCB does not touch shells (except bosses/posts contact faces)", v < 1e-3, f"overlap {v:.4f} mm3")
for part, b in bodies:
    v = max(vol(b, s) for _, s in shells)
    check(f"{part['name']}: body clear of case", v < 1e-3, f"overlap {v:.4f} mm3")
for part, c in caps + pipes:
    v = max(vol(c, s) for _, s in shells)
    check(f"{part['name']}: cap/pipe clear of case (free fit)", v < 1e-3, f"overlap {v:.4f} mm3")
    # retention: a cap/pipe translated forward by 0.3 mm must hit the skin (captured)
    v2 = max(vol(c.translate((0, -0.3, 0)), s) for _, s in shells)
    check(f"{part['name']}: retained by flange (cannot fall out)", v2 > 1e-3, f"forward-shift overlap {v2:.3f} mm3")
for part, b in caps:
    pass

# split line passes through every wall opening -> board drops straight in
for part in PARTS:
    if part["kind"] == "conn":
        lo, hi = part["zc"] - part["cut"][1] / 2, part["zc"] + part["cut"][1] / 2
        blo, bhi = part["zc"] - part["body"][2] / 2, part["zc"] + part["body"][2] / 2
        cw = part["cut"][0]; bw = part["body"][0]
        check(f"{part['name']}: cutout clears body by >= {p.cut_clear} mm",
              (cw - bw) / 2 >= p.cut_clear and blo - lo >= p.cut_clear and hi - bhi >= p.cut_clear,
              f"side {(cw-bw)/2:.2f}, below {blo-lo:.2f}, above {hi-bhi:.2f} mm")
        check(f"{part['name']}: top web above cutout >= 1.0 mm", z_top - hi >= 1.0, f"{z_top-hi:.2f} mm")
        face = (-part["overhang"]) if part["edge"] == "front" else (p.board_d + part["overhang"])
        recess = (face - oy0) if part["edge"] == "front" else (oy1 - face)
        check(f"{part['name']}: connector face recess from outer surface <= 2.0 mm", 0 <= recess <= 2.0, f"{recess:.2f} mm")
    elif part["kind"] == "button":
        lo, hi = p.act_axis_z - p.btn_pocket_d / 2, p.act_axis_z + p.btn_pocket_d / 2
    else:
        lo, hi = p.led_axis_z - p.pipe_pocket_d / 2, p.led_axis_z + p.pipe_pocket_d / 2
    check(f"{part['name']}: split line z={p.split_z} runs through its opening", lo < p.split_z < hi, f"opening z {lo:.2f}..{hi:.2f}")

# webs between neighbouring openings (through-cut widths)
for edge in ("front", "rear"):
    spans = []
    for part in PARTS:
        if part["edge"] != edge:
            continue
        w = part["cut"][0] if part["kind"] == "conn" else (p.btn_hole_d if part["kind"] == "button" else p.pipe_hole_d)
        spans.append((part["x"] - w / 2, part["x"] + w / 2, part["name"]))
    spans.sort()
    for a, b in zip(spans, spans[1:]):
        check(f"{edge}: web {a[2]} | {b[2]} >= 2.0 mm", b[0] - a[1] >= 2.0, f"{b[0]-a[1]:.2f} mm")
    check(f"{edge}: openings inside wall span", spans[0][0] - ix0 >= 2.0 and ix1 - spans[-1][1] >= 2.0,
          f"left margin {spans[0][0]-ix0:.2f}, right margin {ix1-spans[-1][1]:.2f} mm")

# part bodies vs mounting-hole keep-outs (2D)
for part, b in bodies:
    bb = b.val().BoundingBox()
    for (hx, hy) in holes:
        dx = max(bb.xmin - hx, 0, hx - bb.xmax)
        dy = max(bb.ymin - hy, 0, hy - bb.ymax)
        d = math.hypot(dx, dy)
        if d < p.keepout_d / 2 + 2:
            check(f"{part['name']}: clear of hole keep-out at ({hx},{hy})", d >= p.keepout_d / 2, f"{d - p.keepout_d/2:.2f} mm margin")

# tallest part vs roof
check("tallest part below roof", z_ceil - p.max_part_h >= p.top_clear - 1e-9, f"{z_ceil - p.max_part_h:.2f} mm clearance")

# button mechanics
gap_cap_act = (-p.act_tip_overhang) - y_flange_back
check("button: cap-to-actuator gap 0.15-0.35 mm", 0.15 <= gap_cap_act <= 0.35, f"{gap_cap_act:.2f} mm")
check("button: cap still proud when fully pressed", p.cap_proud - gap_cap_act - p.sw_travel >= 0.3,
      f"{p.cap_proud - gap_cap_act - p.sw_travel:.2f} mm proud at bottom of travel")
check("button: radial clearance shank/hole 0.25-0.4 mm (SLA cap in MJF wall)",
      0.25 <= (p.btn_hole_d - p.cap_shank_d) / 2 <= 0.4, f"{(p.btn_hole_d - p.cap_shank_d)/2:.2f} mm")
# LED
led_gap = p.led_face_y - (y_pskin_in + p.pipe_flange_t)
check("LED: pipe back face 0.05-1.0 mm in front of LED", 0.05 <= led_gap <= 1.0, f"{led_gap:.2f} mm")

# screw stack
z_head_seat = z_bot + p.cbore_h
z_tip = z_head_seat + p.screw_len
engage = z_tip - 0.0
check("screw: full insert engagement", engage >= p.insert_len - 0.2, f"{engage:.2f} mm into post (insert {p.insert_len})")
check("screw: tip does not bottom out", z_tip <= p.insert_hole_depth - 0.3, f"tip z={z_tip:.2f}, hole depth {p.insert_hole_depth}")
check("screw: material under head >= 2 mm", (z_board_bot - z_head_seat) >= 2.0, f"{z_board_bot - z_head_seat:.2f} mm")
check("foot pocket covers screw counterbore", p.foot_pocket_d > p.cbore_d + 1.0, f"pocket {p.foot_pocket_d} vs cbore {p.cbore_d}")
check("board-to-wall slack covers MJF tolerance", min(p.gap_side, p.gap_fr) * 2 > 0.43 * 2 - 0.0,
      f"side gaps {p.gap_side}, front/rear {p.gap_fr}; MJF +/-0.43 at 105 mm")

summary = dict(
    outer_mm=[round(ox1 - ox0, 2), round(oy1 - oy0, 2), round(z_top - z_bot, 2)],
    z_levels=dict(bottom=z_bot, floor_top=z_floor_top, pcb_bottom=z_board_bot, pcb_top=0.0,
                  split=p.split_z, ceiling=z_ceil, top=z_top),
    screw=f"4x M3x{p.screw_len:g} DIN912 socket head + 4x M3 brass insert (JLC3DP service)",
    feet=f"4x {p.foot_d:g} mm self-adhesive rubber feet (cover the screws)",
    passed=sum(r["ok"] for r in results), total=len(results),
    checks=results, params=P, parts=PARTS,
)
with open(os.path.join(OUT, "fit_report.json"), "w") as f:
    json.dump(summary, f, indent=1)

# ---------------------------------------------------------------- export
def exp(wp, name):
    cq.exporters.export(wp, os.path.join(OUT, name + ".step"))
    cq.exporters.export(wp, os.path.join(OUT, name + ".stl"), tolerance=0.02, angularTolerance=0.15)


exp(base, "kvm_case_base")
exp(lid, "kvm_case_lid")
exp(cap.translate((0, -oy0, 0)), "kvm_button_cap")
exp(pipe.translate((0, -oy0, 0)), "kvm_light_pipe")

asm = cq.Assembly()
asm.add(base, name="base", color=cq.Color(0.15, 0.15, 0.15))
asm.add(lid, name="lid", color=cq.Color(0.25, 0.25, 0.25))
asm.add(pcb, name="pcb", color=cq.Color(0.1, 0.5, 0.2))
for part, b in bodies:
    asm.add(b, name=part["name"].replace(" ", "_").replace("/", "_"), color=cq.Color(0.75, 0.75, 0.75))
for part, c in caps + pipes:
    asm.add(c, name=part["name"].replace(" ", "_") + "_loose", color=cq.Color(0.9, 0.9, 1.0))
asm.save(os.path.join(OUT, "kvm_assembly.step"))
cq.exporters.export(pcb, os.path.join(OUT, "kvm_pcb_dummy.stl"))
for i, (part, b) in enumerate(bodies):
    cq.exporters.export(b, os.path.join(OUT, f"_part_{i}.stl"))
for i, (part, c) in enumerate(caps + pipes):
    cq.exporters.export(c, os.path.join(OUT, f"_loose_{i}.stl"))

# PCB outline + holes + edge-part centre marks for KiCad (Edge.Cuts / User layer import)
sk = (cq.Workplane("XY").rect(p.board_w, p.board_d, centered=False).val())
dxf = cq.Workplane("XY").add(rbox(0, p.board_w, 0, p.board_d, -0.1, 0, p.board_r).faces(">Z").wires().vals())
for (hx, hy) in holes:
    dxf = dxf.add(cq.Workplane("XY").circle(p.hole_d / 2).translate((hx, hy, 0)).wires().vals())
cq.exporters.export(dxf, os.path.join(OUT, "kvm_pcb_outline.dxf"))

print(f"outer {summary['outer_mm']} mm; checks {summary['passed']}/{summary['total']} passed")
for r in results:
    if not r["ok"]:
        print("FAIL:", r["check"], "-", r["detail"])
