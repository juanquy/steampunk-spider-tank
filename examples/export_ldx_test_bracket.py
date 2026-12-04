"""Export a print-ready LDX-218 / LDX-227 U-bracket for fit-testing."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from build123d import export_step, export_stl

from parts.servo_bracket import make_servo_mockup, make_u_bracket
from servos.specs import LDX218, PrintTolerances


def main() -> None:
    spec = LDX218
    tol = PrintTolerances()

    servo = make_servo_mockup(spec)
    u_bracket = make_u_bracket(spec, tol)

    exports_dir = ROOT / "exports"
    exports_dir.mkdir(exist_ok=True)
    stl_path = exports_dir / f"{spec.name.lower()}_u_bracket.stl"
    step_path = exports_dir / f"{spec.name.lower()}_u_bracket.step"
    export_stl(u_bracket, str(stl_path))
    export_step(u_bracket, str(step_path))
    print(f"Exported STL:  {stl_path}")
    print(f"Exported STEP: {step_path}")

    try:
        from ocp_vscode import set_port, show

        set_port(3939)
        show(
            u_bracket,
            servo,
            names=["u_bracket", f"{spec.name}_mockup"],
            colors=["steelblue", "dimgray"],
            alphas=[1.0, 0.45],
        )
        print("Sent assembly to live OCP CAD Viewer on port 3939.")
    except Exception as exc:
        print(f"Live viewer not connected ({exc}). Run: uv run python -m ocp_viewer")


if __name__ == "__main__":
    main()
