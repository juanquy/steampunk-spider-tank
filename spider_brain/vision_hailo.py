"""Pi AI Camera + Hailo-8 (26 TOPS AI HAT+) object detection interface."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Detection:
    """Normalized detection from Hailo-8 YOLOv8 (.hef) on Pi AI Camera frames."""

    label: str
    confidence: float
    cx: float      # Horizontal center in [-1.0 (left), +1.0 (right)]
    cy: float      # Vertical center in [-1.0 (top), +1.0 (bottom)]
    width: float   # Normalized box width [0..1]
    height: float  # Normalized box height [0..1]


class HailoVision:
    """Runs yolov8s.hef / yolov8m.hef on Pi 5 AI HAT+ (26 TOPS) with mock fallback."""

    def __init__(
        self,
        hef_path: str = "/usr/share/hailo-models/yolov8s_h8.hef",
        conf_threshold: float = 0.45,
        mock: bool = True,
    ) -> None:
        self.hef_path = hef_path
        self.conf_threshold = conf_threshold
        self.mock = mock
        self._mock_detections: list[Detection] = []

    def set_mock_detections(self, detections: list[Detection]) -> None:
        self._mock_detections = list(detections)

    def detect(self, target_label: str | None = None) -> list[Detection]:
        """Return detections above threshold, optionally filtered by target_label."""
        dets = self._mock_detections if self.mock else self._run_hailo_frame()
        return [
            d
            for d in dets
            if d.confidence >= self.conf_threshold and (target_label is None or d.label == target_label)
        ]

    def _run_hailo_frame(self) -> list[Detection]:
        # On Pi 5: connect picamera2 RGB stream -> hailo_platform / hailo-apps-infra YOLOv8 pipeline
        return []
