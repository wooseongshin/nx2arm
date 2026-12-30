# Galaxy S24 / iPhone local co-op (experimental branch)

Target: SM-S921N / Exynos 2400, Xclipse 940. Keep the frozen arm branch, game
profiles, guest binaries and existing per-game correctness settings unchanged.
No game files or keys are part of this change.

## Use

1. Build the Android app from this branch with the existing packaging workflow.
   Select the new edge/build core and rebuild the game's runtime before playing.
2. In the game's run options select the system Vulkan driver (Xclipse, not
   Adreno/Turnip) and enable external display. Connect the USB-C/HDMI monitor.
3. Connect both phones to a trusted local Wi-Fi network (or the S24 hotspot).
   Tap **iPhone 2P** on the S24, choose its reachable private IPv4 address,
   scan the QR code with the iPhone camera, open Safari and tap Connect.
4. Enter the game's local multiplayer mode. S24 touch remains P1; the web pad
   claims P2. Stop the session in the pairing dialog or leave the game.

A physical P2 already in use is not stolen. Games that only support P1 can
still merge other controller slots under the existing guest HID semantics.
The web pad is an independent local controller, not the upstream PocketPad
Windows protocol or Android Bluetooth HID mode. It requires no PC or iOS app.

## Performance choices

- Guest/graphics execution remains native ARM64 C; rewriting the launcher in C
  would not remove GPU driver, shader, guest synchronization or frame pacing
  bottlenecks.
- The new app/JNI path reuses pointer arrays (maximum 16), takes only the live
  pointer region, and uses primitive controller axes. No per-event boxed lists,
  empty arrays or axis-array copies on the new path. Old runtime fallback stays.
- The browser sends immediate 10-byte binary input snapshots and a 100 ms
  heartbeat, not JSON. The receiver uses a dedicated socket thread and reuses
  its frame buffers, then passes primitives directly to the native P2 state.
  The 750 ms inactivity watchdog and lifecycle close release held input.
- The explicit per-session URL is random, origin/host checked, and bound to
  one address selected on the S24. This is plain HTTP/WS on a trusted LAN,
  not an encrypted remote-access service. Never expose the port publicly.
- For Exynos S24 the existing adaptive replay affinity is requested by default
  (pack settings win), selecting the performance cluster on a single-prime
  SoC when replay is slow. Existing ADPF and thermal-aware pacing stay in
  charge. No forced overclocking, no blanket async replay (some games need
  synchronization), and no forced 60 FPS; those require per-game evidence.
- Xclipse uses the system driver by default only when the pack has no selected
  driver. No claim of tested Xclipse-specific shader correctness. A custom
  RADV/Xclipse driver, compiler tuning, LTO or GPU-specific cache policy needs
  device A/B measurements before it becomes a default.

## Validation

Run `python -m unittest discover tests -p 'test_s24_remote_pad.py' -v`
followed by the full test suite and Android NDK/Gradle builds. The focused
tests exercise production Java socket IO, browser-generated binary packets,
watchdog and invalid traffic, real native P2 slot allocation and replay CPU
mask logic. They can run without a game, firmware, GPU or Android phone.

A host/JVM simulation is not an Android/iOS device test. For release readiness,
run the following on SM-S921N and an iPhone, with legitimately supplied games:

- Build and install only a test APK with permission; rebuild the data pack.
- Connect/disconnect the monitor and pair/stop/reconnect the iPhone; verify
  actual P1/P2 Npad state in a local two-player game, multitouch and both sticks.
- Run a representative 2D/3D local co-op game for 30 minutes; capture distinct
  game/replay CPU and GPU times, FPS, p95/p99 frame times, memory and thermal
  state. Compare default and adaptive affinity, system driver and cache states.
- Record touch-to-photon latency with a high-speed camera, including the monitor
  and iPhone path, baseline vs new branch. Host processing/loopback observations
  are not a substitute. No measured S24 FPS or real iPhone pairing is claimed.

### Host evidence for the initial change

Focused host tests: seven new tests passed (native slot and publish,
single-prime affinity, authenticated WebSocket, browser packet simulation,
watchdog, malformed frame and a 100-packet input burst). The upstream
external-event and stick-axis tests, and external-display attach/detach
and app-wiring checks also passed. In the 100-packet loopback run the
Python send-to-JVM stdout callback witness was median 0.072 ms, p95
0.298 ms, max 0.647 ms. This includes loopback and process output, but
not Android ART/JNI, Wi-Fi, game's input sampling, or the monitor.
The Android SDK/NDK, full checkout and physical devices were not
available in the host test environment; the repository's push CI
provides a separate full-suite and native-build gate.
