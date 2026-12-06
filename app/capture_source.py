"""Analog-capture-card frame source for the PC -> goggles H.264 tunnel.

Wraps a USB UVC capture dongle (the kind that digitizes an analog FPV
receiver's CVBS output -- e.g. an RX5808/RTC6715 module feeding a cheap
"EasyCap"-style grabber) behind the same `get_latest_frame()` / `stop()`
interface that `h264send.H264Sender` already expects from dxcam, so the
existing NVENC-encode -> vc8000d-decoder-tunnel pipeline (see
docs/PC-TO-GOGGLES.md) can be fed from an analog receiver instead of the
desktop.

This module only grabs frames from a local capture device. It does not
touch the goggles, ADB, or any vendor component; wiring it to the goggles
happens in capture_live.py via the existing N3Live/H264Sender code path.

Import is optional: callers should catch ImportError (OpenCV may not be
installed) exactly like h264send does for dxcam/PyAV.
"""
from __future__ import annotations

import platform
import threading
import time


def _backend():
    import cv2
    if platform.system() == "Windows":
        return cv2.CAP_DSHOW
    return cv2.CAP_ANY


def list_capture_devices(max_index: int = 10, probe_timeout: float = 0.5):
    """Best-effort enumeration: open each index, read one frame, close.

    Returns a list of {"index": int, "width": int, "height": int} for
    indices that produced a frame. Capture-card/webcam naming is not
    exposed by OpenCV's VideoCapture on most platforms, so this reports
    indices and resolutions only; pick the one that matches your
    dongle's known resolution (most analog grabbers report 720x480 or
    720x576).
    """
    import cv2
    found = []
    backend = _backend()
    for idx in range(max_index):
        cap = cv2.VideoCapture(idx, backend)
        try:
            if not cap.isOpened():
                continue
            t0 = time.time()
            ok, frame = False, None
            while time.time() - t0 < probe_timeout:
                ok, frame = cap.read()
                if ok and frame is not None:
                    break
            if ok and frame is not None:
                h, w = frame.shape[:2]
                found.append({"index": idx, "width": w, "height": h})
        finally:
            cap.release()
    return found


class CaptureCardSource:
    """Continuously reads a UVC capture device in a background thread.

    Mirrors dxcam's `get_latest_frame()` (returns the newest BGRA frame,
    or None if nothing new yet) and `start()`/`stop()`, so it drops in
    wherever h264send.H264Sender expects a dxcam-like camera object.
    """

    def __init__(self, device_index: int = 0, width: int | None = None,
                 height: int | None = None, fourcc: str | None = None):
        self.device_index = device_index
        self.request_width = width
        self.request_height = height
        self.fourcc = fourcc
        self._cap = None
        self._thread = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._frame = None
        self._frame_id = 0
        self._last_read_id = -1
        self.actual_width = 0
        self.actual_height = 0
        self.last_error = ""

    # -- dxcam-compatible surface -----------------------------------
    def start(self, target_fps: int = 60, video_mode: bool = True) -> None:
        import cv2
        backend = _backend()
        cap = cv2.VideoCapture(self.device_index, backend)
        if not cap.isOpened():
            self.last_error = ("Could not open capture device index %d"
                                % self.device_index)
            raise RuntimeError(self.last_error)
        if self.request_width:
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.request_width)
        if self.request_height:
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.request_height)
        if self.fourcc:
            cap.set(cv2.CAP_PROP_FOURCC,
                    cv2.VideoWriter_fourcc(*self.fourcc))
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # drop stale frames, not queue
        if target_fps:
            cap.set(cv2.CAP_PROP_FPS, target_fps)
        self._cap = cap
        self.actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def _loop(self) -> None:
        import cv2
        while not self._stop.is_set():
            ok, frame = self._cap.read()
            if not ok or frame is None:
                time.sleep(0.005)
                continue
            bgra = cv2.cvtColor(frame, cv2.COLOR_BGR2BGRA)
            with self._lock:
                self._frame = bgra
                self._frame_id += 1

    def get_latest_frame(self):
        with self._lock:
            if self._frame_id == self._last_read_id:
                return None
            self._last_read_id = self._frame_id
            return self._frame

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None
        if self._cap is not None:
            self._cap.release()
            self._cap = None
