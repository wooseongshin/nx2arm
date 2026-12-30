# Galaxy S24 host with Galaxy S26 and iPhone 12 controllers

Experimental Android branch. No game data, keys or TLS identity are included.

## Pairing

1. Build this branch, select its edge core and rebuild the game's runtime.
   Old packs without capability 32 need rebuilding. Use system Vulkan for
   Exynos/Xclipse. Enable external display and connect the S24 to the TV.
2. Join the same trusted private Wi-Fi. Open **LAN 1P + 2P** on the S24.
   Choose the S24 LAN address for buttons and sticks over HTTP. For motion,
   select **Use HTTPS** first and follow the certificate requirements below.
3. Scan the first QR with S26 Chrome. Tap **Show 2P QR** and scan that code
   with iPhone 12 Safari. Tap **Connect** on each, then **Done** on the S24.
   The QR determines player number. Pair in either order. Keep browsers visible.
4. For motion, tap **Motion** on each phone, allow sensor access and place
   each face up on a level surface until **Motion on** appears. Use **Reset**
   after changing grip or orientation, laying the phone flat again. Try small
   tilts first. If permission is denied, buttons and sticks still work.
5. Enter local multiplayer in the game. Verify each controller separately,
   then together. Disconnect one and check the other still works. Pausing the
   S24 app or losing the display stops both listeners. Reopen for fresh links.

## HTTPS setup for motion

Use a dedicated PKCS#12 server identity (.p12) with its private key and
certificate chain. Its IP subject alternative name must match the selected
S24 IPv4 address. Both phones must already trust its issuer. Use a stable
LAN address and a certificate from your own managed test PKI. Import only the
server identity on the S24 using the file picker, enter its password, then tap
the matching address. The server loads the identity in memory. Never distribute
the private key to controllers or bypass browser warnings. No automatic
certificate provisioning is included. If the IP changes, update the identity.
HTTP has no motion channel and is unencrypted. Never expose either port publicly.

## Game evidence

The [port list](PORT_CHECKLIST.md) marks Super Mario Odyssey 1.4.1 playable
and documents a shake to throw Cappy. Try P1 motion there first. Tears of the
Kingdom 1.4.3 and Breath of the Wild 1.9.0 are experimental aiming candidates.
Nintendo Switch Sports has no entry in the checked list. Mario Golf: Super Rush
and Mario Kart 8 Deluxe are unchecked. A playable profile does not establish
two-player motion support. Two LAN players are two Npad slots, not independent
left and right motion sources for each hand. No new game port is claimed.

## Performance choices

- Guest/graphics execution remains native ARM64 C; rewriting the launcher in C
  would not remove GPU driver, shader, guest synchronization or frame pacing
  bottlenecks.
- The new app/JNI path reuses pointer arrays (maximum 16), takes only the live
  pointer region, and uses primitive controller axes. No per-event boxed lists,
  empty arrays or axis-array copies on the new path. Old runtime fallback stays.
- The browser sends immediate 10-byte binary input snapshots and a 100 ms
  heartbeat, not JSON. The receiver uses a dedicated socket thread and reuses
  its frame buffers, then passes primitives directly to the native player state.
  The 750 ms inactivity watchdog and lifecycle close release held input.
- The explicit per-session URL is random, origin/host checked, and bound to
  one address selected on the S24. The HTTPS option also checks the HTTPS origin and uses WSS.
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

Run `python -m unittest discover tests -p 'test_s24*.py' -v`
followed by the full test suite and Android NDK/Gradle builds. The focused
tests exercise production Java socket IO, browser-generated binary packets,
watchdog and invalid traffic, native dual slot allocation and replay CPU
mask logic. They can run without a game, firmware, GPU or Android phone.

A host/JVM simulation is not an Android/iOS device test. For release readiness,
run the following on SM-S921N with an S26 and iPhone 12, with legitimately supplied games:

- Build and install only a test APK with permission; rebuild the data pack.
- Connect/disconnect the monitor and pair/stop/reconnect the iPhone; verify
  actual P1/P2 Npad state in a local two-player game, multitouch and both sticks.
- Run a representative 2D/3D local co-op game for 30 minutes; capture distinct
  game/replay CPU and GPU times, FPS, p95/p99 frame times, memory and thermal
  state. Compare default and adaptive affinity, system driver and cache states.
- Record touch-to-photon latency with a high-speed camera, including the monitor
  and iPhone path, baseline vs new branch. Host processing/loopback observations
  are not a substitute. No measured S24 FPS or real iPhone pairing is claimed.

### Dual-controller checks

The dual test uses two concurrent JVM TLS WebSockets with a temporary test
identity. It checks slot routing and release, sensor bytes in a Node browser
simulation, and the actual HID filter in a C harness. No physical hardware
or game is exercised. Check browser permissions, axis signs and input latency
on both devices before relying on motion.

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

## Four-game local co-op target matrix

The four existing Android profiles are preserved (see their `android.tsv` and
`game.tsv`). All four are upstream-playable on other devices; none has been
certified for local two-player mode on SM-S921N. Do not change correct guest
memory, shader tables or per-game patches to meet an arbitrary FPS target.
The APK CI validates that the rolling game-profile package actually contains
all four targeted versions and their shader manifests before publishing artifacts.

| Title | Known upstream build | Upstream evidence | S24 local co-op acceptance |
| --- | --- | --- | --- |
| Untitled Goose Game | 1.1.2 (v458752) | 60 FPS on S23 Ultra/Y700; existing launch-crash patch | 10 cold starts; both players walk, honk, grab; finish a shared task and reload save |
| Moving Out 2 | 1.3.315 (v327680) | Y700 60 FPS; 8 GiB *virtual* alias region fixes startup | Two movers join, independently grab and move an object, complete level, retry and reload; offline local mode |
| Kirby's Return to Dream Land Deluxe | 1.0.0 (v0) | AYN Thor 60 FPS; console font requirement, short yield watchdog issue | Correct fonts, P2 joins/drops, both move, jump and attack; finish a level/reload. Use legitimately supplied system fonts where required |
| Super Mario Bros. Wonder | 1.2.1 (v327680) | Y700 60 FPS, dips under load; GPU timings dependent on driver | Join P2 on character selection; both move/jump, collect a Wonder Flower, finish a stage, save and reload |

For **each** game on the actual S24: game version and driver recorded; 10 cold
starts, 30 minutes of two-player gameplay including a level/task completion;
verify independent input, simultaneous direction/buttons, iPhone reconnect,
HDMI reconnect, save/reload, no stuck input, crash, obvious corruption or audio
underrun; record p50/p95/p99 frame times, CPU replay, GPU time, temperature and
throttling, peak RSS and high-speed-camera input-to-photon latency. Compare
stock firmware and settings before any optional kernel tuning. Start at the
system Vulkan driver, original game FPS, no frame generation, no forced clocks.
Choose per-game changes only after reproducing a measured bottleneck. Do not
assume Qualcomm/Turnip settings apply to Xclipse. Graphics and game validation
require the actual devices and user-owned game data. No game assets are shipped.

Manual test APK builds may fall back to existing lexical-only search if the
optional upstream embedding-model release cannot be fetched. Tagged releases
retain the strict download gate. This fallback changes search ranking only.
