"""Sensor drivers: TOFFUTURE XT-S1 laser ToF (0.3-30m), US-100 ultrasonic (2-30cm), RasAdapter 5A."""

from dataclasses import dataclass


@dataclass
class SensorReading:
    """Fused range + system telemetry reading."""

    xt_s1_m: float | None = None   # Long-range turret laser ToF (0.30 - 30.0 m)
    us100_m: float | None = None   # Close-range under-claw ultrasonic (0.02 - 4.5 m)
    battery_v: float = 7.8

    @property
    def best_target_distance_m(self) -> float | None:
        """Use US-100 below 0.30 m (high precision) and XT-S1 at 0.30 m+."""
        if self.us100_m is not None and self.us100_m < 0.30:
            return self.us100_m
        if self.xt_s1_m is not None and self.xt_s1_m >= 0.30:
            return self.xt_s1_m
        return self.us100_m


class XTS1Rangefinder:
    """TOFFUTURE XT-S1 single-point 940nm laser ToF reader (UART / I2C, 50 Hz)."""

    def __init__(self, port: str = "/dev/ttyAMA0", baudrate: int = 115200, mock: bool = True) -> None:
        self.port = port
        self.baudrate = baudrate
        self.mock = mock
        self._mock_distance_m = 1.20
        self._serial = None
        if not mock:
            import serial

            self._serial = serial.Serial(port, baudrate, timeout=0.05)

    def set_mock_distance(self, dist_m: float) -> None:
        self._mock_distance_m = dist_m

    def read_distance_m(self) -> float | None:
        if self.mock or self._serial is None:
            return self._mock_distance_m if self._mock_distance_m >= 0.30 else None
        # Standard 9-byte TF/XT-S1 UART frame: 0x59 0x59 DistL DistH ... Checksum
        data = self._serial.read(18)
        for i in range(len(data) - 8):
            if data[i] == 0x59 and data[i + 1] == 0x59:
                frame = data[i : i + 9]
                if (sum(frame[:8]) & 0xFF) == frame[8]:
                    dist_cm = frame[2] + (frame[3] << 8)
                    return dist_cm / 100.0
        return None


class US100Ultrasonic:
    """US-100 ultrasonic sensor in UART mode (send 0x55 -> 2 bytes mm)."""

    def __init__(self, port: str = "/dev/ttyAMA2", baudrate: int = 9600, mock: bool = True) -> None:
        self.port = port
        self.baudrate = baudrate
        self.mock = mock
        self._mock_distance_m = 0.50
        self._serial = None
        if not mock:
            import serial

            self._serial = serial.Serial(port, baudrate, timeout=0.05)

    def set_mock_distance(self, dist_m: float) -> None:
        self._mock_distance_m = dist_m

    def read_distance_m(self) -> float | None:
        if self.mock or self._serial is None:
            return self._mock_distance_m
        self._serial.write(b"\x55")
        raw = self._serial.read(2)
        if len(raw) == 2:
            mm = (raw[0] << 8) + raw[1]
            return mm / 1000.0
        return None


class RasAdapterIO:
    """Hiwonder RasAdapter 5A V1.0 helper (buzzer feedback & RGB status)."""

    def __init__(self, mock: bool = True) -> None:
        self.mock = mock
        self.last_chirp: str | None = None

    def chirp(self, pattern: str = "ack") -> None:
        self.last_chirp = pattern
        if self.mock:
            return
        # On Pi 5: drive buzzer GPIO / I2C on RasAdapter 5A
