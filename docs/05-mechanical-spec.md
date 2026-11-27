# USB-C KVM — mechanical spec (rev A, JLC3DP printed case)

Source of truth: parametric CadQuery model `mechanical/case/kvm_case.py` (case rev A, 2026-11-27). This doc mirrors its parameters; if they differ, the script wins. Fit checks: 68/68 pass (see 07-verification-2026-11-27.md, R-CASE).

## Concept
- PCB with all LEDs, buttons and connectors soldered by JLCPCB on the board edges — no wires.
- Two-piece MJF clamshell (base + lid) split 1.2 mm above the PCB top. The split runs through every edge opening, so the board drops straight in and the button caps / light pipes are trapped when the lid closes.
- 4× M3×8 screws from underneath → base boss → PCB hole → brass insert in lid post. One set of screws clamps the board and closes the case. Rubber feet cover the screws.

## Coordinates
Origin = PCB front-left corner on the PCB top surface. X along front edge, Y toward rear, Z up.

## PCB
- 100 × 70 × 1.6 mm, corner radius 2. 4× Ø3.2 holes at (4,4), (96,4), (4,66), (96,66); Ø7 keep-out (bosses/posts land here, top and bottom).
- All components top side. Max height 5.7 mm (edge connectors); bottom side THT legs ≤2.0 mm.
- Height rules for the schematic/layout (roof is 6.7 mm above the PCB top):
  - Interior parts ≤5.0 mm: buck inductor, polymer/ceramic bulk caps (no tall electrolytics), crystals, fuse.
  - Bring-up headers (external Pico, debug) are **footprint only / not populated** on boards that go into the case; SWD and SPI-flash programming use pads (Tag-Connect or pogo), not pin headers.
  - Nothing within the Ø7 mm keep-outs around the 4 holes, top or bottom (bosses and posts land there).
- Keep the PD controller, muxes and redriver-class parts away from the front edge parts so the case vents (x 30–74, y 30–56) sit over the warm area (TPS65988, HD3SS215; floorplan checks this).
- Edge connectors placed so their face overhangs the PCB edge by **1.0 mm**.
- Outline DXF for KiCad: `mechanical/case/out/kvm_pcb_outline.dxf`.

### Front edge (Y = 0)
| Part | X | Notes |
|---|---|---|
| LED A, side-view SMD | 14 | emission axis 0.4 mm above PCB (CONFIRM) |
| Button A, right-angle tactile | 22 | actuator axis 1.75 mm, tip 0.5 mm past edge (CONFIRM) |
| LED B | 36 | |
| Button B | 44 | |
| USB-A keyboard, right-angle | 64 | |
| USB-A mouse, right-angle | 84 | |

### Rear edge (Y = 70)
| Part | X |
|---|---|
| USB-C power + service | 14 |
| USB-C Mac A | 38 |
| USB-C Mac B | 58 |
| DisplayPort | 80 |

## Case
| Item | Value |
|---|---|
| Outside | 105.5 × 75.0 × 15.8 mm, corner radius 3 |
| Wall / floor / roof | 2.0 / 2.0 / 2.0 mm |
| PCB edge to inner wall | 0.75 mm sides, 0.5 mm front/rear |
| Standoff (PCB bottom to floor) | 3.5 mm |
| Roof clearance over tallest part | 1.0 mm |
| Split line | 1.2 mm above PCB top |
| Connector cutouts (sized for plug overmolds) | USB-C 13.0×7.0 stadium; USB-A 16.0×8.5; DP 21.5×9.5 |
| Connector face recess | 1.5 mm behind outer surface |
| Vent slots | 5× 1.5 × 26 mm over x 30–74, y 30–56 (over TPS65988 + HD3SS215; floorplan F1 Q8) |
| Labels | debossed 0.4 mm on lid: A, B, KBD, MOUSE, PWR, MAC A, MAC B, DP |

## Buttons
- Right-angle tactile switch on PCB (JLC-soldered).
- SLA cap: Ø6.0 shank, 1.2 mm proud, Ø9.0 × 0.75 flange.
- Wall: Ø6.6 through hole in a 1.0 mm skin + Ø9.6 × 1.0 pocket from inside, split across lid and base.
- 0.25 mm cap-to-actuator gap; 0.7 mm still proud at full travel.
- Firmware: ~20 ms debounce; ignore both pressed; pressing the active side does nothing.

## LEDs
- Side-view LED on PCB edge (JLC-soldered).
- SLA clear light pipe Ø3.0 with Ø4.4 × 0.5 flange in a Ø4.8 × 0.6 split pocket; Ø3.3 hole through the skin.
- Pipe back face 0.6 mm in front of the LED. Front face flush, frosted.

## Fasteners
- 4× M3×8 DIN912 socket head.
- 4× M3 brass inserts in the lid posts (JLC3DP threaded-insert service; hole modelled Ø4.0 × 5.0 — CONFIRM with JLC3DP).
- Base: Ø3.4 clearance hole, Ø6.0 × 3.2 counterbore, Ø10.5 × 0.6 foot pocket.
- Stack-up: full 4 mm insert engagement, tip 0.9 mm short of hole bottom, 2.3 mm material under head.
- 4× Ø10 mm rubber feet.

## Materials / order
| Part | Material | Qty |
|---|---|---|
| Base | MJF PA12-HP, dyed black | 1 |
| Lid + 4 M3 inserts | MJF PA12-HP, dyed black | 1 |
| Button cap | SLA Black Resin (or Transparent 8001) | 2 |
| Light pipe | SLA Transparent 8001, frosted | 2 |

Tolerance: MJF ±0.3 mm (≤100 mm), ±0.4% beyond; SLA ±0.2 mm.

## Assembly
1. Drop caps and light pipes into the base front-wall half-pockets.
2. Lay PCB on the 4 bosses.
3. Fit lid.
4. 4× M3×8 from underneath; stick on feet.

## Workflow
1. Pick exact switch, LED and connector parts → update CONFIRM parameters → re-run script (all cutouts and checks follow).
2. Import DXF outline into KiCad; place edge parts at the X positions above with 1.0 mm overhang.
3. Export the PCB STEP from KiCad and overlay it on `kvm_assembly.step` to confirm.
4. Print one case set + order bare PCB to fit-check, then PCBA.
