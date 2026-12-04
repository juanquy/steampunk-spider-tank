"""100% 3D-printed Steampunk Geared Parallel Claw (Option A) for 1x LDX-218 servo."""

import math

from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    Cylinder,
    Locations,
    Mode,
    Part,
    chamfer,
)

from servos.specs import LDX218, PrintTolerances


def _spur_gear_blank(pitch_r: float = 10.5, teeth: int = 12, thickness: float = 6.0) -> Part:
    """Create a printable spur-gear sector with generous FDM tooth clearance."""
    tooth_h = 2.6
    tooth_w = 2.1
    with BuildPart() as gear:
        Cylinder(radius=pitch_r - tooth_h * 0.4, height=thickness, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for i in range(teeth):
            ang = 360.0 * i / teeth
            rad = math.radians(ang)
            tx = pitch_r * math.cos(rad)
            ty = pitch_r * math.sin(rad)
            with Locations((tx, ty, 0)):
                Box(tooth_h, tooth_w, thickness, align=(Align.CENTER, Align.CENTER, Align.MIN)).rotate(
                    Axis.Z, ang
                )
    return gear.part


def make_claw_base(tol: PrintTolerances = PrintTolerances()) -> Part:
    """Claw palm/housing: cradles 1x LDX-218 servo & bolts onto arm_shoulder via U-clevis."""
    with BuildPart() as base:
        # Main palm plate (46 x 58 x 8 mm)
        Box(46.0, 58.0, 8.0, align=(Align.MIN, Align.CENTER, Align.CENTER))
        chamfer(base.edges().filter_by(Axis.Z), length=4.0)

        # Rear U-clevis (wraps arm_shoulder's 40.0 mm Y-span & 20.04 mm Z-thickness)
        with Locations((-2.0, 0, 0)):
            Box(6.0, 46.0, 22.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        for sy in (-1, 1):
            with Locations((-11.5, sy * 21.8, 0)):
                Box(22.0, 3.0, 22.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))

        # 4x 15.00 x 15.00 mm case screw holes on both clevis ears (bolts to arm_shoulder)
        for ix in (0, 1):
            for sz in (-1, 1):
                hx = -2.5 - ix * 15.0
                hz = sz * 7.5
                with Locations((hx, 0, hz)):
                    Cylinder(
                        radius=(2.0 + tol.hole_clearance) / 2,
                        height=50.0,
                        rotation=(90, 0, 0),
                        align=(Align.CENTER, Align.CENTER, Align.CENTER),
                        mode=Mode.SUBTRACT,
                    )

        # Pocket & 27.5 mm M2 ear holes for 10g micro servo (SG90/MG90S, drive shaft at x=34, y=+10.5 mm)
        with Locations((28.65, 10.5, -2.0)):
            Box(23.2, 12.4, 10.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
        for sx in (-1, 1):
            with Locations((28.65 + sx * 13.75, 10.5, 0)):
                Cylinder(
                    radius=(2.0 + tol.hole_clearance) / 2,
                    height=12.0,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )

        # 2x M3 gear pivot holes (y = +/-10.5 mm, pitch center distance = 21.0 mm)
        for sy in (-1, 1):
            with Locations((34.0, sy * 10.5, 0)):
                Cylinder(
                    radius=(3.0 + tol.hole_clearance) / 2,
                    height=16.0,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
            # 2x M3 parallel-link pivot holes (y = +/-21.0 mm)
            with Locations((24.0, sy * 21.0, 0)):
                Cylinder(
                    radius=(3.0 + tol.hole_clearance) / 2,
                    height=16.0,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
    return base.part


def make_claw_jaw(is_drive: bool = True, tol: PrintTolerances = PrintTolerances()) -> Part:
    """Steampunk geared parallel pincer jaw (left=drive with 16 mm PCD horn holes, right=driven)."""
    pitch_r = 10.5
    thick = 6.0
    gear = _spur_gear_blank(pitch_r=pitch_r, teeth=12, thickness=thick)

    with BuildPart() as jaw:
        # Sweeping steampunk pincer finger extending from gear hub (flat bottom at z=0 for support-free K1C print)
        with Locations((0, 0, 0)):
            Box(42.0, 10.0, thick, align=(Align.MIN, Align.CENTER, Align.MIN))
        # Bold inward front catch-hook tip (prevents round bottles/balls from sliding forward)
        with Locations((40.0, -4.5, 0)):
            Box(20.0, 9.0, 10.0, align=(Align.MIN, Align.CENTER, Align.MIN)).rotate(Axis.Z, -32)

        # Taller (10 mm) serrated inner grip pad along the pincer face (doubles contact area for cylinders/cubes)
        with Locations((32.0, -3.5, 0)):
            Box(22.0, 3.5, 10.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for gx in (24.0, 28.5, 33.0, 37.5, 42.0):
            with Locations((gx, -5.8, 0)):
                Box(2.2, 2.2, 10.0, align=(Align.CENTER, Align.CENTER, Align.MIN))

        # M3 center pivot bore
        Cylinder(
            radius=(3.0 + tol.hole_clearance) / 2,
            height=thick + 2.0,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
            mode=Mode.SUBTRACT,
        )

        # Drive jaw gets an MG90S/SG90 single-arm horn recess + 2x M1.5 horn screw holes
        if is_drive:
            with Locations((7.0, 0, 0)):
                Box(18.0, 5.2, 2.0, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
            for hx in (6.5, 11.5):
                with Locations((hx, 0, -0.5)):
                    Cylinder(
                        radius=0.8,
                        height=thick + 2.0,
                        align=(Align.CENTER, Align.CENTER, Align.MIN),
                        mode=Mode.SUBTRACT,
                    )

        # Parallel guide-link pivot hole
        with Locations((16.0, 3.0, -0.5)):
            Cylinder(
                radius=(3.0 + tol.hole_clearance) / 2,
                height=thick + 2.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

    return Part(gear.wrapped) + jaw.part


def make_claw_link(tol: PrintTolerances = PrintTolerances()) -> Part:
    """Parallel 4-bar guide link (keeps geared jaw fingertips parallel)."""
    with BuildPart() as link:
        Box(24.0, 7.0, 3.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for sx in (-1, 1):
            with Locations((sx * 8.5, 0, -0.5)):
                Cylinder(
                    radius=(3.0 + tol.hole_clearance) / 2,
                    height=5.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )
    return link.part
