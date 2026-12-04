"""Parametric Junk-X torso chassis (1-piece sculpted shell + sliding front chest plate)."""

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
    fillet,
)

from parts.servo_bracket import make_servo_mockup
from servos.specs import LDX227, PrintTolerances


def make_electronics_mockups() -> dict[str, Part]:
    """Reference bounding-box mockups for internal payloads (for clearance checks)."""
    with BuildPart() as pi_stack:
        with Locations((0, 0, 16)):
            Box(85.0, 56.0, 42.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with BuildPart() as lsc32:
        with Locations((0, 0, -26)):
            Box(65.0, 50.0, 22.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with BuildPart() as batteries:
        with Locations((-56, -18.5, -30), (-56, 18.5, -30)):
            Box(19.0, 35.01, 66.85, align=(Align.CENTER, Align.CENTER, Align.MIN))
    neck_servo = (
        make_servo_mockup(LDX227)
        .rotate(Axis.Y, 180)
        .translate((LDX227.shaft_offset_from_center_x, 0, 118.7))
    )
    # US-100 ultrasonic sensor mounted behind lower front chest plate (z=-1 mm)
    with BuildPart() as us100:
        with Locations((46.5, 0, -1.0)):
            Box(2.0, 45.0, 20.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        for ty in (-13.0, 13.0):
            with Locations((52.5, ty, -1.0)):
                Cylinder(
                    radius=8.0,
                    height=12.0,
                    rotation=(0, 90, 0),
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                )

    return {
        "pi5_ai_hat_stack": pi_stack.part,
        "lobot_lsc32": lsc32.part,
        "urgenex_2s_pair": batteries.part,
        "neck_ldx227": neck_servo,
        "us100_sensor": us100.part,
    }


def make_junk_x_torso(tol: PrintTolerances = PrintTolerances()) -> Part:
    """Build a unified 1-piece sculpted Junk-X torso with front sliding access bay."""
    wall = tol.wall_thickness
    outer_x = 100.0
    outer_y = 114.0
    outer_z = 104.0
    z_min = -36.0
    z_max = z_min + outer_z  # 68.0 mm
    floor_z = z_min + wall + 2.0  # -31.6 mm

    with BuildPart() as torso:
        # 1. Full unbroken sculpted torso hull
        with Locations((0, 0, z_min)):
            Box(
                outer_x,
                outer_y,
                outer_z,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
        chamfer(torso.edges().filter_by(Axis.Z), length=10.0)
        top_bot_edges = torso.edges().filter_by(
            lambda e: abs(e.center().Z - z_max) < 0.1 or abs(e.center().Z - z_min) < 0.1
        )
        chamfer(top_bot_edges, length=5.0)
        fillet(torso.edges(), radius=2.2)

        # 2. Integrated top neck collar deck (z=67..73 mm)
        with Locations((0, 0, z_max - 1.0)):
            Box(62.0, 62.0, 6.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        collar_edges = torso.edges().filter_by(lambda e: e.center().Z > z_max + 3.5)
        chamfer(collar_edges, length=2.0)

        # 3. Side hip armor fenders (framing the H3 hip mounts)
        hip_z = -18.0
        for sy in (-1, 1):
            with Locations((0, sy * (outer_y / 2 + 2.5), hip_z)):
                Box(
                    52.0,
                    7.0,
                    44.0,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                )
        fender_edges = torso.edges().filter_by(
            lambda e: abs(e.center().Y) > outer_y / 2 + 4.5
        )
        chamfer(fender_edges, length=2.5)

        # 4. Rear armored battery cage (holds 2x URGENEX 2S packs side-by-side)
        bay_x = 24.0
        bay_y = 80.0
        bay_z = 74.0
        with Locations((-outer_x / 2 - bay_x / 2 + 2.0, 0, z_min + 4.0)):
            Box(
                bay_x,
                bay_y,
                bay_z,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
        rear_edges = torso.edges().filter_by(
            lambda e: e.center().X < -outer_x / 2 - bay_x + 4.5
        )
        chamfer(rear_edges, length=3.0)

        # --- SUBTRACTIVE CUTS ---

        # Hollow main electronics bay
        inner_x = outer_x - 2 * wall - 2.0
        inner_y = outer_y - 2 * wall - 4.0
        with Locations((0, 0, floor_z)):
            Box(
                inner_x,
                inner_y,
                outer_z - 2 * wall - 2.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # Front sliding access opening (86 mm wide x 86 mm tall) behind the chest plate
        with Locations((outer_x / 2 - 2.0, 0, floor_z + 2.0)):
            Box(
                14.0,
                86.0,
                86.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
        # Vertical slide rails on left/right of front opening (accepts sliding chest plate)
        for sy in (-1, 1):
            with Locations((outer_x / 2 - 2.5, sy * 44.5, floor_z + 2.0)):
                Box(
                    3.2,
                    4.0,
                    88.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )

        # Cut open rear battery pocket + wire pass-through
        with Locations((-outer_x / 2 - bay_x / 2 + 1.0, 0, z_min + 7.0)):
            Box(
                20.5,
                72.0,
                76.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
        with Locations((-outer_x / 2, 0, z_min + 14.0)):
            Box(
                16.0,
                32.0,
                18.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # Side cooling / cable-routing vents
        vent_pts = [
            (vx, sy * outer_y / 2, 32.0)
            for vx in (-18.0, 0.0, 18.0)
            for sy in (-1, 1)
        ]
        with Locations(*vent_pts):
            Box(
                7.0,
                16.0,
                26.0,
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
                mode=Mode.SUBTRACT,
            )

        # Lower-side leg servo cable slots (right above the H3 hip mounts)
        for sy in (-1, 1):
            with Locations((18.0, sy * outer_y / 2, -2.0)):
                Box(
                    16.0,
                    16.0,
                    10.0,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )

        # Left & right H3 metal hip bracket mounting holes (16 mm PCD 4-hole + center)
        for sy in (-1, 1):
            y_face = sy * (outer_y / 2 + 3.0)
            with Locations((0, y_face, hip_z)):
                Cylinder(
                    radius=5.0,
                    height=20.0,
                    rotation=(90, 0, 0),
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
            pcd_r = 8.0
            hip_holes = [
                (
                    pcd_r * math.cos(i * math.pi / 2),
                    y_face,
                    hip_z + pcd_r * math.sin(i * math.pi / 2),
                )
                for i in range(4)
            ]
            with Locations(*hip_holes):
                Cylinder(
                    radius=(2.5 + tol.hole_clearance) / 2,
                    height=20.0,
                    rotation=(90, 0, 0),
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )

        # Top collar deck: 16.0 mm PCD horn mount + CSI ribbon slot
        neck_top_z = z_max + 5.0
        with Locations((0, 0, neck_top_z)):
            Cylinder(
                radius=4.0,
                height=16.0,
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
                mode=Mode.SUBTRACT,
            )
        neck_holes = [
            (8.0 * math.cos(i * math.pi / 2), 8.0 * math.sin(i * math.pi / 2), neck_top_z)
            for i in range(4)
        ]
        with Locations(*neck_holes):
            Cylinder(
                radius=(2.0 + tol.hole_clearance) / 2,
                height=16.0,
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
                mode=Mode.SUBTRACT,
            )
        with Locations((-24.0, 0, neck_top_z)):
            Box(
                6.0,
                22.0,
                16.0,
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
                mode=Mode.SUBTRACT,
            )

        # --- INTERNAL SLED SLIDE RAILS (left/right lower guides for electronics sled) ---
        for sy in (-1, 1):
            with Locations((0, sy * (inner_y / 2 - 2.0), floor_z + 4.0)):
                Box(
                    inner_x - 2.0,
                    4.0,
                    3.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                )

    return torso.part


def make_junk_x_electronics_sled(tol: PrintTolerances = PrintTolerances()) -> Part:
    """Removable workbench-wired sled holding both LOBOT LSC-32 and Pi 5 + AI HAT+."""
    floor_z = -31.6
    sled_z = floor_z + 0.5  # slides cleanly under the z=-27.6 mm internal rails
    with BuildPart() as sled:
        # 1. Lower sled base tray (84 x 96 x 3 mm)
        with Locations((0, 0, sled_z)):
            Box(84.0, 96.0, 3.0, align=(Align.CENTER, Align.CENTER, Align.MIN))

        # Front pull-tab handle
        with Locations((43.0, 0, sled_z)):
            Box(4.0, 26.0, 8.0, align=(Align.CENTER, Align.CENTER, Align.MIN))

        # 2. 4x LOBOT LSC-32 standoffs (54 x 44 mm grid, z=-31.1..-26.0 mm)
        lsc_pts = [(sx * 27.0, sy * 22.0, sled_z + 2.5) for sx in (-1, 1) for sy in (-1, 1)]
        with Locations(*lsc_pts):
            Cylinder(radius=3.5, height=2.6, align=(Align.CENTER, Align.CENTER, Align.MIN))

        # 3. 4x corner support pillars rising clear of LSC-32 to Pi 5 deck (z=13..16 mm)
        pillar_pts = [(sx * 36.0, sy * 34.0, sled_z + 2.5) for sx in (-1, 1) for sy in (-1, 1)]
        with Locations(*pillar_pts):
            Box(6.0, 6.0, 42.0, align=(Align.CENTER, Align.CENTER, Align.MIN))

        # 4. Upper Pi 5 mounting frame (z=13..16 mm)
        with Locations((0, 0, 13.0)):
            Box(80.0, 74.0, 3.0, align=(Align.CENTER, Align.CENTER, Align.MIN))

        # Cut large center airflow / cable window in Pi 5 upper deck
        with Locations((0, 0, 12.5)):
            Box(44.0, 36.0, 5.0, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)

        # 4x Pi 5 M2.5 mounting holes (58 x 49 mm grid)
        pi_pts = [(sx * 29.0, sy * 24.5, 12.5) for sx in (-1, 1) for sy in (-1, 1)]
        with Locations(*pi_pts):
            Cylinder(
                radius=(2.5 + tol.hole_clearance) / 2,
                height=5.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # 4x LSC-32 M2.5 mounting holes (54 x 44 mm grid)
        with Locations(*[(px, py, sled_z - 0.5) for px, py, _ in lsc_pts]):
            Cylinder(
                radius=(2.5 + tol.hole_clearance) / 2,
                height=8.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
    return sled.part


def make_junk_x_torso_front_plate(tol: PrintTolerances = PrintTolerances()) -> Part:
    """Sliding front chest armor plate with sci-fi grille louvers & US-100 mount."""
    outer_x = 100.0
    z_min = -36.0
    floor_z = z_min + tol.wall_thickness + 2.0

    with BuildPart() as plate:
        # Slide tongue that engages the front vertical rails
        with Locations((outer_x / 2 - 2.5, 0, floor_z + 2.5)):
            Box(2.6, 90.0, 85.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        # Outer sculpted Junk-X chest armor panel
        with Locations((outer_x / 2 + 2.0, 0, z_min + 26.0)):
            Box(7.0, 76.0, 56.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        chest_edges = plate.edges().filter_by(lambda e: e.center().X > outer_x / 2 + 4.0)
        chamfer(chest_edges, length=2.5)

        # Front chest recessed sci-fi grille louvers
        for gz in (40.0, 30.0, 20.0):
            with Locations((outer_x / 2 + 4.0, 0, gz)):
                Box(6.0, 48.0, 4.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # US-100 dual 16 mm ultrasonic transducer bores (26 mm center-to-center, z=-1 mm)
        for ty in (-13.0, 13.0):
            with Locations((outer_x / 2 + 1.0, ty, -1.0)):
                Cylinder(
                    radius=8.0 + tol.fit_clearance,
                    height=14.0,
                    rotation=(0, 90, 0),
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
    return plate.part
