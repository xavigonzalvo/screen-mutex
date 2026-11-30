# Project plan and PCB design process (rev A)

## End-to-end plan
| Stage | Content | Status |
|---|---|---|
| A. Requirements and architecture | Product design, chip choice, verification | Done (`docs/06`, `docs/07`) |
| B. Case | Parametric JLC3DP case, fit checks | Rev A model done; re-checked whenever the board changes |
| C. PCB | Phases F1 → L6 below | **F1 approved 2026-11-27; S1 closed 2026-11-28; L1 closed 2026-11-28; L2 approved 2026-11-29**; L3 in progress (see HANDOFF.md) |
| D. Parts and order | Buy TPS65988DH stock, JLC PCBA (5 boards) + 1 case set | After L6 |
| E. Firmware | RP2040 app, TPS65988 config (`docs/03`) | Can start in parallel with S1 |
| F. Bring-up | Ordered procedure, test points (`hardware/bringup.md`, written in L5) | When boards arrive |

## How every phase runs
1. **Do**: Claude builds the phase output with scripts in this repo (no hand edits).
2. **Check**: scripted checks that can FAIL (each new check is shown to fail on a deliberately broken input).
3. **Verify**: an independent reviewer (a separate Claude agent that did not do the work) checks the output against the phase gate and the sources; findings go back to step 1, max 3 rounds, then the owner decides.
4. **Owner checkpoint**: a review page (claude.ai artifact) with the board picture, labelled parts, open questions and the check results. The owner answers in chat or as page comments.
5. **Iterate**: Claude answers every comment, changes the scripts, republishes, and logs the round (`*/review-log.md`).
6. **Record and close**: decisions into `docs/06-design-review-merged.md` and the project docs, commit + push, phase marked approved here.

Same way of working as github.com/xavigonzalvo/rv1106-linux-board: every board change is made by a script in this repo, every phase ends with checks that can fail, and the owner reviews at checkpoints. Review pages are claude.ai artifacts; the owner comments on parts, questions or table rows, Claude reads the comment threads, answers, changes the scripts and republishes.

| Phase | What Claude does | Output | Gate |
|---|---|---|---|
| F1 Floorplan ✅ | Key parts at real package size, orientation, main buses as bundles; checks against the case model | `floorplan/floorplan.py`, `floorplan/out/` (placement.csv, buses.csv, checks.txt, floorplan.html) | 0 FAIL (on board, courtyard gaps, hole keep-outs, heights, edge parts = case model) → **CHECKPOINT F1: owner reviews the floorplan page** |
| F1.n Iterations | Read comments, answer, change the script, republish | updated page + `floorplan/review-log.md` | every comment answered or turned into a change; owner approves |
| S1 Schematic | Full schematic as code (SKiDL, one module per block), ERC, net checks against datasheets and the floorplan buses | `schematic/` | ERC clean or justified; every bus of F1 exists as nets; decoupling per datasheet |
| L1 Footprints ✅ | Footprints for every part (KiCad library or scripted from the datasheet drawing) | `footprints/` (gen_footprints.py, check_footprints.py 378/378, independent verifier) | every pad the netlist uses exists; dimensions re-measured |
| L2 Placement ✅ | Netlist → KiCad board from the approved floorplan; all passives placed | `pcb/scripts/`, renders, review page | DRC courtyards 0; floorplan positions kept or deviations recorded → **CHECKPOINT L2** |
| L3 Critical routing (in progress) | DP lanes (85–90 Ω Type-C side, 100 Ω after the mux), AUX, USB 2.0, CC, power paths | routed board, length/impedance report | length/skew/impedance rules met, DRC 0 |
| L4 Remaining routing + planes | The rest, pours, stitching | routed board, review page | 0 unconnected, DRC 0, all checks 0 FAIL → **CHECKPOINT L4** |
| L5 Review fixes | Owner and independent-verifier findings | fix review doc | every finding fixed or recorded |
| L6 Fabrication | Gerbers, drill, JLC BOM + CPL, renders, order notes; case STEP overlay | `pcb/fab/` | files regenerate from scripts; case fit checks still pass |

Tools: KiCad 10.0.8 (`kicad-cli`, `pcbnew` Python from the app bundle) on the Mac; footprint/schematic checks use the repo `.venv` (Python 3.12, skidl, pymupdf, cadquery).

## Current review
- L2 placement page: https://claude.ai/artifact/7BWrwYtZKeLmB41dQSsb2Z (source `pcb/out/placement-review.html`).
- F1 floorplan page: https://claude.ai/artifact/Qic7nUcGB595M75gUZwGdJ (round log in `floorplan/review-log.md`).
