# Footprints (phase L1, library `board` = `board.pretty/`)

Generated from datasheet numbers by scripts in this folder; `check_footprints.py` is the L1 gate.

```
python3 gen_usbc24.py && python3 check_usbc24.py     # USB-C 24P (15 checks)
python3 gen_footprints.py                            # the 8 footprints below
python3 check_footprints.py --mutate                 # L1 gate F1-F7 + proof that each check can fail
```

Conventions (as rv1106-linux-board D-99): mm, KiCad axes (x right, y down), rotation 0 = datasheet top view. Copper 1:1
with the mask opening; SMD pads carry paste 1:1 unless the TI stencil says otherwise; exposed pads with a TI stencil have
no paste on the pad and separate paste-only apertures (windowpane). Silk 0.15 mm, ≥ 0.15 mm from copper; pin 1 = filled
silk dot; F.CrtYd = bbox(copper, body) + 0.25. Edge parts: origin = centre of the front face (mating / actuator /
emitting face), −y into the board; our footprints carry a `Height` property (mm above the PCB) that L2 checks.

How TI land patterns were read: the TI "Example board layout" and "Example stencil design" pages are vector PDFs, so
pad outlines were measured from the PDF drawing data with pymupdf (scale from the pad pitch) and cross-checked against
the printed dimensions; other drawings were rendered at 300–600 dpi and read from the dimension labels.

| Footprint | Part (refs) | Source | Notes |
|---|---|---|---|
| USB_C_24P_SHOUHAN_TYPE-C-24P-QT | SHOU HAN TYPE-C 24P QT, C2681555 (J2, J3) | datasheet p6 layout | `gen_usbc24.py` / `check_usbc24.py` |
| TI_RSH0056E_VQFN-56_7x7mm_P0.4mm_3EP | TPS65988DHRSHR, C2156209 (U1) | SLVSDB5 p.79–81, 4223928/B | 0.4 pitch, 0.7 × 0.2 pads on a 6.7 square; **pin pairs 1+2, 3+4, 11+12, 13+14 share one lead** (TI's solder-mask-defined ⊐ land 0.7 × 0.6 = two prongs + 0.2 bar at the inner end); EPs 57 DRAIN2 (1.75 × 2.6), 58 DRAIN1 (1.75 × 2.55), 59 GND (3.4 × 5.5) are **non**-solder-mask-defined; stencil 75 % / 75 % / 70 %. TI's 0.05 mm metal under the mask around the ⊐ lands is not drawn (copper = the opening). Thermal vias left to L3/L4. |
| TI_RTQ0056B_VQFN-56_8x8mm_P0.5mm_EP4.5x5.2mm | HD3SS215IRTQR, C2674393 (U8) | SLAS971E p.33–35, 4219130/C | replaces the stock QFN-56 8×8 EP5.6 in S1: the real EP is **4.5 × 5.2**; 0.6 × 0.24 pads on a 7.8 square; stencil 12 × 1.26 × 1.07 = 69 % |
| TI_RET0040A_WQFN-40_3x6mm_P0.4mm_EP1.7x4.5mm | TMUXHS4446RETR, C35471229 (U6, U7) | SLASF51 p.24–26, 4229203/A | body 3 × 6 (long sides = pins 1–14 / 21–34), 0.45 × 0.2 pads, EP 1.7 × 4.5, stencil 4 × 1.55 × 0.94 = 76 % |
| TI_RUK0020B_WQFN-20_3x3mm_P0.4mm_EP1.7x1.7mm | TPD8S300RUKR, C571205 (U4, U5) | SLVSDD6B p.32–34, 4222676/A | package is RUK0020**B**; 0.6 × 0.2 pads on a 2.8 square, EP 1.7, stencil 4 × 0.75² = 78 % |
| TI_DQA0010A_USON-10_1x2.5mm_P0.5mm | TPD4E05U06DQAR, C138714 (D3–D6) | SLVSBO7O p.28–30, 4220328/A | rows 0.835 apart, 0.565 × 0.2 pads, GND 3/8 0.565 × 0.4 (paste 0.36); flow-through: pin 10 faces pin 1 |
| DisplayPort_Molex_47272-0001 | Molex 47272-0001, C587824 (J4) | SD-47272-001 rev D sheet 1 "Recommended PCB layout" | 20 tails 0.28 × 2.40 at 0.5, pin 12 on the shell centreline (pin 1 +5.5, pin 20 −4.0); shell slots 0.6 wide (land 1.2): front 1.70 long 0.90 behind the Ø1.40 peg, rear 2.20 long 7.68 behind it, 16.50 apart; front face **1.02** past the PCB edge (Dwgs.User line); **height 6.50 shell / 6.65 flange** |
| SW_ALPS_SKRTLAE010_SidePush | ALPS SKRTLAE010, C110293 (SW1, SW2) | ALPS SKRT sheet 'Dimensions', 'Land Dimensions', circuit diagram; cross-checked with JLC EasyEDA footprint + 3D model | terminals 0.565/0.60/0.565 × 1.80 on 3.2 and bracket pads 1.3 × 0.78 (ALPS 0.75 / 0.9 trimmed on the hole side so copper is ≥ 0.25 from the Ø0.9 boss holes); 1 and 3 internally common -> both numbered 1; bracket pads MP on 5.0, 0.30 in front of the body; ALPS no-track area as an F.Cu keep-out; body 4.5 × 2.56 × 3.3, **actuator Ø2 at 1.7 above the PCB**, 0.84 proud, travel 0.2 |
| LED_ROHM_SML-A12_SideView_1.6x1.15mm | ROHM SML-A12WTT86 yellow 590 nm, C47126704 (D1, D2) | SML-A1x data sheet Rev.013 p.1 'Recommended solder pattern [Sn plated electrode type]' (tin-plated terminals per ROHM; same as JLC's EasyEDA footprint) | pads 0.6 × 0.8, 0.9 apart (2.1 overall) on the 0.68 body block, lens 0.47 in front; **pad 1 = cathode at +x** with the lens facing +y (corrected after the round-1 verifier); t = 0.55; Vf 2.0 V. The 2013 sheet shows only the larger 'Others' pattern; JLC's footprint and the 2020 Sn pattern are used |
| TI_RSE0010A_UQFN-10_1.5x2mm_P0.5mm | TS3USB221A (U10) | copied from rv1106-linux-board (proven) | — |
| USB_A_AF90_WJDG_RightAngle_THT | USB-A AF90 (J5, J6) | copied from rv1106-linux-board (proven) | origin = body centre, mouth at +y 7.1 |
| L_FHD4020S_4.0x4.0mm | FHD4020S-2R2MT (L1) | copied from rv1106-linux-board (proven) | — |

Stock KiCad 10 footprints (checked by F1/F2): passives 0402/0603/0805, SOT-23-5/6, Crystal_SMD_3225-4Pin, D_SMA,
Fuse 1812, PinHeader 1×08, USB_C_Receptacle_HRO_TYPE-C-31-M-12 (J1), QFN-56 7×7 EP3.2 (RP2040), QFN-36 6×6 EP3.7
(USB2512B), Winbond_USON-8-1EP_3x2mm_P0.5mm_EP0.2x1.6mm (W25X20CLUXIG = W25X20CL datasheet rev F §10.4 UX: D 2.0,
E 3.0, e 0.5, b 0.25, L 0.45, D2 1.6, E2 0.2; W25Q16JVUXIQ same package code), TestPoint_Pad_D1.0mm.

## Corrections to the S1 hand-off found in L1
- Refs: TPD8S300 = U4/U5, TMUXHS4446 = U6/U7 (as the floorplan), U15 is the RP2040 flash W25Q16JV.
- TPS65988: exposed pads are NSMD; the SMD lands are the 4 joined pin pairs.
- HD3SS215 exposed pad 4.5 × 5.2, not 5.6 × 5.6 (stock footprint replaced).
- Molex 47272-0001 is 6.65 mm tall (case model and floorplan assumed 5.6). Case model updated (L1).
- L2 round 1 (owner): the XKB TS-1109TP-B (6.3 mm tall, 2 in stock) and Everlight 99-218 white LED (0 in stock) were
  replaced by the ALPS SKRTLAE010 and ROHM SML-A12WTT86; LED resistor 220 Ω (~6 mA at Vf 1.9 V).
