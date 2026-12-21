# OctoPrint-Crealitycloud (with WebRTC live video)

![main.png](https://cdn.nlark.com/yuque/0/2022/png/22795356/1642471464755-f2818b50-20a2-4b88-8dcd-ac3a56c80654.png#clientId=u473873a0-7629-4&crop=0&crop=0&crop=1&crop=1&from=drop&id=ub6c0b987&margin=%5Bobject%20Object%5D&name=main.png&originHeight=631&originWidth=700&originalType=binary&ratio=1&rotation=0&showTitle=false&size=443430&status=done&style=none&taskId=u403a724d-b949-42c7-90ae-1a1b334eeb7&title=)

Creality Cloud plugin for OctoPrint: connect OctoPrint to Creality Cloud and
control/print from the Creality Cloud app. This version also restores **live
camera video (WebRTC)** in the app.

## Relationship with upstream

This repository is a fork of
[crealitycloud/OctoPrint-Crealitycloud](https://github.com/crealitycloud/OctoPrint-Crealitycloud)
(branch master, base 1.0.9 plus the OctoPrint 2.x fixes). All live-video work
is kept as one commit on top of upstream so it is easy to review, rebase or
propose upstream as a pull request. To update from upstream:

`ash
git remote add upstream https://github.com/crealitycloud/OctoPrint-Crealitycloud.git
git fetch upstream
git rebase upstream/master
`

## Live video (WebRTC)

This fork is based on `crealitycloud/OctoPrint-Crealitycloud` 1.0.9 and ports
the live-video functionality from
`OctoPrint-CrealityCloud-With-Video` 1.1.6, keeping compatibility with current
OctoPrint versions (tested on OctoPrint 2.0.3 / Python 3.11 on Raspberry Pi OS
Bookworm).

How it works:

1. The plugin runs the bundled `rtsp-simple-server` (armv7l binary).
2. `ffmpeg` reads the OctoPi webcam MJPEG stream
   (`http://127.0.0.1/webcam/?action=stream`) and publishes an H.264
   Constrained Baseline 640x480 10 fps stream on `rtsp://127.0.0.1:8554/ch0_0`
   with a 1 s keyframe interval.
3. The plugin opens that RTSP stream with PyAV/aiortc and sends it to the app
   over WebRTC when the app requests `livestream=1`.

The ffmpeg command is defined in
`octoprint_crealitycloud/bin/Linux32_armv7l/rtsp-simple-server.yml` under
`paths.ch0_0.runOnInit`. It applies `hflip,vflip` (180 degree rotation)
because the reference camera is mounted upside down. If your camera image is
already upright, remove `,hflip,vflip` from the `-vf scale=640:480,hflip,vflip`
filter; use only `hflip` or `vflip` for other mountings, then restart
OctoPrint.

### Requirements on the Raspberry Pi

- OctoPrint (OctoPi or Raspberry Pi OS + OctoPrint), Python 3.11 for the
  reference setup.
- `ffmpeg` with `libx264` at `/usr/bin/ffmpeg`.
- A webcam stream reachable at `http://127.0.0.1/webcam/?action=stream`
  (OctoPi / camera-streamer).
- Python packages `websocket-client` (installed with the plugin) and
  `av` 10.x + `aiortc` 1.4.x for video.

`websocket-client` is declared in the package dependencies and is installed
automatically by OctoPrint's plugin manager. `av` and `aiortc` are optional
dependencies (`pip install .[video]`). On Raspberry Pi OS Bookworm armv7l it is
usually much faster and more reliable to use the Debian packages:

```bash
sudo apt update
sudo apt install -y python3-av python3-aiortc python3-numpy
sudo apt-mark hold python3-av python3-aiortc
```

Then expose those system packages to OctoPrint's virtualenv (OctoPi uses
`/opt/octopi/oprint`; adjust the path if your venv is elsewhere):

```bash
SITE=/opt/octopi/oprint/lib/python3.11/site-packages
sudo mkdir -p "$SITE/webrtc_deps"
for p in av aiortc aioice cryptography OpenSSL pyee pylibsrtp numpy; do
    sudo ln -sfn "/usr/lib/python3/dist-packages/$p" "$SITE/webrtc_deps/$p"
done
sudo ln -sf /usr/lib/python3/dist-packages/crc32c*.so "$SITE/webrtc_deps/"
echo webrtc_deps | sudo tee "$SITE/webrtc_deps.pth"
/opt/octopi/oprint/bin/pip install websocket-client
```

Verify with:

```bash
/opt/octopi/oprint/bin/python -c "import av, aiortc, websocket; print(av.__version__, aiortc.__version__)"
```

The plugin still works for cloud printing/control without `av`/`aiortc`; only
live video is disabled in that case (an error is logged when the app requests
it).

## Setup Creality Cloud Plugin on OctoPrint

1. Install the plugin in OctoPrint's Plugin Manager. Use either the repository
   URL/zip or upload the release zip. The bundled `bin/` folder is required for
   live video.
2. Install the plugins the Creality Cloud plugin depends on (recommended by
   upstream), otherwise temperatures or some features may be incomplete:
   - [OctoPrint-Creality2xTemperatureReportingFix](https://github.com/SimplyPrint/OctoPrint-Creality2xTemperatureReportingFix/archive/master.zip)
   - [OctoPrint-DisplayLayerProgress 1.26.0](https://github.com/OllisGit/OctoPrint-DisplayLayerProgress/releases/download/1.26.0/master.zip)
3. Restart OctoPrint when prompted.

## Generate A Key File in Creality Cloud APP

1. Download and open the Creality Cloud app, select "Printing" > click the
   "+" icon to add device > choose "Raspberry Pi" > click "Create Raspberry Pi"
   > click "Download Key File".
2. Transfer the key file to your computer.
3. In OctoPrint, open Settings > Crealitycloud Plugin > click "Browse" to select
   and upload the key file.

## Slice & Print

1. Connect your 3D printer to the Raspberry Pi through a USB cable (Raspberry
   Pi 3 or newer recommended) and select the detected serial port in OctoPrint.
2. Open the Creality Cloud app, select My Devices > Raspberry Pi > slice a
   model and start printing.

## Privacy

The Creality Cloud plugin needs to enable cloud services, and your 3D printing
data will be uploaded to the Creality Cloud servers (temperature, printing
speed, printing status, etc.). More detailed information about the privacy
policy can be viewed at:
- [https://www.crealitycloud.com/policy?type=policy](https://www.crealitycloud.com/policy?type=policy)
- Inside the Creality Cloud app: My Space > About > User Agreement

## Notes

- Logs are written through OctoPrint's logger (`octoprint.plugins.crealitycloud`
  and `octoprint.plugins.crealityprinter`). Signaling tokens and ICE
  credentials are masked/not logged.
- The upstream Software Update check (`get_update_information`) was removed on
  purpose: upstream releases do not include live video, so pointing the
  updater at them would offer a downgrade. If you publish this fork and want
  in-app updates, re-add a `get_update_information()` pointing to your fork
  and hook it under `octoprint.plugin.softwareupdate.check_config`.
- Based on `crealitycloud/OctoPrint-Crealitycloud` (AGPL-3.0-or-later) and
  `crealitycloud/OctoPrint-CrealityCloud-With-Video`. See `CHANGELOG.md`.
