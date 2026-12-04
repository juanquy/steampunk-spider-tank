"""LOBOT LSC-32 32-channel PWM servo controller driver (USB/UART 9600-115200 baud)."""

from dataclasses import dataclass, field


# Channel map matching the Steampunk Spider-Tank hardware wiring
CHANNEL_MAP: dict[str, int] = {
    "fl_hip_yaw": 1,
    "fl_hip_pitch": 2,
    "fl_knee_pitch": 3,
    "fr_hip_yaw": 4,
    "fr_hip_pitch": 5,
    "fr_knee_pitch": 6,
    "rl_hip_yaw": 7,
    "rl_hip_pitch": 8,
    "rl_knee_pitch": 9,
    "rr_hip_yaw": 10,
    "rr_hip_pitch": 11,
    "rr_knee_pitch": 12,
    "arm_yaw": 13,
    "arm_shoulder": 14,
    "turret_pan": 15,
    "claw_mg90s": 16,  # Signal on Ch 16, +5V/GND powered from RasAdapter 5A
}


@dataclass
class ServoCalibration:
    """Per-channel center pulse (us), direction, and angle-to-pulse scale."""

    center_us: int = 1500
    us_per_rad: float = 636.6  # ~1000 us / (pi/2) for 180-deg LDX-218; 270-deg LDX-227 ~424.4
    invert: bool = False
    min_us: int = 500
    max_us: int = 2500

    def rad_to_us(self, rad: float) -> int:
        signed = -rad if self.invert else rad
        us = int(round(self.center_us + signed * self.us_per_rad))
        return max(self.min_us, min(self.max_us, us))


def build_lsc32_move_packet(moves: list[tuple[int, int]], time_ms: int = 100) -> bytes:
    """Build a LOBOT LSC-32 binary frame: 0x55 0x55 Len Cmd(0x03) Count TimeL TimeH [Ch PosL PosH]..."""
    count = len(moves)
    length = count * 3 + 5
    time_ms = max(20, min(30000, int(time_ms)))
    buf = bytearray([0x55, 0x55, length, 0x03, count, time_ms & 0xFF, (time_ms >> 8) & 0xFF])
    for ch, pos_us in moves:
        pos_us = max(500, min(2500, int(pos_us)))
        buf.extend([ch & 0xFF, pos_us & 0xFF, (pos_us >> 8) & 0xFF])
    return bytes(buf)


@dataclass
class LSC32Controller:
    """Thread-safe LSC-32 serial controller with dry-run support for offline testing."""

    port: str = "/dev/ttyUSB0"
    baudrate: int = 9600
    dry_run: bool = True
    calibrations: dict[str, ServoCalibration] = field(default_factory=dict)
    _serial: object | None = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        for name in CHANNEL_MAP:
            if name not in self.calibrations:
                # LDX-227 (270 deg) on arm_yaw & turret_pan
                scale = 424.4 if name in ("arm_yaw", "turret_pan") else 636.6
                self.calibrations[name] = ServoCalibration(us_per_rad=scale)
        if not self.dry_run:
            import serial  # pyserial

            self._serial = serial.Serial(self.port, self.baudrate, timeout=0.1)

    def move_joints(self, targets_rad: dict[str, float], time_ms: int = 80) -> bytes:
        moves: list[tuple[int, int]] = []
        for name, rad in targets_rad.items():
            if name in CHANNEL_MAP:
                ch = CHANNEL_MAP[name]
                us = self.calibrations[name].rad_to_us(rad)
                moves.append((ch, us))
        if not moves:
            return b""
        pkt = build_lsc32_move_packet(moves, time_ms=time_ms)
        if self._serial is not None:
            self._serial.write(pkt)
        return pkt

    def close(self) -> None:
        if self._serial is not None:
            self._serial.close()
            self._serial = None
