"""Simulation-side Studio plugin for the Steampunk Spider-Tank (#3)."""

import math
import os

import messages as user_messages
import mujoco
from mujoco.studio import messages
from mujoco.studio import plugin
import numpy as np

SCENE_XML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scene.xml")

SERVO_MASS = 0.056
SERVO_MAX_TORQUE = 1.67  # LDX-218/227 @ 7.4V


class SimPlugin(plugin.SimPlugin):
    """4-legged Steampunk Spider-Tank with 4-DOF grabber & 2-DOF camera turret."""

    walking: bool = False
    action: str = "Idle"
    action_start_time: float | None = None
    step_freq: float = 1.5
    stride_rad: float = 0.28
    lift_rad: float = 0.45
    arm_yaw: float = 0.0
    arm_reach: float = 0.0
    claw_close: bool = False
    turret_pan: float = 0.0
    turret_tilt: float = 0.15
    leg_angles: tuple[float, ...] = (0.0,) * 12

    walk_start_time: float | None = None
    spec: mujoco.MjSpec | None = None
    reset_requested: bool = True

    def _default_targets(self) -> dict[str, float]:
        targets = {}
        for leg in ("fl", "fr", "rl", "rr"):
            targets[f"{leg}_hip_yaw"] = 0.0
            targets[f"{leg}_hip_pitch"] = 0.0
            targets[f"{leg}_knee_pitch"] = 0.0
        targets["arm_yaw"] = 0.0
        targets["arm_shoulder"] = 0.0
        targets["arm_elbow"] = 0.0
        targets["claw_left"] = 0.35
        targets["claw_right"] = 0.35
        targets["turret_pan"] = 0.0
        targets["turret_tilt"] = 0.15
        return targets

    def build_spec(self) -> mujoco.MjSpec:
        spec = mujoco.MjSpec()
        spec.modelname = "steampunk_spider_tank"
        spec.option.timestep = 0.002
        spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
        spec.compiler.degree = False

        spec.visual.headlight.diffuse = [0.65, 0.65, 0.65]
        spec.visual.headlight.ambient = [0.35, 0.35, 0.35]
        spec.visual.global_.azimuth = 135
        spec.visual.global_.elevation = -22

        spec.add_texture(
            type=mujoco.mjtTexture.mjTEXTURE_SKYBOX,
            builtin=mujoco.mjtBuiltin.mjBUILTIN_GRADIENT,
            rgb1=[0.24, 0.20, 0.16],
            rgb2=[0.05, 0.05, 0.06],
            width=256,
            height=1536,
        )
        spec.add_texture(
            name="groundplane",
            type=mujoco.mjtTexture.mjTEXTURE_2D,
            builtin=mujoco.mjtBuiltin.mjBUILTIN_CHECKER,
            mark=mujoco.mjtMark.mjMARK_EDGE,
            rgb1=[0.24, 0.22, 0.20],
            rgb2=[0.16, 0.14, 0.13],
            markrgb=[0.7, 0.6, 0.5],
            width=300,
            height=300,
        )
        ground = spec.add_material(
            name="groundplane", texrepeat=[6, 6], texuniform=True, reflectance=0.15
        )
        ground.textures[mujoco.mjtTextureRole.mjTEXROLE_RGB] = "groundplane"

        spec.default.geom.friction = [0.95, 0.01, 0.005]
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

        # CAD STL meshes exported from robots/steampunk_spider.py (mm -> meters)
        exports_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "exports")
        for mesh_name, stl_file in (
            ("spider_body_mesh", "steampunk_spider_body.stl"),
            ("rear_plate_mesh", "steampunk_spider_rear_plate.stl"),
            ("belly_cover_mesh", "steampunk_spider_belly_cover.stl"),
            ("batt_cover_mesh", "steampunk_spider_battery_cover_x2.stl"),
            ("turret_front_mesh", "steampunk_spider_turret.stl"),
            ("turret_rear_mesh", "steampunk_spider_turret_rear.stl"),
            ("shin_mesh", "steampunk_spider_shin.stl"),
            ("claw_base_mesh", "steampunk_claw_base.stl"),
            ("claw_jaw_drive_mesh", "steampunk_claw_jaw_drive.stl"),
            ("claw_jaw_driven_mesh", "steampunk_claw_jaw_driven.stl"),
        ):
            spec.add_mesh(
                name=mesh_name,
                file=os.path.join(exports_dir, stl_file),
                scale=[0.001, 0.001, 0.001],
            )

        # Steampunk palette
        bronze = [0.48, 0.30, 0.16, 1.0]
        brass = [0.78, 0.60, 0.22, 1.0]
        copper = [0.72, 0.38, 0.20, 1.0]
        gunmetal = [0.22, 0.23, 0.25, 1.0]
        optic = [0.18, 0.72, 0.88, 1.0]
        crimson = [0.80, 0.16, 0.22, 1.0]

        # Main spider body (CAD mesh origin at z=0, belly at -0.026 m, straight shins touch z=0)
        body = world.add_body(name="spider_body", pos=[0.0, 0.0, 0.095])
        body.add_freejoint(name="root")
        body.add_geom(
            name="carapace",
            type=mujoco.mjtGeom.mjGEOM_MESH,
            meshname="spider_body_mesh",
            mass=0.85,
            rgba=bronze,
        )
        body.add_geom(
            name="rear_plate",
            type=mujoco.mjtGeom.mjGEOM_MESH,
            meshname="rear_plate_mesh",
            mass=0.04,
            rgba=copper,
        )
        body.add_geom(
            name="belly_cover",
            type=mujoco.mjtGeom.mjGEOM_MESH,
            meshname="belly_cover_mesh",
            mass=0.02,
            rgba=copper,
        )
        body.add_geom(
            name="batt_cover_left",
            type=mujoco.mjtGeom.mjGEOM_MESH,
            meshname="batt_cover_mesh",
            mass=0.02,
            rgba=copper,
        )
        body.add_geom(
            name="batt_cover_right",
            type=mujoco.mjtGeom.mjGEOM_MESH,
            meshname="batt_cover_mesh",
            pos=[0.0, -0.125, 0.0],
            mass=0.02,
            rgba=copper,
        )
        # Front US-100 ultrasonic goggle eyes + raycast site
        for ey in (-0.013, 0.013):
            body.add_geom(
                name=f"us100_eye_{ey:+.3f}",
                type=mujoco.mjtGeom.mjGEOM_CYLINDER,
                pos=[0.090, ey, -0.015],
                euler=[0, math.pi / 2, 0],
                size=[0.008, 0.004, 0.0],
                mass=0.01,
                rgba=brass,
            )
        body.add_site(name="us100_site", pos=[0.096, 0.0, -0.015], size=[0.003, 0.003, 0.003])

        # 4x 3-DOF Spider Legs (monolithic body corner cavities + H3 brackets + CAD shins)
        leg_defs = (
            ("fl", 0.067, 0.070, math.radians(55)),
            ("fr", 0.067, -0.070, math.radians(-55)),
            ("rl", -0.078, 0.068, math.radians(125)),
            ("rr", -0.078, -0.068, math.radians(-125)),
        )
        for leg, hx, hy, yaw0 in leg_defs:
            coxa = body.add_body(
                name=f"{leg}_coxa",
                pos=[hx, hy, 0.022],
                euler=[0, 0, yaw0],
            )
            coxa.add_joint(
                name=f"{leg}_hip_yaw",
                type=mujoco.mjtJoint.mjJNT_HINGE,
                axis=[0, 0, 1],
                range=[-0.8, 0.8],
            )
            coxa.add_geom(
                name=f"{leg}_coxa_servo",
                type=mujoco.mjtGeom.mjGEOM_BOX,
                pos=[-0.00987, 0, 0],
                size=[0.0199, 0.010, 0.020],
                mass=SERVO_MASS,
                rgba=gunmetal,
            )
            # Thin 2 mm H3 Bracket 1 top/bottom bars + front bridge
            for sz in (-0.026, 0.026):
                coxa.add_geom(
                    name=f"{leg}_coxa_br_{sz:+.3f}",
                    type=mujoco.mjtGeom.mjGEOM_BOX,
                    pos=[0.014, 0, sz],
                    size=[0.022, 0.011, 0.0012],
                    mass=0.006,
                    rgba=brass,
                )
            coxa.add_geom(
                name=f"{leg}_coxa_br_end",
                type=mujoco.mjtGeom.mjGEOM_BOX,
                pos=[0.035, 0, 0],
                size=[0.0012, 0.011, 0.027],
                mass=0.006,
                rgba=brass,
            )

            femur = coxa.add_body(name=f"{leg}_femur", pos=[0.036, 0, 0])
            femur.add_joint(
                name=f"{leg}_hip_pitch",
                type=mujoco.mjtJoint.mjJNT_HINGE,
                axis=[0, 1, 0],
                range=[-1.4, 1.4],
            )
            femur.add_geom(
                name=f"{leg}_femur_servo",
                type=mujoco.mjtGeom.mjGEOM_BOX,
                pos=[0.00987, 0, 0],
                size=[0.0199, 0.020, 0.010],
                mass=SERVO_MASS,
                rgba=gunmetal,
            )
            # Thin 2 mm H3 Bracket 2 side arms bridging femur to knee_pitch
            for sy in (-0.023, 0.023):
                femur.add_geom(
                    name=f"{leg}_femur_br_{sy:+.3f}",
                    type=mujoco.mjtGeom.mjGEOM_BOX,
                    pos=[0.046, sy, 0],
                    size=[0.026, 0.0012, 0.011],
                    mass=0.010,
                    rgba=brass,
                )

            tibia = femur.add_body(name=f"{leg}_tibia", pos=[0.068, 0, 0])
            tibia.add_joint(
                name=f"{leg}_knee_pitch",
                type=mujoco.mjtJoint.mjJNT_HINGE,
                axis=[0, 1, 0],
                range=[-0.4, 2.2],
            )
            # 3rd leg servo (LDX-218 knee_pitch servo) seated inside the CAD shin U-clevis
            tibia.add_geom(
                name=f"{leg}_knee_servo",
                type=mujoco.mjtGeom.mjGEOM_BOX,
                pos=[0.00987, 0, 0],
                size=[0.0199, 0.020, 0.010],
                mass=SERVO_MASS,
                rgba=gunmetal,
            )
            tibia.add_geom(
                name=f"{leg}_tibia_geom",
                type=mujoco.mjtGeom.mjGEOM_MESH,
                meshname="shin_mesh",
                pos=[0.030, 0, 0],
                mass=0.045,
                rgba=copper,
            )
            tibia.add_geom(
                name=f"{leg}_foot",
                type=mujoco.mjtGeom.mjGEOM_SPHERE,
                pos=[0.046, 0, -0.105],
                size=[0.010, 0, 0],
                mass=0.015,
                rgba=gunmetal,
                contype=1,
                conaffinity=1,
            )

        # Front Grabber Arm (arm_yaw wrapped in nose cavity at x=0.106, z=0.022)
        arm_base = body.add_body(name="arm_base", pos=[0.106, 0.0, 0.022])
        arm_base.add_joint(
            name="arm_yaw", type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, 1], range=[-1.2, 1.2]
        )
        arm_base.add_geom(
            name="arm_base_g", type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0.018, 0, 0], size=[0.018, 0.012, 0.026], mass=SERVO_MASS, rgba=brass
        )
        upper_arm = arm_base.add_body(name="upper_arm", pos=[0.036, 0, 0])
        upper_arm.add_joint(
            name="arm_shoulder", type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 1, 0], range=[-1.4, 1.4]
        )
        upper_arm.add_geom(
            name="upper_arm_g",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            pos=[0.018, 0, 0],
            size=[0.020, 0.020, 0.012],
            mass=SERVO_MASS + 0.02,
            rgba=gunmetal,
        )
        forearm = upper_arm.add_body(name="forearm", pos=[0.0355, 0, 0])
        forearm.add_joint(
            name="arm_elbow", type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 1, 0], range=[-1.5, 1.5]
        )
        forearm.add_geom(
            name="forearm_g",
            type=mujoco.mjtGeom.mjGEOM_MESH,
            meshname="claw_base_mesh",
            mass=0.04,
            rgba=bronze,
        )
        forearm.add_geom(
            name="claw_palm_pad",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            pos=[0.050, 0.0, 0.007],
            size=[0.003, 0.010, 0.014],
            mass=0.003,
            rgba=gunmetal,
            priority=1,
            friction=[4.0, 0.20, 0.10],
            solref=[0.003, 1.0],
            solimp=[0.98, 0.995, 0.0005, 0.5, 2.0],
            contype=1,
            conaffinity=1,
        )
        for side_name, fy, fz, mesh_n, eul in (
            ("left", 0.0105, 0.0045, "claw_jaw_drive_mesh", [0.0, 0.0, 0.0]),
            ("right", -0.0105, 0.0105, "claw_jaw_driven_mesh", [math.pi, 0.0, 0.0]),
        ):
            finger = forearm.add_body(name=f"claw_{side_name}", pos=[0.034, fy, fz], euler=eul)
            finger.add_joint(
                name=f"claw_{side_name}",
                type=mujoco.mjtJoint.mjJNT_HINGE,
                axis=[0, 0, 1],
                range=[-0.35, 0.75],
            )
            # Visual STL jaw mesh (contype=0 so convex hull doesn't push objects out)
            finger.add_geom(
                name=f"claw_{side_name}_g",
                type=mujoco.mjtGeom.mjGEOM_MESH,
                meshname=mesh_n,
                mass=0.012,
                rgba=brass,
            )
            # High-friction stiff rubberized inner grip pad + front hook tip (prevents V-ejection)
            finger.add_geom(
                name=f"claw_{side_name}_pad",
                type=mujoco.mjtGeom.mjGEOM_BOX,
                pos=[0.034, -0.003, 0.003],
                size=[0.018, 0.003, 0.014],
                mass=0.004,
                rgba=gunmetal,
                priority=1,
                friction=[4.0, 0.15, 0.08],
                solref=[0.003, 1.0],
                solimp=[0.98, 0.995, 0.0005, 0.5, 2.0],
                contype=1,
                conaffinity=1,
            )
            finger.add_geom(
                name=f"claw_{side_name}_tip",
                type=mujoco.mjtGeom.mjGEOM_BOX,
                pos=[0.051, -0.007, 0.003],
                size=[0.004, 0.006, 0.014],
                mass=0.002,
                rgba=gunmetal,
                priority=1,
                friction=[4.0, 0.15, 0.08],
                solref=[0.003, 1.0],
                solimp=[0.98, 0.995, 0.0005, 0.5, 2.0],
                contype=1,
                conaffinity=1,
            )

        # Top Panning Twin-Optic Armored Turret (Pi AI Camera + TOFFUTURE XT-S1)
        turret_base = body.add_body(name="turret_base", pos=[0.058, 0.0, 0.0722])
        turret_base.add_joint(
            name="turret_pan", type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 0, 1], range=[-2.35, 2.35]
        )
        turret_base.add_geom(
            name="turret_horn",
            type=mujoco.mjtGeom.mjGEOM_CYLINDER,
            size=[0.010, 0.002, 0],
            mass=0.015,
            rgba=gunmetal,
        )
        turret_head = turret_base.add_body(name="turret_head", pos=[0.0, 0.0, 0.0])
        turret_head.add_joint(
            name="turret_tilt", type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, 1, 0], range=[-0.35, 0.35]
        )
        turret_head.add_geom(
            name="turret_front_g", type=mujoco.mjtGeom.mjGEOM_MESH, meshname="turret_front_mesh", mass=0.05, rgba=brass
        )
        turret_head.add_geom(
            name="turret_rear_g", type=mujoco.mjtGeom.mjGEOM_MESH, meshname="turret_rear_mesh", mass=0.02, rgba=brass
        )
        turret_head.add_geom(
            name="turret_lens",
            type=mujoco.mjtGeom.mjGEOM_CYLINDER,
            pos=[0.025, 0.0105, 0.017],
            euler=[0, math.pi / 2, 0],
            size=[0.0085, 0.004, 0],
            mass=0.01,
            rgba=optic,
        )
        turret_head.add_geom(
            name="xt_s1_box",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            pos=[0.0, -0.0125, 0.017],
            size=[0.022, 0.008, 0.0135],
            mass=0.009,
            rgba=crimson,
        )
        # Simulated Pi AI Camera (63 deg FOV) + XT-S1 laser ToF raycast site
        turret_head.add_camera(
            name="turret_cam",
            pos=[0.028, 0.0105, 0.017],
            euler=[0.0, -math.pi / 2.0, -math.pi / 2.0],
            fovy=52.0,
        )
        turret_head.add_site(name="xt_s1_site", pos=[0.025, -0.0125, 0.017], size=[0.003, 0.003, 0.003])

        # Grabbable target object on the floor (24 mm wide x 90 mm tall green block matching 21 mm claw span)
        target = world.add_body(name="target_cube", pos=[0.35, 0.0, 0.046])
        target.add_freejoint(name="target_free")
        target.add_geom(
            name="target_geom",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            size=[0.012, 0.012, 0.045],
            mass=0.030,
            rgba=[0.18, 0.78, 0.42, 1.0],
            friction=[2.5, 0.05, 0.02],
            contype=1,
            conaffinity=1,
        )

        # Training library objects & obstacles (parked off-arena until deployed via DeploySceneEvent)
        bottle = world.add_body(name="prop_bottle", pos=[-2.0, 0.0, 0.046])
        bottle.add_freejoint(name="prop_bottle_free")
        bottle.add_geom(
            name="prop_bottle_g",
            type=mujoco.mjtGeom.mjGEOM_CYLINDER,
            size=[0.012, 0.045, 0.0],
            mass=0.030,
            rgba=[0.88, 0.20, 0.20, 1.0],
            friction=[2.5, 0.05, 0.02],
            contype=1,
            conaffinity=1,
        )
        ball = world.add_body(name="prop_ball", pos=[-2.2, 0.0, 0.025])
        ball.add_freejoint(name="prop_ball_free")
        ball.add_geom(
            name="prop_ball_g",
            type=mujoco.mjtGeom.mjGEOM_SPHERE,
            size=[0.014, 0.0, 0.0],
            mass=0.025,
            rgba=[0.20, 0.55, 0.90, 1.0],
            friction=[2.5, 0.05, 0.02],
            contype=1,
            conaffinity=1,
        )
        crate = world.add_body(name="obs_crate", pos=[-2.4, 0.0, 0.045])
        crate.add_freejoint(name="obs_crate_free")
        crate.add_geom(
            name="obs_crate_g",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            size=[0.05, 0.05, 0.045],
            mass=0.35,
            rgba=[0.55, 0.40, 0.24, 1.0],
            contype=1,
            conaffinity=1,
        )
        wall = world.add_body(name="obs_wall", pos=[-2.6, 0.0, 0.060])
        wall.add_freejoint(name="obs_wall_free")
        wall.add_geom(
            name="obs_wall_g",
            type=mujoco.mjtGeom.mjGEOM_BOX,
            size=[0.03, 0.22, 0.060],
            mass=0.80,
            rgba=[0.35, 0.36, 0.38, 1.0],
            contype=1,
            conaffinity=1,
        )

        # Position actuators (1.67 N*m LDX-218/227 torque limit, crisp kp=75 for jump/stance)
        for jname in self._default_targets():
            act = spec.add_actuator(
                name=f"act_{jname}",
                target=jname,
                trntype=mujoco.mjtTrn.mjTRN_JOINT,
                dyntype=mujoco.mjtDyn.mjDYN_NONE,
                gaintype=mujoco.mjtGain.mjGAIN_FIXED,
                biastype=mujoco.mjtBias.mjBIAS_AFFINE,
            )
            act.gainprm[0] = 75.0
            act.biasprm[1] = -75.0
            act.biasprm[2] = -0.25
            act.forcerange = [-SERVO_MAX_TORQUE, SERVO_MAX_TORQUE]
            act.forcelimited = True

        return spec

    def _raycast_m(self, model: mujoco.MjModel, data: mujoco.MjData, site_name: str, min_m: float, max_m: float) -> float:
        sid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, site_name)
        if sid < 0:
            return -1.0
        pos = data.site_xpos[sid]
        dir_vec = data.site_xmat[sid].reshape(3, 3) @ np.array([1.0, 0.0, 0.0])
        geomid = np.array([-1], dtype=np.int32)
        dist = float(mujoco.mj_ray(model, data, pos, dir_vec, None, 1, -1, geomid))
        if dist < 0.0 or dist < min_m or dist > max_m:
            return -1.0
        return dist

    def _detect_target_in_turret_cam(self, model: mujoco.MjModel, data: mujoco.MjData) -> tuple[bool, float]:
        hid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "turret_head")
        tid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, self.active_target)
        if hid < 0 or tid < 0:
            return False, 0.0
        rel = data.xmat[hid].reshape(3, 3).T @ (data.xpos[tid] - data.xpos[hid])
        if rel[0] <= 0.05:
            return False, 0.0
        yaw_err = math.atan2(rel[1], rel[0])
        if abs(yaw_err) > 0.55:
            return False, 0.0
        cx = max(-1.0, min(1.0, -rel[1] / (rel[0] * 0.62)))
        return True, float(cx)

    def _apply_pose(self, model: mujoco.MjModel, data: mujoco.MjData) -> None:
        for jname, angle in self._default_targets().items():
            jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, jname)
            if jid >= 0:
                data.qpos[model.jnt_qposadr[jid]] = angle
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
        self._apply_pose(event.model, event.data)

    @messages.handler
    def on_hot_reload(self, event: messages.HotReloadEvent) -> None:
        if self in event.plugins:
            self.handle.reload()

    @messages.handler
    def on_spider_control(self, snapshot: user_messages.SpiderControl) -> None:
        if snapshot.action != self.action:
            self.action_start_time = None
            self.walk_start_time = None
        if snapshot.walking and not self.walking:
            self.walk_start_time = None
        self.walking = snapshot.walking
        self.action = snapshot.action
        self.step_freq = snapshot.step_freq
        self.stride_rad = snapshot.stride_rad
        self.lift_rad = snapshot.lift_rad
        self.arm_yaw = snapshot.arm_yaw
        self.arm_reach = snapshot.arm_reach
        self.claw_close = snapshot.claw_close
        self.turret_pan = snapshot.turret_pan
        self.turret_tilt = snapshot.turret_tilt
        self.leg_angles = snapshot.leg_angles

    scene_preset: str | None = None
    active_target: str = "target_cube"
    grab_start_time: float | None = None

    @messages.handler
    def on_deploy_scene(self, event: user_messages.DeploySceneEvent) -> None:
        self.scene_preset = event.preset
        self.active_target = event.target_body
        self.grab_start_time = None

    @messages.handler
    def on_reset(self, event: user_messages.ResetSpiderEvent) -> None:
        del event
        self.walk_start_time = None
        self.grab_start_time = None
        self.reset_requested = True

    @messages.handler
    def on_bake(self, event: user_messages.BakeEvent) -> None:
        del event
        if self.spec is None:
            return
        with open(SCENE_XML, "w", encoding="utf-8") as f:
            f.write(self.spec.to_xml())
        self.handle.dispatch(messages.LoadModelEvent(path=SCENE_XML))

    @messages.handler
    def on_pre_step(self, event: messages.PreStepEvent) -> None:
        model, data = event.model, event.data
        if self.reset_requested:
            self.reset_requested = False
            mujoco.mj_resetData(model, data)
            self._apply_pose(model, data)
            return

        if self.scene_preset is not None:
            preset = self.scene_preset
            self.scene_preset = None
            placements = {
                "Green Cube": {
                    "target_free": [0.35, 0.0, 0.046, 1, 0, 0, 0],
                    "prop_bottle_free": [-2.0, 0.0, 0.046, 1, 0, 0, 0],
                    "prop_ball_free": [-2.2, 0.0, 0.025, 1, 0, 0, 0],
                    "obs_crate_free": [-2.4, 0.0, 0.045, 1, 0, 0, 0],
                    "obs_wall_free": [-2.6, 0.0, 0.060, 1, 0, 0, 0],
                },
                "Red Cylinder": {
                    "target_free": [-2.0, 0.0, 0.046, 1, 0, 0, 0],
                    "prop_bottle_free": [0.35, 0.0, 0.046, 1, 0, 0, 0],
                    "prop_ball_free": [-2.2, 0.0, 0.025, 1, 0, 0, 0],
                    "obs_crate_free": [-2.4, 0.0, 0.045, 1, 0, 0, 0],
                    "obs_wall_free": [-2.6, 0.0, 0.060, 1, 0, 0, 0],
                },
                "Blue Ball": {
                    "target_free": [-2.0, 0.0, 0.046, 1, 0, 0, 0],
                    "prop_bottle_free": [-2.1, 0.0, 0.046, 1, 0, 0, 0],
                    "prop_ball_free": [0.35, 0.0, 0.025, 1, 0, 0, 0],
                    "obs_crate_free": [-2.4, 0.0, 0.045, 1, 0, 0, 0],
                    "obs_wall_free": [-2.6, 0.0, 0.060, 1, 0, 0, 0],
                },
                "Multi-Object": {
                    "target_free": [0.35, 0.0, 0.046, 1, 0, 0, 0],
                    "prop_bottle_free": [0.42, 0.16, 0.046, 1, 0, 0, 0],
                    "prop_ball_free": [0.38, -0.15, 0.025, 1, 0, 0, 0],
                    "obs_crate_free": [-2.4, 0.0, 0.045, 1, 0, 0, 0],
                    "obs_wall_free": [-2.6, 0.0, 0.060, 1, 0, 0, 0],
                },
                "Obstacle Course": {
                    "target_free": [0.65, 0.0, 0.046, 1, 0, 0, 0],
                    "prop_bottle_free": [0.45, -0.22, 0.046, 1, 0, 0, 0],
                    "prop_ball_free": [0.55, 0.24, 0.025, 1, 0, 0, 0],
                    "obs_crate_free": [0.34, 0.14, 0.045, 1, 0, 0, 0],
                    "obs_wall_free": [0.45, -0.28, 0.060, 1, 0, 0, 0],
                },
            }.get(preset, {})
            for jname, qvals in placements.items():
                jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, jname)
                if jid >= 0:
                    adr = model.jnt_qposadr[jid]
                    data.qpos[adr : adr + 7] = qvals
                    vadr = model.jnt_dofadr[jid]
                    data.qvel[vadr : vadr + 6] = 0.0
            mujoco.mj_forward(model, data)

        targets = self._default_targets()
        if self.action_start_time is None:
            self.action_start_time = float(data.time)
        act_t = float(data.time) - self.action_start_time

        if self.action in ("Walk", "Walk Back", "Run", "Turn Left", "Turn Right") or self.walking:
            if self.walk_start_time is None:
                self.walk_start_time = float(data.time)
            freq = 2.6 if self.action == "Run" else self.step_freq
            stride = 0.42 if self.action == "Run" else self.stride_rad
            lift = 0.55 if self.action == "Run" else self.lift_rad
            phi = 2.0 * math.pi * freq * (float(data.time) - self.walk_start_time)

            swing_a = math.sin(phi)
            lift_a = max(0.0, math.cos(phi))
            lift_b = max(0.0, -math.cos(phi))

            # Pair A: fl, rr | Pair B: fr, rl
            if self.action == "Turn Left":
                l_dir, r_dir = -1.0, 1.0
            elif self.action == "Turn Right":
                l_dir, r_dir = 1.0, -1.0
            elif self.action == "Walk Back":
                l_dir, r_dir = 1.0, 1.0
            else:
                l_dir, r_dir = -1.0, -1.0

            targets["fl_hip_yaw"] = l_dir * stride * swing_a
            targets["fl_hip_pitch"] = -0.35 - lift * lift_a
            targets["fl_knee_pitch"] = 1.15 - 0.35 * lift * lift_a

            targets["rr_hip_yaw"] = -r_dir * stride * swing_a
            targets["rr_hip_pitch"] = -0.35 - lift * lift_a
            targets["rr_knee_pitch"] = 1.15 - 0.35 * lift * lift_a

            targets["fr_hip_yaw"] = r_dir * stride * swing_a
            targets["fr_hip_pitch"] = -0.35 - lift * lift_b
            targets["fr_knee_pitch"] = 1.15 - 0.35 * lift * lift_b

            targets["rl_hip_yaw"] = -l_dir * stride * swing_a
            targets["rl_hip_pitch"] = -0.35 - lift * lift_b
            targets["rl_knee_pitch"] = 1.15 - 0.35 * lift * lift_b
        elif self.action == "Stand":
            for leg in ("fl", "fr", "rl", "rr"):
                targets[f"{leg}_hip_pitch"] = -0.35
                targets[f"{leg}_knee_pitch"] = 1.15
        elif self.action == "Jump":
            # Physics jump tuned for 1.67 N*m LDX-218 servos: crouch -> full push-off -> mid-air tuck -> land
            cycle = act_t % 1.45
            if cycle < 0.40:
                hp, kp = -0.55, 1.45
            elif cycle < 0.72:
                hp, kp = 0.85, -0.15
            elif cycle < 0.95:
                hp, kp = -0.55, 1.45
            else:
                hp, kp = -0.35, 1.15
            for leg in ("fl", "fr", "rl", "rr"):
                targets[f"{leg}_hip_pitch"] = hp
                targets[f"{leg}_knee_pitch"] = kp
        elif self.action == "Wave":
            for leg in ("fr", "rl", "rr"):
                targets[f"{leg}_hip_pitch"] = -0.35
                targets[f"{leg}_knee_pitch"] = 1.15
            targets["fl_hip_yaw"] = 0.45 * math.sin(6.0 * act_t)
            targets["fl_hip_pitch"] = -1.05
            targets["fl_knee_pitch"] = 0.25
        elif self.action == "Auto Grab":
            detected, cx = self._detect_target_in_turret_cam(model, data)
            b_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "spider_body")
            t_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, self.active_target)
            dist_xy = float(np.linalg.norm(data.xpos[t_id][:2] - data.xpos[b_id][:2]))
            for leg in ("fl", "fr", "rl", "rr"):
                targets[f"{leg}_hip_pitch"] = -0.35
                targets[f"{leg}_knee_pitch"] = 1.15
            if not detected:
                self.turret_pan = 1.2 * math.sin(1.4 * act_t)
            else:
                self.turret_pan = max(-1.8, min(1.8, self.turret_pan - 0.08 * cx))
                if dist_xy > 0.244 and self.grab_start_time is None:
                    phi = 2.0 * math.pi * self.step_freq * act_t
                    swing_a = math.sin(phi)
                    lift_a = max(0.0, math.cos(phi))
                    lift_b = max(0.0, -math.cos(phi))
                    steer = max(-0.5, min(0.5, self.turret_pan))
                    l_dir = -1.0 - steer
                    r_dir = -1.0 + steer
                    targets["fl_hip_yaw"] = l_dir * self.stride_rad * swing_a
                    targets["fl_hip_pitch"] = -0.35 - self.lift_rad * lift_a
                    targets["fl_knee_pitch"] = 1.15 - 0.35 * self.lift_rad * lift_a
                    targets["rr_hip_yaw"] = -r_dir * self.stride_rad * swing_a
                    targets["rr_hip_pitch"] = -0.35 - self.lift_rad * lift_a
                    targets["rr_knee_pitch"] = 1.15 - 0.35 * self.lift_rad * lift_a
                    targets["fr_hip_yaw"] = r_dir * self.stride_rad * swing_a
                    targets["fr_hip_pitch"] = -0.35 - self.lift_rad * lift_b
                    targets["fr_knee_pitch"] = 1.15 - 0.35 * self.lift_rad * lift_b
                    targets["rl_hip_yaw"] = -l_dir * self.stride_rad * swing_a
                    targets["rl_hip_pitch"] = -0.35 - self.lift_rad * lift_b
                    targets["rl_knee_pitch"] = 1.15 - 0.35 * self.lift_rad * lift_b
        else:
            for li, leg in enumerate(("fl", "fr", "rl", "rr")):
                targets[f"{leg}_hip_yaw"] = self.leg_angles[li * 3 + 0]
                targets[f"{leg}_hip_pitch"] = self.leg_angles[li * 3 + 1]
                targets[f"{leg}_knee_pitch"] = self.leg_angles[li * 3 + 2]

        # Grabber arm & claw (-1.0 = high UP, 0.0 = level forward, +1.0 = DOWN to floor)
        if self.action == "Grab":
            for leg in ("fl", "fr", "rl", "rr"):
                targets[f"{leg}_hip_pitch"] = -0.35
                targets[f"{leg}_knee_pitch"] = 1.15
            targets["arm_yaw"] = 0.0
            targets["arm_shoulder"] = 0.40
            targets["arm_elbow"] = 0.10
            claw_ang = -0.15 if (act_t % 2.0) > 0.8 else 0.58
        elif self.action == "Auto Grab":
            detected, _ = self._detect_target_in_turret_cam(model, data)
            b_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "spider_body")
            t_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, self.active_target)
            dist_xy = float(np.linalg.norm(data.xpos[t_id][:2] - data.xpos[b_id][:2]))
            rel_t = data.xmat[b_id].reshape(3, 3).T @ (data.xpos[t_id] - data.xpos[b_id])
            aim_yaw = math.atan2(rel_t[1], max(0.05, rel_t[0] - 0.106))
            targets["arm_yaw"] = max(-1.0, min(1.0, aim_yaw))
            if (detected and dist_xy <= 0.244) or self.grab_start_time is not None:
                if self.grab_start_time is None:
                    self.grab_start_time = float(data.time)
                gt = float(data.time) - self.grab_start_time
                is_ball = self.active_target == "prop_ball"
                down_sh = 0.54 if is_ball else 0.40
                down_el = 0.18 if is_ball else 0.10
                if gt < 0.45:
                    # Lower wide-open claw around target
                    targets["arm_shoulder"] = down_sh
                    targets["arm_elbow"] = down_el
                    claw_ang = 0.58
                elif gt < 0.95:
                    # Squeeze grip pads firmly onto target
                    targets["arm_shoulder"] = down_sh
                    targets["arm_elbow"] = down_el
                    claw_ang = -0.24
                else:
                    # Lift grabbed object high into the air!
                    targets["arm_shoulder"] = -0.55
                    targets["arm_elbow"] = -0.15
                    claw_ang = -0.24
            else:
                # Hold arm raised & wide open while walking so it never knocks the target over!
                targets["arm_shoulder"] = -0.35
                targets["arm_elbow"] = -0.10
                claw_ang = 0.58
        else:
            targets["arm_yaw"] = self.arm_yaw
            targets["arm_shoulder"] = 0.85 * self.arm_reach
            targets["arm_elbow"] = 0.35 * self.arm_reach
            claw_ang = 0.02 if self.claw_close else 0.42
        targets["claw_left"] = claw_ang
        targets["claw_right"] = claw_ang

        # Camera turret
        targets["turret_pan"] = self.turret_pan
        targets["turret_tilt"] = self.turret_tilt

        for jname, angle in targets.items():
            aid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"act_{jname}")
            if aid >= 0:
                data.ctrl[aid] = angle

    @messages.handler
    def on_post_step(self, event: messages.PostStepEvent) -> None:
        model, data = event.model, event.data
        b_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "spider_body")
        t_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, self.active_target)
        dist = float(np.linalg.norm(data.xpos[t_id][:2] - data.xpos[b_id][:2]))
        max_tau = float(np.max(np.abs(data.actuator_force))) if model.nu > 0 else 0.0
        xt_s1_m = self._raycast_m(model, data, "xt_s1_site", 0.30, 30.0)
        us100_m = self._raycast_m(model, data, "us100_site", 0.02, 4.5)
        detected, cx = self._detect_target_in_turret_cam(model, data)
        if self.action == "Auto Grab":
            auto_state = "GRAB" if (detected and dist <= 0.25) else ("APPROACH" if detected else "SCAN")
        else:
            auto_state = self.action.upper()

        self.handle.send_to_viewer(
            user_messages.SpiderTelemetry(
                sim_time=float(data.time),
                pos_x=float(data.xpos[b_id][0]),
                body_height=float(data.xpos[b_id][2]),
                target_dist=dist,
                max_torque=max_tau,
                xt_s1_m=xt_s1_m,
                us100_m=us100_m,
                cam_detected=detected,
                cam_cx=cx,
                auto_state=auto_state,
            )
        )
