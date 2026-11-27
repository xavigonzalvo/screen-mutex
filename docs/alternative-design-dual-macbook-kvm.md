# Dual-MacBook USB-C KVM PCB Design

## 1. Objective

Design a single desktop device that connects two MacBooks to one monitor, one keyboard, and one mouse. Two illuminated buttons select the active MacBook. Each MacBook connects through one USB-C cable.

The design deliberately uses **USB-C DisplayPort Alt Mode plus USB 2.0**, not Thunderbolt. The PCB negotiates DisplayPort Alt Mode with each MacBook, separates video from USB data, and switches those signals independently.

## 2. User-facing behavior

- Button 1 selects MacBook 1.
- Button 2 selects MacBook 2.
- The selected MacBook receives the keyboard and mouse and drives the monitor.
- The illuminated button identifies the active computer.
- Development mode permits manual control, diagnostics, firmware updates, and recovery.
- Optional later revisions can charge both MacBooks over their USB-C connections.

## 3. External connections

| Connection | Purpose |
| --- | --- |
| USB-C Host 1 | MacBook 1: DisplayPort Alt Mode, USB 2.0, optional charging |
| USB-C Host 2 | MacBook 2: DisplayPort Alt Mode, USB 2.0, optional charging |
| DisplayPort output | Selected video signal to the monitor |
| USB-A downstream 1 | Keyboard |
| USB-A downstream 2 | Mouse |
| Service USB-C | Firmware, diagnostics, configuration, and recovery |
| DC input | Board power and, in a later revision, MacBook charging |
| Button 1 / Button 2 | Select active MacBook |

## 4. System architecture

```mermaid
flowchart TB
  M1["MacBook 1"] --> F1["USB-C Alt Mode front end 1"]
  M2["MacBook 2"] --> F2["USB-C Alt Mode front end 2"]
  F1 -->|"DisplayPort"| VS["DisplayPort mux + redriver"]
  F2 -->|"DisplayPort"| VS
  F1 -->|"USB 2.0"| US["USB 2:1 switch"]
  F2 -->|"USB 2.0"| US
  VS --> MON["Monitor"]
  US --> HUB["Two-port USB hub"]
  HUB --> KB["Keyboard"]
  HUB --> MS["Mouse"]
  MCU["Controller + two buttons"] --> VS
  MCU --> US
  MCU --> F1
  MCU --> F2
```

Each USB-C front end negotiates DisplayPort Alt Mode and handles cable orientation. The design requests four DisplayPort lanes while retaining USB 2.0 on the dedicated D+/D− pins. This maximizes video bandwidth while providing more than enough USB bandwidth for a keyboard and mouse.

## 5. Proposed major components

| Function | Candidate component | Notes |
| --- | --- | --- |
| Dual-port USB-C PD/Alt Mode control | Infineon **CYPD5235** | Dock upstream variant; requires custom CCG5 firmware/configuration and an accessible programming path |
| USB-C orientation and Alt Mode routing | **2 × TI TMUXHS4446** | One per MacBook; routes four high-speed lanes and SBU/AUX according to cable orientation |
| DisplayPort source selection and signal conditioning | **TI TDP20MB421** candidate | Integrated 2:1 DisplayPort mux/redriver; final choice requires validation against monitor resolution, refresh rate, lane rate, and availability |
| AUX and related low-speed selection | **TI TMUX1574** candidate | Used where the selected video component does not switch all required AUX/sideband signals |
| USB 2.0 host selection | **TI TS3USB221A** | Bidirectional 2:1 USB 2.0 switch with output enable |
| Keyboard/mouse hub | **Microchip USB2512B** | Two-port USB 2.0 hub |
| Main controller | **RP2040** or suitable STM32 | Buttons, LEDs, sequencing, service interface, logging, and configuration bridge |
| Protection | Appropriate low-capacitance ESD arrays | Required for CC, SBU, USB, DisplayPort, and external connectors |

The earlier passive `HD3SS214` option is not the preferred default. Combining a passive USB-C orientation mux, another passive DisplayPort mux, connectors, cables, and PCB traces may exceed the DisplayPort HBR3 insertion-loss budget. A mux with redrive capability is preferred, subject to a complete signal-integrity analysis.

## 6. Important protocol details

### 6.1 DisplayPort AUX

DisplayPort AUX travels through the USB-C SBU pins. The TMUXHS4446 routes it according to USB-C cable orientation. AUX must then follow the selected DisplayPort source all the way to the monitor.

### 6.2 Hot-plug detection

Monitor HPD is not transported as a dedicated physical HPD wire through USB-C. The design must:

1. Observe the monitor's physical HPD state.
2. Route that state to the selected USB-C/PD controller context.
3. Have the PD controller report DisplayPort Status/Attention messages to the selected MacBook over the USB-C CC channel.
4. Report HPD low/disconnected to the inactive MacBook.

Incorrect HPD handling can leave macOS believing that a nonexistent display remains connected or prevent the newly selected MacBook from detecting the monitor.

### 6.3 USB behavior

The selected MacBook's USB 2.0 D+/D− pair connects through the TS3USB221A to the upstream port of the USB2512B hub. The hub exposes two downstream ports for keyboard and mouse. The controller must be able to disable the USB switch and reset or power-cycle the hub during host changes.

## 7. Switching sequence

Switching must be break-before-make. When changing from MacBook 1 to MacBook 2:

1. Tell MacBook 1 that the display is disconnecting by deasserting its logical HPD state.
2. Disable the USB 2:1 switch.
3. Disable the DisplayPort path.
4. Wait for the required electrical and protocol settling intervals.
5. Select MacBook 2 on the video, AUX, and USB controls.
6. Enable the new DisplayPort path.
7. Report the monitor's HPD state to MacBook 2 through the PD controller.
8. Enable USB and reset/reconnect the USB hub if required.
9. Illuminate Button 2 and extinguish Button 1.

At no point may both MacBooks drive a shared high-speed or sideband line simultaneously.

## 8. Development and recovery mode

A permanent service path is essential. No failed firmware update should require removal or rework of a BGA device.

### 8.1 Service USB-C port

The dedicated service port connects to the main MCU and exposes:

- Firmware update and bootloader access
- USB serial command console
- USB-to-I²C bridge access to the CYPD5235 and configurable mux/redriver devices
- Live status for CC negotiation, DP Alt Mode, HPD, USB selection, and power rails
- Manual switching and signal-control commands
- Configuration backup and restoration

Example diagnostic commands:

```text
status
pd status 1
pd status 2
video select 1
usb select 2
hpd 1 low
redriver eq 3
switch macbook1
```

### 8.2 Hardware recovery interfaces

Provide labeled pads or compact headers for:

- MCU SWD/JTAG
- MCU UART logging
- CYPD5235 I²C programming
- System I²C
- MCU and PD-controller reset
- Boot-mode straps
- HPD input and per-host logical HPD state
- CC1 and CC2 observation
- AUX test access where electrically safe
- USB hub reset
- Mux enable and select controls
- Every important power rail

Use zero-ohm resistors or jumpers to isolate the MCU from shared I²C buses during recovery.

### 8.3 Operating modes

| Mode | Behavior |
| --- | --- |
| Normal | Buttons perform coordinated video and USB switching |
| Development | Service console permits manual control, configuration, and diagnostics |
| Recovery | Hardware straps expose MCU or PD-controller bootloaders independently |

## 9. Power architecture

### Revision 1

Do not charge the MacBooks from the PCB. Each MacBook uses its normal charger. The board supplies only its internal electronics and downstream USB devices. This greatly simplifies bring-up and separates protocol/signal-integrity problems from high-power USB-PD problems.

### Later charging revision

One-cable charging for both MacBooks requires:

- Two independent USB-PD source power paths
- Appropriate DC/DC conversion for each port
- Current and voltage sensing
- VCONN support
- Overcurrent, overvoltage, reverse-current, short-circuit, and thermal protection
- A power supply sized for the board plus both charging budgets, likely 150–200 W depending on the selected profiles

The CYPD5235 negotiates and controls power policy but does not itself replace the required high-power conversion stages.

## 10. PCB and signal-integrity requirements

- Prefer a fixed controlled-impedance 6- or 8-layer stackup.
- Use the fabricator's published stackup rather than designing around nominal dielectric assumptions.
- Route DisplayPort differential pairs at the impedance required by the component and DisplayPort specifications.
- Route USB 2.0 differential pairs at their required differential impedance.
- Match intra-pair skew and obey the strictest component reference-layout constraints.
- Keep high-speed paths short and minimize vias and stubs.
- Use ENIG and filled/plated-over via-in-pad where required for BGA escape.
- Place ESD protection close to every external connector.
- Include optional redriver footprints, tuning components, isolation links, and measurement points where practical.
- Perform an end-to-end insertion-loss and return-loss budget before finalizing the video path.
- Confirm the target monitor resolution, refresh rate, color depth, lane rate, and DSC behavior before freezing the design.

JLCPCB can fabricate and assemble this class of board if the design conforms to its selected stackup, BGA, via, and assembly capabilities. Assembly does not provide firmware creation, PD/DisplayPort compliance validation, redriver tuning, or high-speed eye testing.

## 11. Development plan

### Phase 1: Functional architecture prototype

- Use two proven USB-C DisplayPort Alt Mode dock modules or evaluation platforms.
- Build a separate PCB containing DisplayPort switching/redrive, USB switching, USB hub, MCU, buttons, LEDs, and service interface.
- Validate macOS display detection, keyboard/mouse reconnection, switching latency, sleep/wake, and repeated switching.

### Phase 2: USB-C/PD controller development

- Develop and validate the CYPD5235 firmware/configuration.
- Confirm both ports negotiate the intended four-lane DisplayPort Alt Mode.
- Validate HPD Status/Attention behavior independently of the final high-speed board.

### Phase 3: Integrated board

- Integrate both USB-C front ends with the proven switching subsystem.
- Complete signal-integrity budgeting and simulation.
- Manufacture a small bring-up batch with all recovery interfaces populated.

### Phase 4: Charging

- Add independent PD power-conversion paths.
- Validate thermal behavior and fault protection before enabling high-power profiles.

## 12. Principal risks

| Risk | Mitigation |
| --- | --- |
| CCG5 firmware availability and complexity | Validate tooling and implement firmware on evaluation hardware before committing the integrated PCB |
| DisplayPort signal loss | Use a redriver/mux, calculate the channel budget, follow reference layouts, and retain tuning access |
| Incorrect HPD/AUX behavior | Implement explicit per-host state handling and test repeated switching, sleep, wake, and cable reconnection |
| Unrecoverable programmed device | Provide direct programming, reset, boot straps, isolation links, and service firmware |
| Parts unavailable to assembler | Verify LCSC/JLC inventory early or arrange consigned parts |
| Charging substantially expands scope | Exclude charging from revision 1 |

## 13. Revision 1 definition

The first custom board should contain:

- Two buttons and status LEDs
- Main MCU and service USB-C port
- DisplayPort 2:1 mux/redriver and required AUX handling
- USB 2.0 2:1 switch
- Two-port USB 2.0 hub
- DisplayPort output
- Keyboard and mouse ports
- Inputs from two known-good USB-C Alt Mode front-end modules
- Complete debug, configuration, and recovery access

Revision 1 should prove coordinated switching before integrating USB-C Alt Mode negotiation or MacBook charging onto the same PCB.
