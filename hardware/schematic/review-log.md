# Schematic S1 review log

## Round 1 (2026-11-27)
- Built in SKiDL: 221 parts, 191 nets. check_schematic: 318 pass / 0 fail; 7/7 mutations detected.
- Independent verifier: no blockers. Pin tables checked against datasheets; Type-C -> TMUXHS4446 -> HD3SS215 -> DP lane order and polarity confirmed.
- 17 findings, resolutions in review/findings.json (CC caps, DP_PWR switch U9, AUX bias swap, 10k selects, PP_CABLE NC, 0R lane links, hub straps/filters, larger PD flash).
- Review page: https://claude.ai/artifact/MR8uSPQDQdqe87CcbWKscn
- Open with the owner: qs1-qs6 (USB-C 24P part C168695, switch/LED parts, HPD through HD3SS215, mux control by the PD controller, USB-A bulk, BP_WaitFor3V3_External).

## Owner answers (2026-11-28)
- qs2-qs6: accepted as recommended (switch/LED parts, HPD via HD3SS215, PD GPIOs drive TMUX CONF, ceramic-only USB-A bulk, BP_WaitFor3V3_External).
- qs1: datasheet opened. C168695 is a sink-board (mid-mount, 0.8 mm PCB) part; rejected because the case and floorplan use a top-mount connector on a 1.6 mm board. Replacement still to be confirmed from its drawing.
- qs1 closed: SHOU HAN TYPE-C 24P QT (C2681555) chosen. Top-mount R/A, body 8.94 x 7.90 x 3.16 mm; case Mac A/B bodies updated, 68/68 fit checks pass. Footprint pad coordinates still to transcribe from a sharp copy of the drawing.
- 2026-11-28: owner supplied the C2681555 PDF. Footprint generated from the p6 layout (24 staggered pads 0.5 mm, 4 plated shell slots incl. hooked rear legs, 2 NPTH posts); 15/15 footprint checks pass; KiCad render matches the drawing.
