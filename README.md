# screen-mutex — dual-MacBook USB-C KVM

A small desktop box that lets **two MacBooks share one monitor, keyboard and mouse**. Each Mac connects with one USB-C cable (DisplayPort Alt Mode + USB 2.0). Two front buttons, **A** and **B**, pick the active Mac; a light next to each shows which one is live.

- PCB fabricated and assembled by **JLCPCB** (all connectors, buttons and LEDs soldered on the board edges, no internal wiring).
- Case **3D-printed by JLC3DP** (MJF nylon shells, SLA button caps and light pipes), held together by 4× M3 screws.

![Exploded view](mechanical/case/renders/render_exploded.png)

## Status (2026-11-27)
| Area | State |
|---|---|
| Architecture | Decided — see [design review](docs/06-design-review-merged.md) |
| Chip list | Frozen for rev A schematic |
| Case | Rev A CAD done, 68/68 fit checks pass — [mechanical/case](mechanical/case) |
| Verification | [Report](docs/07-verification-2026-11-27.md) against datasheets / suppliers |
| Schematic / PCB | F1 floorplan in owner review — [hardware/PLAN.md](hardware/PLAN.md), [floorplan](hardware/floorplan) |
| Firmware | Planned — [firmware/](firmware), [plan](docs/03-firmware-plan.md) |

## How it works
```
MacBook A ─USB-C─┐                        ┌─► DisplayPort ─► active DP→HDMI 2.0 cable ─► monitor (HDMI)
                 ├─► PD controller + ─► DP 2:1 mux
MacBook B ─USB-C─┘   orientation muxes ─► USB 2.0 2:1 switch ─► hub ─► USB-A keyboard / mouse
                          ▲
             RP2040: buttons A/B, LEDs, mux selects, HPD sequencing
```
- Each Mac sees a simple dock: DP Alt Mode **pin assignment C** (4 DP lanes) + USB 2.0 on D+/D−.
- Monitor HPD goes through the MCU to the PD controller, which tells the active Mac (Status/Attention VDMs over CC); the inactive Mac sees the display unplugged.
- Switching is break-before-make: video and USB from the old Mac are released before the new Mac is connected.

## Core chips (rev A)
| Function | Part |
|---|---|
| Dual USB-C PD / DP Alt Mode controller | TI TPS65988DH (NRND — prototype stock bought up front) + ≥64 kB SPI flash |
| USB-C orientation crosspoint | TI TMUXHS4446 ×2 |
| DP 2:1 mux (lanes + AUX + HPD) | TI HD3SS215 |
| USB 2.0 2:1 switch | TI TS3USB221A |
| USB 2.0 hub | Microchip USB2512B |
| MCU | Raspberry Pi RP2040 |
| CC/SBU protection, ESD | TI TPD8S300 ×2, TPD4E05U06 |

## Repository layout
```
docs/                      design documents (06 and 07 are the current source of truth)
mechanical/case/           parametric CadQuery case: script, STEP/STL/DXF, fit report, renders
hardware/                  KiCad project (to come)
firmware/                  RP2040 firmware (to come)
```

## Next steps
Rev A is the test vehicle — no separate test board (see [development plan](docs/06-design-review-merged.md#development-plan-rev-a--test-vehicle)).
1. Buy TPS65988DH stock (10–15 pcs) into JLC parts pre-order.
2. Test the active DP→HDMI 2.0 cable on the monitor (4K60).
3. Optional: build the TPS65988 config on a TPS65988EVM (checks DP Alt Mode negotiation with a Mac; the EVM can't pass video).
4. Pick exact edge parts → update CONFIRM values in `mechanical/case/kvm_case.py` → re-run fit checks.
5. Schematic and layout with design-for-bring-up features ([hardware/](hardware)).
6. Order 5 assembled boards + 1 case set; bring up.

## Known limitations
- macOS rearranges windows on the inactive Mac when it loses the display.
- No laptop charging in rev A.
- Needs full-featured USB-C cables (charge-only cables carry no video).
