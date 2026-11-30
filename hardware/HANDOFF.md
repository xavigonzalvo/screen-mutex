# Handoff: where the board work stands (2026-11-29)

Start here in a new session, then read `hardware/PLAN.md` ("How every phase runs").

## Status
| Phase | State | Where |
|---|---|---|
| F1 floorplan | approved 2026-11-27; edge-part bodies updated in L1 (95/95) | `hardware/floorplan/` |
| S1 schematic | closed 2026-11-28 (318/318, 7/7 mutations); L1 closed all TBD LCSC numbers, LED resistor 1 k -> 100 R | `hardware/schematic/` |
| Case | 68/68 with the real DP (6.65 mm), ALPS SKRTLAE010 switch (axis 1.7) and ROHM SML-A12 LED; outer 105.5 x 75.0 x 16.75 | `mechanical/case/kvm_case.py` |
| **L1 footprints** | **closed 2026-11-28**: 378/378, 7/7 mutations, independent verifier (one LED finding, fixed) | `hardware/footprints/README.md` |
| **L2 placement** | **approved 2026-11-29** (round 1: new switch + LED, LEDs 0.2 mm in); 135/135, 7/7 mutations, two verifier rounds | `hardware/pcb/`, `hardware/pcb/review-log.md` |

## L2 outcome (owner answers in `hardware/pcb/review-log.md`)
Review page: https://claude.ai/artifact/7BWrwYtZKeLmB41dQSsb2Z (source `hardware/pcb/out/placement-review.html`).
Taller case accepted; switch -> ALPS SKRTLAE010 (C110293), LED -> ROHM SML-A12WTT86 yellow (C47126704) with 220 R;
RP2040/hub moves and port front-end orientation approved; USB-C local DRC rule to be confirmed in JLC DFM at L6.
Open item for L6: the switch bracket pads sit 0.30 mm from the front edge (JLC minimum).

## Environment (Mac)
- KiCad 10.0.8 at /Applications/KiCad (copied from the Homebrew cask DMG; the cask's own installer needs sudo).
- poppler + python@3.12 via Homebrew; repo `.venv` (Python 3.12): skidl 3.0.0, pymupdf, pillow, numpy, cadquery 2.8.
- Run:
  - `cd hardware/schematic && ../../.venv/bin/python board.py && ../../.venv/bin/python check_schematic.py --mutate`
  - `cd hardware/footprints && ../../.venv/bin/python gen_footprints.py && ../../.venv/bin/python check_footprints.py --mutate`
  - `cd hardware/floorplan && ../../.venv/bin/python floorplan.py`; `cd mechanical/case && ../../.venv/bin/python kvm_case.py`
  - pcb: see `hardware/pcb/README.md` (KiCad's bundled Python).
- Datasheets are not in the repo; each footprint docstring cites the document, page and drawing number.

## Next after L2 approval: L3 critical routing
Fix the JLC 6-layer stackup (JLC06161H-3313) and trace geometry for 85-90 ohm (Type-C side), 100 ohm (after the mux),
90 ohm USB 2.0; thermal vias / DRAIN pours for U1 (TPS65988 layout guide 11.10); silk cleanup comes after routing.

## Review pages (claude.ai artifacts)
- Floorplan: https://claude.ai/artifact/Qic7nUcGB595M75gUZwGdJ
- Schematic: https://claude.ai/artifact/MR8uSPQDQdqe87CcbWKscn
