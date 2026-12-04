"""Example page script: one 3.3 V buck group and one LED group, drawn with schgen.py in the house style.
Copy schgen.py into the project tools/ folder, add a sheet block for sheets/03_power.kicad_sch to the root sheet,
then run:  python tools/pages/example_page.py
Read it as the pattern: part at the centre of its group, passives at their pins, power symbols on stubs, group box,
note beside the circuit, PWR_FLAG block in a corner.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from schgen import Sheet

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
s = Sheet(os.path.join(REPO, "hardware/sheets/03_power.kicad_sch"), os.path.join(REPO, "hardware/my-board.kicad_sch"), "Power", 3)
R0402 = {"Footprint": "Resistor_SMD:R_0402_1005Metric"}
C0402 = {"Footprint": "Capacitor_SMD:C_0402_1005Metric"}
C0805 = {"Footprint": "Capacitor_SMD:C_0805_2012Metric"}


def cap(x, y, value, fields=C0402, spec=None):
    """Vertical cap hanging from a rail at (x, y), its own GND symbol under it."""
    s.part("Device", "C", "C", value, x, y + 3.81, fields=fields, spec=spec)
    s.power("GND", x, y + 7.62)


def res(x, y, value, spec=None):
    """Vertical resistor, pin 1 at (x, y)."""
    return s.part("Device", "R", "R", value, x, y + 3.81, fields=R0402, spec=spec)


# ------------------------------------------------ 3.3 V BUCK (TLV62569): input left, output right, GND below
u = s.part("Regulator_Switching", "TLV62569DBV", "U", "TLV62569DBVR", 91.44, 66.04,
           fields={"MPN": "TLV62569DBVR", "Manufacturer": "Texas Instruments",
                   "Datasheet": "https://www.ti.com/lit/ds/symlink/tlv62569.pdf", "Description": "2 A buck, 3V3 from 5V_IN"})
vin, en, sw, fb = u["VIN"], u["EN"], u["SW"], u["FB"]
s.power("5V_IN", 40.64, vin[1]); s.wire((40.64, vin[1]), vin)
cap(55.88, vin[1], "10µF", C0805, "25V X5R"); cap(71.12, vin[1], "100nF")
s.wire(en, (81.28, en[1]), (81.28, 81.28), (45.72, 81.28)); s.power("5V_IN", 45.72, 81.28, down=True)  # always on
s.power("GND", *u["GND"])
L = s.part("Device", "L", "L", "2.2µH", 109.22, sw[1], rot=90, spec="Isat ≥ 3A",
           fields={"Footprint": "Inductor_SMD:L_Coilcraft_XAL4020-XXX", "MPN": "XAL4020-222MEC", "Manufacturer": "Coilcraft"})
s.wire(sw, L["1"]); s.wire(L["2"], (160.02, sw[1])); s.power("3V3", 160.02, sw[1])
res(121.92, sw[1], "453kΩ", "1%"); res(121.92, sw[1] + 7.62, "100kΩ", "1%"); s.power("GND", 121.92, sw[1] + 15.24)
s.wire(fb, (101.6, fb[1]), (101.6, sw[1] + 7.62), (121.92, sw[1] + 7.62))
cap(137.16, sw[1], "22µF", C0805, "10V X5R")
s.group(f"TLV62569DBVR ({u.ref})", 15.24, 15.24, 172.72, 119.38, note="3V3 BUCK, 5V_IN -> 3.32 V, ALWAYS ON")
s.note(["VOUT = 0.6 V x (1 + 453k / 100k) = 3.32 V (datasheet eq. 2, R2 <= 200k)",
        "L 2.2 µH, COUT 22 µF (10-47 µF allowed)"], 22.86, 96.52)

# ------------------------------------------------ POWER LED: 3V3 present
s.power("3V3", 198.12, 45.72)
res(198.12, 45.72, "1kΩ")
s.part("Device", "LED", "D", "GRN", 198.12, 57.15, rot=90, fields={"Footprint": "LED_SMD:LED_0603_1608Metric"})
s.power("GND", 198.12, 60.96)
s.group("POWER LED", 177.8, 15.24, 241.3, 86.36)
s.note(["(3.3 V - 2.1 V) / 1 kΩ = 1.2 mA"], 182.88, 71.12)

# ------------------------------------------------ PWR_FLAG block: input rails come from a connector, 3V3 through the inductor
s.flag_box(15.24, 251.46, 106.68, 281.94)
for i, rail in enumerate(("5V_IN", "GND", "3V3")):
    fx = 30.48 + i * 25.4
    fl = s.part("power", "PWR_FLAG", "#FLG", "PWR_FLAG", fx, 264.16); fl.ref = s.ref("#FLG")
    s.wire((fx, 264.16), (fx, 269.24)); s.power(rail, fx, 269.24, down=rail != "GND")

s.write()
