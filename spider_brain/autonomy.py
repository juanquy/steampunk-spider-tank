"""Autonomous Spider-Tank state machine: Voice + Hailo-8 Vision + XT-S1 + US-100 -> LSC-32."""

from dataclasses import dataclass, field
import math

from spider_brain.lsc32 import LSC32Controller
from spider_brain.sensors import RasAdapterIO, SensorReading, US100Ultrasonic, XTS1Rangefinder
from spider_brain.vision_hailo import HailoVision
from spider_brain.voice import VoiceCommandListener


@dataclass
class SpiderAutonomy:
    """Closes the perception-to-action loop across turret, legs, and MG90S claw."""

    lsc32: LSC32Controller = field(default_factory=LSC32Controller)
    xt_s1: XTS1Rangefinder = field(default_factory=XTS1Rangefinder)
    us100: US100Ultrasonic = field(default_factory=US100Ultrasonic)
    ras_io: RasAdapterIO = field(default_factory=RasAdapterIO)
    vision: HailoVision = field(default_factory=HailoVision)
    voice: VoiceCommandListener = field(default_factory=VoiceCommandListener)

    state: str = "IDLE"          # IDLE, SCAN, APPROACH, ALIGN, GRAB, DONE, MANUAL_ACTION
    target_label: str = "bottle"
    manual_action: str = "Idle"
    turret_pan: float = 0.0
    scan_phase: float = 0.0

    def step(self, dt: float = 0.05) -> dict[str, float]:
        """Run one autonomy tick: check voice -> read sensors/vision -> compute servo targets."""
        intent = self.voice.poll_intent()
        if intent is not None:
            self.ras_io.chirp("ack")
            if intent.action in ("Grab", "Scan"):
                self.target_label = intent.target_label or self.target_label
                self.state = "SCAN"
            elif intent.action == "Idle":
                self.state = "IDLE"
                self.manual_action = "Idle"
            else:
                self.state = "MANUAL_ACTION"
                self.manual_action = intent.action

        reading = SensorReading(
            xt_s1_m=self.xt_s1.read_distance_m(),
            us100_m=self.us100.read_distance_m(),
        )
        dets = self.vision.detect(self.target_label)
        targets: dict[str, float] = {"turret_pan": self.turret_pan, "claw_mg90s": 0.42}

        if self.state == "SCAN":
            if dets:
                self.state = "APPROACH"
            else:
                self.scan_phase += dt * 1.4
                self.turret_pan = 1.2 * math.sin(self.scan_phase)
                targets["turret_pan"] = self.turret_pan

        elif self.state == "APPROACH":
            if not dets:
                self.state = "SCAN"
            else:
                best = max(dets, key=lambda d: d.confidence)
                self.turret_pan = max(-1.8, min(1.8, self.turret_pan - 0.35 * best.cx))
                targets["turret_pan"] = self.turret_pan
                targets["arm_yaw"] = max(-0.8, min(0.8, self.turret_pan))
                dist = reading.best_target_distance_m
                if dist is not None and dist <= 0.22:
                    self.state = "ALIGN"

        elif self.state == "ALIGN":
            dist_close = reading.us100_m
            if dist_close is not None and dist_close <= 0.14:
                self.state = "GRAB"

        elif self.state == "GRAB":
            targets["arm_shoulder"] = 0.75
            targets["claw_mg90s"] = 0.02
            self.ras_io.chirp("grab_ok")
            self.state = "DONE"

        self.lsc32.move_joints(targets, time_ms=int(dt * 1000))
        return targets
