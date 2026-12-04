"""Build, export, and preview the lengthened Steampunk Spider-Tank (#3) in OCP CAD Viewer."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from build123d import Axis, Color, Compound, export_step, export_stl

from parts.steampunk_claw import make_claw_base, make_claw_jaw, make_claw_link
from robots.steampunk_spider import (
    make_spider_body,
    make_spider_camera_turret,
    make_spider_camera_turret_rear,
    make_spider_claw,
    make_spider_claw_parts,
    make_spider_electronics_sled,
    make_spider_hardware_mockups,
    make_spider_rear_plate,
    make_spider_shin,
    make_spider_side_battery_cover,
    make_spider_turret_belly_cover,
)
from servos.specs import PrintTolerances


def main() -> None:
    # Tuned for Creality K1C + PETG (0.4 mm factory nozzle)
    tol = PrintTolerances(fit_clearance=0.30, hole_clearance=0.25, wall_thickness=2.4)
    body = make_spider_body(tol)
    sled = make_spider_electronics_sled(tol)
    rear_plate = make_spider_rear_plate(tol)
    belly_cover = make_spider_turret_belly_cover(tol)
    batt_cover_l = make_spider_side_battery_cover(1, tol)
    batt_cover_r = make_spider_side_battery_cover(-1, tol)
    shin = make_spider_shin(tol)
    claw = make_spider_claw(tol)
    turret = make_spider_camera_turret(tol).translate((58.0, 0, 72.2))
    turret_rear = make_spider_camera_turret_rear(tol).translate((58.0, 0, 72.2))
    hw = make_spider_hardware_mockups()

    exports_dir = ROOT / "exports"
    exports_dir.mkdir(exist_ok=True)
    export_stl(body, str(exports_dir / "steampunk_spider_body.stl"))
    export_step(body, str(exports_dir / "steampunk_spider_body.step"))
    export_stl(sled, str(exports_dir / "steampunk_spider_sled.stl"))
    export_stl(rear_plate, str(exports_dir / "steampunk_spider_rear_plate.stl"))
    export_stl(belly_cover, str(exports_dir / "steampunk_spider_belly_cover.stl"))
    export_stl(batt_cover_l, str(exports_dir / "steampunk_spider_battery_cover_x2.stl"))
    export_stl(shin, str(exports_dir / "steampunk_spider_shin.stl"))
    export_stl(claw, str(exports_dir / "steampunk_spider_claw.stl"))
    export_stl(make_claw_base(tol), str(exports_dir / "steampunk_claw_base.stl"))
    export_stl(make_claw_jaw(True, tol), str(exports_dir / "steampunk_claw_jaw_drive.stl"))
    export_stl(make_claw_jaw(False, tol), str(exports_dir / "steampunk_claw_jaw_driven.stl"))
    export_stl(make_claw_link(tol), str(exports_dir / "steampunk_claw_link.stl"))
    export_stl(make_spider_camera_turret(tol), str(exports_dir / "steampunk_spider_turret.stl"))
    export_stl(make_spider_camera_turret_rear(tol), str(exports_dir / "steampunk_spider_turret_rear.stl"))
    print("Exported sleek 58mm Steampunk Spider body, sled, rear plate, belly cover, shin, claw, and turret.")

    try:
        from ocp_vscode import set_port, show

        set_port(3939)
        claw_parts = make_spider_claw_parts(tol)
        claw_colors = {
            "claw_base": "saddlebrown",
            "claw_jaw_drive": "darkgoldenrod",
            "claw_jaw_driven": "goldenrod",
            "claw_link_left": "peru",
            "claw_link_right": "peru",
            "claw_sg90_servo": "royalblue",
        }
        claw_children = []
        for pname, part in claw_parts.items():
            p = part.translate((177.5, 0, 22.0))
            p.label = pname
            p.color = Color(claw_colors[pname])
            claw_children.append(p)
        claw_group = Compound(label="claw_mechanism", children=claw_children)

        objs = [
            body,
            sled,
            rear_plate,
            belly_cover,
            batt_cover_l,
            batt_cover_r,
            turret,
            turret_rear,
            hw["ras_adapter"],
            hw["pi5_ai_hat"],
            hw["lobot_lsc32"],
            hw["us100"],
            hw["xt_s1"],
            hw["urgenex_2s"],
            hw["turret_servo"],
            *hw["arm_parts"][:-1],
            claw_group,
            *hw["legs"],
        ]
        names = [
            "spider_body",
            "electronics_sled",
            "rear_retention_plate",
            "turret_belly_cover",
            "battery_cover_left",
            "battery_cover_right",
            "camera_turret_front",
            "camera_turret_rear",
            "ras_adapter_5a",
            "pi5_ai_hat",
            "lobot_lsc32",
            "us100_sensor",
            "xt_s1_lidar",
            "urgenex_2s_inside",
            "turret_ldx227_hidden",
            "arm_yaw",
            "arm_yaw_bracket3",
            "arm_shoulder_bracket3",
            "arm_shoulder",
            "claw_mechanism",
            *[f"leg_part_{i}" for i in range(len(hw["legs"]))],
        ]
        # Each leg has 6 parts: hip_yaw_servo, Bracket1, hip_pitch_servo, Bracket2, knee_servo, shin
        leg_colors = ["dimgray", "gold", "dimgray", "gold", "dimgray", "peru"]
        colors = [
            "saddlebrown",
            "goldenrod",
            "sienna",
            "sienna",
            "sienna",
            "sienna",
            "darkgoldenrod",
            "darkgoldenrod",
            "teal",
            "forestgreen",
            "royalblue",
            "mediumseagreen",
            "crimson",
            "darkorange",
            "dimgray",
            "dimgray",
            "gold",
            "gold",
            "dimgray",
            "darkgoldenrod",
            *(leg_colors * 4),
        ]
        alphas = (
            [0.82, 0.90, 0.90, 0.90, 0.55, 0.55, 0.90, 0.85, 0.65]
            + [0.75, 0.95, 0.95, 0.95, 0.75, 0.95]
            + [0.85] * len(hw["legs"])
        )
        show(*objs, names=names, colors=colors, alphas=alphas)
        print("Sent updated Steampunk Spider-Tank to live OCP CAD Viewer on port 3939.")
    except Exception as exc:
        print(f"Live viewer not connected ({exc}). Run: uv run python -m ocp_viewer")


if __name__ == "__main__":
    main()
