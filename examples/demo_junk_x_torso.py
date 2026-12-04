"""Build, export, and preview the unified Junk-X torso + head with sliding access plates."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from build123d import export_step, export_stl

from robots.junk_x_head import (
    make_junk_x_head,
    make_junk_x_head_backplate,
    make_pi_ai_camera_mockup,
)
from robots.junk_x_torso import (
    make_electronics_mockups,
    make_junk_x_electronics_sled,
    make_junk_x_torso,
    make_junk_x_torso_front_plate,
)
from servos.specs import PrintTolerances


def main() -> None:
    tol = PrintTolerances()
    torso = make_junk_x_torso(tol)
    sled = make_junk_x_electronics_sled(tol)
    front_plate = make_junk_x_torso_front_plate(tol)
    head = make_junk_x_head(tol).translate((0, 0, 78))
    head_back = make_junk_x_head_backplate(tol).translate((0, 0, 78))
    ai_cam = make_pi_ai_camera_mockup().translate((28, 22, 103))
    mockups = make_electronics_mockups()

    exports_dir = ROOT / "exports"
    exports_dir.mkdir(exist_ok=True)
    export_stl(torso, str(exports_dir / "junk_x_torso.stl"))
    export_step(torso, str(exports_dir / "junk_x_torso.step"))
    export_stl(sled, str(exports_dir / "junk_x_electronics_sled.stl"))
    export_stl(front_plate, str(exports_dir / "junk_x_torso_front_plate.stl"))
    export_stl(head, str(exports_dir / "junk_x_head.stl"))
    export_step(head, str(exports_dir / "junk_x_head.step"))
    export_stl(head_back, str(exports_dir / "junk_x_head_backplate.stl"))
    print("Exported unified Junk-X torso, electronics sled, front plate, head, and backplate.")

    try:
        from ocp_vscode import set_port, show

        set_port(3939)
        show(
            torso,
            sled,
            front_plate,
            head,
            head_back,
            ai_cam,
            mockups["pi5_ai_hat_stack"],
            mockups["lobot_lsc32"],
            mockups["urgenex_2s_pair"],
            mockups["neck_ldx227"],
            mockups["us100_sensor"],
            names=[
                "junk_x_torso",
                "junk_x_electronics_sled",
                "junk_x_torso_front_plate",
                "junk_x_head",
                "junk_x_head_backplate",
                "pi_ai_camera",
                "pi5_ai_hat_stack",
                "lobot_lsc32",
                "urgenex_2s_pair",
                "neck_ldx227",
                "us100_sensor",
            ],
            colors=[
                "slategray",
                "goldenrod",
                "slategray",
                "lightsteelblue",
                "lightsteelblue",
                "deepskyblue",
                "forestgreen",
                "royalblue",
                "darkorange",
                "dimgray",
                "mediumseagreen",
            ],
            alphas=[0.90, 0.95, 0.90, 0.90, 0.90, 0.90, 0.55, 0.55, 0.70, 0.65, 0.95],
        )
        print("Sent unified Junk-X assembly to live OCP CAD Viewer on port 3939.")
    except Exception as exc:
        print(f"Live viewer not connected ({exc}). Run: uv run python -m ocp_viewer")


if __name__ == "__main__":
    main()
