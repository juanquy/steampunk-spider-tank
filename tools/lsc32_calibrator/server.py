"""Local web server for the LOBOT LSC-32 Visual Wiring & Servo Centering Tool.

Run:
    uv run python tools/lsc32_calibrator/server.py
Open:
    http://127.0.0.1:8090
"""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
import threading

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from serial.tools import list_ports

from spider_brain.lsc32 import CHANNEL_MAP, LSC32Controller, build_lsc32_move_packet

STATIC_DIR = Path(__file__).resolve().parent
CALIBRATION_PATH = ROOT / "spider_brain" / "calibration.json"

STATE_LOCK = threading.Lock()
CONTROLLER = LSC32Controller(dry_run=True)
CURRENT_PORT = "DRY-RUN"


def _load_calibration() -> dict[str, dict]:
    if CALIBRATION_PATH.exists():
        return json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
    return {
        name: {"channel": ch, "trim_us": 0, "invert": False}
        for name, ch in CHANNEL_MAP.items()
    }


def _save_calibration(data: dict[str, dict]) -> None:
    CALIBRATION_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


class CalibratorHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def _send_json(self, payload: dict, status: int = 200) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(body.decode("utf-8"))

    def do_GET(self) -> None:
        if self.path == "/api/ports":
            ports = [
                {"device": p.device, "description": p.description}
                for p in list_ports.comports()
            ]
            self._send_json({"ports": ports, "current": CURRENT_PORT, "dry_run": CONTROLLER.dry_run})
            return
        if self.path == "/api/calibration":
            self._send_json({"calibration": _load_calibration(), "channels": CHANNEL_MAP})
            return
        super().do_GET()

    def do_POST(self) -> None:
        global CONTROLLER, CURRENT_PORT
        try:
            data = self._read_json()
            if self.path == "/api/connect":
                port = str(data.get("port", "DRY-RUN"))
                baud = int(data.get("baudrate", 9600))
                with STATE_LOCK:
                    CONTROLLER.close()
                    if port == "DRY-RUN":
                        CONTROLLER = LSC32Controller(dry_run=True)
                        CURRENT_PORT = "DRY-RUN"
                    else:
                        CONTROLLER = LSC32Controller(port=port, baudrate=baud, dry_run=False)
                        CURRENT_PORT = port
                self._send_json({"ok": True, "port": CURRENT_PORT, "dry_run": CONTROLLER.dry_run})
                return

            if self.path == "/api/move":
                moves = [(int(m["ch"]), int(m["us"])) for m in data.get("moves", [])]
                time_ms = int(data.get("time_ms", 250))
                pkt = build_lsc32_move_packet(moves, time_ms=time_ms)
                with STATE_LOCK:
                    if CONTROLLER._serial is not None:
                        CONTROLLER._serial.write(pkt)
                self._send_json({"ok": True, "hex": pkt.hex(" "), "dry_run": CONTROLLER.dry_run})
                return

            if self.path == "/api/save_calibration":
                cal = data.get("calibration", {})
                _save_calibration(cal)
                self._send_json({"ok": True, "path": str(CALIBRATION_PATH)})
                return

            self._send_json({"ok": False, "error": "Unknown endpoint"}, status=404)
        except Exception as exc:
            self._send_json({"ok": False, "error": str(exc)}, status=500)


def main() -> None:
    port = int(os.environ.get("LSC32_PORT", "8090"))
    server = ThreadingHTTPServer(("127.0.0.1", port), CalibratorHandler)
    print(f"LSC-32 Calibrator running at http://127.0.0.1:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        CONTROLLER.close()


if __name__ == "__main__":
    main()
