# Changelog

## 1.1.0

Backport of the WebRTC live video support from
`OctoPrint-CrealityCloud-With-Video` 1.1.6 onto the 1.0.9 code base
(compatible with current OctoPrint releases, including OctoPrint 2.x on
Python 3.11).

### Added

- WebRTC live video streaming to the Creality Cloud app (`webrtc_manager.py`,
  `signaling_channel.py`, `media_handlers.py`).
- Bundled RTSP server (`rtsp-simple-server` for armv7l) and `ffmpeg` pipeline
  that publishes the OctoPi webcam stream on `rtsp://127.0.0.1:8554/ch0_0`.
- `token`, `pullclient` and `livestream` device properties used by the app to
  request, keep alive and close the live stream.
- Graceful fallback: if `av`/`aiortc` are not installed, the plugin keeps
  working as a cloud print/control plugin and only live video is disabled.

### Fixed / changed compared with With-Video 1.1.6

- `ffmpeg` publishes H.264 Constrained Baseline, 640x480, yuv420p at 10 fps
  with a 1 s keyframe interval (`-g 10`), over TCP. This is compatible with
  WebRTC/app playback and starts much faster than the previous 720p 4:2:2
  stream.
- Video is rotated 180 degrees (`hflip,vflip`) for cameras mounted upside
  down; see README to remove or change the rotation for other mounts.
- RTSP input in `aiortc`/PyAV uses TCP with a short probe/analyse delay,
  reducing stream startup time to roughly 1-2 seconds.
- Credentials and signaling tokens are masked in logs.
- `pullclient`/`token` are applied before `livestream` so the right peer is
  closed when the app stops viewing.
- `livestream=0` without a known peer closes all active peers.
- Removed garbled log strings and hard-coded camera URL; code cleanups.
