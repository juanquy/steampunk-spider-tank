"""Simulation-side Studio plugin for the Junk-X 6-DOF biped."""

import math
import os

import messages as user_messages
import mujoco
from mujoco.studio import messages
from mujoco.studio import plugin
import numpy as np

SCENE_XML = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "scene.xml"
)

# LDX-218 / LDX-227 servo specs in SI units
SERVO_MASS = 0.056       # kg
SERVO_MAX_TORQUE = 1.67  # N*m (17 kg*cm @ 7.4V)
BATTERY_MASS = 0.260     # kg (2S LiPo)
PI_STACK_MASS = 0.140    # kg (Pi 5 + AI HAT+ + RasAdapter + LSC-32)


class SimPlugin(plugin.SimPlugin):
    """Procedural MuJoCo model and standing balance testbed for Junk-X."""

    thigh_length: float = 0.068
    shin_length: float = 0.070
    hip_width: float = 0.130
    foot_length: float = 0.095
    foot_width: float = 0.060
    torso_mass: float = 0.85
    battery_z_offset: float = -0.025
    crouch_deg: float = 16.0

    # Live walking gait parameters (updated without model reload)
    walking: bool = False
    step_freq: float = 1.4
    stride_rad: float = 0.18
    lift_rad: float = 0.600
    sway_rad: float = 0.22
    walk_start_time: float | None = None

    spec: mujoco.MjSpec | None = None
    reset_requested: bool = True

    def _standing_targets(self) -> dict[str, float]:
        crouch = math.radians(self.crouch_deg)
        return {
            "left_hip_yaw": 0.0,
            "left_hip_roll": 0.0,
            "left_hip_pitch": -crouch,
            "left_knee_pitch": 2.0 * crouch,
            "left_ankle_pitch": -crouch,
            "left_ankle_roll": 0.0,
            "right_hip_yaw": 0.0,
            "right_hip_roll": 0.0,
            "right_hip_pitch": -crouch,
            "right_knee_pitch": 2.0 * crouch,
            "right_ankle_pitch": -crouch,
            "right_ankle_roll": 0.0,
            "neck_yaw": 0.0,
            "neck_pitch": 0.05,
            "head_roll": 0.0,
        }

    def build_spec(self) -> mujoco.MjSpec:
        spec = mujoco.MjSpec()
        spec.modelname = "junk_x_biped"
        spec.option.timestep = 0.002
        spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
        spec.compiler.degree = False

        spec.visual.headlight.diffuse = [0.65, 0.65, 0.65]
        spec.visual.headlight.ambient = [0.35, 0.35, 0.35]
        spec.visual.global_.azimuth = 135
        spec.visual.global_.elevation = -18

        spec.add_texture(
            type=mujoco.mjtTexture.mjTEXTURE_SKYBOX,
            builtin=mujoco.mjtBuiltin.mjBUILTIN_GRADIENT,
            rgb1=[0.25, 0.32, 0.40],
            rgb2=[0.06, 0.08, 0.11],
            width=256,
            height=1536,
        )
        spec.add_texture(
            name="groundplane",
            type=mujoco.mjtTexture.mjTEXTURE_2D,
            builtin=mujoco.mjtBuiltin.mjBUILTIN_CHECKER,
            mark=mujoco.mjtMark.mjMARK_EDGE,
            rgb1=[0.22, 0.24, 0.27],
            rgb2=[0.14, 0.16, 0.19],
            markrgb=[0.6, 0.6, 0.6],
            width=300,
            height=300,
        )
        ground = spec.add_material(
            name="groundplane", texrepeat=[6, 6], texuniform=True, reflectance=0.15
        )
        ground.textures[mujoco.mjtTextureRole.mjTEXROLE_RGB] = "groundplane"

        spec.default.geom.friction = [0.9, 0.01, 0.005]
        spec.default.geom.condim = 6
        spec.default.geom.contype = 0
        spec.default.geom.conaffinity = 0
        spec.default.joint.damping = [0.12, 0.12, 0.12]
        spec.default.joint.armature = 0.002

        world = spec.worldbody
        world.add_light(
            pos=[0.6, -0.8, 2.0],
            dir=[-0.3, 0.4, -1.0],
            type=mujoco.mjtLightType.mjLIGHT_DIRECTIONAL,
        )
        world.add_geom(
            name="floor",
            type=mujoco.mjtGeom.mjGEOM_PLANE,
            size=[0, 0, 0.05],
            material="groundplane",
            contype=1,
            conaffinity=1,
        )

        crouch = math.radians(self.crouch_deg)
        hip_z_in_torso = -0.035
        hip_roll_z_offset = 0.012
        foot_bottom_offset = 0.018
        leg_drop = (self.thigh_length + self.shin_length) * math.cos(crouch)
        torso_spawn_z = leg_drop + hip_roll_z_offset + foot_bottom_offset - hip_z_in_torso + 0.001

        # Colors
        steel = [0.56, 0.59, 0.63, 1.0]
        gunmetal = [0.22, 0.24, 0.27, 1.0]
        accent = [0.86, 0.44, 0.12, 1.0]
        rubber = [0.12, 0.12, 0.14, 1.0]
        optic = [0.15, 0.68, 0.92, 1.0]

        # Torso (root body)
        torso = world.add_body(name="torso", pos=[0.0, 0.0, torso_spawn_z])
        torso.add_freejoint(name="root")

        shell_mass = max(0.20, self.torso_mass - BATTERY_MASS - PI_STACK_MASS)
        torso.add_geom(
            name="chassis_core",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            pos=[0.006, 0.0, 0.0],
            size=[0.055, 0.058, 0.050],
            mass=shell_mass,
            rgba=steel,
        )
        # Exposed rear battery pack (tucked close to torso so CoM stays centered)
        torso.add_geom(
            name="battery_pack",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            pos=[-0.044, 0.0, self.battery_z_offset],
            size=[0.016, 0.042, 0.036],
            mass=BATTERY_MASS,
            rgba=accent,
        )
        # Top Pi 5 + AI HAT+ electronics bay
        torso.add_geom(
            name="pi_compute_bay",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            pos=[0.010, 0.0, 0.042],
            size=[0.045, 0.045, 0.018],
            mass=PI_STACK_MASS,
            rgba=gunmetal,
        )

        # Head & Neck (3x LDX-227 270-deg servos)
        neck = torso.add_body(name="neck_base", pos=[0.010, 0.0, 0.062])
        neck.add_joint(
            name="neck_yaw",
            type=mujoco.mjtJoint.mjJNT_HINGE,
            axis=[0, 0, 1],
            range=[-2.35, 2.35],
        )
        neck.add_geom(
            name="neck_servo",
            type=mujoco.mjtGeom.mjGEOM_CYLINDER,
            size=[0.016, 0.014, 0.0],
            mass=SERVO_MASS,
            rgba=gunmetal,
        )

        head_pitch_body = neck.add_body(name="head_pitch_link", pos=[0.0, 0.0, 0.020])
        head_pitch_body.add_joint(
            name="neck_pitch",
            type=mujoco.mjtJoint.mjJNT_HINGE,
            axis=[0, 1, 0],
            range=[-1.2, 1.2],
        )
        head_pitch_body.add_geom(
            name="neck_yoke",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            size=[0.015, 0.018, 0.012],
            mass=SERVO_MASS,
            rgba=gunmetal,
        )

        head = head_pitch_body.add_body(name="head", pos=[0.005, 0.0, 0.026])
        head.add_joint(
            name="head_roll",
            type=mujoco.mjtJoint.mjJNT_HINGE,
            axis=[1, 0, 0],
            range=[-1.0, 1.0],
        )
        head.add_geom(
            name="head_box",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            size=[0.034, 0.056, 0.026],
            mass=0.12,
            rgba=steel,
        )
        # Pi AI Camera lens housing + secondary sensor eye
        head.add_geom(
            name="ai_camera_lens",
            type=mujoco.mjtGeom.mjGEOM_CYLINDER,
            pos=[0.036, 0.020, 0.0],
            euler=[0, math.pi / 2, 0],
            size=[0.015, 0.008, 0.0],
            mass=0.025,
            rgba=optic,
        )
        head.add_geom(
            name="aux_sensor_eye",
            type=mujoco.mjtGeom.mjGEOM_CYLINDER,
            pos=[0.035, -0.024, 0.0],
            euler=[0, math.pi / 2, 0],
            size=[0.010, 0.006, 0.0],
            mass=0.010,
            rgba=gunmetal,
        )
        # Twin Junk-X antennas
        for side_name, ay in (("left", 0.042), ("right", -0.042)):
            head.add_geom(
                name=f"antenna_{side_name}",
                type=mujoco.mjtGeom.mjGEOM_CYLINDER,
                pos=[-0.015, ay, 0.042],
                size=[0.003, 0.020, 0.0],
                mass=0.005,
                rgba=gunmetal,
            )

        # Two 6-DOF legs (12x LDX-218 180-deg servos)
        for side, y_sign in (("left", 1.0), ("right", -1.0)):
            hip_y = y_sign * (self.hip_width / 2.0)

            hip_yaw_b = torso.add_body(
                name=f"{side}_hip_yaw_link",
                pos=[0.0, hip_y, hip_z_in_torso],
            )
            hip_yaw_b.add_joint(
                name=f"{side}_hip_yaw",
                type=mujoco.mjtJoint.mjJNT_HINGE,
                axis=[0, 0, 1],
                range=[-1.2, 1.2],
            )
            hip_yaw_b.add_geom(
                name=f"{side}_hip_block",
                type=mujoco.mjtGeom.mjGEOM_BOX,
                size=[0.024, 0.018, 0.022],
                mass=SERVO_MASS,
                rgba=gunmetal,
            )

            hip_roll_b = hip_yaw_b.add_body(
                name=f"{side}_hip_roll_link", pos=[0.0, 0.0, -0.012]
            )
            hip_roll_b.add_joint(
                name=f"{side}_hip_roll",
                type=mujoco.mjtJoint.mjJNT_HINGE,
                axis=[1, 0, 0],
                range=[-0.7, 0.7],
            )
            hip_roll_b.add_geom(
                name=f"{side}_hip_roll_servo",
                type=mujoco.mjtGeom.mjGEOM_BOX,
                size=[0.022, 0.016, 0.016],
                mass=SERVO_MASS,
                rgba=steel,
            )

            thigh = hip_roll_b.add_body(
                name=f"{side}_thigh", pos=[0.0, y_sign * 0.008, 0.0]
            )
            thigh.add_joint(
                name=f"{side}_hip_pitch",
                type=mujoco.mjtJoint.mjJNT_HINGE,
                axis=[0, 1, 0],
                range=[-1.57, 1.57],
            )
            thigh.add_geom(
                name=f"{side}_thigh_link",
                type=mujoco.mjtGeom.mjGEOM_BOX,
                pos=[0.0, 0.0, -self.thigh_length / 2.0],
                size=[0.018, 0.014, self.thigh_length / 2.0],
                mass=SERVO_MASS + 0.035,
                rgba=gunmetal,
            )

            shin = thigh.add_body(
                name=f"{side}_shin", pos=[0.0, 0.0, -self.thigh_length]
            )
            shin.add_joint(
                name=f"{side}_knee_pitch",
                type=mujoco.mjtJoint.mjJNT_HINGE,
                axis=[0, 1, 0],
                range=[-0.1, 2.3],
            )
            shin.add_geom(
                name=f"{side}_knee_servo",
                type=mujoco.mjtGeom.mjGEOM_CYLINDER,
                euler=[math.pi / 2, 0, 0],
                size=[0.014, 0.018, 0.0],
                mass=SERVO_MASS,
                rgba=accent,
            )
            shin.add_geom(
                name=f"{side}_shin_link",
                type=mujoco.mjtGeom.mjGEOM_BOX,
                pos=[0.0, 0.0, -self.shin_length / 2.0],
                size=[0.015, 0.012, self.shin_length / 2.0],
                mass=SERVO_MASS + 0.030,
                rgba=steel,
            )

            ankle = shin.add_body(
                name=f"{side}_ankle", pos=[0.0, 0.0, -self.shin_length]
            )
            ankle.add_joint(
                name=f"{side}_ankle_pitch",
                type=mujoco.mjtJoint.mjJNT_HINGE,
                axis=[0, 1, 0],
                range=[-1.2, 1.2],
            )
            ankle.add_geom(
                name=f"{side}_ankle_servo",
                type=mujoco.mjtGeom.mjGEOM_BOX,
                size=[0.014, 0.014, 0.010],
                mass=SERVO_MASS,
                rgba=gunmetal,
            )

            foot = ankle.add_body(name=f"{side}_foot", pos=[0.0, 0.0, -0.006])
            foot.add_joint(
                name=f"{side}_ankle_roll",
                type=mujoco.mjtJoint.mjJNT_HINGE,
                axis=[1, 0, 0],
                range=[-0.6, 0.6],
            )
            foot.add_geom(
                name=f"{side}_foot_pad",
                type=mujoco.mjtGeom.mjGEOM_BOX,
                pos=[0.004, 0.0, -0.004],
                size=[self.foot_length / 2.0, self.foot_width / 2.0, 0.008],
                mass=SERVO_MASS + 0.035,
                rgba=rubber,
                contype=1,
                conaffinity=1,
            )

        # Position actuators for all 15 joints (capped at LDX-218/227 1.67 N*m)
        for jname in self._standing_targets():
            act = spec.add_actuator(
                name=f"act_{jname}",
                target=jname,
                trntype=mujoco.mjtTrn.mjTRN_JOINT,
                dyntype=mujoco.mjtDyn.mjDYN_NONE,
                gaintype=mujoco.mjtGain.mjGAIN_FIXED,
                biastype=mujoco.mjtBias.mjBIAS_AFFINE,
            )
            is_roll = jname.endswith("_roll")
            kp = 55.0 if is_roll else 35.0
            kv = 3.0 if is_roll else 2.2
            act.gainprm[0] = kp
            act.biasprm[1] = -kp
            act.biasprm[2] = -kv
            act.forcerange = [-SERVO_MAX_TORQUE, SERVO_MAX_TORQUE]
            act.forcelimited = True

        return spec

    def _apply_standing_pose(self, model: mujoco.MjModel, data: mujoco.MjData) -> None:
        targets = self._standing_targets()
        for jname, angle in targets.items():
            jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, jname)
            if jid >= 0:
                qadr = model.jnt_qposadr[jid]
                data.qpos[qadr] = angle
            aid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"act_{jname}")
            if aid >= 0:
                data.ctrl[aid] = angle
        mujoco.mj_forward(model, data)

    @messages.handler
    def on_load_model(self, event: messages.LoadModelEvent) -> bool:
        if event.path:
            return False
        self.spec = self.build_spec()
        self.handle.set_model(self.spec)
        return True

    @messages.handler
    def on_post_model(self, event: messages.PostModelEvent) -> None:
        if self.reset_requested:
            self.reset_requested = False
            mujoco.mj_resetData(event.model, event.data)
        self._apply_standing_pose(event.model, event.data)

    @messages.handler
    def on_hot_reload(self, event: messages.HotReloadEvent) -> None:
        if self in event.plugins:
            self.handle.reload()

    @messages.handler
    def on_robot_config(self, snapshot: user_messages.RobotConfig) -> None:
        self.thigh_length = snapshot.thigh_length
        self.shin_length = snapshot.shin_length
        self.hip_width = snapshot.hip_width
        self.foot_length = snapshot.foot_length
        self.foot_width = snapshot.foot_width
        self.torso_mass = snapshot.torso_mass
        self.battery_z_offset = snapshot.battery_z_offset
        self.crouch_deg = snapshot.crouch_deg
        self.reset_requested = True
        self.handle.reload()

    @messages.handler
    def on_reset_pose(self, event: user_messages.ResetPoseEvent) -> None:
        del event
        self.walk_start_time = None
        self.reset_requested = True

    @messages.handler
    def on_gait_config(self, snapshot: user_messages.GaitConfig) -> None:
        if snapshot.walking and not self.walking:
            self.walk_start_time = None
        self.walking = snapshot.walking
        self.step_freq = snapshot.step_freq
        self.stride_rad = snapshot.stride_rad
        self.lift_rad = snapshot.lift_rad
        self.sway_rad = snapshot.sway_rad

    @messages.handler
    def on_pre_step(self, event: messages.PreStepEvent) -> None:
        model, data = event.model, event.data
        if self.reset_requested:
            self.reset_requested = False
            mujoco.mj_resetData(model, data)
            self._apply_standing_pose(model, data)
            return
        targets = self._standing_targets()

        # Simple IMU-like torso pitch/roll stabilization trim
        t_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "torso")
        if t_id >= 0:
            rmat = data.xmat[t_id].reshape(3, 3)
            pitch_rad = float(math.asin(np.clip(-rmat[2, 0], -1.0, 1.0)))
            roll_rad = float(math.atan2(rmat[2, 1], rmat[2, 2]))
        else:
            pitch_rad = 0.0
            roll_rad = 0.0

        pitch_trim = 0.35 * pitch_rad
        roll_trim = -0.25 * roll_rad

        if self.walking:
            if self.walk_start_time is None:
                self.walk_start_time = float(data.time)
            t_walk = float(data.time) - self.walk_start_time
            # Ramp amplitude smoothly over the first 0.4 s
            ramp = min(1.0, t_walk / 0.4)
            phi = 2.0 * math.pi * self.step_freq * t_walk

            sway = -ramp * self.sway_rad * math.sin(phi)
            stride = ramp * self.stride_rad * math.cos(phi)
            lift_l = ramp * self.lift_rad * max(0.0, -math.sin(phi))
            lift_r = ramp * self.lift_rad * max(0.0, math.sin(phi))

            crouch = math.radians(self.crouch_deg)
            # Left leg
            targets["left_hip_roll"] = sway
            targets["left_ankle_roll"] = -sway + roll_trim
            targets["left_hip_pitch"] = -crouch - stride - 0.5 * lift_l
            targets["left_knee_pitch"] = 2.0 * crouch + lift_l
            targets["left_ankle_pitch"] = -crouch + stride - 0.5 * lift_l + pitch_trim

            # Right leg
            targets["right_hip_roll"] = sway
            targets["right_ankle_roll"] = -sway + roll_trim
            targets["right_hip_pitch"] = -crouch + stride - 0.5 * lift_r
            targets["right_knee_pitch"] = 2.0 * crouch + lift_r
            targets["right_ankle_pitch"] = -crouch - stride - 0.5 * lift_r + pitch_trim

            # Subtle expressive head counter-bob
            targets["neck_yaw"] = 0.12 * ramp * math.sin(phi)
        else:
            for side in ("left", "right"):
                targets[f"{side}_ankle_pitch"] += pitch_trim
                targets[f"{side}_ankle_roll"] += roll_trim

        for jname, angle in targets.items():
            aid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"act_{jname}")
            if aid >= 0:
                data.ctrl[aid] = angle

    @messages.handler
    def on_bake(self, event: user_messages.BakeEvent) -> None:
        del event
        if self.spec is None:
            return
        with open(SCENE_XML, "w", encoding="utf-8") as f:
            f.write(self.spec.to_xml())
        self.handle.dispatch(messages.LoadModelEvent(path=SCENE_XML))

    @messages.handler
    def on_unbake(self, event: user_messages.UnbakeEvent) -> None:
        del event
        if os.path.exists(SCENE_XML):
            os.remove(SCENE_XML)
        self.reset_requested = True
        self.handle.dispatch(messages.LoadModelEvent(path=""))

    @messages.handler
    def on_post_step(self, event: messages.PostStepEvent) -> None:
        model, data = event.model, event.data
        total_mass = float(np.sum(model.body_mass))
        com = data.subtree_com[1]  # torso subtree CoM (world frame)

        lf_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "left_foot")
        rf_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "right_foot")
        feet_mid = 0.5 * (data.xpos[lf_id] + data.xpos[rf_id])

        t_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "torso")
        rmat = data.xmat[t_id].reshape(3, 3)
        pitch_deg = float(math.degrees(math.asin(np.clip(-rmat[2, 0], -1.0, 1.0))))
        roll_deg = float(math.degrees(math.atan2(rmat[2, 1], rmat[2, 2])))
        torso_z = float(data.xpos[t_id][2])

        max_torque = float(np.max(np.abs(data.actuator_force))) if model.nu > 0 else 0.0
        standing = torso_z > 0.10 and abs(pitch_deg) < 25.0 and abs(roll_deg) < 25.0

        self.handle.send_to_viewer(
            user_messages.BalanceTelemetry(
                sim_time=float(data.time),
                total_mass=total_mass,
                com_height=float(com[2]),
                com_offset_x=float(com[0] - feet_mid[0]),
                com_offset_y=float(com[1] - feet_mid[1]),
                torso_pitch_deg=pitch_deg,
                torso_roll_deg=roll_deg,
                max_joint_torque=max_torque,
                standing=standing,
            )
        )
