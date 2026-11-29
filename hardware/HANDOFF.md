# Handoff: where the board work stands (2026-11-28, end of day)

Start here in a new session (Claude Code on a clone of this repo), then read `hardware/PLAN.md` ("How every phase runs").
The owner wants to continue from the plan without manual steps: download datasheets yourself, run the checks, and stop only at the owner checkpoints the plan names (L2 placement review, L4 routing review).

## Status
| Phase | State | Where |
|---|---|---|
| F1 floorplan | approved 2026-11-27 | `hardware/floorplan/` (95/95 checks, reads the case model) |
| S1 schematic | closed 2026-11-28 | `hardware/schematic/` (SKiDL, 221 parts, 191 nets, 318/318 checks, 7/7 mutations). Owner answers in `review/questions.json`, verifier findings in `review/findings.json`, history in `review-log.md` |
| Case | 68/68 fit checks | `mechanical/case/kvm_case.py` |
| **L1 footprints** | **in progress** | `hardware/footprints/board.pretty/` |
| L2 placement | next (owner checkpoint) | — |

## L1 progress
Done:
- `USB_C_24P_SHOUHAN_TYPE-C-24P-QT` (J2, J3; LCSC C2681555), generated from the datasheet p6 layout by `gen_usbc24.py`, checked by `check_usbc24.py` (15/15). Body 8.94 × 7.90 × 3.16 mm, already in the case model and floorplan.
- Copied unchanged from the owner's proven rv1106 board (`xavigonzalvo/rv1106-linux-board`, `design/pcb/board.pretty/`): `TI_RSE0010A_UQFN-10_1.5x2mm_P0.5mm` (TS3USB221A), `USB_A_AF90_WJDG_RightAngle_THT` (USB-A), `L_FHD4020S_4.0x4.0mm` (buck inductor).
- 18 footprint types come from the KiCad stock library (passives, SOT-23-5/6, crystal, SMA, fuse, header, HRO TYPE-C-31-M-12, RP2040 QFN-56 EP3.2, USB2512B QFN-36).

To do (download each PDF into a scratch folder, read the package / land-pattern pages at full resolution with `pdftoppm -r 600`, then generate + check like `gen_usbc24.py`):
| Ref | Part | Footprint name in `schematic/lib.py` | Datasheet | Notes |
|---|---|---|---|---|
| U1 | TPS65988DHRSHR (C2156209) | `board:TI_RSH0056_VQFN-56_7x7mm_P0.4mm` | https://www.ti.com/lit/ds/symlink/tps65988.pdf (mechanical pages at the end, ~p76-82) | **Three exposed pads, not one:** GND/thermal = pin 59, DRAIN1 = pin 58, DRAIN2 = pin 57 (schematic already has all three). Land pattern 0.4 mm pitch, pads ~0.7 × 0.2, row span ~6.7. Pads 57/58/59 solder-mask defined; paste 75 % on 57/58, 70 % on 59. DRAIN1/DRAIN2 never tied to each other or GND; bottom-layer DRAIN pours (layout guide §11.10). |
| U8 | HD3SS215IRTQR (C2674393) | stock `QFN-56-1EP_8x8mm_P0.5mm_EP5.6x5.6mm` — **verify EP size** | https://www.ti.com/lit/ds/symlink/hd3ss215.pdf | |
| U5, U6 | TMUXHS4446RETR (C35471229) | `board:TI_RET0040A_WQFN-40_6x3mm` — **verify package name and size** | https://www.ti.com/lit/ds/symlink/tmuxhs4446.pdf | |
| U3, U4 | TPD8S300RUKR | `board:TI_RUK0020A_WQFN-20_3x3mm_P0.4mm` | https://www.ti.com/lit/ds/symlink/tpd8s300.pdf | LCSC number still TBD |
| D3–D6 | TPD4E05U06DQAR | stock `USON-10_2.5x1.0mm_P0.5mm` — verify pin map (flow-through) | https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf | LCSC TBD |
| U2, U15 | W25X20CLUXIG | stock `Winbond_USON-8-1EP_3x2mm...` — verify | Winbond W25X20CL datasheet | LCSC TBD |
| J4 | Molex 47272-0001 (C587824) | `board:DisplayPort_Molex_47272-0001` | Molex sales drawing (molex.com part 472720001) | check against case model (rear edge x = 80) |
| SW1, SW2 | **chosen:** XKB TS-1109TP-B (LCSC C1121892), SMD right-angle with bracket, 6.4 × 4.8 × 3.15 mm | `board:SW_RightAngle_TBD` → rename | https://datasheet.lcsc.com/lcsc/2110111930_XKB-Connection-TS-1109TP-B_C1121892.pdf | set `act_axis_z` (CONFIRM) in `kvm_case.py`, re-run case checks |
| D1, D2 (LEDs) | **chosen:** Everlight 99-218 side-view white (JLC C710224, 99-218GUN2C/L6575G6J7U37/TR8-T(DQD)), SMD 3.8 × 0.9 mm | `LED_SMD:LED_0603_1608Metric_TBD_sideview` → replace | family drawing: https://xonstorage.blob.core.windows.net/pdf/everlight_99218glm2c4048nfltr8tts_apr22_xonlink.pdf | set `led_axis_z`, `led_body` (CONFIRM) in `kvm_case.py`; LED resistor value for its Vf |

Also close the remaining `TBD` LCSC numbers in `schematic/lib.py` PARTS (TPD8S300, TPD4E05U06, W25X20CL, crystal 2, 44.2k).

L1 exit check (write `hardware/footprints/check_footprints.py`): every footprint in `schematic/out/parts.csv` resolves (stock lib or `board.pretty`); every schematic pin number of every part exists as a pad in its footprint; no `TBD` in LCSC or footprint names. Then an independent verifier agent re-measures each generated footprint against its datasheet.

## Then L2 placement (owner checkpoint)
Netlist `schematic/out/board.net` → KiCad 7 board with the case outline (`mechanical/case/out/*.dxf`), parts at the floorplan positions (`hardware/floorplan/`), JLC 6-layer stackup. Checks: courtyard DRC 0; positions match floorplan or deviations recorded; edge parts match the case model. Independent verifier, then a review page (claude.ai artifact or HTML) for the owner's comments. The rv1106 repo has the placement scripts and checks to copy the pattern from (`design/pcb/`).

## Environment
- Python 3, KiCad 7 (`kicad-cli`), poppler (`pdftoppm`), `pip install skidl==3.0.0 cadquery==2.8 pyvista playwright`.
- Regenerate and check:
  - `cd hardware/schematic && python3 board.py && python3 check_schematic.py --mutate`
  - `cd hardware/floorplan && python3 floorplan.py`
  - `cd mechanical/case && python3 kvm_case.py`
  - `cd hardware/footprints && python3 gen_usbc24.py && python3 check_usbc24.py`
- Commits: end messages with the session's attribution lines.

## Review pages (claude.ai artifacts)
- Floorplan: https://claude.ai/artifact/Qic7nUcGB595M75gUZwGdJ
- Schematic: https://claude.ai/artifact/MR8uSPQDQdqe87CcbWKscn
