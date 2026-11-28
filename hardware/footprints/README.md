# Footprints (board.pretty)

Generated from datasheet numbers by scripts in this folder; each has a check script that fails on a wrong value.

| Footprint | Part | Source | Generator / check |
|---|---|---|---|
| USB_C_24P_SHOUHAN_TYPE-C-24P-QT | SHOU HAN TYPE-C 24P QT, LCSC C2681555 (J2, J3) | datasheet p6 'Recommended P.C.B. layout' (images usbc24_shouhan_*.png) | gen_usbc24.py / check_usbc24.py (15 checks) |

Origin: connector centreline at the front (plug) face; -y goes into the board. The case model puts the front face 1.0 mm past the board edge.
