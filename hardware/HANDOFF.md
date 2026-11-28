# Handoff: where the board work stands (2026-11-28)

Read this first in a new session, then `hardware/PLAN.md` ("How every phase runs").

## Status
- F1 floorplan: approved. `hardware/floorplan/` (95/95 checks, case-aware).
- S1 schematic: closed. `hardware/schematic/` (SKiDL, 221 parts, 191 nets, 318/318 checks, 7/7 mutations caught). Owner answers qs1–qs6 in `review/questions.json`; verifier findings in `review/findings.json`.
- Case: `mechanical/case/kvm_case.py` (68/68 fit checks). USB-C Mac ports = SHOU HAN TYPE-C 24P QT (C2681555), body 8.94 × 7.90 × 3.16 mm.
- Footprints started: `hardware/footprints/board.pretty/` — USB-C 24P done (gen + check scripts, 15/15).

## Next: L1 footprints, then L2 placement (owner checkpoint)
1. L1: every `board:` footprint named in `schematic/out/parts.csv` must exist in `hardware/footprints/board.pretty/`, either copied from the KiCad stock library or generated from the datasheet drawing with a check script (pattern: `gen_usbc24.py` / `check_usbc24.py`). Still `board:` / TBD: TPS65988 VQFN-56, TPD8S300 WQFN-20, TMUXHS4446 WQFN-40, TS3USB221A UQFN-10, HD3SS215 (RTQ), DP Molex 47272-0001, USB-A AF90, FHD4020S inductor, side-view LED, right-angle switch, and any other `board:` entry.
2. Close the remaining `TBD` LCSC numbers in `schematic/lib.py` PARTS (TPD8S300, TPD4E05U06, W25X20CL, LEDs, switches, 44.2k).
3. L2: netlist (`schematic/out/board.net`) → KiCad 7 board with the case DXF outline (`mechanical/case/out/`), parts at floorplan positions, 6-layer JLC stackup. Checks: DRC courtyards 0, positions match floorplan or deviations recorded, edge parts match the case model. Independent verifier, then a review page for the owner.

## Environment (what this work used)
- Python 3, KiCad 7 (`kicad-cli`), `pip install skidl==3.0.0 cadquery==2.8 pyvista playwright`.
- Regenerate: `cd hardware/schematic && python3 board.py && python3 check_schematic.py --mutate`; `cd hardware/floorplan && python3 floorplan.py`; `cd mechanical/case && python3 kvm_case.py`; `cd hardware/footprints && python3 gen_usbc24.py && python3 check_usbc24.py`.

## Review pages (claude.ai artifacts)
- Floorplan: https://claude.ai/artifact/Qic7nUcGB595M75gUZwGdJ
- Schematic: https://claude.ai/artifact/MR8uSPQDQdqe87CcbWKscn
