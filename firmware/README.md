# Firmware (RP2040) — to come

See `../docs/03-firmware-plan.md`. Summary:
- Raspberry Pi Pico SDK (C); VS Code + Raspberry Pi Pico extension.
- Flashing: SWD (Raspberry Pi Debug Probe) for bring-up; UF2 drag-and-drop via the USB-C power/service port (hold button A at power-up).
- Responsibilities: buttons A/B (20 ms debounce), LEDs, DP/USB mux selects, HPD sequencing to the TPS65988, break-before-make switching, remember last selection, USB serial log console, watchdog.
- TPS65988 configuration comes from TI's TPS65988X-CONFIG tool and is stored in the PD controller's own SPI flash (MCU-over-I2C loading only as an optional path).
