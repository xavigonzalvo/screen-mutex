"""Schematic blocks (one function per block). Net names are the contract with the floorplan buses
and with ref_connections.csv. Pin names/numbers per lib.KIND (cited sources)."""
from lib import part, two, cap, res, tp

G = "GND"
V3 = "VCC_3V3"


# ============================================================================================ power
def power():
    blk = "power"
    part("J1", "USBC16", "USB-C 16P", {
        "A4": "VBUS_IN", "A9": "VBUS_IN", "B4": "VBUS_IN", "B9": "VBUS_IN",
        "A1": G, "A12": G, "B1": G, "B12": G, "SH": G,
        "A5": "J1_CC1", "B5": "J1_CC2", "A6": "J1_DP", "B6": "J1_DP", "A7": "J1_DM", "B7": "J1_DM",
        "A8": None, "B8": None}, blk, "5 V input + RP2040 USB service port")
    res("5.1k", "J1_CC1", G, blk, "J1 CC1 Rd (sink)", "J1 A5")
    res("5.1k", "J1_CC2", G, blk, "J1 CC2 Rd (sink)", "J1 B5")
    two("F", "PPTC 3A", "VBUS_IN", "VBUS_5V", blk, "input PPTC", ref="F1")
    part("D9", "D", "SMAJ5.0A", {"K": "VBUS_5V", "A": G}, blk, "input TVS")
    cap("22uF 25V", "VBUS_5V", blk, "5 V bulk")
    part("U16", "USBLC6", "USBLC6", {"IO1": "J1_DP", "IO2": "J1_DM", "VBUS": "VBUS_5V", "GND": G}, blk,
         "ESD on J1 D+/D-", "J1")
    res("27R", "J1_DP", "RP_USB_DP", blk, "RP2040 USB D+ series 27R (RP2040 HW design guide)", "U14 pin 47")
    res("27R", "J1_DM", "RP_USB_DM", blk, "RP2040 USB D- series 27R", "U14 pin 46")
    # 3.3 V buck: TLV62569, values as rv1106-linux-board U6 (442k / 100k, 6.8 pF FF, 2.2 uH)
    part("U17", "TLV62569", "TLV62569", {"VIN": "VBUS_5V", "EN": "BUCK_EN", "SW": "BUCK_SW", "FB": "BUCK_FB",
                                         "GND": G}, blk, "5 V -> 3.3 V buck")
    res("10k", "VBUS_5V", "BUCK_EN", blk, "buck EN pull-up to VIN", "U17 pin 1")
    cap("10uF 25V", "VBUS_5V", blk, "buck input", "U17 pin 4")
    cap("100nF", "VBUS_5V", blk, "buck input HF", "U17 pin 4")
    two("L", "2.2uH", "BUCK_SW", V3, blk, "buck inductor", ref="L1")
    res("442k 1%", V3, "BUCK_FB", blk, "FB top (Vout = 0.6 x (1 + 442/100) = 3.25 V)", "U17 pin 5")
    two("C", "6.8pF", V3, "BUCK_FB", blk, "FB feed-forward", place_near="U17 pin 5")
    res("100k", "BUCK_FB", G, blk, "FB bottom", "U17 pin 5")
    cap("22uF", V3, blk, "buck output", "L1")
    cap("22uF", V3, blk, "buck output", "L1")
    # 5 V sense for the MCU ADC: 100k / 47k -> 1.6 V at 5.0 V
    res("100k", "VBUS_5V", "RP_5V_SENSE", blk, "5 V sense divider top")
    res("47k", "RP_5V_SENSE", G, blk, "5 V sense divider bottom")
    for n in ("VBUS_5V", V3, G):
        tp(n, blk)


# ============================================================================================ one Mac port
def mac_port(x, j, u_tpd, u_mux, d_e1, d_e2):
    """Mac port x ('A' or 'B'): USB-C 24P -> lane ESD -> TPD8S300 (CC/SBU OVP, D+/D- ESD) -> TMUXHS4446 (sink table,
    GPIO mode). Identical block for both ports (rev B PD swap stays local)."""
    blk = f"port{x}"
    m = f"MAC{x}_"
    vb = f"VBUS_MAC{x}"
    part(j, "USBC24", "USB-C 24P", {
        "A1": G, "A12": G, "B1": G, "B12": G, "SH": G,
        "A4": vb, "A9": vb, "B4": vb, "B9": vb,
        "A2": m + "CTX1_P", "A3": m + "CTX1_N", "B11": m + "CRX1_P", "B10": m + "CRX1_N",
        "B2": m + "CTX2_P", "B3": m + "CTX2_N", "A11": m + "CRX2_P", "A10": m + "CRX2_N",
        "A5": m + "C_CC1", "B5": m + "C_CC2", "A8": m + "C_SBU1", "B8": m + "C_SBU2",
        "A6": m + "USB_DP", "B6": m + "USB_DP", "A7": m + "USB_DM", "B7": m + "USB_DM"}, blk,
        f"USB-C from Mac {x}: DP Alt Mode pin C + USB 2.0")
    cap("10nF 50V", vb, blk, "VBUS 10 nF at connector (TPS65988 SLVSDB5 §9: 10 nF at each Type-C VBUS pin)", j)
    cap("1uF 25V", vb, blk, "VBUS sense capacitance 1 uF typ (TPS65988 VBUSx 0.5-12 uF)", j)
    # lane ESD, row 1 end (TX1/RX1) and row 2 end (TX2/RX2)
    # flow-through (TI SLVSBO7O: NC pins "used for optional straight-through routing"): pads 10/9/7/6 face
    # 1/2/4/5 and carry the same lines, so each lane runs straight over its pad pair (L3)
    # ESD channels are identical: the P/N pin order of each channel is chosen so the connector -> ESD hop needs no
    # P/N swap (rear-row lanes RX1 / TX2 leave the connector toward its face, which reverses their order, L3)
    part(d_e1, "TPD4E05U06", "TPD4E05U06", {"D1+": m + "CTX1_P", "D1-": m + "CTX1_N", "D2+": m + "CRX1_N",
                                            "D2-": m + "CRX1_P", "GND": G, "NC10": m + "CTX1_P",
                                            "NC9": m + "CTX1_N", "NC7": m + "CRX1_N", "NC6": m + "CRX1_P"}, blk, "SS lane ESD TX1/RX1", j)
    # flow-through (TI SLVSBO7O: NC pins "used for optional straight-through routing"): pads 10/9/7/6 face
    # 1/2/4/5 and carry the same lines, so each lane runs straight over its pad pair (L3)
    part(d_e2, "TPD4E05U06", "TPD4E05U06", {"D1+": m + "CTX2_N", "D1-": m + "CTX2_P", "D2+": m + "CRX2_P",
                                            "D2-": m + "CRX2_N", "GND": G, "NC10": m + "CTX2_N",
                                            "NC9": m + "CTX2_P", "NC7": m + "CRX2_P", "NC6": m + "CRX2_N"}, blk, "SS lane ESD TX2/RX2", j)
    # TPD8S300: no dead-battery Rd needed (box powered from J1; TPS65988 VIN_3V3 from the board) -> RPD_G to GND
    part(u_tpd, "TPD8S300", "TPD8S300", {
        "C_SBU1": m + "C_SBU1", "C_SBU2": m + "C_SBU2", "C_CC1": m + "C_CC1", "C_CC2": m + "C_CC2",
        "VBIAS": m + "TPD_VBIAS", "RPD_G1": G, "RPD_G2": G, "GND": G, "EP": G, "FLT": m + "TPD_FLT_N",
        "VPWR": V3, "CC1": m + "CC1", "CC2": m + "CC2", "SBU1": m + "SBU1", "SBU2": m + "SBU2",
        "D1": m + "USB_DP", "D2": m + "USB_DM", "D3": m + "USB_DP", "D4": m + "USB_DM"}, blk,
        f"CC/SBU 24 V OVP + 8-ch ESD, Mac {x}")
    cap("100nF 50V", m + "TPD_VBIAS", blk, "TPD8S300 VBIAS 0.1 uF >= 35 V (SLVSDD6B)", f"{u_tpd} pin 3")
    cap("1uF", V3, blk, "TPD8S300 VPWR 1 uF", f"{u_tpd} pin 10")
    res("10k", m + "TPD_FLT_N", V3, blk, "TPD8S300 FLT open-drain pull-up", f"{u_tpd} pin 9")
    # TMUXHS4446 in GPIO mode (MODE0 = 0); CONF[2:0] = 0 MUX_DP MUX_FLIP: 000 off (pull-downs), 010 4-lane DP,
    # 011 4-lane DP flipped (SLASF51 Table 6-4 sink)
    part(u_mux, "TMUXHS4446", "TMUXHS4446", {
        "MODE0": G, "MODE1": G, "A0": G, "CONF2": G, "CONF1": m + "MUX_DP", "CONF0": m + "MUX_FLIP",
        "VCC": V3, "GND": G, "EP": G,
        "CTX1+": m + "CTX1_P", "CTX1-": m + "CTX1_N", "CRX1+": m + "CRX1_P", "CRX1-": m + "CRX1_N",
        "CTX2+": m + "CTX2_P", "CTX2-": m + "CTX2_N", "CRX2+": m + "CRX2_P", "CRX2-": m + "CRX2_N",
        "SBU1": m + "SBU1", "SBU2": m + "SBU2",
        "DP0+": m + "ML0_P", "DP0-": m + "ML0_N", "DP1+": m + "ML1_P", "DP1-": m + "ML1_N",
        "DP2+": m + "ML2_P", "DP2-": m + "ML2_N", "DP3+": m + "ML3_P", "DP3-": m + "ML3_N",
        "AUX+": m + "AUX_P", "AUX-": m + "AUX_N",
        "SSTX+": None, "SSTX-": None, "SSRX+": None, "SSRX-": None}, blk,
        f"USB-C orientation crosspoint, sink table, Mac {x}")
    for _ in range(6):
        cap("100nF", V3, blk, "TMUXHS4446 VCC 100 nF (SLASF51 app schematic 6 x 100 nF)", u_mux)
    cap("1uF", V3, blk, "TMUXHS4446 VCC 1 uF", u_mux)
    cap("10uF", V3, blk, "TMUXHS4446 VCC 10 uF", u_mux)
    res("100k", m + "MUX_DP", G, blk, "CONF1 pull-down: mux off (000) until the PD controller drives it", u_mux)
    res("100k", m + "MUX_FLIP", G, blk, "CONF0 pull-down", u_mux)
    # UFP_D AUX bias on the Mac side of the mux (VERIFY against VESA DP Alt Mode UFP_D requirement)
    res("1M", m + "AUX_P", V3, blk, "UFP_D AUX_P 1M pull-up (TI TUSB1064 DP Alt Mode FAQ; Intel DP sink detection)", u_mux)
    res("1M", m + "AUX_N", G, blk, "UFP_D AUX_N 1M pull-down", u_mux)


# ============================================================================================ PD controller
def pd():
    blk = "pd"
    L3 = "PD_LDO_3V3"
    part("U1", "TPS65988", "TPS65988DH", {
        "PP_HV1": G, "PP_HV2": G,                      # unused power paths: tie to GND (SLVSDB5 Table 5-1)
        "VBUS1": "VBUS_MACA", "VBUS2": "VBUS_MACB", "VIN_3V3": V3,
        "ADCIN1": "PD_ADCIN1", "ADCIN2": "PD_ADCIN2",
        "DRAIN1": "PD_DRAIN1", "DRAIN2": "PD_DRAIN2",  # own copper islands, not GND (SLVSDB5 §10)
        "LDO_3V3": L3, "LDO_1V8": "PD_LDO_1V8",
        "GPIO0": None, "GPIO1": "PD_GPIO1", "GPIO2": None,
        "I2C3_SCL": None, "I2C3_SDA": None, "I2C3_IRQ": None,   # muxes in GPIO mode: I2C3 unused (float)
        "C1_CC1": "MACA_CC1", "C1_CC2": "MACA_CC2", "C2_CC1": "MACB_CC1", "C2_CC2": "MACB_CC2",
        "PP1_CABLE": None, "PP2_CABLE": None,           # VCONN not sourced (UFP): float + "Not Used" in config (TI E2E 766496)
        "I2C1_SCL": "PD_I2C1_SCL", "I2C1_SDA": "PD_I2C1_SDA", "I2C1_IRQ": None,
        "I2C2_SCL": "PD_SCL", "I2C2_SDA": "PD_SDA", "I2C2_IRQ": "PD_IRQ_N",
        "HPD1": "MACA_HPD", "HPD2": "MACB_HPD",
        "SPI_POCI": "PD_SPI_POCI", "SPI_PICO": "PD_SPI_PICO", "SPI_CLK": "PD_SPI_CLK", "SPI_CS": "PD_SPI_CS",
        "GPIO12": "PD_GPIO12", "GPIO13": "PD_GPIO13", "GPIO14": "PD_GPIO14", "GPIO15": "PD_GPIO15",
        "HRESET": "PD_HRESET", "GPIO16": None, "GPIO17": None,
        "C1_USB_P": None, "C1_USB_N": None, "C2_USB_P": None, "C2_USB_N": None,
        "GND": G, "GND_PAD": G}, blk, "dual-port PD / DP Alt Mode controller, UFP_D pin C only")
    cap("22uF 25V", V3, blk, "VIN_3V3 >= 5 uF effective (0805 22 uF for DC-bias margin)", "U1 pin 5")
    cap("22uF 25V", L3, blk, "LDO_3V3 5-25 uF (0805 22 uF for DC-bias margin)", "U1 pin 9")
    cap("4.7uF", "PD_LDO_1V8", blk, "LDO_1V8 4.7 uF typ (2.2-12 uF)", "U1 pin 35")
    # boot straps (SLVSDB5 ADCIN tables): ADCIN1 DIV 0.441 -> SPI_POCI=1: BP_WaitFor3V3_External;
    # ADCIN2 DIV 0.091 -> I2C address bits 000b (port 1) / 100b (port 2)
    res("56k 1%", L3, "PD_ADCIN1", blk, "ADCIN1 divider top", "U1 pin 6")
    res("44.2k 1%", "PD_ADCIN1", G, blk, "ADCIN1 divider bottom (DIV 0.441)", "U1 pin 6")
    res("100k", L3, "PD_ADCIN2", blk, "ADCIN2 divider top", "U1 pin 10")
    res("10k", "PD_ADCIN2", G, blk, "ADCIN2 divider bottom (DIV 0.091)", "U1 pin 10")
    res("1M", "PD_GPIO1", G, blk, "GPIO1 unused: 1M to GND (Table 5-1)", "U1 pin 17")
    res("10k", "PD_I2C1_SCL", L3, blk, "I2C1 unused: 10k to I/O voltage (Table 5-1)")
    res("10k", "PD_I2C1_SDA", L3, blk, "I2C1 unused: 10k to I/O voltage")
    res("10k", "PD_SCL", V3, blk, "I2C2 pull-up (MCU <-> PD)")
    res("10k", "PD_SDA", V3, blk, "I2C2 pull-up")
    res("10k", "PD_IRQ_N", V3, blk, "I2C2_IRQ open-drain pull-up")
    res("100k", "PD_HRESET", G, blk, "HRESET pull-down (run); MCU may pulse high", "U1 pin 44")
    # config flash on LDO_3V3 (dead-battery capable), pull-ups to LDO_3V3 (SLVSDB5 §8.3 flash requirements)
    part("U2", "SPIFLASH8", "W25X20CL", {"CS#": "PD_SPI_CS", "DO": "PD_SPI_POCI", "WP#": "PD_FLASH_WP",
                                         "GND": G, "DI": "PD_SPI_PICO", "CLK": "PD_SPI_CLK",
                                         "HOLD#": "PD_FLASH_HOLD", "VCC": L3, "EP": None}, blk,
         "TPS65988 config flash (2 Mbit; TI minimum 64 kB)", "U1 SPI pins")
    cap("100nF", L3, blk, "flash VCC", "U2 pin 8")
    res("10k", "PD_SPI_CS", L3, blk, "flash CS pull-up")
    res("10k", "PD_SPI_POCI", L3, blk, "SPI_POCI pull-up (boot strap = 1 with flash)")
    res("10k", "PD_FLASH_WP", L3, blk, "flash WP# pull-up")
    res("10k", "PD_FLASH_HOLD", L3, blk, "flash HOLD# pull-up")
    # mux control: PD GPIO events -> TMUX CONF (fitted 0R); MCU alternative path (DNP 0R) for bring-up
    for g, net in (("PD_GPIO12", "MACA_MUX_FLIP"), ("PD_GPIO13", "MACA_MUX_DP"),
                   ("PD_GPIO14", "MACB_MUX_FLIP"), ("PD_GPIO15", "MACB_MUX_DP")):
        res("0R", g, net, blk, f"{g} -> {net} (TPS65988 GPIO event mapping, fitted)")
    for n in ("MACA_CC1", "MACA_CC2", "MACB_CC1", "MACB_CC2"):
        cap("220pF", n, blk, "CC capacitance 220 pF (TPS65988 SLVSDB5 layout example; PD total 200-600 pF incl. TPD8S300)", "U1 CC pin")
    for n in ("PD_LDO_3V3", "PD_LDO_1V8", "PD_SCL", "PD_SDA", "MACA_CC1", "MACB_CC1"):
        tp(n, blk)


# ============================================================================================ video path
def video():
    blk = "video"
    conn = {"AUX_SEL": "DP_AUX_SEL", "Dx_SEL": "DP_SEL", "OE": "DP_OE", "VDD": V3, "GND": G, "EP": G,
            "HPDC": "DP_HPD", "HPDA": "MACA_HPD", "HPDB": "MACB_HPD",
            "AUXAp": "MACA_AUX_P", "AUXAn": "MACA_AUX_N", "AUXBp": "MACB_AUX_P", "AUXBn": "MACB_AUX_N",
            "AUXCp": "DP_AUX_P_SW", "AUXCn": "DP_AUX_N_SW"}
    for k in range(4):
        conn[f"DA{k}p"], conn[f"DA{k}n"] = f"MACA_ML{k}_P", f"MACA_ML{k}_N"
        conn[f"DB{k}p"], conn[f"DB{k}n"] = f"MACB_ML{k}_P", f"MACB_ML{k}_N"
        conn[f"DC{k}p"], conn[f"DC{k}n"] = f"DP_ML{k}_P", f"DP_ML{k}_N"
    for n in ("DDCCLK_A", "DDCDAT_A", "DDCCLK_B", "DDCDAT_B", "DDCCLK_C", "DDCDAT_C", "NC20", "NC21", "NC42"):
        conn[n] = None
    part("U8", "HD3SS215", "HD3SS215I", conn, blk, "DP 2:1 mux A/B -> C, lanes + AUX + HPD")
    cap("100nF", V3, blk, "HD3SS215 VDD", "U8 pin 19")
    cap("100nF", V3, blk, "HD3SS215 VDD", "U8 pin 55")
    cap("10uF", V3, blk, "HD3SS215 VDD bulk", "U8")
    res("10k", "DP_SEL", G, blk, "Dx_SEL default A (3-level input: 10k, SLAS971E)", "U8 pin 56")
    res("10k", "DP_AUX_SEL", G, blk, "AUX_SEL = L: AUX only (3-level input: 10k)", "U8 pin 1")
    res("100k", "DP_OE", G, blk, "OE default low: switch off until the MCU enables it", "U8 pin 43")
    # HPD: monitor HPD -> HPDC -> selected port HPDA/HPDB -> TPS65988 HPD1/HPD2; unselected port pulled low
    res("100k", "DP_HPD", G, blk, "HPD pull-down at J4")
    res("100k", "MACA_HPD", G, blk, "HPD A pull-down (unselected = low)")
    res("100k", "MACB_HPD", G, blk, "HPD B pull-down")
    res("1k", "DP_HPD", "MCU_HPD_SENSE", blk, "HPD sense to the MCU")
    # AUX toward the monitor: AC coupling + source-side bias (VERIFY values against VESA DP source spec)
    two("C", "100nF", "DP_AUX_P_SW", "DP_AUX_P", blk, "AUX+ AC coupling", place_near="J4 pin 15")
    two("C", "100nF", "DP_AUX_N_SW", "DP_AUX_N", blk, "AUX- AC coupling", place_near="J4 pin 17")
    res("100k", "DP_AUX_P", G, blk, "source AUX+ 100k pull-down (VERIFY)", "J4 pin 15")
    res("100k", "DP_AUX_N", V3, blk, "source AUX- 100k pull-up (VERIFY)", "J4 pin 17")
    # main-link lanes go straight from HD3SS215 port C to J4 (L3, owner: 0 R links removed; the DP source
    # AC-couples the main link, the HD3SS215 is a passive switch)
    conn = {"GND": G, "CONFIG1": "DP_CONFIG1", "CONFIG2": G, "AUX+": "DP_AUX_P", "AUX-": "DP_AUX_N",
            "HPD": "DP_HPD", "RTN": G, "DP_PWR": "DP_PWR", "SHIELD": G}
    for k in range(4):
        conn[f"ML{k}+"], conn[f"ML{k}-"] = f"DP_ML{k}_P", f"DP_ML{k}_N"
    part("J4", "DP20", "DP receptacle", conn, blk, "DisplayPort out (to monitor via active DP->HDMI cable)")
    res("1M", "DP_CONFIG1", G, blk, "CONFIG1 1M to GND (VERIFY)", "J4 pin 13")
    part("U9", "SY6280", "SY6280", {"IN": V3, "EN": "DP_PWR_EN", "ISET": "DP_PWR_ISET", "OUT": "DP_PWR", "GND": G},
         blk, "DP_PWR 3.3 V current-limited switch (low drop; DP_PWR >= 2.97 V at 0.5 A)")
    res("11k 1%", "DP_PWR_ISET", G, blk, "ISET: ILIM = 6800/11k = 0.62 A", "U9 pin 3")
    res("100k", "DP_PWR_EN", G, blk, "DP_PWR off until the MCU enables it", "U9 pin 4")
    cap("1uF", V3, blk, "SY6280 IN", "U9 pin 5")
    cap("1uF", "DP_PWR", blk, "DP_PWR decoupling", "J4 pin 20")
    tp("DP_HPD", blk)


# ============================================================================================ USB 2.0
def usb2():
    blk = "usb2"
    part("U10", "TS3USB221A", "TS3USB221A", {"1D+": "MACA_USB_DP", "1D-": "MACA_USB_DM", "2D+": "MACB_USB_DP",
                                             "2D-": "MACB_USB_DM", "D+": "HUB_UP_DP", "D-": "HUB_UP_DM",
                                             "S": "USB_SEL", "OE": "USB_OE_N", "VCC": V3, "GND": G}, blk,
         "USB 2.0 2:1 switch (S=L: 1D = Mac A)")
    cap("100nF", V3, blk, "TS3USB221A VCC", "U10 pin 10")
    res("100k", "USB_SEL", G, blk, "S default Mac A")
    res("10k", "USB_OE_N", V3, blk, "OE pull-up: switch disabled until the MCU enables it")
    part("U11", "USB2512B", "USB2512B", {
        "USBDM_DN1": "KBD_DM", "USBDP_DN1": "KBD_DP", "USBDM_DN2": "MOUSE_DM", "USBDP_DN2": "MOUSE_DP",
        "VDDA33": V3, "VDD33": V3, "TEST": G, "PRTPWR1": "KBD_PWR_EN", "PRTPWR2": "MOUSE_PWR_EN",
        "OCS_N1": "HUB_OCS1_N", "OCS_N2": "HUB_OCS2_N", "CRFILT": "HUB_CRFILT", "PLLFILT": "HUB_PLLFILT",
        "SDA_NONREM1": "HUB_NONREM1", "SCL_CFGSEL0": "HUB_CFGSEL0", "CFG_SEL1": "HUB_CFGSEL1",
        "LOCALPWR_NONREM0": "HUB_NONREM0", "RESET_N": "HUB_RESET_N", "VBUS_DET": "HUB_VBUS_DET",
        "USBDM_UP": "HUB_UP_DM", "USBDP_UP": "HUB_UP_DP", "XTALOUT": "HUB_XO", "XTALIN": "HUB_XI",
        "RBIAS": "HUB_RBIAS", "EP": G,
        "NC6": None, "NC7": None, "NC8": None, "NC9": None, "NC18": None, "NC19": None, "NC20": None,
        "NC21": None}, blk, "USB 2.0 hub, 2 downstream ports, CFG_SEL 00 (internal default config)")
    for pin in (5, 10, 29, 36):
        cap("100nF", V3, blk, "VDDA33", f"U11 pin {pin}")
    for pin in (15, 23):
        cap("100nF", V3, blk, "VDD33", f"U11 pin {pin}")
    cap("1uF", V3, blk, "hub 3.3 V bulk", "U11")
    cap("100nF", "HUB_CRFILT", blk, "CRFILT <= 0.1 uF low ESR (USB251xB datasheet)", "U11 pin 14")
    cap("100nF", "HUB_PLLFILT", blk, "PLLFILT <= 0.1 uF low ESR", "U11 pin 34")
    res("12k 1%", "HUB_RBIAS", G, blk, "RBIAS 12.0k 1%", "U11 pin 35")
    for n in ("HUB_NONREM1", "HUB_CFGSEL0", "HUB_CFGSEL1", "HUB_NONREM0"):
        res("100k", n, G, blk, f"{n} strap = 0 (100k per Microchip checklist)")
    res("10k", "HUB_OCS1_N", V3, blk, "OCS_N1 inactive (SY6280 has no fault output)")
    res("10k", "HUB_OCS2_N", V3, blk, "OCS_N2 inactive")
    res("100k", "HUB_RESET_N", G, blk, "hub held in reset until the MCU releases it")
    res("100k", "HUB_VBUS_DET", G, blk, "VBUS_DET low until the MCU signals a host (self-powered hub)")
    part("Y2", "XTAL4", "24MHz", {"X1": "HUB_XI", "X2": "HUB_XO", "GND": G}, blk, "hub 24 MHz crystal", "U11 pins 32/33")
    cap("18pF", "HUB_XI", blk, "crystal load", "Y2 pin 1")
    cap("18pF", "HUB_XO", blk, "crystal load", "Y2 pin 3")
    for port, u, j, ue in (("KBD", "U12", "J5", "U18"), ("MOUSE", "U13", "J6", "U19")):
        vb = f"VBUS_{port}"
        part(u, "SY6280", "SY6280", {"IN": "VBUS_5V", "EN": f"{port}_PWR_EN", "ISET": f"{port}_ISET",
                                     "OUT": vb, "GND": G}, blk, f"USB-A {port} VBUS current limit")
        res("6.8k", f"{port}_ISET", G, blk, "ISET: ILIM 0.75-1.25 A [rv1106 RSET]", f"{u} pin 3")
        res("100k", f"{port}_PWR_EN", G, blk, "EN must not float; keeps hub BC_EN strap low", f"{u} pin 4")
        cap("10uF 25V", "VBUS_5V", blk, "SY6280 IN", f"{u} pin 5")
        cap("22uF 25V", vb, blk, "SY6280 OUT", f"{u} pin 1")
        cap("47uF", vb, blk, f"USB-A {port} bulk (ceramic, case height rule)", j)
        part(j, "USBA", "USB-A", {"VBUS": vb, "D-": f"{port}_DM", "D+": f"{port}_DP", "GND": G, "SHIELD": G},
             blk, f"USB-A {port}")
        part(ue, "USBLC6", "USBLC6", {"IO1": f"{port}_DP", "IO2": f"{port}_DM", "VBUS": vb, "GND": G}, blk,
             f"ESD on USB-A {port}", j)


# ============================================================================================ MCU + UI + debug
def mcu():
    blk = "mcu"
    gp = {
        "GPIO0": "MCU_UART_TX", "GPIO1": "MCU_UART_RX", "GPIO2": "BTN_A_N", "GPIO3": "BTN_B_N",
        "GPIO4": "LED_A_DRV", "GPIO5": "LED_B_DRV", "GPIO6": "PD_SDA", "GPIO7": "PD_SCL", "GPIO8": "PD_IRQ_N",
        "GPIO9": "PD_HRESET", "GPIO10": "DP_SEL", "GPIO11": "DP_AUX_SEL", "GPIO12": "DP_OE",
        "GPIO13": "USB_SEL", "GPIO14": "USB_OE_N", "GPIO15": "HUB_RESET_N", "GPIO16": "HUB_VBUS_DET",
        "GPIO17": "MCU_HPD_SENSE", "GPIO18": "MACA_TPD_FLT_N", "GPIO19": "MACB_TPD_FLT_N",
        "GPIO20": "MCU_MUXA_FLIP", "GPIO21": "MCU_MUXA_DP", "GPIO22": "MCU_MUXB_FLIP", "GPIO23": "MCU_MUXB_DP",
        "GPIO24": "DP_PWR_EN", "GPIO25": "MCU_SPARE25",
        "GPIO26_ADC0": "MCU_J1_CC1", "GPIO27_ADC1": "MCU_J1_CC2", "GPIO28_ADC2": "RP_5V_SENSE",
        "GPIO29_ADC3": "MCU_SPARE29",
    }
    conn = dict(gp)
    conn.update({"IOVDD": V3, "DVDD": "RP_1V1", "VREG_VIN": V3, "VREG_VOUT": "RP_1V1", "USB_VDD": V3,
                 "ADC_AVDD": V3, "TESTEN": G, "XIN": "RP_XIN", "XOUT": "RP_XOUT", "SWCLK": "RP_SWCLK",
                 "SWDIO": "RP_SWDIO", "RUN": "RP_RUN", "USB_DM": "RP_USB_DM", "USB_DP": "RP_USB_DP",
                 "QSPI_SS": "RP_QSPI_SS", "QSPI_SCLK": "RP_QSPI_SCLK", "QSPI_SD0": "RP_QSPI_SD0",
                 "QSPI_SD1": "RP_QSPI_SD1", "QSPI_SD2": "RP_QSPI_SD2", "QSPI_SD3": "RP_QSPI_SD3", "GND": G})
    part("U14", "RP2040", "RP2040", conn, blk, "MCU: buttons, LEDs, mux selects, HPD sequencing, PD I2C, USB console")
    for pin in (1, 10, 22, 33, 42, 49):
        cap("100nF", V3, blk, "IOVDD", f"U14 pin {pin}")
    cap("100nF", "RP_1V1", blk, "DVDD", "U14 pin 23")
    cap("100nF", "RP_1V1", blk, "DVDD", "U14 pin 50")
    cap("1uF", V3, blk, "VREG_VIN 1 uF (RP2040 HW design guide)", "U14 pin 44")
    cap("1uF", "RP_1V1", blk, "VREG_VOUT 1 uF", "U14 pin 45")
    cap("100nF", V3, blk, "USB_VDD", "U14 pin 48")
    cap("100nF", V3, blk, "ADC_AVDD", "U14 pin 43")
    part("Y1", "XTAL4", "12MHz", {"X1": "RP_XIN", "X2": "RP_XOUT_R", "GND": G}, blk, "RP2040 12 MHz crystal", "U14 pins 20/21")
    res("1k", "RP_XOUT", "RP_XOUT_R", blk, "XOUT series 1k (RP2040 HW design guide)", "U14 pin 21")
    cap("15pF", "RP_XIN", blk, "crystal load (VERIFY for chosen crystal CL)", "Y1 pin 1")
    cap("15pF", "RP_XOUT_R", blk, "crystal load (VERIFY)", "Y1 pin 3")
    part("U15", "SPIFLASH8", "W25Q16JV", {"CS#": "RP_QSPI_SS", "DO": "RP_QSPI_SD1", "WP#": "RP_QSPI_SD2",
                                          "GND": G, "DI": "RP_QSPI_SD0", "CLK": "RP_QSPI_SCLK",
                                          "HOLD#": "RP_QSPI_SD3", "VCC": V3, "EP": None}, blk, "RP2040 QSPI flash")
    cap("100nF", V3, blk, "flash VCC", "U15 pin 8")
    res("1k", "RP_QSPI_SS", "RP_BOOTSEL", blk, "BOOTSEL: short TP to GND at reset (RP2040 HW design guide)")
    tp("RP_BOOTSEL", blk, "BOOTSEL pad (short to GND)")
    res("10k", "RP_RUN", V3, blk, "RUN pull-up")
    for n in ("RP_RUN", "RP_SWCLK", "RP_SWDIO", "MCU_UART_TX", "MCU_UART_RX", "RP_1V1",
              "MCU_SPARE25", "MCU_SPARE29"):
        tp(n, blk)
    # J1 CC sense (detect a 3 A source) and MCU alternative mux control (DNP 0R)
    res("10k", "J1_CC1", "MCU_J1_CC1", blk, "J1 CC1 -> ADC0 (10k limits clamp current)")
    res("10k", "J1_CC2", "MCU_J1_CC2", blk, "J1 CC2 -> ADC1")
    for a, b in (("MCU_MUXA_FLIP", "MACA_MUX_FLIP"), ("MCU_MUXA_DP", "MACA_MUX_DP"),
                 ("MCU_MUXB_FLIP", "MACB_MUX_FLIP"), ("MCU_MUXB_DP", "MACB_MUX_DP")):
        res("0R", a, b, blk, f"{a} -> {b} (bring-up alternative, DNP)", dnp=True)
    # UI: buttons to GND with pull-ups, LEDs driven high through 220R (yellow LED Vf ~1.9 V at 5 mA from a 3.3 V GPIO, L2 round 1)
    for sw, led, x in (("SW1", "D1", "A"), ("SW2", "D2", "B")):
        two("SW2", "Tact RA", f"BTN_{x}_N", G, blk, f"button {x}", ref=sw)
        res("10k", f"BTN_{x}_N", V3, blk, f"button {x} pull-up")
        res("220R", f"LED_{x}_DRV", f"LED_{x}_A", blk, f"LED {x} series (220R: ~6 mA at Vf 1.9 V)")
        part(led, "LED", "LED", {"A": f"LED_{x}_A", "K": G}, blk, f"LED {x} (lit = Mac {x} active)")
    # debug header, footprint only (not populated on boards that go into the case)
    part("J7", "HDR8", "HDR8 DNP", {"1": G, "2": V3, "3": "PD_SDA", "4": "PD_SCL", "5": "PD_IRQ_N",
                                     "6": "RP_SWCLK", "7": "RP_SWDIO", "8": "RP_RUN"}, blk,
         "bring-up header (DNP): external Pico/debugger", dnp=True)
