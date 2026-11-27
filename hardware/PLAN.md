# PCB design process (rev A)

Same way of working as github.com/xavigonzalvo/rv1106-linux-board: every board change is made by a script in this repo, every phase ends with checks that can fail, and the owner reviews at checkpoints. Review pages are claude.ai artifacts; the owner comments on parts, questions or table rows, Claude reads the comment threads, answers, changes the scripts and republishes.

| Phase | What Claude does | Output | Gate |
|---|---|---|---|
| F1 Floorplan | Key parts at real package size, orientation, main buses as bundles; checks against the case model | `floorplan/floorplan.py`, `floorplan/out/` (placement.csv, buses.csv, checks.txt, floorplan.html) | 0 FAIL (on board, courtyard gaps, hole keep-outs, heights, edge parts = case model) → **CHECKPOINT F1: owner reviews the floorplan page** |
| F1.n Iterations | Read comments, answer, change the script, republish | updated page + `floorplan/review-log.md` | every comment answered or turned into a change; owner approves |
| S1 Schematic | Full schematic as code (SKiDL, one module per block), ERC, net checks against datasheets and the floorplan buses | `schematic/` | ERC clean or justified; every bus of F1 exists as nets; decoupling per datasheet |
| L1 Footprints | Footprints for every part (KiCad library or scripted from the datasheet drawing) | `pcb/board.pretty/` | every pad the netlist uses exists; dimensions re-measured |
| L2 Placement | Netlist → KiCad board from the approved floorplan; all passives placed | `pcb/scripts/`, renders, review page | DRC courtyards 0; floorplan positions kept or deviations recorded → **CHECKPOINT L2** |
| L3 Critical routing | DP lanes (85–90 Ω Type-C side, 100 Ω after the mux), AUX, USB 2.0, CC, power paths | routed board, length/impedance report | length/skew/impedance rules met, DRC 0 |
| L4 Remaining routing + planes | The rest, pours, stitching | routed board, review page | 0 unconnected, DRC 0, all checks 0 FAIL → **CHECKPOINT L4** |
| L5 Review fixes | Owner and independent-verifier findings | fix review doc | every finding fixed or recorded |
| L6 Fabrication | Gerbers, drill, JLC BOM + CPL, renders, order notes; case STEP overlay | `pcb/fab/` | files regenerate from scripts; case fit checks still pass |

Tools: KiCad 7 (`kicad-cli`, `pcbnew` Python) in the Claude workspace; files open in KiCad 10 on the Mac.

## Current review
- F1 floorplan page: https://claude.ai/artifact/Qic7nUcGB595M75gUZwGdJ (round log in `floorplan/review-log.md`).
