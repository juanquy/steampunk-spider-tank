"""Parametric servo mockup and 3D-printable mounting bracket generator."""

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
    fillet,
)

from servos.specs import PrintTolerances, ServoSpec


def make_servo_mockup(spec: ServoSpec) -> Part:
    """Build a simplified 3D reference model of a servo for clearance checks."""
    with BuildPart() as servo:
        # Main body
        Box(
            spec.body_length,
            spec.body_width,
            spec.body_height,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
        # Mounting flange (only for flanged servos)
        if spec.flange_thickness > 0:
            with Locations((0, 0, spec.flange_z_from_bottom)):
                Box(
                    spec.flange_length,
                    spec.body_width,
                    spec.flange_thickness,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                )
        # Output shaft
        with Locations((spec.shaft_offset_from_center_x, 0, spec.body_height)):
            Cylinder(
                radius=spec.shaft_diameter / 2,
                height=spec.shaft_height,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
        # Optional bottom auxiliary support shaft (dual-shaft servos)
        if spec.has_bottom_shaft and spec.bottom_shaft_diameter > 0:
            with Locations((spec.shaft_offset_from_center_x, 0, -spec.bottom_shaft_height)):
                Cylinder(
                    radius=spec.bottom_shaft_diameter / 2,
                    height=spec.bottom_shaft_height,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                )
        # Optional top & bottom round horn discs
        if spec.horn is not None:
            horn = spec.horn
            with Locations(
                (spec.shaft_offset_from_center_x, 0, spec.body_height + horn.standoff_from_body - horn.thickness),
                (spec.shaft_offset_from_center_x, 0, -horn.standoff_from_body),
            ):
                Cylinder(
                    radius=horn.outer_diameter / 2,
                    height=horn.thickness,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                )
    return servo.part


def make_servo_bracket(
    spec: ServoSpec,
    tol: PrintTolerances = PrintTolerances(),
) -> Part:
    """Build a 3D-printable saddle bracket that cradles the servo body."""
    pocket_l = spec.body_length + 2 * tol.fit_clearance
    pocket_w = spec.body_width + 2 * tol.fit_clearance
    outer_l = max(spec.flange_length, pocket_l + 2 * tol.wall_thickness)
    outer_w = pocket_w + 2 * tol.wall_thickness
    bracket_h = spec.flange_z_from_bottom

    with BuildPart() as bracket:
        Box(
            outer_l,
            outer_w,
            bracket_h,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
        # Cut servo pocket from the top down to leave a base floor
        with Locations((0, 0, tol.wall_thickness)):
            Box(
                pocket_l,
                pocket_w,
                bracket_h,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
        # Mounting screw holes through the flange lands
        hole_r = (spec.hole_diameter + tol.hole_clearance) / 2
        y_positions = (
            [-spec.hole_spacing_y / 2, spec.hole_spacing_y / 2]
            if spec.hole_spacing_y > 0
            else [0.0]
        )
        hole_pts = [
            (sx * spec.hole_spacing_x / 2, sy, 0)
            for sx in (-1, 1)
            for sy in y_positions
        ]
        with Locations(*hole_pts):
            Cylinder(
                radius=hole_r,
                height=bracket_h + 1,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
        fillet(bracket.edges().filter_by(Axis.Z), radius=1.2)
    return bracket.part


def make_u_bracket(
    spec: ServoSpec,
    tol: PrintTolerances = PrintTolerances(),
    arm_length: float = 36.0,
) -> Part:
    """Build a 3D-printable U-bracket for a dual-shaft servo."""
    if not spec.has_bottom_shaft:
        raise ValueError(f"{spec.name} is not configured as a dual-shaft servo.")

    wall = tol.wall_thickness
    shaft_x = spec.shaft_offset_from_center_x
    arm_w = spec.body_width + 2 * wall
    arm_r = arm_w / 2
    standoff = spec.horn.standoff_from_body if spec.horn else tol.fit_clearance
    z_top_arm = spec.body_height + standoff
    z_bot_arm = -standoff - wall
    total_h = (z_top_arm + wall) - z_bot_arm

    with BuildPart() as u_bracket:
        # Top and bottom arms spanning from shaft center (rounded end) to spine
        for z_pos in (z_bot_arm, z_top_arm):
            with Locations((shaft_x, 0, z_pos)):
                Cylinder(
                    radius=arm_r,
                    height=wall,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                )
            with Locations((shaft_x + arm_length / 2, 0, z_pos)):
                Box(
                    arm_length,
                    arm_w,
                    wall,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                )

        # Vertical spine connecting top and bottom arms
        with Locations((shaft_x + arm_length - wall / 2, 0, z_bot_arm)):
            Box(
                wall,
                arm_w,
                total_h,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )

        # Center M3 screw access holes on both arms
        center_r = (3.2 + tol.hole_clearance) / 2
        for z_pos in (z_bot_arm - 0.5, z_top_arm - 0.5):
            with Locations((shaft_x, 0, z_pos)):
                Cylinder(
                    radius=center_r,
                    height=wall + 1.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )

        # Multi-hole horn bolt pattern (e.g., 16.0 mm PCD on LDX-218/227)
        if spec.horn is not None:
            horn = spec.horn
            pcd_r = horn.pcd / 2
            bolt_r = (horn.hole_diameter + tol.hole_clearance) / 2
            bolt_pts = [
                (
                    shaft_x + pcd_r * math.cos(2 * math.pi * i / horn.hole_count),
                    pcd_r * math.sin(2 * math.pi * i / horn.hole_count),
                    z_pos,
                )
                for i in range(horn.hole_count)
                for z_pos in (z_bot_arm - 0.5, z_top_arm - 0.5)
            ]
            with Locations(*bolt_pts):
                Cylinder(
                    radius=bolt_r,
                    height=wall + 1.0,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                    mode=Mode.SUBTRACT,
                )
    return u_bracket.part
