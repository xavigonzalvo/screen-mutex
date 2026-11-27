# Hardware (KiCad) — to come

Inputs already fixed for the PCB:
- Board outline and mounting holes: `../mechanical/case/out/kvm_pcb_outline.dxf` (import to Edge.Cuts). 100 × 70 × 1.6 mm, 4× Ø3.2 at 4 mm from the corners, Ø7 keep-out top and bottom.
- Edge-part positions and 1.0 mm connector overhang: `../docs/05-mechanical-spec.md`.
- Chip list and circuit requirements: `../docs/06-design-review-merged.md`.
- Stackup: JLC 6-layer impedance-controlled (e.g. JLC06161H-3313); Type-C → mux ~85–90 Ω diff, mux → DP 100 Ω, USB 2.0 90 Ω.
- All parts on the top side (single-sided JLC assembly).

After layout, export the PCB STEP and overlay it on `../mechanical/case/out/kvm_assembly.step` to confirm the fit.
