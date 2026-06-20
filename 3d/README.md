# PiTurret — 3D Hardware & Airsoft Gun Variants

This folder fills the **"5. 3D print coming ..."** TODO from the project root
README. It contains a parametric pan/tilt mount and **three airsoft gun
variants**, each with generated STL files and rendered previews of the printed
hardware and the final assembled setup.

## Concept review (what's in the repo today)

`run.py` spins two threads: `reader.py` decodes a USB joystick (evdev) and
pushes commands onto a queue; `turret.py` drains the queue and drives the
hardware. Motion is a 2-axis pan/tilt — `MOTOR_X` (pan) and `MOTOR_Y` (tilt)
are NEMA 17 steppers on the Adafruit Stepper HAT, geared through GT2 belts.
Firing is a single GPIO line (`TRIGGER_PIN = 17`) driving a 5V relay wired
between the airsoft gun's battery and its firing motor, i.e. the relay
replaces the trigger switch.

**Key design constraint:** the firing architecture only works with **electric
(AEG) guns** — there is no solenoid/HPA path. So every variant below stays
electric, which keeps the Pi/HAT/relay electronics identical and changes
**only the printed mount geometry** between variants. That is the clean
abstraction the variants are built around: one "brain", three "weapon modules".

Two small notes spotted while reviewing, for whenever firmware work resumes
(not changed here): `reader.py` never enqueues pan commands on `ABS_X`
(rotate is wired to `ABS_RZ` only), and the trigger relay is a single GPIO
line, so the dual-gun variant fires both barrels together unless a second
relay + GPIO is added.

## The three variants

All AEG/electric, all share the same Pi 3B+, Stepper HAT, NEMA 17 pair, GT2
drivetrain, and relay-fire scheme. They differ in mass, footprint and cradle.

| Variant | Gun(s) | ~Length | Cradle | Tilt strategy | Relays | Best for |
|---|---|---|---|---|---|---|
| **A — Scout** | 1× compact SMG (MP5K / Scorpion EVO) | 420 mm | 70 mm narrow | direct drive | 1 | Lightest & fastest slew; portable sentry |
| **B — Carbine** | 1× full-size M4 / AR15 | 780 mm | 80 mm + counterweight | direct drive | 1 | Balanced general purpose; best range |
| **C — Sentry** | 2× M4 / AR15 (original concept) | 780 mm | 190 mm dual | geared-down / counterweighted | 2 | Max volume of fire; fixed emplacement |

### Where to buy the guns (all electric / AEG)

- **A — Scout (compact SMG):**
  - Elite Force / Umarex H&K MP5K AEG — [Evike](https://www.evike.com/products/16203/) · [Amazon](https://www.amazon.com/Heckler-Koch-Airsoft-Rifle-2275055/dp/B0831V1HDC)
  - ASG CZ Scorpion EVO 3 A1 AEG — [Evike](https://www.evike.com/products/48451/) · [Airsoft Station](https://airsoftstation.com/asg-cz-scorpion-evo-3-a1-carbine-aeg-airsoft-rifle/) · [Amazon](https://www.amazon.com/ASG-Scorpion-Evo-Airsoft-Gun/dp/B00MBR9JZ2)
- **B — Carbine (single M4 / AR15):**
  - SOFT AIR USA Colt M4A1 CQBR AEG — [Amazon](https://www.amazon.com/Soft-CQBR-RIS-Automatic-Electric-Airsoft/dp/B01LX6OTUB)
  - More M4 options — [Evike M4 carbine category](https://www.evike.com/shop/21/672/1110/1111)
- **C — Sentry (2× M4 / AR15):** buy two of the Carbine rifle above, or the original
  build's Jing Gong M4 RIS — [Amazon](https://www.amazon.com/Jing-Gong-RIS-System-Airsoft/dp/B000YKK7TU)

> Batteries/chargers are usually sold separately. Confirm the gun is a true AEG
> (electric) — the relay-fire wiring depends on it. Check local age/retail laws.

### BOM delta vs. the root README
- **A — Scout:** no extra parts; shorter GT2 belt is fine. Smallest base plate.
- **B — Carbine:** add a rear counterweight (~150–250 g) on the cradle to
  balance the long barrel about the tilt axle so the stepper isn't holding
  torque continuously.
- **C — Sentry:** add a **2nd relay channel** and a free GPIO (e.g. BCM 27)
  for independent/volley fire; heavier-duty tilt — either a 5:1 reduction or a
  larger tilt pulley — plus a stiffer (wider) yoke. This is the original
  dual-AR15 build.

## Files

```
3d/
├── generate.py            # numpy mesh generator -> STL + PNG (no CAD install needed)
├── piturret_mount.scad    # editable parametric CAD (OpenSCAD); set VARIANT
├── stl/
│   ├── <variant>_assembly.stl        # full turret + gun(s), for viewing/fit-check
│   └── <variant>_printed_parts.stl   # mount-only, the parts you actually print
└── renders/
    ├── <variant>_hardware.png        # printed mount + drivetrain
    └── <variant>_assembled.png       # final assembled setup with gun(s)
```

## Regenerate

```bash
cd 3d
python3 generate.py            # writes stl/ and renders/ (needs numpy, matplotlib)
# or, to edit the CAD:
openscad piturret_mount.scad   # set VARIANT = scout | carbine | sentry, then export STL
```

## Print / assembly notes
- Material: PETG preferred (UV/impact); PLA fine for indoor testing.
- Suggested: 4 perimeters, 30–40% infill on the yoke uprights and axle hub
  (they carry the tilt load); 20% elsewhere.
- Orient yoke uprights vertically so layer lines don't split along the load.
- The NEMA 17, bearing and pulley dimensions in `piturret_mount.scad`
  (`nema17`, `bearing_od`, `gt2_pulley_d`) match the root-README BOM — adjust
  there if you substitute parts.

> The gun bodies in these models are simplified envelopes for fit/clearance
> visualisation, not replicas. Verify against your actual airsoft gun before
> printing the saddle blocks, and only build/operate this within lawful,
> authorised airsoft contexts.
