"""Common servo datasheet dimensions and 3D-print tolerance presets (all units in mm)."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class HornSpec:
    """Parametric dimensions for a round multi-hole servo horn."""

    outer_diameter: float
    pcd: float            # Pitch circle diameter of mounting holes
    hole_count: int       # Evenly spaced holes around PCD
    hole_diameter: float  # Screw diameter (e.g., M2 or M2.5)
    thickness: float
    standoff_from_body: float  # Distance from servo body face to outer horn face


@dataclass(frozen=True)
class ServoSpec:
    """Parametric dimensions for a hobby or serial-bus robotics servo."""

    name: str
    body_length: float
    body_width: float
    body_height: float
    flange_length: float
    flange_thickness: float
    flange_z_from_bottom: float
    hole_spacing_x: float
    hole_spacing_y: float
    hole_diameter: float
    shaft_offset_from_center_x: float
    shaft_diameter: float
    shaft_height: float
    has_bottom_shaft: bool = False
    bottom_shaft_diameter: float = 0.0
    bottom_shaft_height: float = 0.0
    horn: HornSpec | None = None


@dataclass(frozen=True)
class PrintTolerances:
    """3D-printing clearance presets (in mm) for FDM printers."""

    fit_clearance: float = 0.25  # Clearance around servo body / pockets
    hole_clearance: float = 0.20  # Extra diameter for M2/M3 clearance holes
    wall_thickness: float = 2.4   # Default structural wall thickness


# Reference specs (verify against your physical servo with calipers before printing)
SG90 = ServoSpec(
    name="SG90",
    body_length=22.5,
    body_width=11.8,
    body_height=22.7,
    flange_length=32.2,
    flange_thickness=2.5,
    flange_z_from_bottom=15.9,
    hole_spacing_x=27.5,
    hole_spacing_y=0.0,
    hole_diameter=2.0,
    shaft_offset_from_center_x=5.35,
    shaft_diameter=4.8,
    shaft_height=4.0,
)

MG996R = ServoSpec(
    name="MG996R",
    body_length=40.7,
    body_width=19.7,
    body_height=42.9,
    flange_length=54.0,
    flange_thickness=2.5,
    flange_z_from_bottom=26.6,
    hole_spacing_x=49.5,
    hole_spacing_y=10.0,
    hole_diameter=4.0,
    shaft_offset_from_center_x=10.0,
    shaft_diameter=5.9,
    shaft_height=4.0,
)

STS3215 = ServoSpec(
    name="Feetech_STS3215",
    body_length=45.2,
    body_width=24.7,
    body_height=35.0,
    flange_length=45.2,
    flange_thickness=2.5,
    flange_z_from_bottom=25.0,
    hole_spacing_x=38.0,
    hole_spacing_y=16.0,
    hole_diameter=2.5,
    shaft_offset_from_center_x=11.0,
    shaft_diameter=5.9,
    shaft_height=4.0,
)

# Dual-shaft 39.78 x 20.04 x 40.00 mm body (51.40 mm total horn-to-horn span)
# Verified against RobotShop dimensional drawing + calipers.
LDX_HORN = HornSpec(
    outer_diameter=20.0,
    pcd=16.0,
    hole_count=8,
    hole_diameter=1.8,  # 1.8 + 0.20 hole_clearance = 2.00 mm printed hole (snug M2)
    thickness=2.0,
    standoff_from_body=5.7,  # (51.40 - 40.00) / 2
)

LDX218 = ServoSpec(
    name="LDX218",
    body_length=39.78,
    body_width=20.04,
    body_height=40.00,
    flange_length=39.78,
    flange_thickness=0.0,
    flange_z_from_bottom=20.0,
    hole_spacing_x=13.22,
    hole_spacing_y=14.00,
    hole_diameter=2.0,
    shaft_offset_from_center_x=9.87,
    shaft_diameter=6.0,
    shaft_height=5.7,
    has_bottom_shaft=True,
    bottom_shaft_diameter=6.0,
    bottom_shaft_height=5.7,
    horn=LDX_HORN,
)

# Mechanically identical to LDX218 (270-degree control range vs 180-degree)
LDX227 = replace(LDX218, name="LDX227")
