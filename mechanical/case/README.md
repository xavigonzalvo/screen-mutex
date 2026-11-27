# USB-C KVM case — rev A

Parametric CadQuery model. The PCB and every edge part come from the same parameters as the case, so they always match. Run `python kvm_case.py` to rebuild and re-run the 68 fit checks; results go to `out/fit_report.json`.

## Files (out/)
| File | Order from | Material | Qty |
|---|---|---|---|
| kvm_case_base.step / .stl | JLC3DP | MJF PA12-HP, dyed black | 1 |
| kvm_case_lid.step / .stl | JLC3DP, **with M3 threaded inserts in the 4 post holes** | MJF PA12-HP, dyed black | 1 |
| kvm_button_cap.step / .stl | JLC3DP | SLA Black Resin (or Transparent 8001) | 2 |
| kvm_light_pipe.step / .stl | JLC3DP | SLA Transparent 8001, matte/frosted | 2 |
| kvm_pcb_outline.dxf | import into KiCad Edge.Cuts | 100 × 70 mm, 4× Ø3.2 holes | — |
| kvm_assembly.step | reference only (case + dummy PCB + part envelopes) | — | — |

Hardware: 4× M3×8 DIN912 socket-head screws, 4× Ø10 mm self-adhesive rubber feet (they cover the screw heads).

## Key numbers
- Outside 105.5 × 75.0 × 15.8 mm. Wall/floor/roof 2.0 mm.
- Origin = PCB front-left corner, PCB top surface. PCB sits on 4 bosses (3.5 mm standoff); lid posts clamp it from above.
- Split line 1.2 mm above PCB top: runs through every connector cutout, button pocket and light-pipe pocket → board drops straight in, caps and pipes are trapped when the lid closes.
- Edge-part X centres (mm): front LED 14, button 22, LED 36, button 44, USB-A 64, USB-A 84; rear USB-C 14, 38, 58, DisplayPort 80.
- All edge connectors overhang the PCB edge by 1.0 mm (footprint placement). Faces sit 1.5 mm behind the outer surface; cutouts are sized for plug overmolds.
- Max component height 5.7 mm above PCB (roof clearance 1.0 mm). Bottom side: THT legs ≤ 2.0 mm.

## Values to confirm against the chosen parts (marked CONFIRM in the script)
Switch actuator axis height (1.75 mm) and tip overhang past PCB edge (0.5 mm); side-view LED emission height (0.4 mm); connector body sizes; JLC3DP insert hole size for M3 inserts (modelled Ø4.0 × 5.0 deep). Change the parameter, re-run, and all cutouts, caps and checks follow.

## Assembly
1. Drop 2 button caps and 2 light pipes into their half-pockets in the base front wall.
2. Lay the PCB on the 4 bosses (connectors into the rear half-cutouts).
3. Put the lid on (captures caps/pipes, posts land on the PCB).
4. 4× M3×8 from underneath into the lid inserts. Stick on the feet.
