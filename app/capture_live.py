"""Analog-FPV-receiver -> goggles hardware tunnel.

Feeds the same vc8000d hardware-decoder tunnel that n3live.py (PC Stream)
uses, but with a USB UVC capture-card frame (an analog FPV receiver's CVBS
output digitized by a cheap grabber) instead of the desktop, as the source.

This still goes through the project's own session-only root shell / `.so`
injection path documented in docs/PC-TO-GOGGLES.md and docs/SAFETY.md -- it
is not a stock/official DJI feature, and nothing here changes that. See
README.md and docs/SAFETY.md before using it.

Usage (from app/, with a capture card plugged in):

    import capture_live
    cl = capture_live.CaptureLive(device_index=0, note=print)
    print(capture_live.list_capture_devices())   # find the right index
    cl.start(codec="h264", bitrate=20_000_000)
    ...
    cl.stop()
"""
from __future__ import annotations

from n3live import N3Live
from capture_source import CaptureCardSource, list_capture_devices  # noqa: F401


class CaptureLive(N3Live):
    def __init__(self, device_index: int = 0, width: int | None = None,
                 height: int | None = None, note=None):
        super().__init__(note=note)
        self.device_index = device_index
        self.capture_width = width
        self.capture_height = height

    def _make_source(self) -> CaptureCardSource:
        return CaptureCardSource(device_index=self.device_index,
                                 width=self.capture_width,
                                 height=self.capture_height)

    def start(self, codec="h264", bitrate=20_000_000, auto_display=None):
        # cursor overlay makes no sense for a non-desktop source; forced
        # off inside H264Sender.start() when source= is set, but keep the
        # settings dict consistent too.
        return super().start(codec=codec, bitrate=bitrate, cursor=False,
                             auto_display=auto_display,
                             source_factory=self._make_source)
