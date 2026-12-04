"""Shared messages for the Steampunk Spider-Tank MuJoCo Studio simulation."""

import dataclasses
from mujoco.studio import messages


@dataclasses.dataclass(frozen=True)
class SpiderControl(messages.Snapshot):
    """UI -> sim: live walking gait, grabber arm, and camera turret controls."""

    walking: bool = False
    action: str = "Idle"      # Idle, Stand, Walk, Walk Back, Run, Turn Left, Turn Right, Jump, Wave, Grab
    step_freq: float = 1.5
    stride_rad: float = 0.28
    lift_rad: float = 0.45
    arm_yaw: float = 0.0      # rad (left/right)
    arm_reach: float = 0.0    # -1.0 = high up, 0.0 = level forward, +1.0 = down to floor
    claw_close: bool = False
    turret_pan: float = 0.0   # rad
    turret_tilt: float = 0.15 # rad
    leg_angles: tuple[float, ...] = (0.0,) * 12  # fl/fr/rl/rr x (hip_yaw, hip_pitch, knee_pitch)


@dataclasses.dataclass(frozen=True)
class ResetSpiderEvent(messages.Event):
    """UI -> sim: reset spider and target object."""


@dataclasses.dataclass(frozen=True)
class DeploySceneEvent(messages.Event):
    """UI -> sim: deploy a training object/obstacle preset into the arena."""

    preset: str = "Green Cube"  # Green Cube, Red Cylinder, Blue Ball, Multi-Object, Obstacle Course
    target_body: str = "target_cube"


@dataclasses.dataclass(frozen=True)
class BakeEvent(messages.Event):
    """UI -> sim: write current MjSpec to sim_spider/scene.xml."""


@dataclasses.dataclass(frozen=True)
class SpiderTelemetry(messages.Snapshot):
    """sim -> UI: live spider position, torque, and target distance."""

    sim_time: float = 0.0
    pos_x: float = 0.0
    body_height: float = 0.0
    target_dist: float = 0.0
    max_torque: float = 0.0
    xt_s1_m: float = -1.0
    us100_m: float = -1.0
    cam_detected: bool = False
    cam_cx: float = 0.0
    auto_state: str = "IDLE"
