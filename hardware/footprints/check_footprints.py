"""L1 exit check: footprints against the schematic and the datasheet numbers. Exit 0 = all pass.

    python3 check_footprints.py            # writes check_footprints.log
    python3 check_footprints.py --mutate   # + shows that each check FAILs on a deliberately broken input

  F1  every footprint named in schematic/out/parts.csv resolves (KiCad stock library or board.pretty)
  F2  every schematic pin number of every part (lib.KIND pin table, NC pins included) is a pad of its footprint;
      pads with other names are only mechanical ones (MP, SH, unnamed)
  F3  no 'TBD' in any LCSC number or footprint name
  F4  custom footprints: spot pads, exposed pads, holes against EXPECTED (typed from the drawings, independent of
      gen_footprints.py), tolerance 0.005 mm
  F5  custom footprints: copper gap between pads of different numbers >= 0.15 mm (JLC SMD pad-to-pad), except
      pairs listed in JOINED (one lead, same net by the schematic)
  F6  custom footprints: silk width >= 0.15, silk >= 0.15 mm from every pad/hole; courtyard encloses all copper
  F7  exposed-pad paste coverage equals the TI stencil value (+/- 2 %)
Own s-expression parser, no KiCad Python needed; stock footprints are read from the KiCad app (KICAD_FP env to override).
"""
import csv, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCH = HERE.parent / "schematic"
sys.path.insert(0, str(SCH))
STOCK = Path(os.environ.get("KICAD_FP", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"))
TOL = 0.005

# ---------------------------------------------------------------------------------------------------- expected
# name -> dict(spots={pad: (x, y, w, h)}, ep={pad: (x, y, w, h)}, holes=[(x, y, drill_w, drill_h)], paste={pad: %})
EXPECTED = {
    # TPS65988 SLVSDB5 4223928/B: pad centres on a 6.7 square, 0.4 pitch, 0.7 x 0.2; EPs (TI 57/58/59)
    "TI_RSH0056E_VQFN-56_7x7mm_P0.4mm_3EP": dict(
        spots={"1": (-3.35, -2.6, 0.7, 0.2), "2": (-3.35, -2.2, 0.7, 0.2), "5": (-3.35, -1.0, 0.7, 0.2),
               "14": (-3.35, 2.6, 0.7, 0.2), "15": (-2.6, 3.35, 0.2, 0.7), "28": (2.6, 3.35, 0.2, 0.7),
               "29": (3.35, 2.6, 0.7, 0.2), "42": (3.35, -2.6, 0.7, 0.2), "43": (2.6, -3.35, 0.2, 0.7),
               "56": (-2.6, -3.35, 0.2, 0.7)},
        ep={"57": (-1.875, -1.45, 1.75, 2.6), "58": (-1.875, 1.475, 1.75, 2.55), "59": (1.05, 0.0, 3.4, 5.5)},
        paste={"57": 74.3, "58": 74.3, "59": 70.4}, count=56 + 3 + 4),
    # HD3SS215 SLAS971E 4219130/C: 7.8 square, 0.5 pitch, 0.6 x 0.24; EP 4.5 x 5.2; 69 %
    "TI_RTQ0056B_VQFN-56_8x8mm_P0.5mm_EP4.5x5.2mm": dict(
        spots={"1": (-3.9, -3.25, 0.6, 0.24), "14": (-3.9, 3.25, 0.6, 0.24), "15": (-3.25, 3.9, 0.24, 0.6),
               "29": (3.9, 3.25, 0.6, 0.24), "43": (3.25, -3.9, 0.24, 0.6), "56": (-3.25, -3.9, 0.24, 0.6)},
        ep={"57": (0, 0, 4.5, 5.2)}, paste={"57": 69.0}, count=57),
    # TMUXHS4446 SLASF51 4229203/A: 2.95 x 5.95, 14 + 6 per side, 0.45 x 0.2; EP 1.7 x 4.5; 76 %
    "TI_RET0040A_WQFN-40_3x6mm_P0.4mm_EP1.7x4.5mm": dict(
        spots={"1": (-1.475, -2.6, 0.45, 0.2), "14": (-1.475, 2.6, 0.45, 0.2), "15": (-1.0, 2.975, 0.2, 0.45),
               "20": (1.0, 2.975, 0.2, 0.45), "21": (1.475, 2.6, 0.45, 0.2), "34": (1.475, -2.6, 0.45, 0.2),
               "35": (1.0, -2.975, 0.2, 0.45), "40": (-1.0, -2.975, 0.2, 0.45)},
        ep={"41": (0, 0, 1.7, 4.5)}, paste={"41": 76.2}, count=41),
    # TPD8S300 SLVSDD6B 4222676/A: 2.8 square, 0.4 pitch, 0.6 x 0.2; EP 1.7; 78 %
    "TI_RUK0020B_WQFN-20_3x3mm_P0.4mm_EP1.7x1.7mm": dict(
        spots={"1": (-1.4, -0.8, 0.6, 0.2), "5": (-1.4, 0.8, 0.6, 0.2), "6": (-0.8, 1.4, 0.2, 0.6),
               "11": (1.4, 0.8, 0.6, 0.2), "16": (0.8, -1.4, 0.2, 0.6), "20": (-0.8, -1.4, 0.2, 0.6)},
        ep={"21": (0, 0, 1.7, 1.7)}, paste={"21": 77.9}, count=21),
    # TPD4E05U06 SLVSBO7O 4220328/A: rows 0.835 apart, pitch 0.5, 0.565 x 0.2, GND 0.565 x 0.4; pin 10 opposite pin 1
    "TI_DQA0010A_USON-10_1x2.5mm_P0.5mm": dict(
        spots={"1": (-0.4175, -1.0, 0.565, 0.2), "3": (-0.4175, 0, 0.565, 0.4), "5": (-0.4175, 1.0, 0.565, 0.2),
               "6": (0.4175, 1.0, 0.565, 0.2), "8": (0.4175, 0, 0.565, 0.4), "10": (0.4175, -1.0, 0.565, 0.2)},
        ep={}, count=10),
    # Molex SD-47272-001 rev D sheet 1, origin = front face centre: peg 4.30 in; slots 0.90 / 7.68 behind the peg
    "DisplayPort_Molex_47272-0001": dict(
        spots={"1": (5.5, -14.58, 0.28, 2.4), "12": (0.0, -14.58, 0.28, 2.4), "20": (-4.0, -14.58, 0.28, 2.4)},
        holes=[(0, -4.30, 1.40, 1.40), (-8.25, -5.20, 0.60, 1.70), (8.25, -5.20, 0.60, 1.70),
               (-8.25, -11.98, 0.60, 2.20), (8.25, -11.98, 0.60, 2.20)], ep={}, count=25),
    # ALPS SKRT land dimensions: 3.2 / 0.75 / 0.6 / 1.8 terminals (inner edges kept), 5.0 / 2.4 / 1.3 x 0.9 brackets, 3.3 field, Ø0.9 4.25
    "SW_ALPS_SKRTLAE010_SidePush": dict(
        spots={"1": (-1.1325, -2.10, 0.565, 1.80), "2": (0.0, -2.10, 0.60, 1.80), "MP": (1.85, -0.09, 1.30, 0.78)},  # 1/3 0.75 -> 0.565, MP 0.9 -> 0.78 (0.25 hole clearance)
        holes=[(-2.125, -1.20, 0.9, 0.9), (2.125, -1.20, 0.9, 0.9)], ep={}, count=7, extent=(5.0, 3.3)),
    # ROHM SML-A12 Sn-plated pattern: 0.6 x 0.8 pads, 0.9 gap, 2.1 overall; pads on the 0.68 body block behind the lens
    "LED_ROHM_SML-A12_SideView_1.6x1.15mm": dict(
        spots={"1": (0.75, -0.81, 0.6, 0.8), "2": (-0.75, -0.81, 0.6, 0.8)}, ep={}, count=2, extent=(2.1, 0.8)),  # cathode +x, lens +y
}
JOINED = {"TI_RSH0056E_VQFN-56_7x7mm_P0.4mm_3EP": {("1", "2"), ("3", "4"), ("11", "12"), ("13", "14")}}  # one lead each
MECH = {"MP", "SH", ""}


# ---------------------------------------------------------------------------------------------------- parsing
TOK = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))')


def sexpr(text):
    stack, cur, pos = [], [], 0
    while pos < len(text):
        m = TOK.match(text, pos)
        if not m:
            break
        pos = m.end()
        lp, rp, q, a = m.groups()
        if lp:
            stack.append(cur); cur = []
        elif rp:
            done = cur; cur = stack.pop(); cur.append(done)
        elif q is not None:
            cur.append(q)
        elif a is not None:
            cur.append(a)
    return cur[0]


def kids(node, tag):
    return [c for c in node if isinstance(c, list) and c and c[0] == tag]


def kid(node, tag):
    k = kids(node, tag)
    return k[0] if k else None


def load(path):
    t = sexpr(Path(path).read_text())
    pads, silk, crt = [], [], []
    for p in kids(t, "pad"):
        at = kid(p, "at"); size = kid(p, "size"); lay = kid(p, "layers")
        x, y = float(at[1]), float(at[2]); rot = float(at[3]) if len(at) > 3 else 0.0
        w, h = float(size[1]), float(size[2])
        if round(rot) % 180 == 90:
            w, h = h, w
        drill = kid(p, "drill")
        d = None
        if drill:
            vals = [v for v in drill[1:] if not isinstance(v, list)]
            if vals and vals[0] == "oval":
                d = (float(vals[1]), float(vals[2]))
            elif vals:
                d = (float(vals[0]), float(vals[0]))
            if d and round(rot) % 180 == 90:
                d = (d[1], d[0])
        layers = lay[1:] if lay else []
        pads.append(dict(num=p[1], type=p[2], x=x, y=y, w=w, h=h, drill=d, layers=layers,
                         cu=any("Cu" in l for l in layers)))
    for tag in ("fp_line", "fp_rect", "fp_circle", "fp_poly", "fp_arc"):
        for g in kids(t, tag):
            layer = kid(g, "layer")[1]
            st = kid(g, "stroke"); w = float(kid(st, "width")[1]) if st else float((kid(g, "width") or [0, 0])[1])
            pts = []
            for k in ("start", "end", "center", "mid"):
                v = kid(g, k)
                if v:
                    pts.append((float(v[1]), float(v[2])))
            if tag == "fp_poly":
                pts = [(float(q[1]), float(q[2])) for q in kid(g, "pts")[1:]]
            item = dict(tag=tag, w=w, pts=pts)
            if layer == "F.SilkS":
                silk.append(item)
            if layer == "F.CrtYd":
                crt.append(item)
    return dict(pads=pads, silk=silk, crt=crt)


def resolve(fp):
    lib, name = fp.split(":", 1)
    p = HERE / "board.pretty" / f"{name}.kicad_mod" if lib == "board" else STOCK / f"{lib}.pretty" / f"{name}.kicad_mod"
    return p if p.exists() else None


# ---------------------------------------------------------------------------------------------------- geometry
def gap(a, b):
    gx = abs(a["x"] - b["x"]) - (a["w"] + b["w"]) / 2
    gy = abs(a["y"] - b["y"]) - (a["h"] + b["h"]) / 2
    return max(gx, gy) if (gx > 0 or gy > 0) else min(gx, gy)


def seg_rect_dist(p0, p1, r):
    """distance from segment p0-p1 to axis-aligned rect r=(x0,y0,x1,y1); sampled (fine enough at 0.01 mm)."""
    n = max(2, int(((p1[0] - p0[0]) ** 2 + (p1[1] - p0[1]) ** 2) ** 0.5 / 0.01))
    best = 9e9
    for i in range(n + 1):
        x = p0[0] + (p1[0] - p0[0]) * i / n; y = p0[1] + (p1[1] - p0[1]) * i / n
        dx = max(r[0] - x, 0, x - r[2]); dy = max(r[1] - y, 0, y - r[3])
        best = min(best, (dx * dx + dy * dy) ** 0.5)
    return best


def silk_segments(item):
    t, pts = item["tag"], item["pts"]
    if t == "fp_line":
        return [(pts[0], pts[1])]
    if t == "fp_rect":
        (x0, y0), (x1, y1) = pts[0], pts[1]
        return [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]
    if t == "fp_circle":
        (cx, cy), (ex, ey) = pts[0], pts[1]
        r = ((ex - cx) ** 2 + (ey - cy) ** 2) ** 0.5
        return [((cx - r, cy), (cx + r, cy)), ((cx, cy - r), (cx, cy + r))]
    return list(zip(pts, pts[1:]))


# ---------------------------------------------------------------------------------------------------- checks
def run(parts, kinds, fps):
    res = []

    def add(code, ok, msg):
        res.append((code, ok, msg))

    import lib
    # F1 / F3
    by_fp = {}
    for r in parts:
        by_fp.setdefault(r["footprint"], []).append(r)
        add("F3", "TBD" not in r["lcsc"] and "TBD" not in r["footprint"], f"{r['ref']}: no TBD (LCSC '{r['lcsc']}', {r['footprint']})")
    for fp, rows in sorted(by_fp.items()):
        add("F1", fp in fps, f"{fp} resolves ({len(rows)} parts: {','.join(x['ref'] for x in rows[:6])}{'...' if len(rows) > 6 else ''})")
    # F2
    for fp, rows in sorted(by_fp.items()):
        if fp not in fps:
            continue
        names = {p["num"] for p in fps[fp]["pads"] if p["cu"] or p["type"] == "np_thru_hole"}
        for kind in sorted({r["kind"] for r in rows}):
            want = {n for n, _, _ in kinds[kind][1]}
            miss = sorted(want - names, key=lambda s: (len(s), s))
            extra = sorted(names - want - MECH)
            add("F2", not miss and not extra, f"{fp} / {kind}: schematic pins {len(want)}, missing {miss or '-'}, unexpected pads {extra or '-'}")
    # F4-F7 on custom footprints
    for name, exp in EXPECTED.items():
        fp = fps.get(f"board:{name}")
        add("F4", fp is not None, f"{name}: present")
        if fp is None:
            continue
        cu = [p for p in fp["pads"] if p["cu"]]
        named = {}
        for p in cu:
            named.setdefault(p["num"], []).append(p)
        add("F4", len(cu) == exp["count"], f"{name}: {exp['count']} copper pads ({len(cu)})")
        for k, (x, y, w, h) in {**exp["spots"], **exp.get("ep", {})}.items():
            ok = any(abs(p["x"] - x) < TOL and abs(p["y"] - y) < TOL and abs(p["w"] - w) < TOL and abs(p["h"] - h) < TOL
                     for p in named.get(k, []))
            got = [(round(p["x"], 3), round(p["y"], 3), p["w"], p["h"]) for p in named.get(k, [])]
            add("F4", ok, f"{name}: pad {k} at ({x}, {y}) {w} x {h}  (got {got})")
        for (x, y, dw, dh) in exp.get("holes", []):
            ok = any(p["drill"] and abs(p["x"] - x) < TOL and abs(p["y"] - y) < TOL and abs(p["drill"][0] - dw) < TOL
                     and abs(p["drill"][1] - dh) < TOL for p in fp["pads"])
            add("F4", ok, f"{name}: hole {dw} x {dh} at ({x}, {y})")
        if "extent" in exp:
            ex = max(p["x"] + p["w"] / 2 for p in cu if p["type"] == "smd") - min(p["x"] - p["w"] / 2 for p in cu if p["type"] == "smd")
            ey = max(p["y"] + p["h"] / 2 for p in cu if p["type"] == "smd") - min(p["y"] - p["h"] / 2 for p in cu if p["type"] == "smd")
            add("F4", abs(ex - exp["extent"][0]) < TOL and abs(ey - exp["extent"][1]) < TOL, f"{name}: SMD land extent {exp['extent']} ({ex:.3f} x {ey:.3f})")
        # F5
        joined = JOINED.get(name, set())
        mn, worst = 9.0, None
        for i in range(len(cu)):
            for j in range(i + 1, len(cu)):
                a, b = cu[i], cu[j]
                if a["num"] == b["num"] or (a["num"], b["num"]) in joined or (b["num"], a["num"]) in joined:
                    continue
                if a["num"] in MECH and b["num"] in MECH:
                    continue
                g = gap(a, b)
                if g < mn:
                    mn, worst = g, (a["num"], b["num"])
        add("F5", mn >= 0.15 - 1e-6, f"{name}: min copper gap {mn:.3f} mm >= 0.15 (pads {worst})")
        # F6
        holes = [p for p in fp["pads"] if p["cu"] or p["drill"]]
        dmin, wmin = 9.0, 9.0
        for s in fp["silk"]:
            wmin = min(wmin, s["w"])
            for a, b in silk_segments(s):
                for p in holes:
                    r = (p["x"] - p["w"] / 2, p["y"] - p["h"] / 2, p["x"] + p["w"] / 2, p["y"] + p["h"] / 2)
                    dmin = min(dmin, seg_rect_dist(a, b, r) - s["w"] / 2)
        add("F6", wmin >= 0.15 - 1e-6 and dmin >= 0.15 - 1e-3, f"{name}: silk width {wmin:.2f}, silk-to-copper {dmin:.3f} mm")
        cr = [q for c in fp["crt"] for q in c["pts"]]
        if cr:
            cx0, cx1 = min(q[0] for q in cr), max(q[0] for q in cr)
            cy0, cy1 = min(q[1] for q in cr), max(q[1] for q in cr)
            inside = all(cx0 <= p["x"] - p["w"] / 2 and p["x"] + p["w"] / 2 <= cx1 and cy0 <= p["y"] - p["h"] / 2
                         and p["y"] + p["h"] / 2 <= cy1 for p in holes)
        else:
            inside = False
        add("F6", inside, f"{name}: courtyard encloses all copper")
        # F7
        paste = [p for p in fp["pads"] if p["layers"] == ["F.Paste"]]
        for k, pct in exp.get("paste", {}).items():
            ep = named[k][0]
            r = (ep["x"] - ep["w"] / 2, ep["y"] - ep["h"] / 2, ep["x"] + ep["w"] / 2, ep["y"] + ep["h"] / 2)
            area = sum(q["w"] * q["h"] for q in paste if r[0] <= q["x"] <= r[2] and r[1] <= q["y"] <= r[3])
            got = 100 * area / (ep["w"] * ep["h"])
            inside = all(r[0] - 1e-6 <= q["x"] - q["w"] / 2 and q["x"] + q["w"] / 2 <= r[2] + 1e-6 and
                         r[1] - 1e-6 <= q["y"] - q["h"] / 2 and q["y"] + q["h"] / 2 <= r[3] + 1e-6
                         for q in paste if r[0] <= q["x"] <= r[2] and r[1] <= q["y"] <= r[3])
            add("F7", abs(got - pct) <= 2.0 and inside and "F.Paste" not in ep["layers"],
                f"{name}: EP {k} paste {got:.1f} % (TI {pct} %), apertures inside the pad, no paste on the pad itself")
    return res


def inputs():
    import lib
    parts = list(csv.DictReader(open(SCH / "out" / "parts.csv")))
    fps = {}
    for fp in {r["footprint"] for r in parts} | {f"board:{n}" for n in EXPECTED}:
        p = resolve(fp)
        if p:
            fps[fp] = load(p)
    return parts, lib.KIND, fps


def report(res, quiet=False):
    nf = sum(not ok for _, ok, _ in res)
    if not quiet:
        for code, ok, msg in res:
            print(("PASS " if ok else "FAIL ") + code + "  " + msg)
        print(f"check_footprints: {len(res) - nf} pass, {nf} fail")
    return nf


def mutate(parts, kinds, fps):
    import copy
    cases = []
    def m_unresolved(P, K, F):
        F = dict(F); F.pop("board:TI_RUK0020B_WQFN-20_3x3mm_P0.4mm_EP1.7x1.7mm"); return P, K, F
    def m_pad_renamed(P, K, F):
        F = copy.deepcopy(F); F["board:TI_RET0040A_WQFN-40_3x6mm_P0.4mm_EP1.7x4.5mm"]["pads"][4]["num"] = "99"; return P, K, F
    def m_tbd(P, K, F):
        P = copy.deepcopy(P); P[0]["lcsc"] = "TBD"; return P, K, F
    def m_moved(P, K, F):
        F = copy.deepcopy(F)
        for p in F["board:DisplayPort_Molex_47272-0001"]["pads"]:
            if p["num"] == "1":
                p["x"] += 0.05
        return P, K, F
    def m_gap(P, K, F):
        F = copy.deepcopy(F)
        for p in F["board:TI_RTQ0056B_VQFN-56_8x8mm_P0.5mm_EP4.5x5.2mm"]["pads"]:
            if p["num"] in ("2", "3"):
                p["h"] = 0.40
        return P, K, F
    def m_silk(P, K, F):
        F = copy.deepcopy(F)
        F["board:TI_RUK0020B_WQFN-20_3x3mm_P0.4mm_EP1.7x1.7mm"]["silk"].append(dict(tag="fp_line", w=0.15, pts=[(-1.4, -1.2), (1.4, -1.2)]))
        return P, K, F
    def m_paste(P, K, F):
        F = copy.deepcopy(F)
        F["board:TI_RSH0056E_VQFN-56_7x7mm_P0.4mm_3EP"]["pads"] = [p for p in F["board:TI_RSH0056E_VQFN-56_7x7mm_P0.4mm_3EP"]["pads"]
                                                                   if not (p["layers"] == ["F.Paste"] and p["x"] > 1.5 and p["y"] > 1.5)]
        return P, K, F
    for code, f in (("F1", m_unresolved), ("F2", m_pad_renamed), ("F3", m_tbd), ("F4", m_moved), ("F5", m_gap),
                    ("F6", m_silk), ("F7", m_paste)):
        res = run(*f(parts, kinds, fps))
        hit = any(not ok and c == code for c, ok, _ in res)
        print(f"mutation {f.__name__:15s}: {'detected (' + code + ' FAIL as expected)' if hit else 'NOT DETECTED'}")
        cases.append(hit)
    return all(cases)


if __name__ == "__main__":
    P, K, F = inputs()
    res = run(P, K, F)
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        nf = report(res)
        ok_mut = mutate(P, K, F) if "--mutate" in sys.argv else True
    (HERE / "check_footprints.log").write_text(buf.getvalue())
    print(buf.getvalue())
    sys.exit(1 if nf or not ok_mut else 0)
