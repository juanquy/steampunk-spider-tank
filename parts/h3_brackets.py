"""Exact CAD reference models for the 4 H3 Humanoid stamped aluminum brackets."""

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
)


def _u_channel(span: float = 54.0, w: float = 22.7, reach: float = 20.0, wall: float = 1.5) -> Part:
    """Helper: U-channel with rounded horn-mount ends centered on shaft axis (0, 0, Z)."""
    with BuildPart() as u:
        with Locations((reach, 0, 0)):
            Box(wall, w, span, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        for sz in (-1, 1):
            z_arm = sz * (span / 2.0 - wall / 2.0)
            with Locations((reach / 2.0, 0, z_arm)):
                Box(reach, w, wall, align=(Align.CENTER, Align.CENTER, Align.CENTER))
            with Locations((0, 0, z_arm)):
                Cylinder(radius=w / 2.0, height=wall, align=(Align.CENTER, Align.CENTER, Align.CENTER))
                Cylinder(radius=4.5, height=wall + 1.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
            for i in range(4):
                hx = 8.0 * math.cos(i * math.pi / 2)
                hy = 8.0 * math.sin(i * math.pi / 2)
                with Locations((hx, hy, z_arm)):
                    Cylinder(radius=1.2, height=wall + 1.0, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
    return u.part


def make_h3_bracket1_cross() -> Part:
    """Bracket 1 (4x): Back-to-back 90-deg dual U-bracket (55.6 mm span) for Spider Hips."""
    # U-channel A wraps hip_yaw (vertical Z shaft) with spine at +X.
    # U-channel B wraps hip_pitch (horizontal Y shaft) back-to-back, rotated 90 deg.
    u_a = _u_channel(span=55.6, w=22.7, reach=18.0)
    u_b = _u_channel(span=55.6, w=22.7, reach=18.0).rotate(Axis.X, 90).rotate(Axis.Z, 180).translate((36.0, 0, 0))
    return Part(u_a.wrapped) + Part(u_b.wrapped)


def make_h3_bracket2_hinged() -> Part:
    """Bracket 2 (4x): Dual-horn U-bracket (54 mm U-arms + 40.67/42.85 mm U-tab in same plane)."""
    u_main = _u_channel(span=54.0, w=22.7, reach=18.0)
    outer_w = 42.85
    inner_w = 40.67
    # U-tab on the spine (+X) opens along Z (same plane as the 54 mm U-arms, per bench photo)
    with BuildPart() as tab:
        with Locations((28.0, 0, 0)):
            Box(20.0, 22.7, outer_w, align=(Align.CENTER, Align.CENTER, Align.CENTER))
        with Locations((29.5, 0, 0)):
            Box(19.0, 26.0, inner_w, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
    return Part(u_main.wrapped) + Part(tab.part.wrapped)


def make_h3_bracket3_u() -> Part:
    """Bracket 3 (2x): Standard 54.0 x 22.7 mm aluminum U-bracket for Grabber Arm."""
    return _u_channel(span=54.0, w=22.7, reach=18.0)


def make_h3_bracket4_tapered() -> Part:
    """Bracket 4 (2x): Trapezoidal/slanted servo body cage for Grabber Arm elbow/claw."""
    wall = 1.5
    with BuildPart() as cage:
        with Locations((0, 0, -10.0)):
            Box(36.0, 41.0, wall, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for sy in (-1, 1):
            with Locations((0, sy * 20.0, -10.0)):
                Box(34.0, wall, 24.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return cage.part
