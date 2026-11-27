# Design review: Claude rev 0 vs "Dual-MacBook USB-C KVM PCB Design" (alternative)

Date: 2026-11-27, updated after verification (07-verification-2026-11-27.md), monitor info and user decisions. **Current source of truth for electronics.** Supersedes conflicting items in 01, 02 and 04. The alternative design is in `alternative-design-dual-macbook-kvm.md`.

## Decisions log (2026-11-27)
- **Video output: DisplayPort receptacle on the box** + user-supplied **active DP→HDMI 2.0 (4K60) adapter cable** to the monitor.
- **PD controller: TI TPS65988DH.** NRND accepted → buy all prototype quantity up front.
- Video mux: HD3SS215 (monitor is HDMI-only → ≤4K60).

## Target monitor
User's monitor: Samsung, ~1 year old, **HDMI input only** (no DisplayPort, no USB-C). Exact model, resolution and number of HDMI ports TBC.
- Video target ≤ **4K60 8-bit** → 4× HBR2 is enough → passive **HD3SS215**; TDP20MB421 + TMUX1574 dropped.
- Active DP→HDMI 2.0 cable required (passive adapters won't work: no DP++). DP_PWR 3.3 V on the receptacle helps adapters that draw power from it.
- On-board HDMI (DP→HDMI converter chip) deferred to rev B (vendor firmware, extra rails/heat).
- USB-C video output option dropped (monitor has no USB-C input).

## Item by item
| Area | Decision |
|---|---|
| PD / Alt Mode controller | **TPS65988DH** (VQFN-56, TPS65988X-CONFIG GUI, TPS65988EVM). NRND → stock all prototype parts now. Validate DP sink, pin assignment C only, on the EVM before the PCB. Fallback: Infineon CCG5/CCG6. |
| PD config storage | SPI flash ≥64 kB (W25X05CL-class). |
| Orientation mux | TMUXHS4446 ×2. |
| DP 2:1 mux | HD3SS215 (passive, HBR2, switches main lanes + AUX + HPD). |
| HPD | Monitor HPD → MCU (pulldown + clamp) → GPIO3/4 HPD inputs on TPS65988 → Status/Attention VDMs to the active Mac; inactive Mac sees HPD low. |
| DP receptacle | DP_PWR 3.3 V (fused ~0.5 A), CONFIG1/2, AUX AC caps + bias resistors, main-link AC caps per spec. |
| USB hub | USB2512B (2 ports = keyboard + mouse). |
| USB-A power | Current-limited load switches on each USB-A VBUS. |
| Power | ~7–8 W at 5 V; confirm 3 A source via CC; Mac VBUS isolated (sink-only, no back-feed). |
| ESD / OVP | TPD8S300 per Mac port (set RPD_G); TPD4E05U06 on high-speed lanes. |
| Switching sequence | Alternative's 9-step break-before-make. |
| Service port | Shared with USB-C power. |
| Debug / recovery | Full list incl. 0 Ω I2C isolation and PD SPI-flash pads. |
| Stackup | 6-layer JLC impedance stackup; Type-C → mux ~85–90 Ω, mux → DP 100 Ω, USB2 90 Ω. |
| Dev plan | Prove PD sink + Alt Mode on TPS65988EVM + Pico before the integrated board. |
| Enclosure / buttons / LEDs / firmware | JLC3DP case rev A (05-mechanical-spec.md), 03-firmware-plan.md. |
| Charging | Later revision. |

## Next steps
1. Buy TPS65988DHRSHR stock for all prototypes (e.g. 10–15 pcs; LCSC C2156209) — reserve via JLC parts pre-order so PCBA can use it.
2. Order TPS65988EVM (check TI / distributor availability given NRND).
3. Bench test: Mac → EVM → configure UFP_D DP Alt Mode, pin assignment C only → confirm Mac enters 4-lane DP; HPD via GPIO.
4. Test the active DP→HDMI cable now: Mac → USB-C-to-DP adapter → cable → monitor (4K60).
5. Pick exact edge parts (switch, LED, USB-C, DP, USB-A) → update case CONFIRM params.
6. Schematic.

## Product notes
- Needs full-featured USB-C cables Mac → box; active DP→HDMI 2.0 cable box → monitor.
- External display limits: base M1/M2 = 1; base M3 = 2 with lid closed; base M4/M5 = 2 with lid open.
- macOS rearranges windows when the inactive Mac loses the display (not solved).

## Core chip list (frozen for rev A schematic)
| Function | Part | Qty | JLC/LCSC |
|---|---|---|---|
| PD / Alt Mode (dual) | TPS65988DH | 1 | C2156209 |
| PD config flash | W25X05CL-class SPI ≥64 kB | 1 | |
| Orientation crosspoint | TMUXHS4446 | 2 | C35471229 |
| DP 2:1 mux (+AUX/HPD) | HD3SS215 | 1 | check stock |
| USB 2.0 2:1 switch | TS3USB221A | 1 | C128396 |
| USB 2.0 hub | USB2512B | 1 | C626658 |
| MCU | RP2040 + QSPI flash | 1 | C2040 |
| CC/SBU OVP + ESD | TPD8S300 | 2 | |
| High-speed ESD | TPD4E05U06 | as needed | |
| USB-A load switch | current-limited, ~0.5–1 A | 2 | |
| Power | 5 V USB-C sink, 3.3 V buck, LDOs as needed | — | |
| External | active DP→HDMI 2.0 adapter cable (4K60) | 1 | off-the-shelf |
