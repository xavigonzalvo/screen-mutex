# USB-C KVM — chip list, first pass (2026-11-22)

> **Historical.** The current, frozen chip list is in 06-design-review-merged.md (TPS65988DH, TMUXHS4446, HD3SS215, TS3USB221A, USB2512B, RP2040, TPD8S300, TPD4E05U06). This page records the first candidate list and the firmware-per-chip analysis, which still holds.

| # | Function | Qty | Candidates considered | Outcome |
|---|---|---|---|---|
| 1 | USB-C PD / Alt Mode controller (UFP, advertises DP Alt Mode) | 1 dual | TI TPS65988, TPS65987D ×2, Infineon CCG5/CCG6 | TPS65988DH (NRND, stock bought up front) |
| 2 | Type-C orientation crosspoint | 2 | TI HD3SS460, Parade PS8743 | TMUXHS4446 (HD3SS460 superseded by TI) |
| 3 | 2:1 DisplayPort mux | 1 | TI HD3SS215; later TDP20MB421 + TMUX1574 | HD3SS215 (4K60 target) |
| 4 | DP → HDMI 2.0 converter | 0 | Parade PS176, Lontium LT8711 | Not used — external active cable |
| 5 | 2:1 USB 2.0 switch | 1 | TI TS3USB221, onsemi FSUSB42 | TS3USB221A |
| 6 | USB 2.0 hub | 1 | USB2514B, FE1.1s, USB2512B | USB2512B |
| 7 | MCU | 1 | RP2040, STM32G0 | RP2040 |
| 8 | Power | — | 5 V USB-C sink, 3.3 V buck, LDOs | parts TBD |
| 9 | ESD / protection | — | TPD4E05U06, TPD6S300, TPD8S300 | TPD8S300 ×2 + TPD4E05U06 |

## Firmware / configuration per chip
| Chip | Needs firmware? | What it is | Who writes it |
|---|---|---|---|
| MCU (RP2040) | Yes | Buttons, LEDs, mux select, HPD sequencing, PD-controller I2C, remember last selection | Us. Only real code in the product. |
| PD controller (TPS65988) | Yes — configuration | TI ROM firmware + our config (DP Alt Mode UFP, pin assignment C, SVIDs, GPIO mapping) from TI's configuration GUI, stored in its SPI flash | Us, via vendor tool |
| DP→HDMI converter | — | Not used | — |
| USB 2.0 hub | No (optional EEPROM/SMBus config) | Works with defaults | — |
| Orientation crosspoint, DP mux, USB2 switch | No | Pin-controlled | — |
| Power, ESD | No | — | — |
