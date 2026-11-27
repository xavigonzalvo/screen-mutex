# Schematic S1 review log

## Round 1 (2026-11-27)
- Built in SKiDL: 221 parts, 191 nets. check_schematic: 318 pass / 0 fail; 7/7 mutations detected.
- Independent verifier: no blockers. Pin tables checked against datasheets; Type-C -> TMUXHS4446 -> HD3SS215 -> DP lane order and polarity confirmed.
- 17 findings, resolutions in review/findings.json (CC caps, DP_PWR switch U9, AUX bias swap, 10k selects, PP_CABLE NC, 0R lane links, hub straps/filters, larger PD flash).
- Review page: https://claude.ai/artifact/MR8uSPQDQdqe87CcbWKscn
- Open with the owner: qs1-qs6 (USB-C 24P part C168695, switch/LED parts, HPD through HD3SS215, mux control by the PD controller, USB-A bulk, BP_WaitFor3V3_External).
