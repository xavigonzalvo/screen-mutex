"""Stackup, layer roles and net classes (layout phase L3). Imported by build_board.py (and the routing scripts).

Stackup: JLC06161H-3313 (JLC's standard 6-layer 1.6 mm build, finished 1.54 mm +/-10 %), numbers from the JLC
impedance calculator (jlcpcb.com/pcb-impedance-calculator, read 2026-11-29): L1/L6 1 oz (0.035), 3313 prepreg 0.0994
(Er 4.1), L2-L3 and L4-L5 cores 0.55 (inner Cu 0.0152), 2116 prepreg 0.1088 (Er 4.16) between L3 and L4.

Layer roles: L1 parts + short high-speed (microstrip over L2), L2 GND, L3 high-speed stripline (between L2 and L4),
L4 GND, L5 power pours (3V3, 5 V), L6 low-speed + test pads. JLC's L3 widths assume solid references on both L2 and L4,
so L4 is GND (the F1 floorplan's tentative "L4 power / L5 GND" is swapped; recorded in docs/06).

Impedance widths (JLC calculator, edge gap 0.2032 mm = 8 mil):
                    L1 (ref L2)   L3 (ref L2/L4)
  85 ohm diff         0.1717        0.1600
  90 ohm diff         0.1537        0.1420
  100 ohm diff        0.1191        0.1100
"""

GAP = 0.2032

STACKUP = """		(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (color "Green") (thickness 0.0152) (material "LPI") (epsilon_r 3.8) (loss_tangent 0))
			(layer "F.Cu" (type "signal") (thickness 0.035))
			(layer "dielectric 1" (type "prepreg") (thickness 0.0994) (material "3313 RC57%") (epsilon_r 4.1) (loss_tangent 0.02))
			(layer "In1.Cu" (type "power") (thickness 0.0152))
			(layer "dielectric 2" (type "core") (thickness 0.55) (material "FR4 NP-155F") (epsilon_r 4.6) (loss_tangent 0.02))
			(layer "In2.Cu" (type "signal") (thickness 0.0152))
			(layer "dielectric 3" (type "prepreg") (thickness 0.1088) (material "2116 RC54%") (epsilon_r 4.16) (loss_tangent 0.02))
			(layer "In3.Cu" (type "power") (thickness 0.0152))
			(layer "dielectric 4" (type "core") (thickness 0.55) (material "FR4 NP-155F") (epsilon_r 4.6) (loss_tangent 0.02))
			(layer "In4.Cu" (type "power") (thickness 0.0152))
			(layer "dielectric 5" (type "prepreg") (thickness 0.0994) (material "3313 RC57%") (epsilon_r 4.1) (loss_tangent 0.02))
			(layer "B.Cu" (type "signal") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "Green") (thickness 0.0152) (material "LPI") (epsilon_r 3.8) (loss_tangent 0))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
			(copper_finish "ENIG")
			(dielectric_constraints no)
			(impedance_controlled yes)
		)
"""

LAYER_NAMES = {"F.Cu": "L1.SIG", "In1.Cu": "L2.GND", "In2.Cu": "L3.HS", "In3.Cu": "L4.GND", "In4.Cu": "L5.PWR",
               "B.Cu": "L6.SIG"}

# class -> dict(width per layer {"F.Cu": w, "In2.Cu": w}, gap, clearance to other nets, patterns)
CLASSES = {
    "TYPEC_SS": dict(z="85 ohm diff", w={"F.Cu": 0.1717, "In2.Cu": 0.1600}, gap=GAP, clearance=0.30,
                     patterns=["MAC?_CTX*", "MAC?_CRX*"]),
    "DP_100": dict(z="100 ohm diff", w={"F.Cu": 0.1191, "In2.Cu": 0.1100}, gap=GAP, clearance=0.30,
                   patterns=["MAC?_ML*", "DP_ML*", "DPJ_ML*"]),
    "AUX_100": dict(z="100 ohm diff", w={"F.Cu": 0.1191, "In2.Cu": 0.1100}, gap=GAP, clearance=0.20,
                    patterns=["MAC?_AUX_*", "DP_AUX_P", "DP_AUX_N", "DP_AUX_P_SW", "DP_AUX_N_SW"]),
    "USB_90": dict(z="90 ohm diff", w={"F.Cu": 0.1537, "In2.Cu": 0.1420}, gap=GAP, clearance=0.20,
                   patterns=["MAC?_USB_D?", "HUB_UP_D?", "KBD_D?", "MOUSE_D?", "J1_D?", "RP_USB_D?"]),
    "CC_SBU": dict(z="single, 24 V tolerant side", w={"F.Cu": 0.20, "In2.Cu": 0.20}, gap=None, clearance=0.20,
                   patterns=["MAC?_CC?", "MAC?_C_CC?", "MAC?_SBU?", "MAC?_C_SBU?", "J1_CC?"]),
    "XTAL": dict(z="crystal", w={"F.Cu": 0.15, "In2.Cu": 0.15}, gap=None, clearance=0.30,
                 patterns=["RP_XIN", "RP_XOUT", "RP_XOUT_R", "HUB_XI", "HUB_XO"]),
    "PWR": dict(z="power", w={"F.Cu": 0.50, "In2.Cu": 0.50}, gap=None, clearance=0.20,
                patterns=["VBUS_IN", "VBUS_5V", "VBUS_KBD", "VBUS_MOUSE", "VBUS_MACA", "VBUS_MACB", "DP_PWR",
                          "BUCK_SW", "PD_LDO_3V3", "RP_1V1"]),
}
DEFAULT = dict(w=0.15, clearance=0.127)
VIA_HS = (0.40, 0.20)        # diameter, drill (JLC 6-layer: 0.15 drill / 0.25 pad allowed; 0.2/0.4 keeps margin)
VIA_PWR = (0.60, 0.30)


def dru_rules():
    """Per-layer widths and gaps for the impedance classes (KiCad DRU; later rules win)."""
    out = []
    for name, c in CLASSES.items():
        for layer, w in c["w"].items():
            lines = [f'(rule "{name} {c["z"]} on {layer}"', f'  (layer "{layer}")',
                     f'  (condition "A.NetClass == \'{name}\'")',
                     f'  (constraint track_width (min {w - 0.01:.4f}mm) (opt {w:.4f}mm) (max {w + 0.02:.4f}mm))']
            if c["gap"]:
                lines.append(f'  (constraint diff_pair_gap (min {c["gap"] - 0.01:.4f}mm) (opt {c["gap"]:.4f}mm) (max {c["gap"] + 0.02:.4f}mm))')
                lines.append('  (constraint diff_pair_uncoupled (max 3mm))')
            out.append("\n".join(lines) + ")")
        out.append(f'(rule "{name} to other nets"\n  (condition "A.NetClass == \'{name}\' && B.NetClass != \'{name}\' && B.Type != \'Pad\'")\n'
                   f'  (constraint clearance (min {c["clearance"]:.3f}mm)))')
    return "\n\n".join(out) + "\n"


def project_classes():
    classes = [{"name": "Default", "clearance": DEFAULT["clearance"], "track_width": DEFAULT["w"],
                "via_diameter": 0.40, "via_drill": 0.20, "diff_pair_width": 0.15, "diff_pair_gap": GAP,
                "microvia_diameter": 0.3, "microvia_drill": 0.1, "wire_width": 6, "bus_width": 12,
                "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
                "priority": 2147483647}]
    pats = []
    for i, (name, c) in enumerate(CLASSES.items()):
        via = VIA_PWR if name == "PWR" else VIA_HS
        classes.append({"name": name, "clearance": min(c["clearance"], 0.20), "track_width": c["w"]["F.Cu"],
                        "via_diameter": via[0], "via_drill": via[1],
                        "diff_pair_width": c["w"]["F.Cu"], "diff_pair_gap": c["gap"] or GAP, "diff_pair_via_gap": 0.25,
                        "microvia_diameter": 0.3, "microvia_drill": 0.1, "wire_width": 6, "bus_width": 12,
                        "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)",
                        "priority": i})
        pats += [{"netclass": name, "pattern": p} for p in c["patterns"]]
    return {"classes": classes, "netclass_patterns": pats, "meta": {"version": 4}}
