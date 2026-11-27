# Hardware (KiCad) — to come

Rev A is both the product prototype and the test vehicle (no separate test board). Inputs already fixed:

## Mechanical (must match the case)
- Board outline and mounting holes: `../mechanical/case/out/kvm_pcb_outline.dxf` → Edge.Cuts. 100 × 70 × 1.6 mm, 4× Ø3.2 at 4 mm from the corners, Ø7 keep-out top and bottom.
- Edge-part X positions and 1.0 mm connector overhang past the PCB edge: `../docs/05-mechanical-spec.md`.
  - Front (Y=0): LED 14, button 22, LED 36, button 44, USB-A 64, USB-A 84.
  - Rear (Y=70): USB-C power/service 14, USB-C Mac A 38, USB-C Mac B 58, DisplayPort 80.
- Height: edge connectors ≤5.7 mm, everything else ≤5.0 mm; bottom side THT legs ≤2.0 mm.
- All parts top side (single-sided JLC assembly). Bring-up headers footprint-only.
- After layout, export the PCB STEP and overlay it on `../mechanical/case/out/kvm_assembly.step`. If an edge part's real dimensions differ, update its CONFIRM values in `../mechanical/case/kvm_case.py` and re-run (fit checks must stay 68/68).

## Electrical
- Chip list, circuit requirements and switching sequence: `../docs/06-design-review-merged.md`.
- Stackup: JLC 6-layer impedance-controlled (e.g. JLC06161H-3313); Type-C → mux ~85–90 Ω diff, mux → DP 100 Ω, USB 2.0 90 Ω.
- Draw each Mac port as an identical, self-contained block (USB-C receptacle, TPD8S300, TMUXHS4446, TPS65988 port signals) so a rev B PD-controller swap stays local.

## Design for bring-up
- Port A testable on its own.
- 0 Ω links to isolate the HD3SS215 path, the TS3USB221A path and each I2C bus.
- Test pads: CC1/CC2 (both ports), AUX, monitor HPD and per-port HPD, I2C, mux select/enable lines, every power rail.
- TPS65988 SPI flash programming pads; RP2040 SWD (Tag-Connect TC2030 or pads), BOOTSEL and RUN pads.
- Unpopulated header footprint for an external Raspberry Pi Pico.
