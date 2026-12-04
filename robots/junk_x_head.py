"""Parametric Junk-X binocular sensor head (1-piece sculpted shell + sliding rear plate)."""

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
    fillet,
)

from servos.specs import PrintTolerances


def make_pi_ai_camera_mockup() -> Part:
    """Reference model of the Raspberry Pi AI Camera (25x24x11.5 mm PCB + lens)."""
    with BuildPart() as cam:
        Box(4.0, 25.0, 24.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        with Locations((5.0, 0, 0)):
            Cylinder(
                radius=7.5,
                height=8.0,
                rotation=(0, 90, 0),
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
            )
    return cam.part


def make_junk_x_head(tol: PrintTolerances = PrintTolerances()) -> Part:
    """Build the unified 1-piece Junk-X binocular head with rear sliding access."""
    wall = tol.wall_thickness
    head_x = 64.0
    head_y = 104.0
    head_z = 50.0

    with BuildPart() as head:
        # 1. Full unbroken sculpted binocular head shell
        Box(head_x, head_y, head_z, align=(Align.CENTER, Align.CENTER, Align.MIN))
        chamfer(head.edges().filter_by(Axis.Z), length=7.0)
        top_bot_edges = head.edges().filter_by(
            lambda e: abs(e.center().Z - head_z) < 0.1 or abs(e.center().Z) < 0.1
        )
        chamfer(top_bot_edges, length=3.5)
        fillet(head.edges(), radius=1.8)

        # 2. Left/Main Pi AI Camera optic shroud (+Y = +22 mm)
        cam_y = 22.0
        cam_z = head_z / 2.0
        with Locations((head_x / 2.0 + 2.0, cam_y, cam_z)):
            Cylinder(
                radius=16.5,
                height=10.0,
                rotation=(0, 90, 0),
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
            )

        # 3. Right secondary sensor eye (-Y = -24 mm)
        aux_y = -24.0
        with Locations((head_x / 2.0 + 1.5, aux_y, cam_z)):
            Cylinder(
                radius=11.0,
                height=8.0,
                rotation=(0, 90, 0),
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
            )

        # 4. Twin top-rear antenna mounting bosses
        for ay in (-38.0, 38.0):
            with Locations((-16.0, ay, head_z - 1.0)):
                Cylinder(
                    radius=5.0,
                    height=6.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                )

        # --- SUBTRACTIVE CUTS ---

        # Hollow interior
        with Locations((-1.0, 0, wall + 1.0)):
            Box(
                head_x - 2 * wall - 4.0,
                head_y - 2 * wall - 4.0,
                head_z - 2 * wall - 2.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # Rear sliding access opening (76 mm wide x 38 mm tall)
        with Locations((-head_x / 2.0 + 1.0, 0, wall + 2.0)):
            Box(
                14.0,
                76.0,
                38.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
        # Vertical slide rails on left/right of rear opening
        for sy in (-1, 1):
            with Locations((-head_x / 2.0 + 2.5, sy * 39.5, wall + 2.0)):
                Box(
                    3.2,
                    4.0,
                    40.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )

        # Main Pi AI Camera lens bore
        with Locations((head_x / 2.0 + 2.0, cam_y, cam_z)):
            Cylinder(
                radius=8.5,
                height=18.0,
                rotation=(0, 90, 0),
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
                mode=Mode.SUBTRACT,
            )

        # Secondary sensor recess
        with Locations((head_x / 2.0 + 4.0, aux_y, cam_z)):
            Cylinder(
                radius=6.5,
                height=8.0,
                rotation=(0, 90, 0),
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
                mode=Mode.SUBTRACT,
            )

        # Twin antenna holes (M3 / 3.2 mm)
        for ay in (-38.0, 38.0):
            with Locations((-16.0, ay, head_z)):
                Cylinder(
                    radius=(3.0 + tol.hole_clearance) / 2,
                    height=14.0,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )

        # Bottom neck servo mount (LDX-227 sits upside-down inside head, shaft at (0, 0))
        with Locations((0, 0, 0)):
            Cylinder(
                radius=7.0,
                height=12.0,
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
                mode=Mode.SUBTRACT,
            )
        case_holes = [
            (9.87 - 19.89 + 2.5 + ix * 15.0, sy * 7.5, 0.0)
            for ix in (0, 1)
            for sy in (-1, 1)
        ]
        with Locations(*case_holes):
            Cylinder(
                radius=(2.0 + tol.hole_clearance) / 2,
                height=12.0,
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
                mode=Mode.SUBTRACT,
            )

        # Bottom-rear CSI camera ribbon entry slot (22 x 6 mm)
        with Locations((-22.0, 0, 0)):
            Box(
                6.0,
                22.0,
                12.0,
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
                mode=Mode.SUBTRACT,
            )

    return head.part


def make_junk_x_head_backplate(tol: PrintTolerances = PrintTolerances()) -> Part:
    """Sliding rear access plate that locks flush into the back of the head."""
    head_x = 64.0
    wall = tol.wall_thickness
    with BuildPart() as plate:
        with Locations((-head_x / 2.0 + 2.5, 0, wall + 2.5)):
            Box(2.6, 80.0, 37.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return plate.part
