# PCB layout (phases L2 onwards)

KiCad 10 board `screen-mutex-reva.kicad_pcb`, built and placed only by the scripts below (no hand edits).

```bash
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
$PY hardware/pcb/scripts/build_board.py        # netlist -> board: footprints, nets, outline, holes, fiducials, rules
$PY hardware/pcb/scripts/place.py              # key parts at the floorplan, the rest by the legalizer
$PY hardware/pcb/scripts/check_placement.py --mutate   # L2 gate P1-P7 (+ each check shown to FAIL)
$PY hardware/pcb/scripts/export_l2.py && python3 hardware/pcb/scripts/make_review.py   # review page
```

| File | Content |
|---|---|
| `scripts/boardlib.py` | paths, netlist parser, board-mm <-> KiCad page (rear edge up, page = (50 + x, 120 - y)), case-model reader |
| `scripts/build_board.py` | board from `schematic/out/board.net`; 6 copper layers, 1.6 mm, JLC 6-layer minimum rules; outline and Ø3.2 holes from the case model with Ø7 keep-outs; 3 fiducials; `.kicad_dru` with one local rule for the USB-C 24P datasheet land pattern |
| `scripts/place.py` | key parts at the floorplan centres; edge parts placed by their front face where the case model puts it; `ROT` / `POS` overrides with reasons -> `out/deviations.csv`; other parts at the pin named by the schematic's `place_near` (else small-net neighbours, else block centre), spiral legalizer (courtyard 0.05 apart, 0.3 from the edge, clear of the hole keep-outs) -> `out/placement_l2.csv` |
| `scripts/check_placement.py` | P1 all parts on the board, top side, inside the outline; P2 KiCad DRC: 0 courtyard overlaps / missing courtyards / items in keep-outs / copper-to-edge / hole clearance / annular; P3 floorplan position or recorded deviation; P4 edge faces = case model; P5 heights; P6 hole keep-outs; P7 pin-targeted parts within 4 mm of their pin -> `out/check_placement.txt` |
| `scripts/export_l2.py`, `scripts/make_review.py` | owner review page `out/placement-review.html` |
| `renders/` | `kicad-cli pcb render` / svg exports |

Stackup: 6 layers set; the JLC 6-layer impedance stackup (dielectrics, trace widths for 85-90 / 100 / 90 ohm) is fixed in L3.
