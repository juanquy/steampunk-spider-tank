# 3D-Printed Robotics CAD Workspace

A parametric CAD and 3D-printing workspace for designing **open-source, servo-driven robots**—such as **MicroDuck-style bipedal robots**, **spiders (hexapods/quadrupeds)**, and **humanoids**—from real hardware datasheets to slicer-ready prints.

## What This Project Is For
- **Hardware-First Robot Design:** Encode exact servo, bearing, and fastener dimensions (e.g., `SG90`, `MG996R`, `Feetech STS3215`, Dynamixel) with configurable 3D-printing clearances (`PrintTolerances`) so brackets, horn adapters, and linkages fit right off the print bed.
- **Parametric Mechanical + Shell Modeling:** Use **`build123d`** (Python B-rep CAD) to build both precision kinematic joints/brackets and smooth, lofted outer shells (like MicroDuck's body, head, and beak) in one place without mesh boolean errors.
- **Live Interactive 3D Preview:** Push live updates to **`ocp-viewer`** in the browser (`http://127.0.0.1:3939`) to inspect clearances, hide outer shells, and verify assemblies before printing.
- **Slicer-Ready Exports:** Export clean **`.stl`** and **`.step`** files directly to `exports/` for OrcaSlicer, PrusaSlicer, Bambu Studio, or Cura.
- **Sim-to-Real Ready:** Compatible with **MuJoCo** / **Antigravity Robotics** workflows for testing kinematics, balance, and walking gaits alongside physical prototyping.

## Planned Hardware
- **Main Compute:** Raspberry Pi 5
- **AI Accelerator:** Raspberry Pi AI HAT+ (26 TOPS)
- **Vision:** Raspberry Pi AI Camera
- **Actuators:**
  - 15× **Hiwonder LDX-218** (dual-shaft digital PWM, 180°, 17 kg·cm @ 7.4V)
  - 4× **Lobot / Hiwonder LDX-227** (dual-shaft digital PWM, 270°, 17 kg·cm @ 7.4V)
- **Control & Power Boards:**
  - **LOBOT LSC-32 V1.x** — 32-channel PWM servo controller (`3.3V` TTL UART / Mini-USB, isolated `5–8.4V` servo power terminal)
  - **Hiwonder RasAdapter 5A V1.0** — Raspberry Pi 40-pin power & I/O HAT (`5V/5A` buck converter, I²C/GPIO sensor ports, buzzer/RGB/buttons)
- **Batteries:**
  - 2× **URGENEX 2000 mAh 7.4V (2S Li-ion, 14.8 Wh)** — `66.85 × 35.01 × ~19.0 mm` each (ideal for splitting Pi 5 power via `RasAdapter 5A` and servo power via `LSC-32`)

## Target Robot: "Junk-X" (Compact Sci-Fi 6-DOF Biped)
- **Form Factor:** MicroDuck/BD-1-inspired compact bipedal droid with a boxy industrial torso, rear 2S LiPo battery pack, binocular AI Camera head, and twin antennas.
- **DOF Allocation (15 active + 4 spares):**
  - **Legs (12× `LDX-218`, 6 DOF per leg):** `hip_yaw`, `hip_roll`, `hip_pitch`, `knee_pitch`, `ankle_pitch`, `ankle_roll` (`68 mm` thigh / `70 mm` shin in initial MuJoCo model).
  - **Neck & Head (3× `LDX-227`, 270°):** `neck_yaw`, `neck_pitch`, `head_roll`.
  - **Spares / Aux:** `3× LDX-218` + `1× LDX-227`.

## Directory Structure
```text
Robotics/
├── servos/          # Servo & horn datasheet specs & FDM print tolerances (specs.py)
├── parts/           # Parametric H3 brackets (h3_brackets.py) & geared claw (steampunk_claw.py)
├── robots/          # Steampunk Spider-Tank (#3) CAD assembly (steampunk_spider.py)
├── sim_spider/      # MuJoCo Studio live simulation (12-DOF legs, arm/claw, turret, 9 actions)
├── spider_brain/    # Pi 5 + Hailo-8 AI HAT+ autonomy, voice commands, XT-S1/US-100 & LSC-32 drivers
├── examples/        # Export & preview scripts (demo_steampunk_spider.py)
├── exports/         # Creality K1C PETG-ready .stl and .step files
├── Social_Media/    # Screenshots for LinkedIn / build log
├── pyproject.toml   # uv project & dependencies (build123d, ocp-viewer, ocp-vscode, mujoco)
└── README.md        # Project overview and usage guide
```

## Steampunk Spider-Tank (#3) — Hardware & Wiring Summary
- **Compute & AI:** `Raspberry Pi 5` + `Pi AI HAT+ (26 TOPS Hailo-8)` + `Pi AI Camera` (inside panning Twin-Optic Turret).
- **Power & GPIO Stack:** `DSLRKIT 40-pin GPIO FFC Stacking Extender` connects `Pi 5` → `Hiwonder RasAdapter 5A V1.0` (`5V/5A` buck) on the 3-tier `electronics_sled`, powered by `2× URGENEX 2000 mAh 7.4V 2S` packs in quick-swap side bays behind a `19.5 × 13.0 mm` **Master Rocker Switch** + `Ø6.5 mm` Pi 5 shutdown button on `rear_retention_plate`.
- **Actuators (`17` active):**
  - **4× Legs (`12× LDX-218`):** Mounted in monolithic 4-top / 3-bottom (`13.22 × 14.00 mm` M2) corner cavities with stamped aluminum `H3` brackets and curved S-shins.
  - **Grabber Arm & Claw (`1× LDX-227` + `1× LDX-218` + `1× MG90S`):** `arm_yaw` wrapped in front nose cavity; `MG90S` claw signal on **`LSC-32` Ch 16** with **`+5V`/`GND` on `RasAdapter 5A`**.
  - **Twin-Optic Turret (`1× LDX-227`):** Pans **Pi AI Camera** + **`TOFFUTURE XT-S1`** (`0.3–30 m` laser ToF).
- **Sensors & Control:** `LOBOT LSC-32` connected via USB (`/dev/ttyUSB0`, `9600` baud); `XT-S1` (`UART`/`I²C`) on turret; `US-100` (`2–30 cm`) on front chin under claw.

## Quick Start (Antigravity / Local)
1. **Start the live 3D CAD viewer** (`http://127.0.0.1:3939/viewer`) and export K1C PETG STLs:
   ```bash
   uv run python -m ocp_viewer --port 3939
   uv run python examples/demo_steampunk_spider.py
   ```
2. **Run MuJoCo Studio** (`http://127.0.0.1:8081`) with `sim_spider/`:
   Use `studiod.py --workspace_dir=sim_spider` for live 12-DOF leg controls, arm/claw, turret, and 9 action presets (`Idle`, `Stand`, `Walk`, `Run`, `Turn Left`, `Turn Right`, `Jump`, `Wave`, `Grab`).
3. **Run `spider_brain/` autonomy smoke test:**
   ```bash
   uv run python -c "from spider_brain.autonomy import SpiderAutonomy; print(SpiderAutonomy().step())"
   ```

## Typical Workflow
1. Identify your servos, bearings, and fasteners (e.g., model numbers or caliper measurements).
2. Add or select the component spec in `servos/specs.py`.
3. Design/iterate on brackets, linkages, and shells in `parts/` and `robots/` while inspecting live in `ocp-viewer`.
4. Export `.stl`/`.step` files to `exports/` and slice for your 3D printer.
