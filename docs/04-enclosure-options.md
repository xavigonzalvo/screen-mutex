# USB-C KVM — enclosure options considered (2026-11-22)

> **Historical.** Decision: 3D-printed clamshell from JLC3DP — see 05-mechanical-spec.md and `mechanical/case/`. The Hammond extrusion option was dropped: its slots take a PCB ≤119 × 74 mm in a different orientation, incompatible with the 100 × 70 mm board.

## Principle (still applies)
The JLC-assembled PCB is the whole product. Every connector, button and LED sits on a PCB edge; no internal cables. Final assembly takes a few minutes.

## Options
| Option | Source | Pros | Cons | Outcome |
|---|---|---|---|---|
| Extruded aluminium tube + FR4 end panels | Hammond 1455 series (e.g. 1455J1201, 120 × 78 × 27 mm), DigiKey/Mouser/RS; end panels as JLC FR4 PCBs with silkscreen labels | Off-the-shelf, metal, cheap labelled panels | Board size fixed by slots; CAD as Parasolid | Dropped |
| Custom CNC aluminium | JLCCNC (6061, anodised, laser marking) | Premium look | Cost, lead time; anodising quality varies | Possible later |
| 3D-printed clamshell | JLC3DP (MJF PA12 nylon, SLA resin, brass insert service) | Any shape, cheap iterations, inserts installed by JLC | Plastic look | **Chosen** |
| Generic extrusion | AliExpress | Cheap | Inconsistent dimensions, no drawings | Avoid |
