# OpenDisplay 4

An experimental native OpenDisplay receiver for the **jailbroken iPhone 4 running iOS 6.x**. Built with Objective-C, UIKit, legacy VideoToolbox, and OpenGL ES 2. No Swift, Metal, or modern system APIs.

On an iPhone3,1 running iOS 6.1.3, the app receives and renders **960×640 video with a 60 FPS target**. Decoded BGRA frames are passed to OpenGL ES 2 through the CoreVideo texture cache without copying them on the CPU or reducing the resolution. In a 30-second test, the receiver decoded all 1,800 frames it received, with a steady-state presentation rate of 58.7–60.0 FPS. These measurements apply to the tested device and do not guarantee exactly 60 new frames every second. A static desktop may update less often because the official sender captures screen changes. The official Mac sender works without modification.

## Usage

1. Open **OpenDisplay 4** on the iPhone. The receiver starts automatically.
2. Connect the iPhone by cable, or connect it and the Mac to the same local network.
3. Select **iPhone 4** in the official OpenDisplay app on the Mac.

The **Ready to connect** screen follows the iOS 6 visual style. Tap **Settings & Help** on the waiting screen, or shake the phone while streaming. Settings include connection status, the device name shown on the Mac, a persistent performance-overlay toggle, a shareable connection log, and help. The settings use UIKit on iOS 6; Metal and modern per-app Local Network permission controls are not available. Quality stays in the Mac sender. When the Mac disconnects, the app returns to the waiting screen and continues accepting connections. The receiver starts automatically when the app returns to the foreground. Auto-lock is disabled while the app is open.

Going to the Home screen or locking the device causes the app to exit cleanly. On iOS 6, this releases the system OpenGL cache before suspension. Reopening the app starts a new receiver automatically. The app does not request background execution.

Touch controls the mouse pointer, and two fingers scroll. As in the official iOS client, the receiver delays mouse-down until the finger lifts, the touch lasts 120 ms, or the finger moves more than 10 points. This distinguishes a short tap from a drag and lets the receiver cancel a pending click when a second finger touches the screen. Audio stays on the Mac.

The display rotates automatically: 960×640 in landscape and 640×960 in portrait. The receiver sends a new `hello` with the current dimensions over the existing connection, and the sender reconfigures the desktop. For iPhone 4, select **Native (1x)** in the sender's display size settings. macOS may reject a resize of the small Retina virtual display and revert the orientation. Native mode renders the full frame without downscaling.

Video is H.264 only, with a 60 FPS target. Cursor updates travel over TCP, and the receiver keeps only the newest decoded frame waiting for presentation. HEVC and UDP cursor updates are not implemented. The quality setting in the official sender determines the bitrate.

The icon uses the official OpenDisplay artwork with rounded corners and an iOS 6-style glass highlight. Its appearance was confirmed after refreshing SpringBoard.

The frame mailbox and cursor-session reset have host-side regression tests and were checked on iPhone3,1 / iOS 6.1.3 over USB. A new 640×960/60 test decoded 1,800/1,800 frames and submitted 1,739 presentations; five-second windows were approximately 55–60 FPS. A single-frame stream and cursor reset across replacement connections were also checked on the device. See the dated [test notes](docs/DEVICE-TESTS.md); the earlier measurements above describe the earlier build.

## Download a prebuilt release

See the [latest release and IPA](https://github.com/IlieBanda/OpenDisplay-iPhone4/releases/latest). The build targets jailbroken iPhone 4 devices running iOS 6.x and was tested on iOS 6.1.3.

The IPA is ad hoc signed and requires a jailbreak-compatible installer that supports such apps. The tested installation method uses the `OpenDisplay4-device.tar.gz` archive over SSH. Download it from the release into the `build/` directory, then run `./tools/device.sh install`. This method does not require building the app or installing the SDK. Start the USB tunnel first, as described below.

## Build on macOS

You need Xcode Command Line Tools, `ldid`, Python 3, and FFmpeg with libx264. The legacy SDK is kept locally in `.deps/`:

```sh
./tools/setup-sdk.sh
./tools/test.sh
./tools/build.sh
```

To use your own SDK, set `OD_IOS_SDK=/absolute/path/iPhoneOS6.1.sdk`. Build outputs: `build/OpenDisplay4.ipa` and `build/OpenDisplay4-device.tar.gz`. The armv7 build is ad hoc signed for jailbroken devices. It is not an App Store or TestFlight build.

With this legacy SDK, the modern Apple linker loses Thumb bits at the entry point and in references to Objective-C methods. All code is therefore compiled in ARM mode (`-marm`). This workaround was verified on real A4 hardware. Modern dyld chained fixups must also be absent.

## Install over USB/SSH

OpenSSH must be running on the iPhone. The script prompts for the password interactively and does not store it in the source code. In a separate terminal, run:

```sh
iproxy 2224:22
```

Then run:

```sh
./tools/device.sh install
./tools/device.sh start
./tools/device.sh logs
```

The app is installed at `/Applications/OpenDisplay4.app` and registered on the Home screen. The script updates only this app. Set `OD_SSH_PORT` to change the local SSH tunnel port.

## Test the video stream

```sh
iproxy 9004:9000
python3 tools/test_sender.py 127.0.0.1 --port 9004 --seconds 30
python3 tools/test_sender.py 127.0.0.1 --port 9004 --seconds 30 --profile high
```

For Wi-Fi testing, replace 127.0.0.1 with the iPhone's IP address and omit `--port`. Do not connect a second sender at the same time: the protocol replaces the existing connection with the new one. For isolated USB tests, launch the app with `-ListenPort 9001` and point `iproxy` at port 9001 on the device. Launch arguments do not change the app's saved settings for normal startup.

## Diagnostics

When the app is installed over SSH, the log is written to `/var/mobile/Documents/OpenDisplay-iPhone4.log`. The current log is capped at 1 MiB, and the previous log is retained. The app logs decoder symbols, SPS data, errors, received and decoded frame counts, frame rate, and the most recent decode time. The decode time is neither an end-to-end latency measurement nor a median.

The VideoToolbox property that reports hardware acceleration is unavailable on this version of iOS. Successfully creating a decoder does not establish that hardware acceleration is active.

See the [research notes](IPHONE4-NOTES.md) and [physical device tests](docs/DEVICE-TESTS.md) for details.

## Credits and license

GPL-3.0. See [LICENSE](LICENSE). The protocol and official icon are from [peetzweg/opendisplay](https://github.com/peetzweg/opendisplay), revision `b9eec1f232fb5ea571c87e8392379a84f47b237f`. [Kodi 16.1](https://github.com/xbmc/xbmc/blob/16.1-Jarvis/xbmc/cores/dvdplayer/DVDCodecs/Video/DllVideoToolBox.h) was used as a reference for the pre-iOS 8 VideoToolbox interface. The SDK was sourced from [growtopiajaw/iPhoneOS-SDK](https://github.com/growtopiajaw/iPhoneOS-SDK). [OpenDisplay-NX](https://github.com/IlieBanda/OpenDisplay-NX) was used as a reference for the original single-slot design for decoded frames.

Neither the Switch client's source code nor the installed Mac sender was modified.
