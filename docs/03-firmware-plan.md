# USB-C KVM — firmware plan (rev A)

> Update 2026-11-27: the TPS65988 configuration is stored in its own SPI flash (≥64 kB); MCU-over-I2C loading is optional only (TI support contested). See 06-design-review-merged.md.

## What has firmware
- **MCU (RP2040)** — our code. Only real firmware in the product.
- **PD controller (TPS65988)** — TI ROM firmware + our config/patch bundle (from TI's configuration tool), stored in the PD controller's SPI flash.
- Everything else is pin-controlled.

## Toolchain (on the Mac)
- Raspberry Pi Pico SDK (C), VS Code + official Raspberry Pi Pico extension (installs compiler, CMake, OpenOCD; needs macOS 14+).
- Alternatives: Rust (embassy-rp) if preferred; avoid MicroPython for product firmware.
- Git repo; optional GitHub Actions job that builds the `.uf2` on every push.

## Two ways to load firmware
1. **SWD (bring-up / debugging)**
   - Raspberry Pi Debug Probe → SWD.
   - On PCB: Tag-Connect TC2030 footprint or 3-pin 1.27 mm SWD header + GND. Breakpoints, step-through, flash in seconds.
2. **USB drag-and-drop (UF2, everyday + field updates)**
   - Route RP2040 USB D+/D− to the **USB-C power port** → power port doubles as service port.
   - Enter bootloader: hold **button A while plugging in power** (firmware calls `rom_reset_usb_boot()`), or short a BOOTSEL test pad (QSPI CS to GND) if firmware is bricked.
   - Box appears as a drive "RPI-RP2" on the Mac → drag `kvm.uf2` → reboots into new firmware.
   - In normal mode the same port exposes a USB serial console for logs/settings.

## PCB requirements from this plan
- MCU USB D+/D− → power USB-C (with 27 Ω series resistors, ESD); CC 5.1 kΩ pull-downs.
- SWD pads/Tag-Connect footprint near MCU, reachable with lid off.
- BOOTSEL pad + RUN (reset) pad.
- Test pads: PD controller I2C (SDA/SCL/IRQ), PD SPI flash, 3V3, GND, mux select lines, HPD.
- Status LEDs can blink error codes before USB is up.

## Config and firmware requirements from the schematic review
- TPS65988 config: mark both PP_HV sink paths "not used" (power comes from J1), PP_CABLE "Not Used" (no VCONN as UFP_D), and never select the BP_WaitFor3V3_Internal boot mode; boot mode is set by the ADCIN straps (see qs6).
- Cap the DP link rate at HBR2 in the DP Alt Mode config (the mux path is validated for HBR2/4K60).
- TPS65988 GPIO12-15 drive the TMUXHS4446 CONF0/CONF1 pins; map the orientation and DP-mode GPIO events in the config tool.
- RP2040: disable the default pull-down on GPIO17 (MCU_HPD_SENSE); enable DP_PWR (GPIO24) only after the 3.3 V rail is good; keep KBD/MOUSE_PWR_EN low until the hub is out of reset.

## Firmware structure
1. Boot: init clocks, GPIO, watchdog.
2. Wait for TPS65988 "ready" (config loaded from its SPI flash).
3. Restore last selection (A/B) from flash.
4. Main loop / state machine:
   - Debounce buttons (~20 ms); ignore both-pressed; ignore pressing active side.
   - Break-before-make switch sequence (06-design-review-merged.md): HPD low on old Mac → disable USB switch and DP path → settle → select new Mac → enable DP → HPD to new Mac → enable USB / reset hub → update LEDs → save selection to flash (only on change).
   - Monitor PD controller IRQs (cable plug/unplug, Alt Mode entered) and log over USB serial.
5. Watchdog kick; on fault → safe state (both LEDs blink).

## Before the PCB arrives
- Write the RP2040 state machine (buttons, LEDs, debounce, switching sequence, flash storage, USB serial console) on a Raspberry Pi Pico with LEDs/buttons on a breadboard; it moves to the custom PCB with only pin changes.
- Optional: build and debug the TPS65988 configuration (UFP_D, DP Alt Mode, pin assignment C only, HPD on GPIO3/4) on a TPS65988EVM. The EVM is a source-side (laptop) board, so it can show that a Mac negotiates DP Alt Mode with that config, but it cannot pass video from a Mac to a monitor.
- The real end-to-end video test is rev A board bring-up (see 06-design-review-merged.md).

## Bring-up order on first boards
1. Power rails → SWD connect → blink LEDs.
2. Buttons + LED logic.
3. PD controller I2C + config → Mac enters DP Alt Mode on port A.
4. Video through mux on A, then B, then switching.
5. USB mux + hub → keyboard/mouse.
6. UF2 update path via power port.
