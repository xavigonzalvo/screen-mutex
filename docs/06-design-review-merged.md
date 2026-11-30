# Design review: Claude rev 0 vs "Dual-MacBook USB-C KVM PCB Design" (alternative)

Date: 2026-11-27. **Current source of truth for electronics and the development plan.** Supersedes conflicting items in 01, 02 and 04. The alternative design is in `alternative-design-dual-macbook-kvm.md`.

## Decisions log (2026-11-27)
| Decision | Choice | Why |
|---|---|---|
| Video output | DisplayPort receptacle on the box + user-supplied **active DP→HDMI 2.0 (4K60) cable** to the monitor | Monitor is HDMI-only; avoids an on-board DP→HDMI converter with vendor firmware |
| Video mux | **HD3SS215IRTQR** (industrial grade; passive, switches lanes + AUX + HPD) | ≤4K60 target; LCSC-friendly; TDP20MB421 + TMUX1574 dropped |
| PD controller | **TI TPS65988DH**, one dual-port chip, soldered by JLC | VQFN, TI config GUI, LCSC stock (C2156209). NRND accepted → buy all prototype quantity up front |
| Single-port alternative (2× Infineon CYPD5137 CCG5C) | **Not used in rev A**; rev B fallback | Active part, but needs SDK firmware build, no CCG5C kit, not at LCSC (MOQ 100–200 at distributors) |
| Separate front-end test board / plug-in PD module | **Not used** | A test board is ~¼ of the final board; JLC respins are cheap → rev A full board is the test vehicle |
| Floorplan F1 r1 (Q1, Q2, Q4, Q8) | HD3SS215IRTQR; TPS65988 between the Mac ports (rot −90) with the Mac A DP lanes on an inner stripline where low-speed nets cross; USB-C 24-pin and DP receptacles top-mount SMT with THT shell legs; lid vents moved to x 30–74, y 30–56 | Owner answers 2026-11-27, see hardware/floorplan/review-log.md |

Note: the TPS65988 already gives each Mac an independent port (own CC negotiation, orientation, DP Alt Mode state). A dual-port chip does not couple the two Macs.

## Target monitor
Samsung, ~1 year old, **HDMI input only**. Video target ≤ **4K60 8-bit** → 4× HBR2 (17.28 Gbps) is enough (4K60 needs ~12.8–14.3 Gbps).

## Item by item
| Area | Decision |
|---|---|
| PD / Alt Mode controller | TPS65988DH (VQFN-56 7×7). Each port UFP_D, DP Alt Mode, **pin assignment C only** (multi-function preferred = 0). Config from TPS65988X-CONFIG, stored in SPI flash. |
| PD config storage | SPI flash W25X20CL (2 Mbit; TI minimum 64 kB) + programming pads. |
| Orientation mux | TMUXHS4446 ×2 (sink mapping table), CONF0/CONF1 driven by TPS65988 GPIO12–15 (MCU GPIO20–23 via DNP 0 Ω as fallback). |
| DP 2:1 mux | HD3SS215: lanes + AUX + HPD; SEL from MCU. |
| HPD | Monitor HPD → MCU (pulldown + clamp) → TPS65988 GPIO3/GPIO4 (HPD inputs in sink mode) → Status/Attention VDMs to the active Mac; inactive Mac sees HPD low. |
| DP receptacle | DP_PWR 3.3 V via SY6280 switch U9, ILIM 0.62 A (also powers active DP→HDMI cables), CONFIG1/2, AUX AC caps + bias resistors, 0 Ω main-link links (AC-cap footprints if needed). |
| USB 2.0 | Each Mac's D+/D− → TS3USB221A (OE + SEL from MCU) → USB2512B hub (reset from MCU) → 2× USB-A. |
| USB-A power | Current-limited load switches on each USB-A VBUS. |
| Power | Own USB-C 5 V input (5.1 kΩ Rd per CC, read CC to confirm 3 A). Budget ~7–8 W. Mac VBUS isolated: TPS65988 sink-only, no power path to the 5 V rail, no back-feed between Macs. |
| ESD / OVP | TPD8S300 per Mac port (CC/SBU 24 V short protection; TPS65988 CC pins rated 6 V; set RPD_G to avoid double Rd). TPD4E05U06 on high-speed lanes. ESD on USB-A and power port. |
| MCU | RP2040 + QSPI flash; USB to the power/service port (27 Ω series); SWD pads; BOOTSEL/RUN pads. |
| Switching | 9-step break-before-make (below). |
| Stackup | JLC 6-layer impedance (e.g. JLC06161H-3313); Type-C → mux ~85–90 Ω diff, mux → DP 100 Ω, USB 2.0 90 Ω. |
| Mechanics | JLC3DP case rev A; board outline, holes, edge parts and height limits in 05-mechanical-spec.md. |
| Charging | Later revision. |

## Switching sequence (A → B)
1. MCU tells TPS65988 port A: HPD low (Mac A sees the display unplugged).
2. Disable USB switch (TS3USB221A OE).
3. Disable/park DP path.
4. Wait for settle intervals.
5. Select B on HD3SS215 (lanes, AUX, HPD) and TS3USB221A.
6. Enable DP path.
7. Pass monitor HPD state to TPS65988 port B → Mac B trains the link.
8. Enable USB; reset hub if needed.
9. LED B on, LED A off; save selection.
At no time do both Macs drive a shared high-speed or sideband line.

## Development plan (rev A = test vehicle)
1. **Buy parts:** TPS65988DHRSHR ×10–15 (LCSC C2156209) into JLC parts pre-order so PCBA uses them.
2. **Cable check now:** Mac → USB-C-to-DP adapter → active DP→HDMI 2.0 cable → monitor at 4K60.
3. **Optional PD check on TPS65988EVM:** the EVM is built as a dual-port *laptop/source* (DP input → source-side muxes TUSB546/HD3SS3412 → Type-C), so it can confirm that a Mac negotiates DP Alt Mode with a TPS65988 configured as UFP_D (pin assignment C, HPD), but it **cannot pass video from a Mac to a monitor**. Useful for building and debugging the config file before boards arrive.
4. **Pick edge parts** (right-angle switch, side-view LED, 24-pin USB-C, DP, USB-A) with datasheet drawings → update CONFIRM values in `mechanical/case/kvm_case.py` → re-run fit checks.
5. **Schematic + layout** in KiCad from the DXF outline; each Mac port drawn as an identical self-contained block (connector, TPD8S300, TMUXHS4446, PD-controller port signals) so a rev B PD swap stays local.
6. **Design-for-bring-up on rev A:** port A testable alone; 0 Ω links to isolate HD3SS215 and TS3USB221A paths and I2C buses; test pads on CC1/CC2, AUX, HPD (monitor + per port), I2C, mux selects, every rail; PD SPI-flash and SWD pads; unpopulated header footprint for an external Pico.
7. **Order 5 assembled boards** (JLC PCBA) + one case set (JLC3DP). Fit-check board in case.
8. **Bring-up:** rails → MCU/SWD → buttons/LEDs → PD config → Mac A DP Alt Mode → video A → video B → switching → USB → UF2 update path.
9. **If the TPS65988 front end fails:** rev B replaces the PD block with 2× CCG5C (hand-soldered or consigned); rest of the board and the case unchanged.

## Product notes
- Needs full-featured USB-C cables Mac → box; active DP→HDMI 2.0 cable box → monitor.
- External display limits: base M1/M2 = 1; base M3 = 2 with lid closed; base M4/M5 = 2 with lid open.
- macOS rearranges windows when the inactive Mac loses the display (not solved).

## Core chip list (frozen for rev A schematic)
| Function | Part | Qty | JLC/LCSC |
|---|---|---|---|
| PD / Alt Mode (dual) | TPS65988DH | 1 | C2156209 |
| PD config flash | W25X20CL SPI 2 Mbit | 1 | |
| Orientation crosspoint | TMUXHS4446 | 2 | C35471229 |
| DP 2:1 mux (+AUX/HPD) | HD3SS215IRTQR (industrial, same footprint; F1 Q1) | 1 | C2674393 |
| USB 2.0 2:1 switch | TS3USB221A | 1 | C128396 |
| USB 2.0 hub | USB2512B | 1 | C626658 |
| MCU | RP2040 + QSPI flash | 1 | C2040 |
| CC/SBU OVP + ESD | TPD8S300 | 2 | |
| High-speed ESD | TPD4E05U06 | as needed | |
| USB-A load switch | current-limited, ~0.5–1 A | 2 | |
| Power | 5 V USB-C sink, 3.3 V buck, LDOs as needed | — | |
| External | active DP→HDMI 2.0 adapter cable (4K60) | 1 | off-the-shelf |

## Schematic S1 round 1 changes (2026-11-27, independent verifier)
- 220 pF on all four CC lines at the TPS65988.
- DP_PWR from a SY6280 switch (U9, ILIM 0.62 A, EN = RP2040 GPIO24, 100k pull-down) instead of a PPTC.
- UFP_D AUX bias: AUX_P 1M pull-up, AUX_N 1M pull-down. HD3SS215 Dx_SEL/AUX_SEL 10k pull-downs.
- PP1/PP2_CABLE left floating (no VCONN as UFP). 0R links between HD3SS215 C side and J4 for optional AC caps.
- Hub straps 100k, CRFILT/PLLFILT 100 nF, VIN_3V3/LDO_3V3 22 µF 0805, USB-A EN pull-downs.

## L1 footprints / L2 placement decisions (2026-11-28/29)
- Footprints generated from the datasheet drawings (TI land patterns measured from the PDF vector data); L1 gate 381/381
  plus two independent verifier rounds. HD3SS215 exposed pad is 4.5 × 5.2 (stock footprint replaced); TPS65988 pin
  pairs 1+2, 3+4, 11+12, 13+14 share one land.
- DisplayPort: Molex 47272-0001 (C587824) is 6.65 mm tall -> case tallest-part height 6.65, outer 105.5 × 75.0 × 16.75.
- Buttons: ALPS SKRTLAE010 side-push (C110293), actuator axis 1.7 mm (replaces the 6.3 mm XKB TS-1109TP-B, 2 in stock).
- LEDs: ROHM SML-A12WTT86 yellow 590 nm (C47126704), 220 Ω from the RP2040 GPIO (~6 mA); emitting face 0.2 mm inside the
  edge (replaces the white Everlight 99-218, 0 in stock, which had too little headroom on 3.3 V).
- Placement: RP2040 flash behind the MCU (QSPI pins face the rear), crystals ≤ 3.6 mm from their pins, hub U11 +90,
  TMUXHS4446 +90, TPD8S300 −90, lane-1 ESD east / lane-2 west (no lane crossing). USB-C 24P datasheet land pattern
  needs one local DRC rule (0.15 hole clearance) — confirm in JLC DFM at L6.
