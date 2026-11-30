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

## L3 critical routing (in progress, 2026-11-29)
Done:
- Stackup JLC06161H-3313 from JLC's impedance calculator, layer roles L1 SIG / L2 GND / L3 HS stripline / L4 GND /
  L5 PWR / L6 SIG, impedance net classes and per-layer DRU widths (`pcb/scripts/stackup.py`, used by build_board.py):
  85 ohm Type-C SS (L1 0.1717 / L3 0.160), 100 ohm DP + AUX (0.1191 / 0.110), 90 ohm USB 2.0 (0.1537 / 0.142), gap 0.2032.
- TPD4E05U06 flow-through: NC pins 10/9/7/6 now carry the lane nets (TI's straight-through routing), S1 318/318.
- Router pipeline: `l3_export.py` (KiCad Python -> out/l3/geom.json), `l3_route.py` (.venv: grid 0.05 mm, pair routed
  as one fat centreline by A* on L1/L3 with vias, then split into P/N; render out/l3/l3_pairs.png). First trial:
  18 of 36 pair segments routed. place.py legalizer now caches courtyard offsets (same result, much faster).
Findings to settle before routing further (owner questions for the L3/L4 review):
1. DP output (U8 port C -> J4) is mirrored: entering J4's tails from the south needs a P/N swap on every pair and the
   lanes cross. Entering from the north (around the west end of the tail row, under the connector body on L3) keeps
   lane order and polarity. Plan: J4 ports face north for DP lanes.
2. The eight 0 R DP links R148-R155 (optional AC-cap positions from S1) and the AUX caps C142/C143 sit in that corridor;
   proposal: remove the 0 R links (DP sources AC-couple inside the Mac; HD3SS215 is a passive switch) or place them as
   pairs on the lane pitch.
3. Lane 1 (TX1/RX1) of each USB-C port has P/N in opposite order at J2/J3 and at the TMUX: one crossover per pair
   (4 in total) is unavoidable. Plan: turn the lane-1 ESD (D3/D5) 270 deg so it matches the connector and do the swap
   between ESD and TMUX with a two-via crossover macro (to write).
4. Mac A's lanes run ~35-41 mm to U8 with L3 sections; ML0/ML3 did not route in the first trial (congestion near U1).
Next: settle 1-2, crossover macro, write routes into the board (`l3_write.py`), `check_routing.py` (DRC 0, widths per
layer, P/N skew <= 0.15 mm, lengths report), USB 2.0 / CC / power paths, independent verifier.

## Review pages (claude.ai artifacts)
- Floorplan: https://claude.ai/artifact/Qic7nUcGB595M75gUZwGdJ
- Schematic: https://claude.ai/artifact/MR8uSPQDQdqe87CcbWKscn
