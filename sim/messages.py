"""Shared message definitions for the Junk-X MuJoCo Studio simulation."""

import dataclasses
from mujoco.studio import messages


@dataclasses.dataclass(frozen=True)
class RobotConfig(messages.Snapshot):
    """UI -> sim: parametric dimensions and mass distribution for Junk-X."""

    thigh_length: float = 0.068       # m (68 mm)
    shin_length: float = 0.070        # m (70 mm)
    hip_width: float = 0.130          # m (center-to-center across Y)
    foot_length: float = 0.095        # m (95 mm)
    foot_width: float = 0.060         # m (60 mm)
    torso_mass: float = 0.85          # kg (Pi 5 + AI HAT+ + boards + shell)
    battery_z_offset: float = -0.025  # m (relative to torso center)
    crouch_deg: float = 16.0          # deg (standing knee/hip bend)


@dataclasses.dataclass(frozen=True)
class GaitConfig(messages.Snapshot):
    """UI -> sim: live walking gait parameters (no model rebuild)."""

    walking: bool = False
    step_freq: float = 1.4      # Hz
    stride_rad: float = 0.18    # Hip pitch swing amplitude (rad)
    lift_rad: float = 0.600     # Swing knee lift amplitude (rad)
    sway_rad: float = 0.22      # Lateral hip roll CoM shift (rad)


@dataclasses.dataclass(frozen=True)
class ResetPoseEvent(messages.Event):
    """UI -> sim: reset Junk-X to its standing spawn pose."""


@dataclasses.dataclass(frozen=True)
class BakeEvent(messages.Event):
    """UI -> sim: write the current MjSpec to sim/scene.xml."""


@dataclasses.dataclass(frozen=True)
class UnbakeEvent(messages.Event):
    """UI -> sim: remove sim/scene.xml and return to live Python sliders."""


@dataclasses.dataclass(frozen=True)
class BalanceTelemetry(messages.Snapshot):
    """sim -> UI: CoM, support, and torque telemetry."""

    sim_time: float = 0.0
    total_mass: float = 0.0
    com_height: float = 0.0
    com_offset_x: float = 0.0  # CoM X minus feet midpoint X (m)
    com_offset_y: float = 0.0  # CoM Y minus feet midpoint Y (m)
    torso_pitch_deg: float = 0.0
    torso_roll_deg: float = 0.0
    max_joint_torque: float = 0.0  # Peak actuator torque (N*m)
    standing: bool = True
