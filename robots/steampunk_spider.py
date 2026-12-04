"""Parametric Steampunk Spider-Tank (#3): separated bays, unified sled, H3 metal brackets, faceted legs."""

import math

from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Compound,
    Cylinder,
    Locations,
    Mode,
    Part,
    Plane,
    RectangleRounded,
    Sphere,
    chamfer,
    fillet,
    loft,
)

from parts.h3_brackets import (
    make_h3_bracket1_cross,
    make_h3_bracket2_hinged,
    make_h3_bracket3_u,
    make_h3_bracket4_tapered,
)
from parts.servo_bracket import make_servo_mockup
from parts.steampunk_claw import make_claw_base, make_claw_jaw, make_claw_link
from servos.specs import LDX218, LDX227, SG90, PrintTolerances


def make_servo_at_shaft(spec) -> Part:
    """Place a servo mockup so its rotation shaft axis is at (0, 0, Z) and body centered at Z=0."""
    return make_servo_mockup(spec).translate(
        (-spec.shaft_offset_from_center_x, 0, -spec.body_height / 2.0)
    )


def make_spider_body(tol: PrintTolerances = PrintTolerances()) -> Part:
    """Oval 3-section lofted 176 mm steampunk carapace (R=26 mm corners) with monolithic hip cavities."""
    wall = tol.wall_thickness
    body_x = 176.0
    body_y = 122.0
    z_min = -26.0
    z_top = 68.0

    with BuildPart() as body:
        # 1. Oval 3-section Z-loft (R=26 mm corners: 166x112 belly, 176x122 belt, 164x110 top deck)
        with BuildSketch(Plane.XY.offset(z_min)):
            RectangleRounded(166.0, 112.0, 26.0)
        with BuildSketch(Plane.XY.offset(20.0)):
            RectangleRounded(body_x, body_y, 26.0)
        with BuildSketch(Plane.XY.offset(z_top)):
            RectangleRounded(164.0, 110.0, 26.0)
        loft()

        # 2. Steampunk boiler-hatch dome over the unified electronics bay (x=-22 mm)
        with Locations((-22.0, 0, z_top - 1.0)):
            Cylinder(radius=36.0, height=7.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        dome_top = body.edges().filter_by(lambda e: abs(e.center().Z - (z_top + 6.0)) < 0.1)
        chamfer(dome_top, length=2.0)

        # 3. Forward camera turret collar (x=+58 mm, clear of x=+18.5 mm Pi 5 bay)
        with Locations((58.0, 0, z_top - 1.0)):
            Cylinder(radius=18.0, height=5.0, align=(Align.CENTER, Align.CENTER, Align.MIN))

        # 4. Steampunk side exhaust/pipe trim ribs (flush along upper sides, clear of leg sweep)
        for sy in (-1, 1):
            with Locations((-22.0, sy * (body_y / 2.0 + 1.5), 54.0)):
                Cylinder(
                    radius=4.0,
                    height=84.0,
                    rotation=(0, 90, 0),
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                )

        # 4b. Flat steampunk rear door frame (seats rear_retention_plate flush from z=-18.5..+66.5 mm)
        with Locations((-85.0, 0, 24.0)):
            Box(6.0, 78.0, 85.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))

        # 5. Bottom-front chin US-100 ultrasonic goggle bezel (z=-15 mm, below arm_yaw_bracket3!)
        with Locations((body_x / 2.0 + 2.0, 0, -15.0)):
            Box(8.0, 54.0, 22.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        goggle_edges = body.edges().filter_by(lambda e: e.center().X > body_x / 2.0 + 4.5)
        chamfer(goggle_edges, length=2.5)

        # 6. Front arm mounting shelf + monolithic 40mm nose cavity (x=76..93.5 mm, z=-2.2..+46.0 mm)
        with Locations((96.0, 0, -2.2)):
            Box(28.0, 34.0, 4.2, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for sy in (-1, 1):
            with Locations((84.25, sy * 13.5, 2.0)):
                Box(18.5, 5.5, 44.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((84.25, 0, 42.2)):
            Box(18.5, 32.5, 3.8, align=(Align.CENTER, Align.CENTER, Align.MIN))

        # 7. 4x Monolithic corner hip cavities with integrated top roof (z=-2.5..+46.0 mm, clears H3 Bracket 1!)
        hip_corners = (
            (55.0, 67.0, 70.0),
            (-55.0, 67.0, -70.0),
            (125.0, -78.0, 68.0),
            (-125.0, -78.0, -68.0),
        )
        for ang, hx, hy in hip_corners:
            rad = math.radians(ang)
            ca, sa = math.cos(rad), math.sin(rad)
            # Bottom shelf (z=-2.5..+2.0 mm)
            cx = hx - 12.0 * ca
            cy = hy - 12.0 * sa
            with Locations((cx, cy, -2.5)):
                Box(42.0, 26.0, 4.5, rotation=(0, 0, ang), align=(Align.CENTER, Align.CENTER, Align.MIN))
            # 40 mm-tall side cradle walls + monolithic top roof behind H3 Bracket 1 (lx=-31..-12.5 mm, z=2..46 mm)
            for sy in (-1, 1):
                lx, ly = -21.75, sy * 13.5
                wx = hx + lx * ca - ly * sa
                wy = hy + lx * sa + ly * ca
                with Locations((wx, wy, 2.0)):
                    Box(18.5, 5.5, 44.0, rotation=(0, 0, ang), align=(Align.CENTER, Align.CENTER, Align.MIN))
            rx = hx - 21.75 * ca
            ry = hy - 21.75 * sa
            with Locations((rx, ry, 42.2)):
                Box(18.5, 32.5, 3.8, rotation=(0, 0, ang), align=(Align.CENTER, Align.CENTER, Align.MIN))

        # --- SUBTRACTIVE CUTS ---

        # Unified 3-Tier Electronics Enclosure Bay (x=-72..+24 mm, z=-14..+65 mm, isolated from camera servo)
        with Locations((-24.0, 0, -14.0)):
            Box(
                96.0,
                body_y - 2 * wall - 6.0,
                79.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )

        # Rear sliding access opening (70 mm wide for 64 mm sled, fits inside 74 mm flat rear face!)
        with Locations((-body_x / 2.0 + 2.0, 0, -14.0)):
            Box(18.0, 70.0, 76.0, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)

        # 4x Rear retention plate M3 mounting holes inside flat rear face (y=+/-35, z=-15.5/+62 mm)
        for sy in (-1, 1):
            for sz in (-15.5, 62.0):
                with Locations((-body_x / 2.0 + 4.0, sy * 35.0, sz)):
                    Cylinder(
                        radius=(3.0 + tol.hole_clearance) / 2,
                        height=14.0,
                        rotation=(0, 90, 0),
                        align=(Align.CENTER, Align.CENTER, Align.CENTER),
                        mode=Mode.SUBTRACT,
                    )

        # 2x Side battery access openings (x=-18.0, z=23.0) for quick-swap 2x URGENEX 2S packs
        for sy in (-1, 1):
            with Locations((-18.0, sy * (body_y / 2.0 - 4.0), 23.0)):
                Box(69.0, 14.0, 37.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
            for sx in (-1, 1):
                with Locations((-18.0 + sx * 36.0, sy * (body_y / 2.0 - 3.0), 23.0)):
                    Cylinder(
                        radius=(2.5 + tol.hole_clearance) / 2,
                        height=12.0,
                        rotation=(90, 0, 0),
                        align=(Align.CENTER, Align.CENTER, Align.CENTER),
                        mode=Mode.SUBTRACT,
                    )

        # Separate Forward Camera Servo Bay (x=+26..+72 mm, z=26..66 mm) + bottom screwdriver access
        with Locations((49.0, 0, 26.0)):
            Box(46.0, 46.0, 40.0, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        with Locations((49.0, 0, z_min - 1.0)):
            Box(30.0, 26.0, 52.0, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        # CSI ribbon pass-through slot in the bulkhead wall (x=+25 mm)
        with Locations((25.0, 0, 46.0)):
            Box(12.0, 22.0, 6.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # Forward camera servo (LDX227 at x=58, z=46) 15x15 mm bottom case holes + Ø21 mm idler horn relief
        with Locations((58.0, 0, 24.0)):
            Cylinder(radius=10.5, height=10.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
        for ix in (0, 1):
            for sy in (-1, 1):
                hx = 58.0 - 19.89 + 2.5 + ix * 15.0
                hy = sy * 7.5
                with Locations((hx, hy, 24.0)):
                    Cylinder(
                        radius=(2.0 + tol.hole_clearance) / 2,
                        height=10.0,
                        align=(Align.CENTER, Align.CENTER, Align.CENTER),
                        mode=Mode.SUBTRACT,
                    )

        # US-100 dual 16 mm ultrasonic goggle bores + rear PCB pocket + internal wire channel
        for ty in (-13.0, 13.0):
            with Locations((body_x / 2.0 + 1.0, ty, -15.0)):
                Cylinder(
                    radius=8.0 + tol.fit_clearance,
                    height=16.0,
                    rotation=(0, 90, 0),
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
        with Locations((88.0, 0, -15.0)):
            Box(6.0, 47.0, 22.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
        with Locations((54.0, 0, -11.0)):
            Box(68.0, 12.0, 10.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # Forward recessed camera servo shaft bore (x=+58 mm, Ø22 mm for horn) + CSI ribbon slot
        top_z = z_top + 4.0
        with Locations((58.0, 0, top_z)):
            Cylinder(radius=11.0, height=16.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
        with Locations((34.0, 0, top_z)):
            Box(6.0, 22.0, 16.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # Front arm_yaw servo (LDX227 wrapped in nose at x=106.0, z=22.0): cavity + 4 top + 3 bottom holes + Ø21 mm relief
        with Locations((106.0 - 9.87, 0, 2.0)):
            Box(45.0, 20.8, 40.2, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        with Locations((105.0, 0, 42.0)):
            Box(23.0, 26.0, 20.0, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        with Locations((106.0, 0, 0.0)):
            Cylinder(radius=10.5, height=10.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
        for lx, ly in ((-27.10, -7.0), (-27.10, 7.0), (-27.10 + LDX227.hole_spacing_x, 0.0)):
            with Locations((106.0 + lx, ly, 0.0)):
                Cylinder(
                    radius=(LDX227.hole_diameter + tol.hole_clearance) / 2,
                    height=10.0,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
        for lx in (-27.10, -27.10 + LDX227.hole_spacing_x):
            for sy in (-1, 1):
                with Locations((106.0 + lx, sy * (LDX227.hole_spacing_y / 2.0), 44.0)):
                    Cylinder(
                        radius=(LDX227.hole_diameter + tol.hole_clearance) / 2,
                        height=10.0,
                        align=(Align.CENTER, Align.CENTER, Align.CENTER),
                        mode=Mode.SUBTRACT,
                    )

        # 4x Corner hip_yaw (LDX218) cavities: 4 top + 3 bottom holes (13.22 x 14.00 mm) + Ø21 mm relief
        for ang, hx, hy in hip_corners:
            rad = math.radians(ang)
            ca, sa = math.cos(rad), math.sin(rad)
            px_body = hx - 9.87 * ca
            py_body = hy - 9.87 * sa
            with Locations((px_body, py_body, 2.0)):
                Box(45.0, 20.8, 40.2, rotation=(0, 0, ang), align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
            # Front horn & H3 Bracket 1 clearance above z=42.0 mm (lx > -12.5 mm)
            hx_front = hx - 1.0 * ca
            hy_front = hy - 1.0 * sa
            with Locations((hx_front, hy_front, 42.0)):
                Box(23.0, 26.0, 20.0, rotation=(0, 0, ang), align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
            with Locations((hx, hy, 0.0)):
                Cylinder(radius=10.5, height=10.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
            # 3x Bottom M2 case holes (13.22 x 14.00 mm pattern)
            for lx, ly in ((-27.10, -7.0), (-27.10, 7.0), (-27.10 + LDX218.hole_spacing_x, 0.0)):
                px = hx + lx * ca - ly * sa
                py = hy + lx * sa + ly * ca
                with Locations((px, py, 0.0)):
                    Cylinder(
                        radius=(LDX218.hole_diameter + tol.hole_clearance) / 2,
                        height=10.0,
                        align=(Align.CENTER, Align.CENTER, Align.CENTER),
                        mode=Mode.SUBTRACT,
                    )
            # 4x Top M2 case holes through integrated top roof (13.22 x 14.00 mm pattern)
            for lx in (-27.10, -27.10 + LDX218.hole_spacing_x):
                for sy in (-1, 1):
                    ly = sy * (LDX218.hole_spacing_y / 2.0)
                    px = hx + lx * ca - ly * sa
                    py = hy + lx * sa + ly * ca
                    with Locations((px, py, 44.0)):
                        Cylinder(
                            radius=(LDX218.hole_diameter + tol.hole_clearance) / 2,
                            height=10.0,
                            align=(Align.CENTER, Align.CENTER, Align.CENTER),
                            mode=Mode.SUBTRACT,
                        )

    return body.part


def make_spider_electronics_sled(tol: PrintTolerances = PrintTolerances()) -> Part:
    """3-tier unified sled holding RasAdapter 5A, LSC-32, and Pi 5 + AI HAT+ (side bays free for 2x URGENEX 2S)."""
    with BuildPart() as sled:
        # Bottom tier (z=-13.5..-10.5 mm): RasAdapter 5A V1.0 (58 x 49 mm M2.5 holes)
        with Locations((-24.0, 0, -13.5)):
            Box(88.0, 64.0, 3.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        # Rear pull tab
        with Locations((-70.0, 0, -13.5)):
            Box(4.0, 28.0, 12.0, align=(Align.CENTER, Align.CENTER, Align.MIN))

        # 4x corner pillars spanning RasAdapter -> LSC-32 -> Pi 5 (z=-10.5..+26.5 mm)
        for sx in (-1, 1):
            for sy in (-1, 1):
                with Locations((-24.0 + sx * 38.0, sy * 29.0, -11.0)):
                    Box(6.0, 6.0, 38.0, align=(Align.CENTER, Align.CENTER, Align.MIN))

        # Middle tier (z=+8.5..+11.5 mm): LOBOT LSC-32 (54 x 44 mm M2.5 holes)
        with Locations((-24.0, 0, 8.5)):
            Box(86.0, 64.0, 3.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((-24.0, 0, 8.0)):
            Box(42.0, 32.0, 4.5, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)

        # Top tier (z=+26.5..+29.5 mm): Pi 5 + AI HAT+ (58 x 49 mm M2.5 holes)
        with Locations((-24.0, 0, 26.5)):
            Box(86.0, 64.0, 3.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((-24.0, 0, 26.0)):
            Box(46.0, 36.0, 4.5, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)

        # M2.5 mounting holes for RasAdapter 5A (z=-13.5..-10.5) & Pi 5 (z=26.5..29.5): 58 x 49 mm
        for z_hole in (-14.0, 26.0):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    with Locations((-24.0 + sx * 29.0, sy * 24.5, z_hole)):
                        Cylinder(
                            radius=(2.5 + tol.hole_clearance) / 2,
                            height=5.0,
                            align=(Align.CENTER, Align.CENTER, Align.MIN),
                            mode=Mode.SUBTRACT,
                        )

        # M2.5 mounting holes for LOBOT LSC-32 (z=8.5..11.5): 54 x 44 mm
        for sx in (-1, 1):
            for sy in (-1, 1):
                with Locations((-24.0 + sx * 27.0, sy * 22.0, 8.0)):
                    Cylinder(
                        radius=(2.5 + tol.hole_clearance) / 2,
                        height=5.0,
                        align=(Align.CENTER, Align.CENTER, Align.MIN),
                        mode=Mode.SUBTRACT,
                    )
    return sled.part


def make_spider_rear_plate(tol: PrintTolerances = PrintTolerances()) -> Part:
    """Contoured bolted rear retention door with Master Rocker Switch (19.5x13 mm) & Pi 5 button hole."""
    with BuildPart() as plate:
        with Locations((-89.7, 0, 24.0)):
            Box(3.0, 78.0, 85.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        chamfer(plate.edges().filter_by(Axis.X), length=6.0)
        outer = plate.edges().filter_by(lambda e: e.center().X < -90.8)
        chamfer(outer, length=0.9)

        # Standard panel-mount Master Rocker Switch cutout (19.5 x 13.0 mm)
        with Locations((-89.7, 0.0, 4.0)):
            Box(8.0, 19.5, 13.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # Pi 5 soft shutdown button access hole (Ø6.5 mm at upper Pi 5 deck height)
        with Locations((-89.7, 18.0, 36.0)):
            Cylinder(
                radius=3.25,
                height=8.0,
                rotation=(0, 90, 0),
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
                mode=Mode.SUBTRACT,
            )

        # Upper steampunk cooling vents (clear of rocker switch & Pi button)
        for vy in (-14.0, 0.0):
            with Locations((-89.7, vy, 40.0)):
                Box(8.0, 7.0, 24.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # 4x M3 perimeter mounting holes matching rear carapace
        for sy in (-1, 1):
            for sz in (-15.5, 62.0):
                with Locations((-89.7, sy * 35.0, sz)):
                    Cylinder(
                        radius=(3.0 + tol.hole_clearance) / 2,
                        height=8.0,
                        rotation=(0, 90, 0),
                        align=(Align.CENTER, Align.CENTER, Align.CENTER),
                        mode=Mode.SUBTRACT,
                    )
    return plate.part


def make_spider_side_battery_cover(side: int = 1, tol: PrintTolerances = PrintTolerances()) -> Part:
    """2-screw steampunk side hatch for quick-swapping each URGENEX 2S battery (side=+1 left, -1 right)."""
    y_pos = side * 62.5
    with BuildPart() as cover:
        with Locations((-18.0, y_pos, 23.0)):
            Box(77.0, 2.4, 42.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        # 3x cooling slots
        for vx in (-16.0, 0.0, 16.0):
            with Locations((-18.0 + vx, y_pos, 23.0)):
                Box(6.0, 8.0, 24.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
        # 2x M2.5 mounting holes
        for sx in (-1, 1):
            with Locations((-18.0 + sx * 36.0, y_pos, 23.0)):
                Cylinder(
                    radius=(2.5 + tol.hole_clearance) / 2,
                    height=8.0,
                    rotation=(90, 0, 0),
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
    return cover.part


def make_spider_turret_belly_cover(tol: PrintTolerances = PrintTolerances()) -> Part:
    """2-screw vented belly cover enclosing the forward camera servo access window."""
    with BuildPart() as cover:
        with Locations((49.0, 0, -28.5)):
            Box(38.0, 40.0, 2.4, align=(Align.CENTER, Align.CENTER, Align.MIN))
        # 3x airflow slots
        for vy in (-6.0, 0.0, 6.0):
            with Locations((49.0, vy, -27.3)):
                Box(20.0, 2.8, 6.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
        # 2x M2.5 mounting holes
        for sy in (-1, 1):
            with Locations((49.0, sy * 16.5, -27.3)):
                Cylinder(
                    radius=(2.5 + tol.hole_clearance) / 2,
                    height=6.0,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
    return cover.part


def make_spider_hip_clamp_plate(tol: PrintTolerances = PrintTolerances()) -> Part:
    """4-hole M3 top clamp bridge locking LDX-218/LDX-227 down into its 40 mm corner/arm cradle."""
    with BuildPart() as clamp:
        with Locations((-22.25, 0, 42.2)):
            Box(19.0, 33.0, 3.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for lx in (-27.0, -17.5):
            for sy in (-1, 1):
                with Locations((lx, sy * 13.5, 43.95)):
                    Cylinder(
                        radius=(3.0 + tol.hole_clearance) / 2,
                        height=8.0,
                        align=(Align.CENTER, Align.CENTER, Align.CENTER),
                        mode=Mode.SUBTRACT,
                    )
    return clamp.part


def make_spider_shin(tol: PrintTolerances = PrintTolerances(), length: float = 105.0) -> Part:
    """Curvy lofted S-curve steampunk shin with 40.6 mm U-clevis & 15x15 mm knee servo holes."""
    with BuildPart() as shin:
        # 1. Curvy S-curve loft from knee block down to tapered claw tip
        with BuildSketch(Plane.XY.offset(11.0)):
            RectangleRounded(12.0, 46.0, 3.0)
        with BuildSketch(Plane.XY.offset(-18.0)):
            with Locations((14.0, 0)):
                RectangleRounded(24.0, 34.0, 6.0)
        with BuildSketch(Plane.XY.offset(-62.0)):
            with Locations((22.0, 0)):
                RectangleRounded(18.0, 20.0, 5.0)
        with BuildSketch(Plane.XY.offset(-length)):
            with Locations((16.0, 0)):
                RectangleRounded(12.0, 12.0, 4.0)
        loft()

        # 2. Rear U-clevis ears wrapping knee_pitch servo's 40.0 mm Y-span & 20.04 mm Z-thickness
        for sy in (-1, 1):
            with Locations((-11.5, sy * 21.8, 0)):
                Box(22.0, 3.0, 22.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))

        # 3. 4x 15.00 x 15.00 mm case screw holes on both clevis ears (drilled along Y)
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
    return shin.part


def make_spider_camera_turret(tol: PrintTolerances = PrintTolerances()) -> Part:
    """Unified Steampunk Twin-Optic Armored Turret Head (houses Pi AI Camera + TOFFUTURE XT-S1 side-by-side)."""
    with BuildPart() as turret:
        # 1. Armored steampunk turret hull (50 x 56 x 34 mm, z=0..34 mm)
        with Locations((0, 0, 0)):
            Box(50.0, 56.0, 34.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        chamfer(turret.edges().filter_by(Axis.Z), length=8.0)
        top_edges = turret.edges().filter_by(lambda e: abs(e.center().Z - 34.0) < 0.1)
        chamfer(top_edges, length=3.5)

        # 2. Left brass monocle barrel for Pi AI Camera (y=+10.5, z=17 mm)
        with Locations((25.0, 10.5, 17.0)):
            Cylinder(
                radius=12.0,
                height=8.0,
                rotation=(0, 90, 0),
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
            )
        # 3. Right armored rangefinder bezel for TOFFUTURE XT-S1 (y=-12.5, z=17 mm)
        with Locations((25.0, -12.5, 17.0)):
            Box(8.0, 20.0, 29.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))

        # Hollow interior bay (44 x 48 x 28 mm) + open rear (x < -12 mm) for easy sensor installation
        with Locations((-2.0, 0, 3.0)):
            Box(46.0, 48.0, 28.0, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        with Locations((-12.0, 0, 17.0)):
            Box(20.0, 60.0, 40.0, align=(Align.MAX, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # Left Pi AI Camera lens bore (Ø17 mm)
        with Locations((22.0, 10.5, 17.0)):
            Cylinder(
                radius=8.5,
                height=18.0,
                rotation=(0, 90, 0),
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
                mode=Mode.SUBTRACT,
            )

        # Right XT-S1 laser ToF window (16.4 x 27.4 mm)
        with Locations((22.0, -12.5, 17.0)):
            Box(18.0, 16.4, 27.4, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)

        # Internal Pi AI Camera M2 mounting bosses (21.0 x 12.5 mm PCB grid at y=+10.5, z=17)
        for sy in (-1, 1):
            for sz in (-1, 1):
                with Locations((18.5, 10.5 + sy * 10.5, 17.0 + sz * 6.25)):
                    Cylinder(
                        radius=2.3,
                        height=6.0,
                        rotation=(0, 90, 0),
                        align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    )
                    Cylinder(
                        radius=(2.0 + tol.hole_clearance) / 2,
                        height=8.0,
                        rotation=(0, 90, 0),
                        align=(Align.CENTER, Align.CENTER, Align.CENTER),
                        mode=Mode.SUBTRACT,
                    )

        # 2x M2 rear cap flange tabs (x=-10.0 mm, clear of rear cap at x<=-12.2 mm)
        for sy in (-1, 1):
            with Locations((-10.0, sy * 25.0, 17.0)):
                Box(4.0, 6.0, 7.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
                Cylinder(
                    radius=(2.0 + tol.hole_clearance) / 2,
                    height=8.0,
                    rotation=(0, 90, 0),
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )

        # Bottom 16.0 mm PCD horn mount for recessed turret_ldx227
        for i in range(4):
            hx = 8.0 * math.cos(i * math.pi / 2)
            hy = 8.0 * math.sin(i * math.pi / 2)
            with Locations((hx, hy, 0)):
                Cylinder(
                    radius=(2.0 + tol.hole_clearance) / 2,
                    height=12.0,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
    return turret.part


def make_spider_camera_turret_rear(tol: PrintTolerances = PrintTolerances()) -> Part:
    """Bolted rear armored cap of the Twin-Optic Turret Head (with bottom CSI/UART wire slot)."""
    with BuildPart() as rear:
        with Locations((0, 0, 0)):
            Box(50.0, 56.0, 34.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        chamfer(rear.edges().filter_by(Axis.Z), length=8.0)
        top_edges = rear.edges().filter_by(lambda e: abs(e.center().Z - 34.0) < 0.1)
        chamfer(top_edges, length=3.5)
        with Locations((-2.0, 0, 3.0)):
            Box(46.0, 48.0, 28.0, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        # Keep only x <= -12.2 mm (0.2 mm print clearance seam)
        with Locations((-12.2, 0, 17.0)):
            Box(45.0, 60.0, 40.0, align=(Align.MIN, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
        # Bottom CSI + XT-S1 wire entry slot (26 x 10 mm)
        with Locations((-19.0, 0, 0)):
            Box(10.0, 26.0, 12.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
        # 2x M2 side flange ears matching camera_turret_front
        for sy in (-1, 1):
            with Locations((-13.7, sy * 25.0, 17.0)):
                Box(3.0, 6.0, 7.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
                Cylinder(
                    radius=(2.0 + tol.hole_clearance) / 2,
                    height=8.0,
                    rotation=(0, 90, 0),
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
    return rear.part


def make_spider_claw_parts(tol: PrintTolerances = PrintTolerances()) -> dict[str, Part]:
    """Return individual colorable parts of the Steampunk Geared Parallel Claw."""
    return {
        "claw_base": make_claw_base(tol),
        "claw_jaw_drive": make_claw_jaw(is_drive=True, tol=tol).translate((34.0, 10.5, 4.5)),
        "claw_jaw_driven": make_claw_jaw(is_drive=False, tol=tol).rotate(Axis.X, 180).translate((34.0, -10.5, 10.5)),
        "claw_link_left": make_claw_link(tol).translate((30.0, 16.0, 11.0)),
        "claw_link_right": make_claw_link(tol).translate((30.0, -16.0, 11.0)),
        "claw_sg90_servo": make_servo_at_shaft(SG90).translate((34.0, 10.5, -10.0)),
    }


def make_spider_claw(tol: PrintTolerances = PrintTolerances()) -> Part:
    """Assembled Steampunk Geared Parallel Claw (driven by 1x 10g SG90/MG90S micro servo)."""
    parts = make_spider_claw_parts(tol)
    return (
        parts["claw_base"]
        + parts["claw_jaw_drive"]
        + parts["claw_jaw_driven"]
        + parts["claw_link_left"]
        + parts["claw_link_right"]
        + parts["claw_sg90_servo"]
    )


def make_spider_hardware_mockups() -> dict[str, Part]:
    """Reference mockups for 3-tier sled PCBs, hidden camera servo, H3 brackets, arm, and legs."""
    with BuildPart() as ras_adapter:
        with Locations((-24, 0, -10.0)):
            Box(65.0, 56.0, 18.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with BuildPart() as lsc32:
        with Locations((-24, 0, 12.0)):
            Box(65.0, 50.0, 14.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with BuildPart() as pi_stack:
        with Locations((-24, 0, 30.0)):
            Box(85.0, 56.0, 34.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with BuildPart() as us100:
        with Locations((88.0, 0, -15.0)):
            Box(4.0, 45.0, 20.0, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    with BuildPart() as xt_s1:
        with Locations((58.0, -12.5, 72.2 + 3.5)):
            Box(44.0, 16.0, 27.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    # 2x URGENEX 2S 2000mAh batteries tucked INSIDE the body on left & right of sled (y=+/-44 mm)
    with BuildPart() as batteries:
        for sy in (-1, 1):
            with Locations((-18.0, sy * 44.0, 23.0)):
                Box(66.85, 19.0, 35.01, align=(Align.CENTER, Align.CENTER, Align.CENTER))

    # Recessed forward camera pan servo (x=+58 mm, horn top at z=71.7 mm)
    turret_servo = make_servo_at_shaft(LDX227).translate((58.0, 0, 46.0))

    # Front grabber arm at x=106 mm (arm_yaw wrapped in nose cavity, clears US-100 at z=-15 mm!)
    arm_parts: list[Part] = [
        make_servo_at_shaft(LDX227).translate((106.0, 0, 22.0)),
        make_h3_bracket3_u().translate((106.0, 0, 22.0)),
        make_h3_bracket3_u().rotate(Axis.X, 90).rotate(Axis.Z, 180).translate((142.0, 0, 22.0)),
        make_servo_at_shaft(LDX218).rotate(Axis.X, 90).rotate(Axis.Z, 180).translate((142.0, 0, 22.0)),
        make_spider_claw(PrintTolerances()).translate((177.5, 0, 22.0)),
    ]

    # 4 legs mounted directly in body corner hip pockets (clear of carapace & internal batteries)
    legs: list[Part] = []
    leg_configs = (
        (55.0, 67.0, 70.0),
        (-55.0, 67.0, -70.0),
        (125.0, -78.0, 68.0),
        (-125.0, -78.0, -68.0),
    )
    for ang, hx, hy in leg_configs:
        rad = math.radians(ang)
        hp_x = hx + 36.0 * math.cos(rad)
        hp_y = hy + 36.0 * math.sin(rad)
        knee_x = hp_x + 68.0 * math.cos(rad)
        knee_y = hp_y + 68.0 * math.sin(rad)
        shin_x = knee_x + 36.5 * math.cos(rad)
        shin_y = knee_y + 36.5 * math.sin(rad)

        legs.append(make_servo_at_shaft(LDX218).rotate(Axis.Z, ang).translate((hx, hy, 22.0)))
        legs.append(make_h3_bracket1_cross().rotate(Axis.Z, ang).translate((hx, hy, 22.0)))
        legs.append(make_servo_at_shaft(LDX218).rotate(Axis.X, 90).rotate(Axis.Z, ang + 180).translate((hp_x, hp_y, 22.0)))
        legs.append(make_h3_bracket2_hinged().rotate(Axis.X, 90).rotate(Axis.Z, ang + 180).translate((knee_x, knee_y, 22.0)))
        legs.append(make_servo_at_shaft(LDX218).rotate(Axis.X, 90).rotate(Axis.Z, ang + 180).translate((knee_x, knee_y, 22.0)))
        legs.append(make_spider_shin().rotate(Axis.Z, ang).translate((shin_x, shin_y, 22.0)))

    return {
        "ras_adapter": ras_adapter.part,
        "pi5_ai_hat": pi_stack.part,
        "lobot_lsc32": lsc32.part,
        "us100": us100.part,
        "xt_s1": xt_s1.part,
        "urgenex_2s": batteries.part,
        "turret_servo": turret_servo,
        "arm_parts": arm_parts,
        "legs": legs,
    }
