import glob, os
import pyvista as pv
pv.OFF_SCREEN = True
OUT = "out"
R = lambda f: pv.read(f)
base, lid, pcb = R(f"{OUT}/kvm_case_base.stl"), R(f"{OUT}/kvm_case_lid.stl"), R(f"{OUT}/kvm_pcb_dummy.stl")
parts = [R(f) for f in sorted(glob.glob(f"{OUT}/_part_*.stl"))]
loose = [R(f) for f in sorted(glob.glob(f"{OUT}/_loose_*.stl"))]
CASE, LID, PCB, PART, LOOSE = "#3c3f44", "#4a4e54", "#1f7a3a", "#c9c9c9", "#cfe0ff"


def plotter(title):
    p = pv.Plotter(off_screen=True, window_size=(1400, 950))
    p.set_background("white")
    p.add_text(title, font_size=12, color="black")
    return p


def add(p, m, color, shift=(0, 0, 0), **kw):
    p.add_mesh(m.translate(shift, inplace=False), color=color, smooth_shading=False, **kw)


def scene(fname, title, explode, cam):
    p = plotter(title)
    e = 30 if explode else 0
    add(p, base, CASE)
    add(p, pcb, PCB, (0, 0, e * 0.4))
    for m in parts:
        add(p, m, PART, (0, 0, e * 0.4))
    for m in loose:
        add(p, m, LOOSE, (0, -10 if explode else 0, e * 0.4))
    add(p, lid, LID, (0, 0, e))
    p.camera_position = cam
    p.camera.zoom(1.25)
    p.screenshot(fname)
    p.close()


iso_front = [(-70, -150, 110), (50, 35, 5), (0, 0, 1)]
iso_rear = [(180, 230, 100), (50, 35, 0), (0, 0, 1)]
scene("renders/render_exploded.png", "Exploded: lid | PCB with JLC-soldered parts | button caps + light pipes | base", True, iso_front)
scene("renders/render_assembled_front.png", "Assembled, front: light pipes, buttons A/B, USB-A keyboard + mouse", False, iso_front)
scene("renders/render_assembled_rear.png", "Assembled, rear: USB-C power/service, Mac A, Mac B, DisplayPort", False, iso_rear)


def section(fname, x, title, fy=35, zoom=1.3):
    p = plotter(title)
    for m, c in [(base, CASE), (lid, LID), (pcb, PCB)] + [(m, PART) for m in parts] + [(m, LOOSE) for m in loose]:
        try:
            cut = m.clip_closed_surface(normal="x", origin=(x, 0, 0))
            if cut.n_points:
                cut = cut.clip_closed_surface(normal="-x", origin=(x + 0.8, 0, 0))
        except Exception:
            cut = m.clip(normal="-x", origin=(x, 0, 0))
        if cut.n_points:
            add(p, cut, c)
    p.camera_position = [(x - 160, fy, 1), (x, fy, 1), (0, 0, 1)]
    p.enable_parallel_projection()
    p.camera.zoom(zoom)
    p.screenshot(fname)
    p.close()


section("renders/render_section_button.png", 22.0001, "Section at button A (x=22): cap captured in split pocket, 0.25 mm to switch", fy=4, zoom=4.5)
section("renders/render_section_screw.png", 4.0001, "Section at screw post (x=4): counterbore + boss | PCB | lid post with brass insert hole", fy=8, zoom=3.5)
print("ok")
