# USB-C KVM ("screen mutex") — high-level product design, rev 0

> **Historical (2026-11-22/23).** Superseded where it conflicts with 05-mechanical-spec.md and 06-design-review-merged.md. Since then: DP output + active DP→HDMI cable chosen, TPS65988DH + TMUXHS4446 + HD3SS215 chosen, JLC3DP printed case (105.5 × 75 × 15.8 mm).

## Goal
A small desktop box that lets two MacBooks share one external monitor, keyboard and mouse. Each MacBook connects with a single USB-C cable. Two front-panel buttons (A / B) pick which laptop is active (later: hotkey too). PCB fabbed and assembled by JLCPCB (PCBA), enclosure from JLC3DP / JLC CNC.

## Physical product
- Size target: ~110 × 75 × 25 mm, aluminium or MJF nylon shell.
- Front: two select buttons "A" and "B", each with its own LED (lit = active), 2× USB-A for keyboard/mouse.
- Rear: USB-C "Mac A", USB-C "Mac B", video out (DP or HDMI), USB-C power in.
- Rubber feet, light pipes for LEDs, PCB screws to standoffs.

## Selection control (decided: two buttons)
- Two momentary buttons, A and B, read by the MCU. Press A → Mac A active; press B → Mac B active. Pressing the already-active one does nothing.
- One LED per button shows the active laptop.
- Why buttons over a toggle switch: a latching switch fixes the state mechanically, so a later hotkey or software switch would leave the lever pointing the wrong way. Momentary buttons + LEDs stay truthful whatever triggered the switch.
- Firmware: debounce (~20 ms); remember last selection in flash so power-up returns to it.
- Fallback if MCU-less is ever wanted: a latching SPDT slide switch can drive the mux select lines directly (no firmware), at the cost of no hotkey support.

## Signal architecture
Each Mac sees the box as a simple dock: DisplayPort Alt Mode + USB 2.0.

| Path | Approach (rev A) | Notes |
|---|---|---|
| USB-C negotiation | Dual-port PD controller acting as UFP that advertises DP Alt Mode | Hardest part. |
| Video | DP Alt Mode **pin assignment C** (all 4 SuperSpeed lanes = DP) → USB-C Alt Mode lane switch (handles cable flip) → 2:1 DP mux → output | 4 lanes HBR2 = 4K60 8-bit. |
| AUX/HPD | AUX switched with the lanes; HPD is reported to the Mac by the PD controller (no HPD wire over USB-C) | See 06. |
| Keyboard/mouse | USB 2.0 D+/D− from each port → 2:1 USB 2.0 switch → USB 2.0 hub → USB-A ports | Devices re-enumerate on switch (~1 s). |
| Control | RP2040 | Buttons, LEDs, mux selects, PD controller I2C. |
| Power | Own USB-C 5 V/3 A input | Rev A does NOT charge the laptops. |

## Options considered
1. Monitor target: 4K60 (HBR2) vs 5K/6K or high refresh (HBR3/DSC). → 4K60 (monitor is HDMI 4K60 max).
2. Video out connector: DP vs HDMI. → DP + active adapter cable.
3. Switching style: A. hub + mux (rev A, chosen); B. HID emulation (MCU as USB host, instant/hotkey switching) — rev B.
4. Laptop charging: 65–100 W PD pass-through — later revision.
5. Display hot-plug on switch: macOS rearranges windows when the display disconnects — accepted in rev A.

## Milestones
1. Lock requirements.
2. Part selection + LCSC availability check.
3. Schematic → layout → JLC PCBA order (5 boards).
4. Bring-up: PD negotiation, video on one port, then switching, then USB.
5. Enclosure fit check; order prints.
6. Rev B: hotkeys/HID emulation, HDMI, charging.
