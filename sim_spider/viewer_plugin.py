"""Viewer-side Dear ImGui plugin for the Steampunk Spider-Tank (#3)."""

import sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import messages as user_messages
from mujoco.studio import messages
from mujoco.studio import plugin
from mujoco.studio.app import plugins as app_plugins
from spider_brain.voice import parse_voice_command

imgui = app_plugins.imgui


ACTIONS = ("Idle", "Stand", "Walk", "Walk Back", "Run", "Turn Left", "Turn Right", "Jump", "Wave", "Grab", "Auto Grab")


class ViewerPlugin(plugin.ViewerPlugin):
    """Live walking, grabber arm, and camera turret panel for Steampunk Spider-Tank."""

    walking: bool = False
    action: str = "Idle"
    step_freq: float = 1.5
    stride_rad: float = 0.28
    lift_rad: float = 0.45
    arm_yaw: float = 0.0
    arm_reach: float = 0.0
    claw_close: bool = False
    turret_pan: float = 0.0
    turret_tilt: float = 0.15
    leg_angles: list[float] = [0.0] * 12
    nl_prompt: str = ""
    nl_status: str = ""

    telemetry: user_messages.SpiderTelemetry = user_messages.SpiderTelemetry()
    window_open: bool = True

    @messages.handler
    def on_telemetry(self, snapshot: user_messages.SpiderTelemetry) -> None:
        self.telemetry = snapshot

    def _send(self) -> None:
        self.viewer.send_to_sim(
            user_messages.SpiderControl(
                walking=self.walking,
                action=self.action,
                step_freq=self.step_freq,
                stride_rad=self.stride_rad,
                lift_rad=self.lift_rad,
                arm_yaw=self.arm_yaw,
                arm_reach=self.arm_reach,
                claw_close=self.claw_close,
                turret_pan=self.turret_pan,
                turret_tilt=self.turret_tilt,
                leg_angles=tuple(self.leg_angles),
            )
        )

    @messages.handler
    def on_build_gui(self, event: messages.BuildGuiEvent) -> None:
        del event
        if not self.window_open:
            return
        expanded, self.window_open = imgui.Begin(
            "Steampunk Spider-Tank###SpiderTankWindow", self.window_open
        )
        try:
            if not expanded:
                return

            changed = False
            imgui.TextUnformatted("Robot Actions")
            for idx, act_name in enumerate(ACTIONS):
                if idx % 3 != 0:
                    imgui.SameLine()
                if imgui.Button(f"{act_name}###act_{act_name}"):
                    self.action = act_name
                    self.walking = act_name in ("Walk", "Walk Back", "Run", "Turn Left", "Turn Right")
                    changed = True

            imgui.TextUnformatted(f"Active: {self.action}")
            c, self.step_freq = imgui.SliderFloat("Step freq (Hz)", self.step_freq, 0.6, 3.0)
            changed |= c

            imgui.Separator()
            imgui.TextUnformatted("Natural Language Command")
            _, self.nl_prompt = imgui.InputTextWithHint(
                "###nl_prompt", "e.g. walk back, jump, grab cube...", self.nl_prompt
            )
            enter_pressed = imgui.IsItemDeactivatedAfterEdit()
            imgui.SameLine()
            if imgui.Button("Send") or (enter_pressed and self.nl_prompt.strip()):
                low = self.nl_prompt.lower()
                # Check if user asked for a specific object (red cylinder / bottle, blue ball, green cube)
                if "cylinder" in low or "bottle" in low or "red" in low:
                    self.viewer.send_to_sim(
                        user_messages.DeploySceneEvent(preset="Red Cylinder", target_body="prop_bottle")
                    )
                    self.nl_status = "Spawned Red Cylinder"
                elif "ball" in low or "blue" in low:
                    self.viewer.send_to_sim(
                        user_messages.DeploySceneEvent(preset="Blue Ball", target_body="prop_ball")
                    )
                    self.nl_status = "Spawned Blue Ball"
                elif "cube" in low or "green" in low:
                    self.viewer.send_to_sim(
                        user_messages.DeploySceneEvent(preset="Green Cube", target_body="target_cube")
                    )
                    self.nl_status = "Spawned Green Cube"

                intent = parse_voice_command(self.nl_prompt)
                if intent is not None:
                    act_map = {"Grab": "Auto Grab", "Scan": "Auto Grab"}
                    mapped = act_map.get(intent.action, intent.action)
                    if mapped in ACTIONS:
                        self.action = mapped
                        self.walking = mapped in ("Walk", "Walk Back", "Run", "Turn Left", "Turn Right")
                        self.nl_status = f"-> {mapped}"
                        changed = True
                elif not any(w in low for w in ("cylinder", "bottle", "red", "ball", "blue", "cube", "green")):
                    self.nl_status = "Unknown command"

            if self.nl_status:
                imgui.TextUnformatted(self.nl_status)

            imgui.Separator()
            imgui.TextUnformatted("Training Objects & Obstacles")
            scene_buttons = (
                ("Green Cube", "target_cube"),
                ("Red Cylinder", "prop_bottle"),
                ("Blue Ball", "prop_ball"),
                ("Multi-Object", "target_cube"),
                ("Obstacle Course", "target_cube"),
            )
            for p_idx, (pname, tbody) in enumerate(scene_buttons):
                if p_idx in (1, 2, 4):
                    imgui.SameLine()
                if imgui.Button(pname):
                    self.viewer.send_to_sim(user_messages.DeploySceneEvent(preset=pname, target_body=tbody))
            c, self.stride_rad = imgui.SliderFloat("Stride (rad)", self.stride_rad, 0.10, 0.45)
            changed |= c
            c, self.lift_rad = imgui.SliderFloat("Foot lift (rad)", self.lift_rad, 0.20, 0.70)
            changed |= c

            imgui.Separator()
            imgui.TextUnformatted("4-DOF Grabber Arm")
            c, self.arm_yaw = imgui.SliderFloat("Arm yaw (L/R)", self.arm_yaw, -1.2, 1.2)
            changed |= c
            c, self.arm_reach = imgui.SliderFloat("Arm pitch (Up/Dn)", self.arm_reach, -1.0, 1.0)
            changed |= c
            c, self.claw_close = imgui.Checkbox("Close Claw", self.claw_close)
            changed |= c

            imgui.Separator()
            imgui.TextUnformatted("Pi AI Camera Turret (LDX-227)")
            c, self.turret_pan = imgui.SliderFloat("Turret pan (rad)", self.turret_pan, -2.0, 2.0)
            changed |= c
            c, self.turret_tilt = imgui.SliderFloat("Turret tilt (rad)", self.turret_tilt, -0.6, 0.6)
            changed |= c

            if imgui.CollapsingHeader("Manual Leg Servos (12 DOF)"):
                leg_names = ("FL (Front-Left)", "FR (Front-Right)", "RL (Rear-Left)", "RR (Rear-Right)")
                joint_specs = (
                    ("Hip Yaw", -0.8, 0.8),
                    ("Hip Pitch", -1.4, 1.4),
                    ("Knee Pitch", -0.4, 2.2),
                )
                for li, lname in enumerate(leg_names):
                    imgui.TextUnformatted(lname)
                    for ji, (jlabel, jmin, jmax) in enumerate(joint_specs):
                        idx = li * 3 + ji
                        c, self.leg_angles[idx] = imgui.SliderFloat(
                            f"{lname[:2]} {jlabel}###leg_{idx}", self.leg_angles[idx], jmin, jmax
                        )
                        changed |= c

            if changed:
                self._send()

            if imgui.Button("Reset Spider & Target"):
                self.walking = False
                self.action = "Idle"
                self.arm_yaw = 0.0
                self.arm_reach = 0.0
                self.claw_close = False
                self.leg_angles = [0.0] * 12
                self._send()
                self.viewer.send_to_sim(user_messages.ResetSpiderEvent())

            imgui.Separator()
            t = self.telemetry
            imgui.TextUnformatted(f"Time: {t.sim_time:.2f} s   Body Z: {t.body_height*1000:.1f} mm")
            imgui.TextUnformatted(f"Forward X: {t.pos_x:+.3f} m   Target dist: {t.target_dist*1000:.0f} mm")
            imgui.TextUnformatted(f"Peak torque: {t.max_torque:.2f} / 1.67 N*m")
            xt_str = f"{t.xt_s1_m:.2f}m" if t.xt_s1_m >= 0 else "---"
            us_str = f"{t.us100_m*100:.1f}cm" if t.us100_m >= 0 else "---"
            vis_str = f"LOCKED (cx={t.cam_cx:+.2f})" if t.cam_detected else "SEARCHING"
            imgui.TextUnformatted(f"XT-S1: {xt_str}  US-100: {us_str}")
            imgui.TextUnformatted(f"AI Cam: {vis_str}  [{t.auto_state}]")
        finally:
            imgui.End()
