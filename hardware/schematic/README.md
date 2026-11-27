# Schematic (phase S1): SKiDL source and KiCad netlist, rev A

The board is described in Python with **SKiDL 3.0.0** (same approach as rv1106-linux-board). Running it writes a KiCad netlist; there is no drawn schematic. The netlist is the hand-off to footprints (L1) and placement (L2).

## Run
```
python3 board.py                      # build, SKiDL ERC, write out/board.net, parts.csv, nets.csv
python3 check_schematic.py --mutate   # gate S1 self-check + proof that each check can fail
python3 make_review.py                # review page out/schematic-review.html
```

## Files
| File | Content |
|---|---|
| `lib.py` | Symbol pin tables, each with its cited pin-out source; entries marked VERIFY are checked by the independent verifier. Part/value table (LCSC, MPN, footprint). Net registry and `part()` helper: every pin must be connected or explicitly NC. |
| `blocks.py` | One function per block: `power`, `mac_port` (instantiated twice, identical), `pd`, `video`, `usb2`, `mcu`. |
| `board.py` | Top level: builds all blocks, runs ERC, writes `out/`. |
| `ref_connections.csv` | Hand-written expected connections, each citing a datasheet pin table or the Type-C / DP pin-out. Checked against the netlist, not generated from the code. |
| `check_schematic.py` | Gate check with its own netlist parser. C1 expected connections, C2 no single-node nets, C3 decoupling on every IC supply net, C4 floorplan parts present, C5 every floorplan bus carried by nets, C6 Mac A and Mac B blocks identical, C7 every rail has a source. `--mutate` breaks the netlist 7 ways and shows each check FAILs. |
| `out/board.net` | KiCad netlist. |
| `out/parts.csv`, `out/nets.csv` | Flat listings for review. |
| `out/check.txt` | Last check run. |

## Design choices encoded here (see docs/06 for the decisions)
- **Mux control:** TMUXHS4446 in GPIO mode (MODE0 = 0). CONF2 = 0, CONF1 = DP mode, CONF0 = orientation, driven by TPS65988 GPIO12–15 events through fitted 0 Ω; RP2040 GPIO20–23 can drive them instead through DNP 0 Ω (bring-up fallback). 100 k pull-downs give CONF = 000 (all switches open, powered down) until driven.
- **HPD:** monitor HPD → HD3SS215 HPDC → HPDA/HPDB → TPS65988 HPD1/HPD2; the unselected port is held low by 100 k. The MCU sequences a switch with HD3SS215 OE (break-before-make) and senses HPD on GPIO17.
- **TPS65988 boot:** SPI flash present (SPI_POCI pulled high), ADCIN1 DIV 0.441 → BP_WaitFor3V3_External; ADCIN2 DIV 0.091 → I²C address bits 000b / 100b. Unused PP_HV tied to GND per the pin table.
- **USB hub:** USB2512B CFG_SEL = 00 (internal defaults), held in reset and VBUS_DET low until the MCU has selected a Mac (controlled host attach).
- **Bring-up:** test pads on rails, CC, I²C, HPD, SWD, RUN, UART, BOOTSEL; 1×8 debug header footprint (DNP).

## Last run
See `out/check.txt`.
