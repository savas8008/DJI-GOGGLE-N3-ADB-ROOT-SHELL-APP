# Analog FPV receiver -> goggles (via the PC Stream hardware tunnel)

Status: **untested on real hardware** in this repository. This document
describes how `capture_source.py` / `capture_live.py` plug an analog
receiver into the existing, working `docs/PC-TO-GOGGLES.md` pipeline. It
does not add a new path into the goggles -- it reuses the same root-shell +
`.so`-injection + `vc8000d` hardware tunnel that PC Stream already proves
works, with a USB capture-card frame instead of the desktop as input.

**This is not a stock/official DJI feature.** It requires the project's own
session-only root shell (the `dji_blackbox` RCE) and loading
`hook_overlay.so` / `n3h264live.so` into the running UI process. There is no
ADB command DJI ships that accepts an external video source. See
`docs/SAFETY.md` for exactly what this project does and does not touch
(`/vendor` + `/data/local/tmp` only, never `/system`).

## Why a capture card, not the CVBS signal directly

The hardware tunnel's input is an **H.264/H.265 Annex-B bitstream**, decoded
by the goggles' own `vc8000d` silicon. It cannot take raw analog video. An
analog receiver's CVBS output has to be digitized and encoded on the PC side
before it ever reaches the pipeline described in `PC-TO-GOGGLES.md`:

```
RX5808/RTC6715 (or any analog FPV receiver) --CVBS-->
  USB UVC capture card --BGR frames--> capture_source.CaptureCardSource
  --BGRA--> h264send.H264Sender (NVENC h264_nvenc/hevc_nvenc, yuv420p)
  --Annex-B over TCP--> OMX.dji.video_decoder.avc.vc8000d
  --tunnel--> OMX.dji.iv_renderer.yuv.extra_blending --> panel
```

Most cheap analog-capture dongles ("EasyCap"-style UTV007/STK1160/etc.)
enumerate as a standard UVC webcam on Windows, so OpenCV's
`cv2.VideoCapture(index, cv2.CAP_DSHOW)` opens them like any webcam. That is
the only assumption `capture_source.py` makes.

## What's implemented here

- `app/capture_source.py` -- `CaptureCardSource`: reads a UVC device in a
  background thread, exposes `get_latest_frame()` / `start()` / `stop()`
  matching dxcam's interface closely enough to drop into `H264Sender`.
  `list_capture_devices()` probes indices 0-9 and reports which produced a
  frame, plus their reported resolution (OpenCV does not expose friendly
  device names on most platforms -- match by resolution, or by unplugging
  everything else first).
- `app/h264send.py` -- `H264Sender.start()` now takes an optional `source=`
  argument. When set, it's used instead of `dxcam.create(...)`; the cursor
  overlay is force-disabled (there is no desktop cursor on a capture-card
  feed). Frames of any resolution are scaled to the target 1920x1080 by the
  existing PyAV `reformat()` call -- no separate letterboxing code was
  needed.
- `app/n3live.py` -- `N3Live.start()` now takes an optional
  `source_factory=` (a zero-arg callable returning a fresh source object
  each time the sender (re)starts). Everything else -- root-shell start,
  pushing `n3h264live.so`/`hook_overlay.so`, arming the hardware tunnel,
  display-mode switching, stop/restore -- is unchanged from PC Stream.
- `app/capture_live.py` -- `CaptureLive(N3Live)`: a thin convenience
  wrapper that just supplies `source_factory` from a `CaptureCardSource`.

## Using it

```python
# from the app/ directory
import capture_live

print(capture_live.list_capture_devices())
# -> [{"index": 0, "width": 720, "height": 480}, ...]
# Pick the index that matches your capture card (most analog grabbers
# report 720x480 NTSC or 720x576 PAL).

cl = capture_live.CaptureLive(device_index=0, note=print)
cl.start(codec="h264", bitrate=20_000_000)
# ... goggles should now show the capture card's feed through the
#     1080p60 hardware tunnel ...
cl.stop()  # always restores the stock UI
```

Needs `opencv-python` (`py -3.12 -m pip install opencv-python`) in addition
to the existing PC Stream dependencies (`dxcam`, `av`) -- `capture_source`
imports `cv2` lazily, same pattern `h264send` already uses for `dxcam`/`av`.

## What is NOT done / known gaps

- **Not tested against real hardware.** No capture card or analog receiver
  was available to validate this against the goggles in this repository.
  Treat every claim about device enumeration, color conversion and frame
  timing as a starting point to verify, not a proven result.
- **No deinterlacing.** Most analog-capture chips emit interlaced
  720x480/576 fields merged into one frame; depending on the chip this can
  show as combing on fast motion. A deinterlace pass (e.g. OpenCV's
  `cv2.VideoCapture` sometimes already blends fields; otherwise a
  bob/weave filter) may be needed and isn't implemented here.
- **No analog signal-loss handling.** If the receiver loses lock (channel
  change, out of range), most capture chips either repeat the last frame or
  output black/noise; `CaptureCardSource` passes whatever the chip gives it
  through unchanged.
- **Latency is unmeasured.** PC Stream's screen-capture path measures
  ~40-60 fps end-to-end; a USB capture card adds its own digitizing latency
  (commonly one to a few frames) on top of that, which is not accounted for
  anywhere in this code.
- Everything else in `docs/PC-TO-GOGGLES.md`'s "What is NOT done" and
  `docs/SAFETY.md`'s scope still applies unchanged: session-only root,
  `/vendor` + `/data/local/tmp` writes only, never `/system`, one-click
  stock-UI recovery.
