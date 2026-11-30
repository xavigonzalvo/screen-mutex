# L2 placement review log

## Round 0 (2026-11-28) - built, checked, verified, page published
- Board built from the S1 netlist with the L1 footprints; 221 parts + 4 holes + 3 fiducials.
- `check_placement.py`: 135/135 pass, 7/7 mutations detected.
- Found while placing (all in `out/deviations.csv`): U16 moved 1 mm (real J1 courtyard); RP2040 flash U15 moved behind
  the MCU (QSPI pins face the rear); crystals Y1/Y2 moved next to their XTAL pins (7.3 -> 2.6 mm); TMUXHS4446 U6/U7 +90
  (real 3 x 6 package); flow-through ESD D3-D6 east-west, 0.5 mm outward.
- Owner questions Q1-Q7 on the page (case height for the 6.65 mm DP receptacle, 6.3 mm switch, LED stock and resistor,
  RP2040 corner, TMUX/ESD orientation, USB-C local DRC rule, what is left for L3-L5).

### Independent verifier (round 0)
- Should-fix, all done: lane ESD D3/D4 and D5/D6 were on the wrong sides (lanes would cross) -> swapped; U11 hub +90
  (upstream west to U10, downstream south to J5/J6) with Y2 at its new XTAL side; pull/strap/series parts now sit at the
  end with the fewest pins (R168/R169 at U11, R159/R160 at U10, button/LED parts at SW/D, not halfway).
- Notes acted on: TPD8S300 U4/U5 -90 (connector side north); floorplan markers TP1/TP2/R1 recorded in deviations.csv;
  `missing_courtyard` was 'ignore' in the generated .kicad_pro -> now 'error'; USB-A body width 13.1 -> 14.3 (F.Fab of the
  proven footprint) in the case model and floorplan (case 68/68, floorplan 95/95).
- Noted for the owner / fab: D1/D2 pads and SW1/SW2 peg holes are exactly 0.3 mm from the board edge (JLC minimum).

## Round 1 (2026-11-29) - owner answers ("ok to all" on Claude's proposals)
- Q1 accept the taller case (DP receptacle 6.65 mm, outer height 16.75).
- Q2 replace the TS-1109TP-B with a low-profile right-angle switch that JLC stocks.
- Q3 replace the Everlight 99-218 with an in-stock side-view LED, preferably green/amber (Vf ~2 V), resistor re-sized.
- Q4 approve the RP2040 flash / crystal / hub moves.  Q5 approve the port front-end orientation.
- Q6 accept the local USB-C rule; confirm in JLC DFM at L6.
- Q8 pull the LEDs 0.2 mm in from the front edge (switch margin redone with the new switch).
- Applied: ALPS SKRTLAE010 (C110293) and ROHM SML-A12WTT86 (C47126704) footprints from their drawings (cross-checked
  with JLC's EasyEDA footprints/3D models); ALPS outer terminals 0.75 -> 0.565 and bracket pads 0.9 -> 0.78 on the
  guide-hole side for the 0.25 hole clearance; LED resistor 220 R; case: button axis 1.7, body 0.60 in, tip 0.24 past
  the edge, cap flange 1.0 (gap 0.26), LED face 0.2 in (68/68); floorplan 95/95; L1 381/381; L2 135/135, 7/7 mutations.
- Round-1 verifier on the two new footprints: LED cathode was mirrored (JLC's view has the lens at -y; ours +y) ->
  pad 1 moved to +x; switch confirmed (origin, actuator side, numbering, 1.7 mm axis).
- L2 closed 2026-11-29 (owner: "ok to all").
