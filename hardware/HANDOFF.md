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
- Stackup JLC06161H-3313 (JLC impedance calculator), layers L1 SIG / L2 GND / L3 HS / L4 GND / L5 PWR / L6 SIG,
  impedance classes + per-layer DRU widths (`pcb/scripts/stackup.py`): 85 ohm Type-C SS 0.1717/0.160, 100 ohm DP+AUX
  0.1191/0.110, 90 ohm USB 2.0 0.1537/0.142 (L1/L3), gap 0.2032.
- Owner (L3): 0 R DP links R148-R155 removed (DP_ML nets now U8 -> J4 direct; 213 parts, 183 nets, S1 317/317);
  J4 entered from the north (keeps lane order and P/N; from the south the bundle is mirrored).
- TPD4E05U06 flow-through pins carry the lane nets; each ESD channel's P/N pin order chosen so connector -> ESD needs no
  swap. Lane-1 ESD (D3/D5) at 270 deg. Remaining unavoidable crossover: TX1 of each port (TMUX side).
- Placement: high-speed lane corridors in place.py (no free parts in them), AUX AC caps fixed in the AUX lane;
  legalizer now ~10 s (courtyard offsets cached). check_placement 133/133 (TPD8S300/TPS65988 cap distance allowances
  recorded with reasons).
- Router prototype (`l3_export.py`, `l3_route.py`): pair = fat centreline (A* on L1/L3 with vias), split into P/N;
  ports with direction (J2/J3 rear row exits toward the connector face; J4 from the north); pass-through ESD; crossover
  macro; rip-up/retry passes. Result: all 32 pair segments find a path (pass 5), lengths/skew reported.
Not production quality yet (do not write to the board as is): P/N tapers fold where a path doubles back near a port,
TX1 crossover finds no site (lines cross), some rear-row lanes loop on L1 under the USB-C shell (needs an L1 keep-out
under connector bodies except the via-escape strip), no length/skew tuning, no DRC loop. Next: either finish the
router (keep-outs, 45-degree centreline + proper P/N construction, crossover at a layer change, skew bumps, write +
DRC loop) or route the 16 DP/USB-C pairs interactively in KiCad on these rules and verify with the scripted checks.

## Review pages (claude.ai artifacts)
- Floorplan: https://claude.ai/artifact/Qic7nUcGB595M75gUZwGdJ
- Schematic: https://claude.ai/artifact/MR8uSPQDQdqe87CcbWKscn
