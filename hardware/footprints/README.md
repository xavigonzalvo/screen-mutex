# Footprints (board.pretty)

Generated from datasheet numbers by scripts in this folder; each has a check script that fails on a wrong value.

| Footprint | Part | Source | Generator / check |
|---|---|---|---|
| USB_C_24P_SHOUHAN_TYPE-C-24P-QT | SHOU HAN TYPE-C 24P QT, LCSC C2681555 (J2, J3) | datasheet p6 'Recommended P.C.B. layout' (images usbc24_shouhan_*.png) | gen_usbc24.py / check_usbc24.py (15 checks) |
| TI_RSE0010A_UQFN-10_1.5x2mm_P0.5mm | TS3USB221A (U10) | copied from rv1106-linux-board (proven) | — |
| USB_A_AF90_WJDG_RightAngle_THT | USB-A AF90 (J5, J6) | copied from rv1106-linux-board (proven) | — |
| L_FHD4020S_4.0x4.0mm | FHD4020S-2R2MT (L1) | copied from rv1106-linux-board (proven) | — |

Origin: connector centreline at the front (plug) face; -y goes into the board. The case model puts the front face 1.0 mm past the board edge.
