<div align="center">

<img src="docs/images/logo-badge.svg" height="140" alt="nx2Arm">

<h1>nx2Arm</h1>

**Your Switch games, running natively on Android and ARM Linux.**

Not an emulator. Porting, building and running all happen on the device — no computer.

[![Stars](https://img.shields.io/github/stars/zFitness/nx2Arm?style=social)](https://github.com/zFitness/nx2Arm/stargazers)
[![Forks](https://img.shields.io/github/forks/zFitness/nx2Arm?style=social)](https://github.com/zFitness/nx2Arm/network/members)
[![Issues](https://img.shields.io/github/issues/zFitness/nx2Arm?style=flat)](https://github.com/zFitness/nx2Arm/issues)
[![License](https://img.shields.io/github/license/zFitness/nx2Arm?style=flat&label=license)](LICENSE)

[![中文](https://img.shields.io/badge/🇨🇳_中文-available-blue)](README.zh.md)
[![English](https://img.shields.io/badge/🇺🇸_English-current-green)](README.md)

| 🎮 **Games** | 📱 **Android + ARM Linux** | 🤖 **Built-in agent** | 📚 **Porting cases & docs** |
|:---:|:---:|:---:|:---:|
| **[<!-- count:ported -->199 / 297<!-- /count --> profiles](docs/PORT_CHECKLIST.md)**<br>every game can be tried | The phone APK and the ARM64 Linux launcher (AppImage)<br>one porting pipeline, built on the device itself | Runs in the device's own Linux environment<br>an offline case knowledge base that reads the logs itself | [Porting guide](docs/PORTING_GUIDE.md) · [Full checklist](docs/PORT_CHECKLIST.md)<br>[Getting started](docs/GETTING_STARTED.md) |

</div>

## S24 개발 인수인계

2026-12-30 기준 · 작업 브랜치 `wooseongshin/nx2arm:s24-optimized` · [마지막 기능 커밋 809eb6f](https://github.com/wooseongshin/nx2arm/commit/809eb6f81cf767b8e03c85a616c425f9e2813d63) · 테스트/CI 반영 커밋 `471b0d6c`

**다음 목표는 슈퍼 마리오 오디세이 1.4.1에서 두 웹 패드와 모션을 검증하는 것이다.** 기존 프로필 조사까지 끝냈다. 오디세이용 추가 구현과 실기기 검증은 아직 시작하지 않았다. 아래의 일반 프로젝트 소개와 기기별 실험 결과를 구분한다.

| 기기 | 역할 |
| --- | --- |
| Galaxy S24 기본형 (SM-S921N, Exynos 2400 / Xclipse 940 기준) | 게임 실행, USB-C/HDMI TV 출력, LAN 서버. 시스템 Vulkan부터 테스트 |
| Galaxy S26 · Chrome | 1P, 첫 번째 QR, 마리오 |
| iPhone 12 · Safari | 2P, 두 번째 QR, 캐피 |

### 구현된 범위

- [설정과 테스트 절차](docs/S24_OPTIMIZED.md) 및 [입력 구조](docs/ARCHITECTURE.md) 참고. 외부 화면에서 **LAN 1P + 2P**를 열면 슬롯별 포트와 임시 URL이 생성된다. 접속 순서와 무관하게 QR로 자리가 결정된다. S24 터치도 1P에 합쳐지므로 검증 중에는 호스트 화면을 건드리지 않는다.
- HTTP에서는 버튼과 스틱만 지원한다. 실제 모션은 S24 IP가 SAN에 포함되고 두 브라우저가 신뢰하는 서버 인증서와 개인 키를 담은 `.p12`가 필요하다. S24에서 **Use HTTPS**로 선택한다. 자동 발급은 미구현이다. 각 폰에서 **Connect → Motion → 센서 허용 → 화면을 위로 두고 수평 보정**한다. **Reset**으로 재보정한다. 비밀 키, 인증서 비밀번호, 게임 데이터는 저장소에 올리지 않는다.
- 입력 경로는 [웹 패드](android/app/src/main/assets/remote_pad.html) → [RemotePadServer.java](android/app/src/main/java/com/nx/android/game/RemotePadServer.java) → 같은 폴더의 GameActivity.kt 및 Native.kt → [JNI](nxnative/dm/android/jni_android.c) → [Android 입력](nxnative/dm/android/front_android.c) → [HID](nxnative/dm/host/hle_hid.c) 순서다. 런타임 기능 비트 32가 필요하다. 10바이트 패드 상태와 13바이트 센서 패킷을 구분한다. 센서 중단 200 ms 후 정지 상태를 반환하고 패드 상태가 750 ms 동안 없으면 슬롯을 해제한다.

### 다음 작업 순서

1. 전체 저장소에서 `AGENTS.md`를 읽고 브랜치와 변경 내역을 확인했다. [오디세이 Android 프로필](nxnative/dm/games/0100000000010000/android.tsv) (`DM_VK_PASS_SPLIT=256`, `DM_VK_PASS_SPLIT_DEPTH=1`)과 [빌드 정보](nxnative/dm/games/0100000000010000/game.tsv) (`0100000000010000`, `v393216` / 1.4.1, `core_preempt on`)를 확인했고, [패키지 검사](tests/test_s24_coop_profiles.py)에 오디세이 버전·`core_preempt`·셰이더 목록 검증을 추가했다(`693c5efc`). (기존 구동 기록은 Y700/Adreno 결과이며, [pso_manifest.tsv](nxnative/dm/games/0100000000010000/pso_manifest.tsv)는 주석만 있는 262 B 파일이다.)
2. **핵심 차이** — 기존 프로필에서 모자 던지기가 확인된 경로는 `DM_BTN_SHAKE` 합성 흔들기다. 현재 LAN은 플레이어별 가속도와 자이로 값을 전달하며 로컬 1P 흔들기를 그대로 쓰지 않는다. 먼저 원시 모션을 시험한다. 후속 후보는 슬롯별 선택형 흔들기 보정과 HTTP에서도 쓸 수 있는 수동 **Shake** 버튼이다. 둘 다 아직 없다. 공통 코어에 게임 ID 분기를 넣지 않는다. 보정 시 반대편 플레이어가 움직이지 않는지, 해제 후 입력이 남지 않는지 테스트한다.
3. 전체 테스트 및 [Android APK 워크플로](.github/workflows/android-apk.yml)에서 `809eb6f8` 이후 깨진 CI 회귀 3건(`test_overlay_visibility`의 `dm_lan_motion` 미정의, `test_six_axis_fusion`의 `six_sample` 플레이어 인덱스, Windows `cp1252` UTF-8 인코딩)을 수정(`9391a466`)하고 `tests.test_s24_dual`을 APK 워크플로에 포함(`471b0d6c`)해 수동 실행했다. APK 워크플로에서 `the tests` 단계는 통과했으나 `the app` 단계의 arm64 NDK 툴체인 다운로드 중 일시 네트워크 오류(`ConnectionResetError: 104`)로 중단됐다. 워크플로를 재실행해 APK와 rolling 프로필 아티팩트를 확보한 뒤, 앱에서 새 edge 코어를 선택하고 게임 런타임을 재빌드한다.
4. S24에서 도킹 모드로 시작해 캐피 합류 후 1P 모자 던지기를 확인한다. 게임의 + 메뉴에서 2인 모드를 선택하고 두 패드의 L/R, 독립 이동, 동시 입력, 한쪽 재접속, HDMI 재연결, 저장 후 재시작을 확인한다. 축 부호와 지연, 30분 플레이 중 프레임 시간과 발열을 기록한다.

### 마지막 검증 결과

```sh
python -m unittest discover -s tests -p 'test_s24*.py' -v
python -m unittest discover -s tests -v
```

- 로컬 S24 호스트 테스트(JDK 17): `test_s24*.py` 11개 중 8개 통과, 3개 건너뜀(호스트 `cc` 부재). 임시 zip으로 5개 대상 게임의 `verify_packages()` 통과를 확인했다.
- GitHub Actions `Tests` ([런 52704538193](https://github.com/wooseongshin/nx2arm/actions/runs/52704538193), `471b0d6c`): `android host (NDK)` 통과. `9391a466` 수정으로 `test_overlay_visibility`, `test_six_axis_fusion`, `test_s24_remote_pad`(Windows) 모두 통과했다. 기존 상류 실패 2건(`test_gui_setup`의 `gui` 모듈 누락, `test_theme_packs`의 `skyforce/tablet`)만 남았다.
- GitHub Actions `Android app` ([런 52704573231](https://github.com/wooseongshin/nx2arm/actions/runs/52704573231), `471b0d6c`): `the tests` 단계 통과 후 `build_toolchain.py`가 `android-ndk-27.1.12297006-linux-aarch64-ours.tar.gz`를 내려받는 중 `ConnectionResetError`로 실패했다.
- 최신 APK 빌드 재실행, 실제 브라우저 권한, S24 성능, 오디세이 2인 모션은 미확인이다. 닌텐도 스위치 스포츠는 확인한 포팅 목록에 없었다.

Port your own Switch games to Android, natively: the game's own arm64 code runs on the device, with the Switch's system services stood in for by a host and NVN graphics replayed on Vulkan. Pick the game's file, click **Port**, and get the game's data pack, which the nx2Arm app on the phone runs. Bring your own game files and keys; this repository holds no game content and no keys.

This repository is nx2Arm, built on nx2android — the PC tool that ports a Switch game and packages the APK. nx2Arm moves that to the phone: give it the game's files and it compiles and runs them on the device itself, with no computer in the loop.

The app is the whole tool on the phone: it ports the game on the device and plays the pack it makes. The game files it shows are the player's own.

**This repository's releases hold the phone app itself** (the APK, its file named after the version). The PC tool is released upstream, by nx2android; both routes are in [For players](#for-players-port-a-game-without-programming).

## The same game on four screens

### Android phone

| Game library | Build page |
|:---:|:---:|
| <img src="docs/images/android-4.jpg" width="100%" alt="Game library"> | <img src="docs/images/android-3.jpg" width="100%" alt="Build page"> |
| Built-in agent | Game page |
| <img src="docs/images/android-2.jpg" width="100%" alt="Built-in agent"> | <img src="docs/images/android-1.jpg" width="100%" alt="Game page"> |

### DroidDeck (ARM64 tablet)

| Add an app | Build a game on the desktop |
|:---:|:---:|
| <img src="docs/images/droiddeck-1.jpg" width="100%" alt="Add an app"> | <img src="docs/images/droiddeck-2.jpg" width="100%" alt="Build a game on the desktop"> |
| Add to the Steam library | Run the game |
| <img src="docs/images/droiddeck-4.jpg" width="100%" alt="Add to the Steam library"> | <img src="docs/images/droiddeck-3.jpg" width="100%" alt="Run the game"> |

*DroidDeck on-device screenshots.*

### Droidspaces (Ubuntu 26.04 container)

| Build a game in the desktop launcher | Run the game (L3+R2 brings up the menu) |
|:---:|:---:|
| <img src="docs/images/droidspaces-1.png" width="100%" alt="Build a game in the desktop launcher"> | <img src="docs/images/droidspaces-2.png" width="100%" alt="Run the game (L3+R2 brings up the menu)"> |

*Droidspaces container on-device screenshots.*

### Armada OS (a SteamOS-style ARM64 handheld OS)

<img src="docs/images/platforms/armadaos.svg" width="100%" alt="Armada OS placeholder: the launcher's library page on the left, the Steam library on the right">

*Left: the launcher's library page; right: the Steam library. A placeholder, to be replaced with on-device screenshots.*

---

## What changed on this Android branch

This branch closed the loop on "playing it on the phone": the app went from a player to the whole porting tool.

### The app is now the whole tool

Porting used to happen on the computer: install the tools, pick the file, click Port, copy the data pack back to the phone. Now the phone starts the port itself — pick a game file on the **Builds** tab, tap **Start a port**, the port runs in the background (the notification bar shows "Port progress"), the data pack lands in the app's own folder, and the game is playable from the library.

The library got simpler too: it used to take a folder to be the library, and the scan behind it was recursive — one root directory was a long freeze. Now **the library only holds the games registered on the Builds tab**, the whole folder scan is gone, and an empty library shows one line of guidance instead of buttons.

### What the current release added

<details>
<summary>The features this release added</summary>

| Feature | What it is |
|---|---|
| **Porting on the phone** | Pick a file on the Builds tab and the port starts; it runs in the background and the game is playable when it is done — no computer in the loop |
| **A glibc rootfs** | The app carries a glibc rootfs of its own, and the porting tools are Linux binaries that execute on the device itself: no proot, no root, no compatibility layer in between |
| **Renamed nx2Arm** | The project carries the new name; the phone app's releases live in `zFitness/nx2androidX` (the `nx2Arm` repo name in README.zh.md's badges is the in-progress rename — the release links still point at the nx2androidX repo until that lands) |
| **Onboarding fixed** | It can be finished now, the progress is not lost, and the keys picked in step three are the ones the port uses |
| **The game is a page of the app** | Ending the game falls back to the library instead of the home screen, and the recents hold one entry |
| **The app's own language** | Chinese and English, switchable at any time (the game's own language is picked in the game detail page, one game at a time) |
| **Saves you can share** | An export becomes a package handed to the system share sheet; an import takes one in from anywhere; the save it replaces is backed up first |
| **The game's own menu** | The ☰ button (or the Back key) opens it: the gamepad, the game, the counter and the style, drawn by the host over the picture |
| **Frame generation is gone** | The port no longer carries it — the port is the one frame the game draws |
| **One controller, one player** | The multi-player mapping is gone, and with it the gamepad center: a controller's face buttons are one choice for all of them |
| **Vulkan driver management** | Download (Turnip builds), import from a file or remove, in the Settings tab; one Turnip build ships inside the app |
| **Update check on start** | The release page is checked quietly; a newer version says so on the home page, and the Settings tab can check again on demand |
| **Shareable logs** | The game detail page shares the game's runtime log; the Settings tab clears it |
| **APK 460 MB → 272 MB** | The .NET on the phone went from the SDK to the runtime: the two C# tools are pre-built, so the phone only runs them, never builds them |

</details>

### Onboarding

The first launch walks four steps: storage access → environment → keys → done. The environment (rootfs, the build tools and the .NET runtime, about 700 MB) is unpacked once; later updates of the app only carry the new small tools, and that step does not repeat. Skipped steps are not fatal either: they can be made up in the Settings at any time, and the library's entry says what is missing.

### Saves you can share

The save actions in the library panel became a backup-and-share affair: an export writes the save as a package into the downloads folder and hands it to the system share sheet; an import takes a package in from anywhere — another phone, a cloud drive, a console's save tools. An import replaces the save the game has, so the app exports that one first (a folder ending `-before-import`), and the panel lists every package and backup, to restore, share or delete.

An import is not taken on trust: a package carrying another game's title ID is refused, a path pointing out of the folder is refused, and the unpacked size is capped.

### Vulkan drivers on the phone

The drivers are the player's, not the pack's: the **Vulkan driver** section of the Settings tab can download them (Mesa's Turnip builds, from their own addresses), import one from a file, and remove one. One Turnip build — the Adreno 8xx one — ships inside the app: it unpacks itself into the app's own folder when the app starts (no network, no click) and is marked as the built-in one, so it is not the player's to remove.

The driver a game runs with is picked in the game detail page's run options (**Vulkan driver**), the device's own driver first. The choice is kept in the data pack's `env.txt`, so it lasts, and it takes effect the next time the game starts.

---

## The ARM Linux line (early, test delivery)

Beside the phone app there is a second front of this same repository: a desktop launcher
for ARM64 Linux machines (a Qt app shipped as an AppImage) whose **Library** runs the
ported games natively — the same host, built as a Linux ELF — and whose **Build** tab
runs the same port pipeline on the machine itself. This line is real but young: the
runtime has been proven on a Droidspaces container with two games (Mario vs. Donkey Kong,
13 Sentinels: Aegis Rim, both 60 fps); the rest of the catalogue, the shared in-game menu's
finishing work and the packaging migration are in progress. Its entry points are
[launcher/README.md](launcher/README.md), [launcher/SPEC.md](launcher/SPEC.md) and
[packaging/arm-linux/README.md](packaging/arm-linux/README.md). Since v0.4.1-alpha03 the AppImage
rides the same release tag as the APK (the APK remains the formal artifact; the AppImage's build is
allowed to fail without blocking it).

### Building a game on the ARM64 launcher

The **Build** tab runs the port pipeline on the machine itself. The AppImage carries what a
player should not have to install — clang, glslc, the .NET runtime, the C# tools and the
pipeline's Python modules — and the tab's first card lists only what the machine must still
provide, with the command that installs it (**Copy the install command**).

| Piece | What it is for | Debian / Ubuntu | Fedora | Arch |
|---|---|---|---|---|
| SDL3 development headers | the Linux host compiles against `SDL3/SDL.h` | `libsdl3-dev` | `SDL3-devel` | `sdl3` |
| SDL3 runtime | the game window and input (`libSDL3.so.0`) | `libsdl3-0` (pulled by `libsdl3-dev`) | `SDL3` | `sdl3` |
| Vulkan loader and driver | the game picture | `libvulkan1` + the GPU's driver (`mesa-vulkan-drivers`, or the vendor's) | `vulkan-loader` + `mesa-vulkan-drivers` | `vulkan-icd-loader` + `vulkan-radeon` / `vulkan-intel` / the vendor's |
| FFmpeg development libraries (optional) | cutscene movies; without them the game runs and its movies do not | `libavcodec-dev libavutil-dev libswscale-dev pkg-config` | `ffmpeg-devel` | `ffmpeg` |

```sh
# Debian / Ubuntu: everything the Build tab can ask a package run for
sudo apt-get install -y libsdl3-dev libvulkan1 mesa-vulkan-drivers \
    libavcodec-dev libavutil-dev libswscale-dev pkg-config
```

A thin package (an AppImage shape without the toolchain) is the exception: its card also
asks for a compiler (`clang` or `gcc`) and `glslc`, because there the machine is the
toolchain. A missing required piece stops the build at its host stage; a missing optional
one only drops a feature (FFmpeg: no cutscene movies). The card re-checks on demand and
never blocks **Start a build** — the pipeline stays the authority and says why in the log.

---

## Requirements

### Android

- **Android 8.0 (API 26) or newer**.
- **1.5 GB of free space to start**: the APK is about 272 MB, the environment unpacked on the first launch about 700 MB, on top of your own game files and the data packs.
- **A GPU that reads BC-compressed textures**: the app is developed and tested on Qualcomm **Adreno** (Snapdragon) — the tested device is a Lenovo Legion Y700 (Snapdragon 8 Elite, Adreno 830). Xclipse (Exynos 2200 and later) should read BC textures too, but no Xclipse device has been tested.
- **Other GPUs (Mali/Immortalis on Dimensity, PowerVR)**: untested. They do not read BC textures, so the runtime decodes them on the CPU — slower, and more memory. The desktop tool's install step still refuses them by name; the phone route does not. Your own experiment: if a game runs, tell us the device.

### ARM Linux

**ubuntu/debian:** run this first:

```sh
sudo apt-get install -y -qq \
  libsdl3-dev libavcodec-dev libswscale-dev libavutil-dev pkg-config
```

**arch:** run this first:

```sh
sudo pacman -S --needed --noconfirm \
  sdl3 ffmpeg pkgconf
```

- **A full ARM64 Linux machine** (for example a Droidspaces container on a DroidDeck tablet) — not the rootfs the APK carries.
- The system provides **glibc, python3, a desktop session (X11/Wayland)** and a **Vulkan driver** (the game needs it; the launcher does not). The UI dependencies are the ones in [launcher/README.md](launcher/README.md) and [packaging/arm-linux/README.md](packaging/arm-linux/README.md): a thin package carries only the code, a thick one (`--with-toolchain`) carries the Qt wheels, the clang toolchain and the .NET runtime.
- On a machine without FUSE, run it extracted: `APPIMAGE_EXTRACT_AND_RUN=1 ./nx2Arm-arm64.AppImage`.
- The player flow needs neither ADB nor root; ADB is a development/testing channel only. Profiles come from the release's profiles package import, or from a thick package that carries them.

### In common

- **Your own game files and `prod.keys`**, dumped from your own Switch: the tool never downloads either, and this project provides no method or link to obtain keys.

## Games

The porter carries **<!-- count:ported -->199 / 297<!-- /count -->** profiles, and every game can be tried. No per-game listing here: the state, version, tested device and credit of each game are in [docs/PORT_CHECKLIST.md](docs/PORT_CHECKLIST.md).

## For players: port a game without programming

### Route one: port on the phone (recommended)

1. **Install the app**: download `nx2arm-<version>.apk` from [Releases](https://github.com/zFitness/nx2androidX/releases/latest) and install it with the system's own installer.
2. **First start**: walk the onboarding (storage access → environment → keys → done); the environment step downloads and unpacks about 700 MB.
3. **Builds tab**: tap **Choose a game file**, pick the base game (the updates and the DLC next to it are taken along), then tap **Start a port**. The port runs in the background; the notification bar keeps the progress.
4. **Library tab**: when the port is done the data pack is in the library — tap **Run** and play.

The port's own options sit on the Builds tab too: **Touch game** (the on-screen gamepad starts hidden), **60 fps** and **Experimental port** (a game that is not adapted yet).

### Route two: port on an ARM64 Linux machine (the AppImage)

This repository's own desktop package, for the DroidDeck tablet line and other ARM64 Linux machines: download `nx2arm-<version>-linux-arm64-with-profiles.AppImage` from [Releases](https://github.com/zFitness/nx2androidX/releases/latest), make it executable and run it — the **Build** tab ports the game on the machine itself, the **Library** runs it. The machine provides SDL3, Vulkan and (optionally) FFmpeg; the Build tab's first card lists what is missing, with the command that installs it ([the ARM Linux line](#the-arm-linux-line-early-test-delivery)).

### Route three: port on a PC or a Mac

The PC tool is released upstream, by nx2android; this repository's releases hold the APK, the profiles package and the ARM64 AppImage.

1. Download `nx2android-<version>-windows-x64.zip` (Windows), `nx2android-<version>-macos-arm64.zip` (Mac with Apple silicon), `nx2android-<version>-linux-x64.zip` (Linux on a PC) or `nx2android-<version>-linux-arm64.zip` (Linux on ARM) from the upstream [nx2android Releases](https://github.com/shirai91/nx2android/releases/latest), unzip it and start **nx2android** (on a Mac, see [packaging/INSTALL.md](packaging/INSTALL.md#1-start-the-app) first).
2. **Setup** tab: click **Download missing tools** (the Android NDK, the .NET SDK and platform-tools, about 1 GB, from Google and Microsoft), then set your **prod.keys**. Every line turns green.
3. **Port** tab: choose the folder with the game's NSP, XCI, NSZ or XCZ files (base game, update, DLC) and click **Port**.
4. The port leaves the game's data pack (`<Game>-data/`) in the game folder. The phone app keeps its own data packs in its own private folder and does not read that one — to play on the phone, port the game on the phone (route one).

   A computer is not needed at all: the app ports the game itself, see route one.

### Common switches

- **A game played by touch**: tick **Touch game** on the Builds tab (phone) or the Port tab (PC, `--touch`). The on-screen gamepad then starts hidden and every touch but one on the menu button goes to the game; the pause menu shows the gamepad again.
- **A game slowed by its draw calls in busy scenes**: tick **Multithread replay** on the Port tab (`--mt-replay`). The game's Vulkan commands are then recorded on a thread of their own. It stays on until you port the game again without it.
- **Experimental 2× frame generation**: supply your own `Lossless.dll` (a Lossless Scaling 3.2.2 or newer DLL with the LSFG 3.1 Performance shaders). In the game's pause menu, open the **Picture** tab and choose **Import Lossless.dll**; the app's document picker copies it into the game's own files folder. Import once: the app keeps a shared copy and fills it at launch into any game that has none — including a pack imported from another phone — so no other game asks for the file again. A game that already has its own DLL is never overwritten; to give one game a different version, import inside that game. You can also place the DLL in a game's files folder directly. **Frame generation** stays off until you turn it on, and is unavailable when the DLL is missing or incompatible. **Target FPS** offers **60 FPS** (the default) and **No limit**; the frame counter reports render, display and submitted frame rates separately. If the DLL disappears during play the ordinary presentation resumes and your switch setting is kept. The app ships no DLL; the integration code is MIT-licensed and its notice travels with the APK.
- **To arrange the on-screen controls**: open the pause menu's **Gamepad** tab and choose **Edit layout**: drag a control to move it, pinch or use **− / +** to resize it. **Save** keeps the layout for the next launch and **Cancel** discards your edits. **Snap to grid** (off at first, and remembered) shows a square grid and snaps each control's center to it as you drag.
- **The game opens from the app's library page**: it shows the game, where its files are, and the language and the Vulkan driver to run it with. The main action starts the game, and the choices are kept in the data pack's `env.txt`, so they last.
- **To run a game with a Vulkan driver the device's own does not** (Mesa's Turnip on Adreno GPUs): set **Vulkan driver folder** on the Port tab (`--vulkan-driver-dir`); the pack carries them all and the app lets the player pick one, the device's own driver being the first choice. On the phone the drivers are managed in the app's own **Vulkan driver** section — see [Vulkan drivers on the phone](#vulkan-drivers-on-the-phone) above.
- **A game that crashes with "AllocateAddressRegion … refused (0x1803)" in its log** needs more address space: raise **Extra address space** on the Port tab (`--alias-headroom` on the command line), for example 16 GB, then 24 GB. [packaging/INSTALL.md](packaging/INSTALL.md#when-something-goes-wrong) says more.
- **The app looks for a newer release too**: when it starts, it checks the release page quietly, and if there is a newer version it opens a popup that says which version is out and what changed in it. **Later** puts it away until the next start; the **Settings** tab has a **Check for updates** entry that checks again on demand. The app downloads nothing by itself — the popup leads to the release page, where the APK is.
- **Pokémon Legends: Arceus and Pokémon Legends: Z-A keep their shaders in Oodle-compressed archives**, which only the game's own decoder can open. On the phone the port decodes them here — the phone is the ARM64 machine that runs the game's own code — so nothing else is needed. On the desktop tool the same decode runs on a device you plug in: have platform-tools (adb) from the Setup tab, and connect the device with USB debugging on before you click **Port**.
- **Chinese or Korean text drawn as `???`** (the PC tool): choose a TrueType font with those characters as **System font** on the Port tab (`--shared-font`, a single `.ttf`, not a `.ttc`). It goes in the data pack; the tool ships none. The font needs Latin letters too, and a static one is safest: Super Mario Odyssey crashed at start with a phone's Hangul-only variable font. `devtools/make_shared_font.py` merges fonts you have into one such font, for example your Android phone's own Roboto and Korean font with `--adb` (`python devtools/make_shared_font.py --adb -o korean.ttf`).
- **A game that reads system data from the console's firmware** (`sysdata` in its profile; Mario Kart 8 Deluxe builds its Mii heads from MiiModel; a profile that lists the shared font titles 0100000000000811 and 0100000000000810 needs the same folder for its text and button icons): the PC tool cannot ship the console's own system content files. Copy them (`.nca`) to a folder on the PC and give it with `--firmware <folder>` (or `porter config firmware <folder>` once). Without it the host's empty stand-in is used (the fonts: Android's own font and generated icons).
- **The game is already on the device for an emulator** (the PC tool): the app can read the game's files (its RomFS, most of its size) from that dump's folder instead of a second copy: type the dump's RomFS folder in the app's **RomFS on the device** field (or give it to `--romfs-at`) before you install, which must be the same game version as the port.

## Saves

**On the phone**: the library page → the game → the detail page → **Saves**. **Export the saves** asks the system file manager where the package goes and writes the save there as a zip; **Import the saves…** takes a zip from anywhere the file manager can see.

An import replaces the save the game has, so the app asks before it does it: the package's name, and the fact that the progress it replaces cannot be brought back. A package carrying another game's title ID is refused, and the unpacked size is capped. Uninstalling the app deletes its saves: copy them out first.

**On a computer** (the desktop tool's **Saves** tab): the saves travel between the device and the PC over adb. An export is a folder in `Android/data/<package>/files/saves/` on the device, the save's files as a console's save tools copy them, so a save from a console imports the same way.

## For developers

Start here: [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md) — the tools to install, the two working loops (the desktop tool and the phone app), the tests and the release steps.

Running from the repository, the command line, the repository layout, building the bundle, tests and commit messages: [docs/DEVELOPMENT_GUIDE.md](docs/DEVELOPMENT_GUIDE.md). How it is put together: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Contributing

Contributions are welcome, and the first one does not have to be code.

- **A game runs on your device?** Open a **Game report** issue: the game, your device, the version and the frame rate. It puts the game on the list, with your name on it.
- **A game does not run yet?** Open a **Port request** issue. Some games cannot be ported at all; the issue says which ones, so the next person does not lose an evening over it.
- **A game to port?** [docs/PORTING_GUIDE.md](docs/PORTING_GUIDE.md) — the whole flow, on the phone or on a computer, and no computer is needed at all.
- **Code, docs or translations?** [CONTRIBUTING.md](CONTRIBUTING.md) — the rules, the repository map, the tests and the commit messages.

Still on the todo list — community contributions welcome:

- [ ] **Hardware decoding on Linux**
- [ ] **Cheats and mods**
- [ ] **More games**
- [ ] **Build success rate**

A question that fits no template is welcome too: the **Question** form is the way in. A game that runs goes through the **Game report** form, a game that does not through the **Port request** form.

Every issue starts from a form: an issue with nothing in it is closed by a bot, and the comment on it points back at the forms.

## Keys and game files

Reading your game files while it ports them needs your `prod.keys` — the keys your own console uses. This repository and its releases contain no keys, no game files, no firmware and nothing extracted from them; the tool never downloads any of them, and this project provides no method or link to obtain keys. Dump both from your own Switch, and don't share them or the data packs built from them.

The tool is for running personal backups of the games you own. How you obtain the game files and the keys, and whether that is legal where you live, is for you to judge and to answer for.

The game profiles under `nxnative/dm/games/` hold interoperation metadata only: the hashes that identify a game's shaders, the offsets inside a module, and patch stubs of a few bytes of machine code that make a particular game build run. They are the information the host needs to work with a game, not the game itself.

## Contributors

Everyone who is in this repository's history, and everyone who comes with a pull request: a game brought up, a device bug fixed, a document corrected. A report that a game runs counts too.

<!-- ALL-CONTRIBUTORS-LIST:START - Do not remove or modify this section -->
<!-- prettier-ignore-start -->
<!-- markdownlint-disable -->
<table>
  <tbody>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/shirai91"><img src="https://avatars.githubusercontent.com/u/8848513?v=4&size=100" width="100px" height="100px" alt="Tung Pham"/><br /><sub><b>Tung Pham</b></sub></a><br /><a href="https://github.com/zFitness/nx2Arm/commits?author=shirai91" title="Code">💻</a> <a href="https://github.com/zFitness/nx2Arm/commits?author=shirai91" title="Documentation">📖</a> <a href="https://github.com/zFitness/nx2Arm/commits?author=shirai91" title="Tests">⚠️</a> <a href="https://github.com/zFitness/nx2Arm/pulls?q=is%3Apr+reviewed-by%3Ashirai91" title="Reviewed Pull Requests">👀</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/zFitness"><img src="https://avatars.githubusercontent.com/u/41500499?v=4&size=100" width="100px" height="100px" alt="zfitness"/><br /><sub><b>zfitness</b></sub></a><br /><a href="https://github.com/zFitness/nx2Arm/commits?author=zFitness" title="Code">💻</a> <a href="https://github.com/zFitness/nx2Arm/commits?author=zFitness" title="Documentation">📖</a> <a href="https://github.com/zFitness/nx2Arm/commits?author=zFitness" title="Tests">⚠️</a> <a href="https://github.com/zFitness/nx2Arm/pulls?q=is%3Apr+reviewed-by%3AzFitness" title="Reviewed Pull Requests">👀</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/15622162922"><img src="https://avatars.githubusercontent.com/u/49612681?v=4&size=100" width="100px" height="100px" alt="15622162922"/><br /><sub><b>15622162922</b></sub></a><br /><a href="https://github.com/zFitness/nx2Arm/commits?author=15622162922" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/mijuu"><img src="https://avatars.githubusercontent.com/u/3092175?v=4&size=100" width="100px" height="100px" alt="Raymond"/><br /><sub><b>Raymond</b></sub></a><br /><a href="https://github.com/zFitness/nx2Arm/commits?author=mijuu" title="Code">💻</a> <a href="https://github.com/zFitness/nx2Arm/commits?author=mijuu" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/MWadstein"><img src="https://avatars.githubusercontent.com/u/5479920?v=4&size=100" width="100px" height="100px" alt="Mathew Wadstein"/><br /><sub><b>Mathew Wadstein</b></sub></a><br /><a href="https://github.com/zFitness/nx2Arm/commits?author=MWadstein" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/Lalop0000"><img src="https://avatars.githubusercontent.com/u/107295444?v=4&size=100" width="100px" height="100px" alt="Lalop0000"/><br /><sub><b>Lalop0000</b></sub></a><br /><a href="https://github.com/zFitness/nx2Arm/commits?author=Lalop0000" title="Code">💻</a> <a href="https://github.com/zFitness/nx2Arm/commits?author=Lalop0000" title="Tests">⚠️</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/sweard"><img src="https://avatars.githubusercontent.com/u/17636029?v=4&size=100" width="100px" height="100px" alt="sweard"/><br /><sub><b>sweard</b></sub></a><br /><a href="https://github.com/zFitness/nx2Arm/commits?author=sweard" title="Code">💻</a> <a href="https://github.com/zFitness/nx2Arm/commits?author=sweard" title="Tests">⚠️</a></td>
    </tr>
    <tr>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/xwd627917648"><img src="https://avatars.githubusercontent.com/u/46347882?v=4&size=100" width="100px" height="100px" alt="xwd627917648"/><br /><sub><b>xwd627917648</b></sub></a><br /><a href="https://github.com/zFitness/nx2Arm/commits?author=xwd627917648" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/JackyChenXY"><img src="https://avatars.githubusercontent.com/u/191228325?v=4&size=100" width="100px" height="100px" alt="MicroCool"/><br /><sub><b>MicroCool</b></sub></a><br /><a href="https://github.com/zFitness/nx2Arm/commits?author=JackyChenXY" title="Code">💻</a></td>
      <td align="center" valign="top" width="14.28%"><a href="https://github.com/BlackShenz"><img src="https://avatars.githubusercontent.com/u/22664619?v=4&size=100" width="100px" height="100px" alt="BlackShenz"/><br /><sub><b>BlackShenz</b></sub></a><br /><a href="https://github.com/zFitness/nx2Arm/commits?author=BlackShenz" title="Code">💻</a></td>
    </tr>
  </tbody>
</table>

<!-- markdownlint-restore -->
<!-- prettier-ignore-end -->

<!-- ALL-CONTRIBUTORS-LIST:END -->

## License

The code this repository owns and maintains — the porter, the desktop app, the phone app, the packaging, the docs and the nxnative engine tree this fork maintains — is GPL-3.0-or-later: [LICENSE](LICENSE). [NOTICE.md](NOTICE.md) says what those terms cover, who holds the copyright on what, and which upstream code this repository continues. The third-party code in the tree keeps its own license; every component is listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The phone app carries no further copyleft component: the frame generation is not in this build. The third-party components it does use are permissive, and each one is listed with its license text in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). What that means for the app is in [android/NOTICE.md](android/NOTICE.md).

## Acknowledgements

This project is one branch of a family, and it stands on other people's work:

- **[nx2android](https://github.com/shirai91/nx2android)** — the project this repository is built on: it ports a game on the PC and packages the APK; this repository is its phone side. Its maintainers and contributors are where the assistant's knowledge base comes from: several hundred of their pull requests, distilled into a diagnosis that ships with the app.
- **[seedds/nxnative](https://github.com/seedds/nxnative)** — the engine underneath it: the host that stands in for the console's services, the NVN-on-Vulkan replay, the shader translator, and the game profiles that many of these ports were brought up against. MIT licensed upstream; our fork of it, which lives in `nxnative/`, is GPL-3.0-or-later like the rest of this repository.
- **The nxnative contributors** — for the engine, the tooling and the profiles.
- **The maintainers of both upstreams** — for reviewing pull requests from strangers and keeping the door open for a branch like this one.
- **[NX2Apple](https://github.com/LNPANDY/NX2Apple)** — the Apple route of the same engine: the macOS builder and the shared iPhone/iPad library. Thanks for keeping the line alive on Apple devices.
- **[BananaNative](https://github.com/Raphix91/BananaNative)** — the branch that takes the engine to Android and runs a few Switch 2 games natively on a phone. Thanks for taking it further than we did.
- **[Mesa](https://www.mesa3d.org/)** — for Turnip, the Vulkan driver the app can download for Adreno GPUs.
- **Lossless Scaling** — for Lossless.dll, the frame generator the app can use; its resources are neither bundled here nor downloaded by us.
- **Everyone who filed an issue, sent a patch, wrote a game profile or translated the docs** — this branch stands on their work too.

Everything shipped in the tree keeps its own license; the index is [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Trademarks

Switch, NVN and the game names in this README are trademarks of Nintendo and of the respective publishers and developers; they are used here only to identify the games this tool is compatible with and to explain technical details. The screenshot is of the app itself, running the player's own game files. This project is not affiliated with, endorsed by or sponsored by them.
