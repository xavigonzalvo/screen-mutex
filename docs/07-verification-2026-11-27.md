# Verification report — 2026-11-27

Independent check of all design docs against primary sources (TI/Infineon/Microchip/Raspberry Pi datasheets, LCSC/JLC, JLC3DP, Hammond, Apple). Stock figures are snapshots. Decisions taken after this report (DP out + active HDMI cable, HD3SS215, TPS65988DH) are in 06-design-review-merged.md.

## Summary
| # | Claim | Status | Correction / note |
|---|---|---|---|
| 1 | TPS65988 as dual-port DP Alt Mode sink controller | **Partly wrong** | **TPS65988 is NRND** (not recommended for new designs); TI's suggested replacement TPS25751 has no Alt Mode; TPS65987D and TPS65994AD also NRND. Otherwise correct: dual-port, DP Alt Mode, UFP capable, VQFN-56 7×7 mm, TPS65988X-CONFIG GUI, mux control via GPIO/I2C, GPIO3/4 = HPD inputs in sink mode. No default boot config enables DP → custom config mandatory. CC pins rated 6 V → external CC OVP required. Flash-less I2C patch loading is contested (app note SLVA972 vs TI E2E "no longer supported") → **fit SPI flash ≥64 kB**. LCSC C2156209 (TPS65988DHRSHR) ~190 pcs, ~US$6.31. TPS65988EVM exists. |
| 2 | TMUXHS4446 | Verified | Active; 10 Gbps; SBU↔AUX; separate sink (UFP) mapping table for pin assignment C/D; GPIO or I2C; 3.3 V; WQFN-40 6×3. EVM is host-side (needs rework for sink tests). LCSC C35471229 ~247 pcs, ~US$1.52. |
| 3 | TDP20MB421 | Verified + caveats | 2 RX ports → 1 TX, SEL pin. **Does not switch AUX/HPD** → TMUX1574 required. 3.3 V, 720 mW typ / 970 mW max. No LCSC listing found. (Later dropped in favour of HD3SS215.) |
| 4 | TMUX1574 for AUX | Verified | 4-ch 2:1, 2 GHz BW; JLC C2673120 (Extended). (Dropped with TDP20MB421.) |
| 5 | TS3USB221A, USB2512B/2514B, RP2040 | Verified | All Extended parts at JLC (setup fee each). TS3USB221A C128396 (~93k pcs, ~$0.11); USB2514B C16251; USB2512B C626658; RP2040 C2040. |
| 6 | HD3SS215 / HD3SS460 | Verified | HD3SS215 = 5.4 Gbps, includes AUX/HPD. HD3SS460 5.4 Gbps DP; TI recommends migrating to TMUXHS4446. |
| 7 | Mac support | Partly wrong | Pin assignment C = 4 DP lanes + USB 2.0 OK. **Display limits:** base M1/M2 = 1 external; base M3 = 2 only with lid closed; base M4/M5 = 2 with lid open. |
| 8 | 4×HBR2 enough for 4K60 8-bit | Verified | ~14.3 Gbps (CTA) / ~12.8 Gbps (CVT-RB2) < 17.28. 10-bit only with reduced blanking. |
| 9 | HPD via DP Status/Attention VDMs | Verified | |
| 10 | Passive DP→HDMI adapters won't work | Verified | Active adapter needed. |
| 11 | RP2040 bootloader / tools | Mostly verified | `rom_reset_usb_boot()` (legacy `reset_usb_boot()`); Debug Probe exists (price not confirmed); VS Code extension needs macOS 14+. |
| 12 | JLC3DP materials/tolerance | **Partly wrong** | ±0.2 mm is **SLA only**. **MJF: ±0.3 mm up to 100 mm, then ±0.4%**. Materials and M3/M4/M5 inserts confirmed. |
| 13 | Hammond 1455J1201 | Partly wrong | Dimensions/price OK (£20.55 ex VAT). CAD as Parasolid, not STEP. **Max PCB 119×74 mm → incompatible with our 100×70 board.** Superseded by JLC3DP decision. |
| 14 | JLC 6-layer impedance stackups | Verified | e.g. JLC06161H-3313. |
| 15 | Right-angle tact switch / side-view LED at JLC | Verified | e.g. C393942, C601698 (Extended). |
| 16 | Edge layout | **Partly wrong** | Front USB-A #2 at X=86 hits the corner hole keep-out → moved to 84. Rear DP 82 → 80. USB-A #1 66 → 64 (case web check). |
| 17 | Impedance | Verified | USB2 90 Ω; DP 100 Ω; Type-C to mux ~85–90 Ω, mux to DP receptacle 100 Ω. |
| 18 | CYPD5235 | Verified | BGA-96 6×6; LCSC C2947590 ~23 pcs, ~$5.23. |
| 19 | macOS rearranges windows on disconnect | Unverified (no Apple doc) | Widely reported behaviour. |
| 21 | TPS65988EVM usable to validate the full video path | **Wrong** | The EVM is configured as a dual-port laptop (DFP host); its video path runs DP receptacle → source-side muxes (HD3SS3412, TUSB546) → Type-C. It can validate PD/DP Alt Mode negotiation with a Mac (TPS65988 as UFP_D) but not video from a Mac to a monitor. Rev A board bring-up is the end-to-end test. Source: TI SLVUB62B. |
| 22 | Infineon CYPD5137 (CCG5C) as single-port alternative | Verified (as fallback) | Active, 40-QFN 6×6, 128 KB flash, integrated SBU mux; family targets desktops/notebooks/docks. No CCG5/CCG6 kits (Infineon: use CCG3/CCG4 EVKs). UFP DP sink needs firmware build (UFP_ALT_MODE_SUPP / DP_UFP_SUPP on sibling CCG6). Not at LCSC; distributor MOQ ~100–200. Kept as rev B fallback. |
| 20 | Other | Gaps | Power budget ~7–8 W at 5 V, not 2–3 W. TPD8S300 fits (set RPD_G to avoid double Rd). TPD4E05U06 (0.5 pF) OK for HBR2, use ≤0.25 pF for HBR3+. |

## Requirement R-CASE: board + JLC-soldered LEDs/buttons + printed case must add up
Requirement: a good-looking case printed by JLC3DP; LEDs and buttons soldered on the PCB by JLCPCB (no hand wiring); case printed to fit; PCB fastened with screws; all dimensions must add up.

Implementation: parametric CadQuery model `mechanical/case/kvm_case.py` (rev A). PCB outline, holes, every edge part, cutouts, bosses, posts, caps and light pipes are generated from one parameter set, then checked by script (interference by solid boolean, plus analytic stack-ups).

### Result: 68/68 checks pass (+ caps/pipes clear of PCB and parts; pressed cap reaches actuator)
| Check group | Result |
|---|---|
| PCB vs shells | no interference |
| 10 edge parts (2 LEDs, 2 switches, 2 USB-A, 3 USB-C, DP) vs shells | no interference |
| Connector cutouts clear body by ≥0.5 mm (MJF ±0.3) | pass, all sides |
| Web above each cutout ≥1.0 mm | pass (DP tightest ≈1.15 mm) |
| Connector face recess from outer surface ≤2.0 mm | 1.5 mm (1.0 mm footprint overhang past PCB edge) |
| Split line z=1.2 runs through every opening (board drops straight in) | pass, all 10 |
| Webs between neighbouring openings ≥2.0 mm | pass (closest: USB-A pair) |
| Part bodies clear Ø7 hole keep-outs | pass |
| Tallest part (5.7 mm) to roof | 1.0 mm |
| Button: cap-to-actuator gap | 0.25 mm; still 0.7 mm proud at full press; radial clearance 0.30 mm |
| Button caps / light pipes captured (can't fall out) | pass (flange in split pocket) |
| LED to light pipe | 0.6 mm |
| Screw stack: M3×8 DIN912 | full 4 mm insert engagement, tip 0.9 mm short of hole bottom, 2.3 mm material under head |
| Feet cover screw counterbores | Ø10.5 pocket over Ø6.0 counterbore |
| Board-to-wall slack vs MJF tolerance | 0.75 mm sides / 0.5 mm front-rear |

Outside size: **105.5 × 75.0 × 15.8 mm**.

### Still to confirm (marked CONFIRM in the script)
- Switch actuator axis height (1.75 mm) and tip overhang past PCB edge (0.5 mm) for the chosen right-angle switch.
- Side-view LED emission height (0.4 mm).
- Exact connector body sizes and plug overmold sizes (USB-C 13×7, USB-A 16×8.5, DP 21.5×9.5 cutouts assumed).
- JLC3DP hole spec for M3 brass inserts (modelled Ø4.0 × 5.0).
- JLCPCB acceptance of connectors overhanging the PCB edge by 1.0 mm.
- First print fit check before PCBA order.

## Required design changes (priority order)
1. PD controller NRND risk → resolved: TPS65988DH chosen, prototype stock bought up front.
2. Fit SPI flash (≥64 kB, W25X05CL-class) for the PD controller; MCU-over-I2C loading optional only.
3. Configure UFP_D to advertise **pin assignment C only** (multi-function preferred = 0). Negotiation can be checked on the TPS65988EVM; video is validated at rev A bring-up.
4. DP receptacle support: DP_PWR 3.3 V (fused ~0.5 A), CONFIG1/2, HPD input pulldown + clamp to MCU, AC caps.
5. Power budget ~8 W at 5 V; current-limited load switches on USB-A VBUS; read CC to confirm 3 A source.
6. VBUS isolation: Mac VBUS must not back-feed the 5 V rail or the other Mac.
7. Mechanical: edge positions per 05-mechanical-spec.md (done in case model).
8. MJF tolerance: cutout clearance ≥0.5 mm (done in case model).
9. Drop the Hammond option (done).
10. Product note: users need full-featured USB-C cables (charge-only cables carry no video).

## Still unverified
- Live stock for TPS65988, HD3SS215, USB2512B, RP2040.
- Whether TPS65988 config GUI exposes a UFP_D pin-assignment-C sink profile.
- TMUXHS4446 exact CONF ↔ orientation mapping in sink mode.
- Exact connector footprint widths (need STEP models); DP_PWR/CONFIG requirements from DP spec.
- Debug Probe price; picotool install by VS Code extension.
