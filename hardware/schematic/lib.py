"""Shared SKiDL helpers for the screen-mutex KVM schematic (rev A, phase S1).

Pattern from github.com/xavigonzalvo/rv1106-linux-board design/schematic/lib.py:
symbol pin tables with a cited pin-out source per kind, parts created with every pin
connected or explicitly NC, one global net registry.

Pin numbers below equal the pad names of the footprint. Entries marked VERIFY are taken
from a source that still needs the independent verifier's check against the datasheet.
"""
import builtins
from skidl import Net, Part, Pin, POWER, SKIDL

NC = builtins.NC
T = Pin.types
P, I, O, B, PI, PO, OC = T.PASSIVE, T.INPUT, T.OUTPUT, T.BIDIR, T.PWRIN, T.PWROUT, T.OPENCOLL


def _two(n1="1", n2="2"):
    return [("1", n1, P), ("2", n2, P)]


def _seq(names, start=1):
    return [(str(i + start), n, P) for i, n in enumerate(names)]


# ------------------------------------------------------------------------------------------------------------
# kind -> (ref prefix, [(pad, name, type)], pin-out source)
# ------------------------------------------------------------------------------------------------------------
KIND = {
    "R": ("R", _two(), "2-terminal"),
    "C": ("C", _two(), "2-terminal"),
    "L": ("L", _two(), "2-terminal inductor"),
    "F": ("F", _two(), "2-terminal PPTC"),
    "D": ("D", _two("K", "A"), "pad 1 = cathode, pad 2 = anode (KiCad D_SMA)"),
    "LED": ("D", _two("K", "A"), "ROHM SML-A1x data sheet Rev.013 p.1 cathode index / JLC EasyEDA pin 1: pad 1 = cathode, pad 2 = anode"),
    "TP": ("TP", [("1", "1", P)], "single test pad"),
    "SW2": ("SW", _two(), "ALPS SKRT circuit diagram: switch between terminal 2 and the common terminals 1+3 (both pads numbered 1); bracket pads MP mechanical"),
    # ---------------------------------------------------------------- ICs
    "TPS65988": ("U", [
        ("1", "PP_HV2", P), ("2", "PP_HV2", P), ("3", "VBUS2", PI), ("4", "VBUS2", PI), ("5", "VIN_3V3", PI),
        ("6", "ADCIN1", I), ("7", "DRAIN2", P), ("8", "DRAIN1", P), ("9", "LDO_3V3", PO), ("10", "ADCIN2", I),
        ("11", "PP_HV1", P), ("12", "PP_HV1", P), ("13", "VBUS1", PI), ("14", "VBUS1", PI), ("15", "DRAIN1", P),
        ("16", "GPIO0", B), ("17", "GPIO1", B), ("18", "GPIO2", B), ("19", "DRAIN1", P), ("20", "GND", PI),
        ("21", "I2C3_SCL", B), ("22", "I2C3_SDA", B), ("23", "I2C3_IRQ", I), ("24", "C1_CC1", B),
        ("25", "PP1_CABLE", P), ("26", "C1_CC2", B), ("27", "I2C1_SCL", B), ("28", "I2C1_SDA", B),
        ("29", "I2C1_IRQ", OC), ("30", "HPD1", B), ("31", "HPD2", B), ("32", "I2C2_SCL", B), ("33", "I2C2_SDA", B),
        ("34", "I2C2_IRQ", OC), ("35", "LDO_1V8", PO), ("36", "SPI_POCI", I), ("37", "SPI_PICO", O),
        ("38", "SPI_CLK", O), ("39", "SPI_CS", O), ("40", "GPIO12", B), ("41", "GPIO13", B), ("42", "GPIO14", B),
        ("43", "GPIO15", B), ("44", "HRESET", I), ("45", "C2_CC1", B), ("46", "PP2_CABLE", P), ("47", "C2_CC2", B),
        ("48", "GPIO16", B), ("49", "GPIO17", B), ("50", "C1_USB_P", B), ("51", "GND", PI), ("52", "DRAIN2", P),
        ("53", "C1_USB_N", B), ("54", "C2_USB_P", B), ("55", "C2_USB_N", B), ("56", "DRAIN2", P),
        ("57", "DRAIN2", P), ("58", "DRAIN1", P), ("59", "GND_PAD", PI)],
        "TI SLVSDB5 (TPS65988) Table 5-1 Pin Functions, RSH package; pads 57/58 DRAIN EPs, 59 GND EP"),
    "TPD8S300": ("U", [
        ("1", "C_SBU1", P), ("2", "C_SBU2", P), ("3", "VBIAS", P), ("4", "C_CC1", P), ("5", "C_CC2", P),
        ("6", "RPD_G2", P), ("7", "RPD_G1", P), ("8", "GND", PI), ("9", "FLT", OC), ("10", "VPWR", PI),
        ("11", "CC2", P), ("12", "CC1", P), ("13", "GND", PI), ("14", "SBU2", P), ("15", "SBU1", P),
        ("16", "D4", P), ("17", "D3", P), ("18", "GND", PI), ("19", "D2", P), ("20", "D1", P), ("21", "EP", PI)],
        "TI SLVSDD6B Pin Functions, RUK WQFN-20 (pad 21 = thermal pad, GND)"),
    "TMUXHS4446": ("U", [
        ("1", "MODE0", I), ("2", "DP1+", P), ("3", "DP1-", P), ("4", "VCC", PI), ("5", "DP2+", P), ("6", "DP2-", P),
        ("7", "VCC", PI), ("8", "DP3+", P), ("9", "DP3-", P), ("10", "VCC", PI), ("11", "SSTX+", P),
        ("12", "SSTX-", P), ("13", "MODE1", I), ("14", "A0", I), ("15", "GND", PI), ("16", "SSRX+", P),
        ("17", "SSRX-", P), ("18", "GND", PI), ("19", "AUX+", P), ("20", "AUX-", P), ("21", "SBU2", P),
        ("22", "SBU1", P), ("23", "VCC", PI), ("24", "CRX1-", P), ("25", "CRX1+", P), ("26", "VCC", PI),
        ("27", "CTX1-", P), ("28", "CTX1+", P), ("29", "VCC", PI), ("30", "CTX2-", P), ("31", "CTX2+", P),
        ("32", "VCC", PI), ("33", "CRX2-", P), ("34", "CRX2+", P), ("35", "CONF0", I), ("36", "CONF1", I),
        ("37", "GND", PI), ("38", "CONF2", I), ("39", "DP0+", P), ("40", "DP0-", P), ("41", "EP", PI)],
        "TI SLASF51 (TMUXHS4446) Pin Functions, RET WQFN-40; pad 41 = thermal pad GND"),
    "HD3SS215": ("U", [
        ("1", "AUX_SEL", I), ("2", "DC0p", P), ("3", "DC0n", P), ("4", "GND", PI), ("5", "DC1p", P),
        ("6", "DC1n", P), ("7", "GND", PI), ("8", "DC2p", P), ("9", "DC2n", P), ("10", "GND", PI), ("11", "DC3p", P),
        ("12", "DC3n", P), ("13", "AUXCp", P), ("14", "AUXCn", P), ("15", "HPDC", P), ("16", "HPDA", P),
        ("17", "HPDB", P), ("18", "DDCCLK_C", P), ("19", "VDD", PI), ("20", "NC20", P), ("21", "NC21", P),
        ("22", "DDCCLK_B", P), ("23", "DDCDAT_B", P), ("24", "AUXBp", P), ("25", "AUXBn", P), ("26", "DDCDAT_C", P),
        ("27", "DDCCLK_A", P), ("28", "DDCDAT_A", P), ("29", "AUXAn", P), ("30", "AUXAp", P), ("31", "DB3n", P),
        ("32", "DB3p", P), ("33", "GND", PI), ("34", "DB2n", P), ("35", "DB2p", P), ("36", "GND", PI),
        ("37", "DB1n", P), ("38", "DB1p", P), ("39", "GND", PI), ("40", "DB0n", P), ("41", "DB0p", P),
        ("42", "NC42", P), ("43", "OE", I), ("44", "DA3n", P), ("45", "DA3p", P), ("46", "GND", PI), ("47", "DA2n", P),
        ("48", "DA2p", P), ("49", "GND", PI), ("50", "DA1n", P), ("51", "DA1p", P), ("52", "GND", PI),
        ("53", "DA0n", P), ("54", "DA0p", P), ("55", "VDD", PI), ("56", "Dx_SEL", I), ("57", "EP", PI)],
        "TI SLAS971E (HD3SS215) Pin Functions, RTQ VQFN-56; pad 57 = thermal pad GND"),
    "TS3USB221A": ("U", [("1", "1D+", P), ("2", "1D-", P), ("3", "2D+", P), ("4", "2D-", P), ("5", "GND", PI),
                         ("6", "OE", I), ("7", "D-", P), ("8", "D+", P), ("9", "S", I), ("10", "VCC", PI)],
                   "TI SCDS277A p.3 Pin Functions (RSE) [reused from rv1106-linux-board lib.py]"),
    "USB2512B": ("U", [
        ("1", "USBDM_DN1", P), ("2", "USBDP_DN1", P), ("3", "USBDM_DN2", P), ("4", "USBDP_DN2", P),
        ("5", "VDDA33", PI), ("6", "NC6", P), ("7", "NC7", P), ("8", "NC8", P), ("9", "NC9", P), ("10", "VDDA33", PI),
        ("11", "TEST", I), ("12", "PRTPWR1", O), ("13", "OCS_N1", I), ("14", "CRFILT", P), ("15", "VDD33", PI),
        ("16", "PRTPWR2", O), ("17", "OCS_N2", I), ("18", "NC18", P), ("19", "NC19", P), ("20", "NC20", P),
        ("21", "NC21", P), ("22", "SDA_NONREM1", B), ("23", "VDD33", PI), ("24", "SCL_CFGSEL0", B),
        ("25", "CFG_SEL1", B), ("26", "RESET_N", I), ("27", "VBUS_DET", I), ("28", "LOCALPWR_NONREM0", B),
        ("29", "VDDA33", PI), ("30", "USBDM_UP", P), ("31", "USBDP_UP", P), ("32", "XTALOUT", O),
        ("33", "XTALIN", I), ("34", "PLLFILT", P), ("35", "RBIAS", P), ("36", "VDDA33", PI), ("37", "EP", PI)],
        "Microchip USB251xB DS00001692 pin table, 36-QFN (pins 1/2 inferred from PRT_DIS pairing; pin 25 "
        "CFG_SEL1/HS_IND: VERIFY); pad 37 = ePad VSS"),
    "RP2040": ("U", [
        ("1", "IOVDD", PI), ("2", "GPIO0", B), ("3", "GPIO1", B), ("4", "GPIO2", B), ("5", "GPIO3", B),
        ("6", "GPIO4", B), ("7", "GPIO5", B), ("8", "GPIO6", B), ("9", "GPIO7", B), ("10", "IOVDD", PI),
        ("11", "GPIO8", B), ("12", "GPIO9", B), ("13", "GPIO10", B), ("14", "GPIO11", B), ("15", "GPIO12", B),
        ("16", "GPIO13", B), ("17", "GPIO14", B), ("18", "GPIO15", B), ("19", "TESTEN", I), ("20", "XIN", I),
        ("21", "XOUT", O), ("22", "IOVDD", PI), ("23", "DVDD", PI), ("24", "SWCLK", I), ("25", "SWDIO", B),
        ("26", "RUN", I), ("27", "GPIO16", B), ("28", "GPIO17", B), ("29", "GPIO18", B), ("30", "GPIO19", B),
        ("31", "GPIO20", B), ("32", "GPIO21", B), ("33", "IOVDD", PI), ("34", "GPIO22", B), ("35", "GPIO23", B),
        ("36", "GPIO24", B), ("37", "GPIO25", B), ("38", "GPIO26_ADC0", B), ("39", "GPIO27_ADC1", B),
        ("40", "GPIO28_ADC2", B), ("41", "GPIO29_ADC3", B), ("42", "IOVDD", PI), ("43", "ADC_AVDD", PI),
        ("44", "VREG_VIN", PI), ("45", "VREG_VOUT", PO), ("46", "USB_DM", B), ("47", "USB_DP", B),
        ("48", "USB_VDD", PI), ("49", "IOVDD", PI), ("50", "DVDD", PI), ("51", "QSPI_SD3", B),
        ("52", "QSPI_SCLK", O), ("53", "QSPI_SD0", B), ("54", "QSPI_SD2", B), ("55", "QSPI_SD1", B),
        ("56", "QSPI_SS", B), ("57", "GND", PI)],
        "Raspberry Pi RP2040 datasheet §1.4.2 pin locations / Table 2 (QFN-56, pad 57 = GND) (VERIFY)"),
    "SPIFLASH8": ("U", [("1", "CS#", I), ("2", "DO", B), ("3", "WP#", B), ("4", "GND", PI), ("5", "DI", B),
                        ("6", "CLK", I), ("7", "HOLD#", B), ("8", "VCC", PI), ("9", "EP", P)],
                  "Winbond W25X05CL / W25Q16JV USON-8 (2x3) pin-out: 1 /CS, 2 DO, 3 /WP, 4 GND, 5 DI, 6 CLK, "
                  "7 /HOLD, 8 VCC, EP unconnected (VERIFY per datasheet)"),
    "TPD4E05U06": ("D", [("1", "D1+", P), ("2", "D1-", P), ("3", "GND", PI), ("4", "D2+", P), ("5", "D2-", P),
                         ("6", "NC6", P), ("7", "NC7", P), ("8", "GND", PI), ("9", "NC9", P), ("10", "NC10", P)],
                   "TI SLVSBO7O Table 4-2 TPD4E05U06 DQA: 1/2/4/5 IO, 3/8 GND, 6/7/9/10 NC (L1 verifier: confirmed)"),
    "TLV62569": ("U", [("1", "EN", I), ("2", "GND", PI), ("3", "SW", PO), ("4", "VIN", PI), ("5", "FB", I)],
                 "TI SLVSDG1C p.3 Pin Functions, SOT23-5 (DBV) [reused from rv1106-linux-board]"),
    "SY6280": ("U", [("1", "OUT", PO), ("2", "GND", PI), ("3", "ISET", P), ("4", "EN", I), ("5", "IN", PI)],
               "Silergy AN_SY6280 Rev 0.1 p.2 Pinout table [reused from rv1106-linux-board]"),
    "USBLC6": ("U", [("1", "IO1", P), ("2", "GND", P), ("3", "IO2", P), ("4", "IO2", P), ("5", "VBUS", P),
                     ("6", "IO1", P)],
               "ST USBLC6-2 DocID 11265 Rev 5 p.1 Figure 1 [reused from rv1106-linux-board]"),
    "XTAL4": ("Y", [("1", "X1", P), ("2", "GND", P), ("3", "X2", P), ("4", "GND", P)],
              "3225 4-pad crystal: 1/3 crystal, 2/4 GND (TAXM24M4RFBCCT2T, as rv1106-linux-board Y1)"),
    # ---------------------------------------------------------------- connectors
    "USBC24": ("J", [(n, n, P) for n in (
        "A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10", "A11", "A12",
        "B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B9", "B10", "B11", "B12", "SH")],
        "USB Type-C receptacle 24-pin, USB-IF Type-C spec Table 3-4 receptacle pin-out (A2/A3 TX1, B11/B10 RX1, "
        "B2/B3 TX2, A11/A10 RX2, A5/B5 CC, A6/B6 D+, A7/B7 D-, A8/B8 SBU, A4/A9/B4/B9 VBUS, A1/A12/B1/B12 GND); "
        "shell pads named SH. Part: SHOU HAN TYPE-C 24P QT (C2681555), footprint from its datasheet p6"),
    "USBC16": ("J", [(n, n, P) for n in ("A1", "A4", "A5", "A6", "A7", "A8", "A9", "A12",
                                          "B1", "B4", "B5", "B6", "B7", "B8", "B9", "B12", "SH")],
               "KiCad Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12 pad names [reused from rv1106-linux-board]"),
    "DP20": ("J", [("1", "ML0+", P), ("2", "GND", P), ("3", "ML0-", P), ("4", "ML1+", P), ("5", "GND", P),
                   ("6", "ML1-", P), ("7", "ML2+", P), ("8", "GND", P), ("9", "ML2-", P), ("10", "ML3+", P),
                   ("11", "GND", P), ("12", "ML3-", P), ("13", "CONFIG1", P), ("14", "CONFIG2", P), ("15", "AUX+", P),
                   ("16", "GND", P), ("17", "AUX-", P), ("18", "HPD", P), ("19", "RTN", P), ("20", "DP_PWR", P),
                   ("SH", "SHIELD", P)],
             "DisplayPort source receptacle, VESA DP 1.2 pin-out; Molex 47272-0001 (LCSC C587824) pads 1-20 + shell"),
    "USBA": ("J", [("1", "VBUS", P), ("2", "D-", P), ("3", "D+", P), ("4", "GND", P), ("SH", "SHIELD", P)],
             "USB-A receptacle AF 90 WJDG (C456018): 1 VBUS, 2 D-, 3 D+, 4 GND, shell [reused from rv1106-linux-board]"),
    "HDR8": ("J", [(str(n), str(n), P) for n in range(1, 9)], "1x8 2.54 mm header footprint (DNP)"),
}

# ------------------------------------------------------------------------------------------------------------
# value -> (LCSC, MPN, footprint) for passives and known parts (all closed in phase L1)
# ------------------------------------------------------------------------------------------------------------
PARTS = {
    "100nF": ("C1525", "CL05B104KO5NNNC", "Capacitor_SMD:C_0402_1005Metric"),
    "100nF 50V": ("C307331", "CL05B104KB54PNC (VERIFY 50V 0402 X7R)", "Capacitor_SMD:C_0402_1005Metric"),
    "1uF": ("C52923", "CL05A105KA5NQNC", "Capacitor_SMD:C_0402_1005Metric"),
    "1uF 25V": ("C15849", "CL10A105KB8NNNC (0603 25V)", "Capacitor_SMD:C_0603_1608Metric"),
    "4.7uF": ("C23733", "CL05A475MP5NRNC (VERIFY)", "Capacitor_SMD:C_0402_1005Metric"),
    "10uF": ("C19702", "CL10A106KP8NNNC", "Capacitor_SMD:C_0603_1608Metric"),
    "10uF 25V": ("C96446", "10uF 25V X5R 0603 [rv1106 C_IN_U6]", "Capacitor_SMD:C_0603_1608Metric"),
    "22uF": ("C59461", "CL10A226MQ8NRNC (VERIFY)", "Capacitor_SMD:C_0603_1608Metric"),
    "22uF 25V": ("C45783", "CL21A226MAQNNNE [rv1106 C34]", "Capacitor_SMD:C_0805_2012Metric"),
    "47uF": ("C16780", "CL21A476MQYNNNE (VERIFY 0805 47uF 6.3V)", "Capacitor_SMD:C_0805_2012Metric"),
    "10nF 50V": ("C15195", "CL05B103KB5NNNC (VERIFY)", "Capacitor_SMD:C_0402_1005Metric"),
    "18pF": ("C1549", "0402CG180J500NT [rv1106 C76]", "Capacitor_SMD:C_0402_1005Metric"),
    "15pF": ("C1548", "0402CG150J500NT (VERIFY)", "Capacitor_SMD:C_0402_1005Metric"),
    "6.8pF": ("C1576", "6.8pF C0G 0402 [rv1106 C_FF_U6]", "Capacitor_SMD:C_0402_1005Metric"),
    "220pF": ("C1603", "0402 220pF 50V (VERIFY C0G/X7R part)", "Capacitor_SMD:C_0402_1005Metric"),
    "11k 1%": ("C25749", "0402WGF1102TCE (VERIFY)", "Resistor_SMD:R_0402_1005Metric"),
    "W25X20CL": ("C164121", "W25X20CLUXIG (2 Mbit, 4 KB sectors)", "Package_SON:Winbond_USON-8-1EP_3x2mm_P0.5mm_EP0.2x1.6mm"),
    "0R": ("C17168", "0402WGF0000TCE", "Resistor_SMD:R_0402_1005Metric"),
    "27R": ("C25100", "0402WGF270JTCE (VERIFY)", "Resistor_SMD:R_0402_1005Metric"),
    "1k": ("C11702", "0402WGF1001TCE", "Resistor_SMD:R_0402_1005Metric"),
    "100R": ("C25076", "0402WGF1000TCE", "Resistor_SMD:R_0402_1005Metric"),
    "220R": ("C25091", "0402WGF2200TCE", "Resistor_SMD:R_0402_1005Metric"),
    "5.1k": ("C25905", "0402WGF5101TCE [rv1106 R1]", "Resistor_SMD:R_0402_1005Metric"),
    "6.8k": ("C25917", "0402WGF6801TCE (VERIFY) [rv1106 RSET]", "Resistor_SMD:R_0402_1005Metric"),
    "10k": ("C25744", "0402WGF1002TCE", "Resistor_SMD:R_0402_1005Metric"),
    "12k 1%": ("C25752", "0402WGF1202TCE (VERIFY)", "Resistor_SMD:R_0402_1005Metric"),
    "47k": ("C25792", "0402WGF4702TCE (VERIFY)", "Resistor_SMD:R_0402_1005Metric"),
    "56k 1%": ("C25796", "0402WGF5602TCE (VERIFY)", "Resistor_SMD:R_0402_1005Metric"),
    "44.2k 1%": ("C25895", "0402WGF4422TCE", "Resistor_SMD:R_0402_1005Metric"),
    "100k": ("C25741", "0402WGF1003TCE [rv1106 R_FBB]", "Resistor_SMD:R_0402_1005Metric"),
    "442k 1%": ("C5101", "0402WGF4423TCE [rv1106 R22]", "Resistor_SMD:R_0402_1005Metric"),
    "1M": ("C26083", "0402WGF1004TCE [rv1106 R51]", "Resistor_SMD:R_0402_1005Metric"),
    "2.2uH": ("C602029", "FHD4020S-2R2MT [rv1106 L1]", "board:L_FHD4020S_4.0x4.0mm"),
    "PPTC 3A": ("C883162", "BSMD1812-300-16V [rv1106 F1]", "Fuse:Fuse_1812_4532Metric"),
    "PPTC 0.5A": ("C883122", "BSMD1206-050-6V (0.5 A hold, 6 V)", "Fuse:Fuse_1206_3216Metric"),
    "SMAJ5.0A": ("C113952", "SMAJ5.0A [rv1106 D1]", "Diode_SMD:D_SMA"),
    "TPS65988DH": ("C2156209", "TPS65988DHRSHR", "board:TI_RSH0056E_VQFN-56_7x7mm_P0.4mm_3EP"),
    "TPD8S300": ("C571205", "TPD8S300RUKR", "board:TI_RUK0020B_WQFN-20_3x3mm_P0.4mm_EP1.7x1.7mm"),
    "TMUXHS4446": ("C35471229", "TMUXHS4446RETR", "board:TI_RET0040A_WQFN-40_3x6mm_P0.4mm_EP1.7x4.5mm"),
    "HD3SS215I": ("C2674393", "HD3SS215IRTQR", "board:TI_RTQ0056B_VQFN-56_8x8mm_P0.5mm_EP4.5x5.2mm"),
    "TS3USB221A": ("C128396", "TS3USB221ARSER", "board:TI_RSE0010A_UQFN-10_1.5x2mm_P0.5mm"),
    "USB2512B": ("C626658", "USB2512B-AEZG-TR", "Package_DFN_QFN:QFN-36-1EP_6x6mm_P0.5mm_EP3.7x3.7mm"),
    "RP2040": ("C2040", "RP2040", "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm"),
    "W25X05CL": ("-", "W25X05CLUXIG (unused alternative)", "Package_SON:Winbond_USON-8-1EP_3x2mm_P0.5mm_EP0.2x1.6mm"),
    "W25Q16JV": ("C2843335", "W25Q16JVUXIQ", "Package_SON:Winbond_USON-8-1EP_3x2mm_P0.5mm_EP0.2x1.6mm"),
    "TPD4E05U06": ("C138714", "TPD4E05U06DQAR", "board:TI_DQA0010A_USON-10_1x2.5mm_P0.5mm"),
    "TLV62569": ("C141836", "TLV62569DBVR", "Package_TO_SOT_SMD:SOT-23-5"),
    "SY6280": ("C55136", "SY6280AAC", "Package_TO_SOT_SMD:SOT-23-5"),
    "USBLC6": ("C7519", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6"),
    "24MHz": ("C164058", "TAXM24M4RFBCCT2T (CL 12 pF) [rv1106 Y1]", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm"),
    "12MHz": ("C20625731", "ABRACON ABM8-272-T3 12 MHz 3225, CL 10 pF (RP2040 hardware design guide)", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm"),
    "USB-C 24P": ("C2681555", "SHOU HAN TYPE-C 24P QT: top-mount R/A, SMT pads 0.5 mm + 4 THT shell slots, body 8.94x7.90x3.16; datasheet p6 layout", "board:USB_C_24P_SHOUHAN_TYPE-C-24P-QT"),
    "USB-C 16P": ("C165948", "TYPE-C-31-M-12 [rv1106 J1]", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12"),
    "DP receptacle": ("C587824", "Molex 47272-0001", "board:DisplayPort_Molex_47272-0001"),
    "USB-A": ("C456018", "AF 90 WJDG [rv1106 J4]", "board:USB_A_AF90_WJDG_RightAngle_THT"),
    "LED": ("C47126704", "ROHM SML-A12WTT86 side-view yellow 590 nm, Vf 2.0 V", "board:LED_ROHM_SML-A12_SideView_1.6x1.15mm"),
    "Tact RA": ("C110293", "ALPS SKRTLAE010 side-push tact switch 4.5x3.4x3.3, actuator axis 1.7", "board:SW_ALPS_SKRTLAE010_SidePush"),
    "TP": ("", "test pad", "TestPoint:TestPoint_Pad_D1.0mm"),
    "HDR8 DNP": ("", "1x8 2.54 mm header, not populated", "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical"),
}

POWER_NETS = {"GND", "VBUS_IN", "VBUS_5V", "VCC_3V3", "VBUS_MACA", "VBUS_MACB", "PD_LDO_3V3", "PD_LDO_1V8",
              "RP_1V1", "VBUS_KBD", "VBUS_MOUSE", "DP_PWR"}
_NETS = {}
CREATED = {}
_COUNT = {}


def N(name):
    if name not in _NETS:
        n = Net(name)
        if name in POWER_NETS:
            n.drive = POWER
        _NETS[name] = n
    return _NETS[name]


def _next_ref(pre):
    _COUNT[pre] = _COUNT.get(pre, 100) + 1
    return f"{pre}{_COUNT[pre]}"


def part(ref, kind, value, conns, block, role="", place_near="", dnp=False):
    """Create one part. conns: {pin number or name: net | None (NC)}; every pin must be listed.
    ref=None -> auto ref (prefix + running number from 101)."""
    pre, pins, src = KIND[kind]
    ref = ref or _next_ref(pre)
    assert ref not in CREATED, f"{ref} twice"
    lcsc, mpn, fp = PARTS[value]
    p = Part(tool=SKIDL, name=kind, ref_prefix=pre, footprint=fp, tag=ref,
             pins=[Pin(num=n, name=nm, func=t) for n, nm, t in pins])
    p.ref = ref
    p.value = value
    for k, v in dict(LCSC=lcsc, MPN=mpn, Block=block, Role=role, place_near=place_near, pinout_source=src).items():
        if v:
            p.fields[k] = v
    if dnp:
        p.fields["DNP"] = "yes"
    done = set()
    for key, net in conns.items():
        nums = [n for n, nm, _ in pins if n == str(key)] or [n for n, nm, _ in pins if nm == str(key)]
        assert nums, f"{ref}: no pin {key}"
        for num in nums:
            pin = [q for q in p.pins if str(q.num) == num][0]
            if net is None:
                pin += NC
            else:
                N(net).__iadd__(pin)
            done.add(num)
    missing = [n for n, _, _ in pins if n not in done]
    assert not missing, f"{ref} ({kind}): unconnected pins {missing}"
    CREATED[ref] = p
    return p


def two(kind, value, a, b, block, role="", ref=None, place_near="", dnp=False):
    return part(ref, kind, value, {"1": a, "2": b}, block, role, place_near, dnp)


def cap(value, net, block, role="", place_near="", gnd="GND"):
    return two("C", value, net, gnd, block, role or f"decoupling {net}", place_near=place_near)


def res(value, a, b, block, role="", place_near="", dnp=False, ref=None):
    return two("R", value, a, b, block, role, ref=ref, place_near=place_near, dnp=dnp)


def tp(net, block, role="", ref=None):
    return part(ref, "TP", "TP", {"1": net}, block, role or f"test pad {net}")
