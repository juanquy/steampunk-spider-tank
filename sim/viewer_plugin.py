"""Viewer-side Dear ImGui plugin for tuning Junk-X leg geometry & CoM."""

import messages as user_messages
from mujoco.studio import messages
from mujoco.studio import plugin
from mujoco.studio.app import plugins as app_plugins

imgui = app_plugins.imgui

SERVO_LIMIT_NM = 1.67  # LDX-218 stall torque (17 kg*cm @ 7.4V)


class ViewerPlugin(plugin.ViewerPlugin):
    """Live geometry, CoM, and standing balance panel for Junk-X."""

    thigh_length: float = 0.068
    shin_length: float = 0.070
    hip_width: float = 0.130
    foot_length: float = 0.095
    foot_width: float = 0.060
    torso_mass: float = 0.85
    battery_z_offset: float = -0.025
    crouch_deg: float = 16.0

    walking: bool = False
    step_freq: float = 1.4
    stride_rad: float = 0.18
    lift_rad: float = 0.600
    sway_rad: float = 0.22

    telemetry: user_messages.BalanceTelemetry = user_messages.BalanceTelemetry()
    window_open: bool = True

    @messages.handler
    def on_telemetry(self, snapshot: user_messages.BalanceTelemetry) -> None:
        self.telemetry = snapshot

    def _send_config(self) -> None:
        self.viewer.send_to_sim(
            user_messages.RobotConfig(
                thigh_length=self.thigh_length,
                shin_length=self.shin_length,
                hip_width=self.hip_width,
                foot_length=self.foot_length,
                foot_width=self.foot_width,
                torso_mass=self.torso_mass,
                battery_z_offset=self.battery_z_offset,
                crouch_deg=self.crouch_deg,
            )
        )

    def _send_gait(self) -> None:
        self.viewer.send_to_sim(
            user_messages.GaitConfig(
                walking=self.walking,
                step_freq=self.step_freq,
                stride_rad=self.stride_rad,
                lift_rad=self.lift_rad,
                sway_rad=self.sway_rad,
            )
        )

    @messages.handler
    def on_build_gui(self, event: messages.BuildGuiEvent) -> None:
        del event
        if not self.window_open:
            return
        expanded, self.window_open = imgui.Begin(
            "Junk-X Balance & Geometry###JunkXWindow", self.window_open
        )
        try:
            if not expanded:
                return

            changed = False
            c, self.thigh_length = imgui.SliderFloat(
                "Thigh length (m)", self.thigh_length, 0.045, 0.120
            )
            changed |= c
            c, self.shin_length = imgui.SliderFloat(
                "Shin length (m)", self.shin_length, 0.045, 0.120
            )
            changed |= c
            c, self.hip_width = imgui.SliderFloat(
                "Hip width (m)", self.hip_width, 0.090, 0.180
            )
            changed |= c
            c, self.foot_length = imgui.SliderFloat(
                "Foot length (m)", self.foot_length, 0.065, 0.130
            )
            changed |= c
            c, self.foot_width = imgui.SliderFloat(
                "Foot width (m)", self.foot_width, 0.045, 0.085
            )
            changed |= c
            c, self.torso_mass = imgui.SliderFloat(
                "Torso mass (kg)", self.torso_mass, 0.50, 1.80
            )
            changed |= c
            c, self.battery_z_offset = imgui.SliderFloat(
                "Battery Z offset (m)", self.battery_z_offset, -0.050, 0.040
            )
            changed |= c
            c, self.crouch_deg = imgui.SliderFloat(
                "Standing crouch (deg)", self.crouch_deg, 10.0, 45.0
            )
            changed |= c

            if changed:
                self._send_config()

            if imgui.Button("Reset Standing Pose"):
                self.walking = False
                self._send_gait()
                self.viewer.send_to_sim(user_messages.ResetPoseEvent())

            imgui.Separator()
            imgui.TextUnformatted("Walking Gait (CPG + IMU Trim)")
            gait_changed = False
            w_changed, self.walking = imgui.Checkbox("Walk", self.walking)
            gait_changed |= w_changed
            c, self.step_freq = imgui.SliderFloat(
                "Step freq (Hz)", self.step_freq, 0.8, 2.5
            )
            gait_changed |= c
            c, self.stride_rad = imgui.SliderFloat(
                "Stride (rad)", self.stride_rad, 0.05, 0.35
            )
            gait_changed |= c
            c, self.lift_rad = imgui.SliderFloat(
                "Foot lift (rad)", self.lift_rad, 0.15, 0.90
            )
            gait_changed |= c
            c, self.sway_rad = imgui.SliderFloat(
                "CoM sway (rad)", self.sway_rad, 0.05, 0.32
            )
            gait_changed |= c
            if gait_changed:
                self._send_gait()

            imgui.Separator()
            t = self.telemetry
            status = "STANDING" if t.standing else "TIPPED"
            imgui.TextUnformatted(f"Status: {status}   (t = {t.sim_time:.2f} s)")
            imgui.TextUnformatted(f"Total mass: {t.total_mass:.2f} kg")
            imgui.TextUnformatted(f"CoM height: {t.com_height * 1000:.1f} mm")
            imgui.TextUnformatted(
                f"CoM vs feet: dX={t.com_offset_x * 1000:+.1f} mm, "
                f"dY={t.com_offset_y * 1000:+.1f} mm"
            )
            imgui.TextUnformatted(
                f"Torso tilt: pitch={t.torso_pitch_deg:+.1f} deg, "
                f"roll={t.torso_roll_deg:+.1f} deg"
            )
            pct = 100.0 * t.max_joint_torque / SERVO_LIMIT_NM
            imgui.TextUnformatted(
                f"Peak torque: {t.max_joint_torque:.2f} / {SERVO_LIMIT_NM:.2f} N*m "
                f"({pct:.0f}% LDX-218 stall)"
            )

            imgui.Separator()
            if imgui.Button("Bake to scene.xml"):
                self.viewer.send_to_sim(user_messages.BakeEvent())
            imgui.SameLine()
            if imgui.Button("Live Sliders (Unbake)"):
                self.viewer.send_to_sim(user_messages.UnbakeEvent())
        finally:
            imgui.End()
