"""Demo: build a parametric servo bracket, preview it live, and export for 3D printing."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from build123d import export_step, export_stl

from parts.servo_bracket import make_servo_bracket, make_servo_mockup
from servos.specs import MG996R, PrintTolerances


def main() -> None:
    spec = MG996R
    tol = PrintTolerances()

    servo = make_servo_mockup(spec)
    bracket = make_servo_bracket(spec, tol)

    # Export print-ready files
    exports_dir = ROOT / "exports"
    exports_dir.mkdir(exist_ok=True)
    stl_path = exports_dir / f"{spec.name.lower()}_bracket.stl"
    step_path = exports_dir / f"{spec.name.lower()}_bracket.step"
    export_stl(bracket, str(stl_path))
    export_step(bracket, str(step_path))
    print(f"Exported STL:  {stl_path}")
    print(f"Exported STEP: {step_path}")

    # Send to live OCP CAD Viewer if running (python -m ocp_viewer)
    try:
        from ocp_vscode import set_port, show

        set_port(3939)
        show(
            bracket,
            servo,
            names=["bracket", f"{spec.name}_mockup"],
            colors=["steelblue", "dimgray"],
            alphas=[1.0, 0.45],
        )
        print("Sent assembly to live OCP CAD Viewer on port 3939.")
    except Exception as exc:
        print(f"Live viewer not connected ({exc}). Run: uv run python -m ocp_viewer")


if __name__ == "__main__":
    main()
