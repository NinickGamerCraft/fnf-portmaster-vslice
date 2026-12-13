# Current continuation status — 2026-12-13

> This section is the current source-of-truth checkpoint. Historical notes below are retained for context and must not be mistaken for the active branch state.

## Repository and validation

- Repository: `NinickGamerCraft/fnf-portmaster-vslice`
- Active branch: `fix/led-pulse-release-window`
- Upstream: Friday Night Funkin' V-Slice 0.8.6, pinned to `ee9d492becfc1178b2c80487167d09a880f90146`.
- Last completed successful build before the current follow-up series: **#231**, commit `34e36e38b933ecb980a5383f66a153f7d36cbadf`.
- Follow-up commits are being validated cumulatively. The latest package/runtime validation run is **#237**, commit `75ed1df4c5e29fd6fae95587f7832bbf131c675a`; it was queued when this checkpoint was written.
- Builds #232–#236 were superseded/cancelled by newer pushes; do not count them as successful validation.
- A successful CI compile is not R36T Max hardware validation.

## Device target and compatibility

- Primary target: R36T Max, ArkOS4Clone, 720×720, AArch64, Mali-G31, KMSDRM/GLES2.
- Unsupported handhelds must keep running with Null LED and no-rumble behavior. Do not assume R36S/R36H expose the R36T Max MCU LED.
- Keep hardware work off the render thread; no per-frame shell calls, LED updates, or expensive logs.

## Controls and input

- Menus retain normal controls: A confirms and B backs out.
- Only gameplay note lanes receive the device correction: A/B and X/Y are swapped.
- One-time V4 migration repairs legacy ACCEPT/BACK defaults even when the older V1 flag is absent; it changes only untouched single-button stock bindings and preserves custom multi-button bindings.
- GO-Super X/Y SDL normalization remains scoped to the exact controller GUID and is compensated for Freeplay menu actions.

## LED behavior

- `Dynamic RGB Console Colors` is a persistent enable/disable option.
- `LED Feedback Mode` offers Dynamic Colors and White Beat.
- Dynamic mode handles directional note colors, chord flashes, miss feedback, sustain ownership/release, menu/title/preview feedback, and cyan Game Over BPM pulses.
- White Beat is strictly BPM-only: title/menu/loading/preview/song/Game Over beat callbacks flash white; note hits, misses, sustained-lane colors, and non-beat confirmations are suppressed. Dynamic Colors retains directional hits, purple miss feedback, and cyan Game Over beats.
- Tap flashes now scale from the current step duration and are clamped to 150–240 ms to avoid lingering across multiple beats.
- LED transitions use a bounded FIFO; OFF requests supersede stale queued colors. Idle/exit cleanup requests OFF.
- The ArkOS `mcu_led` interface exposes named presets, not arbitrary hex values. The R36T Max ring therefore approximates the software palette; do not claim exact hex reproduction on the MCU path. The current abstraction has `McuPortMasterLedBackend` plus a safe `NullPortMasterLedBackend`; a generic SDL gamepad RGB backend is not implemented in this pinned Lime build.

## Gameplay, UI, and performance changes already present in the patch set

- Sustain trails use custom-geometry scaling; note splashes inherit note-style/receptor scale and have bounded lifetimes.
- Hold-cover start/end callbacks are guarded against stale pooled sprites; sustain LEDs are released on early release, completion, and strumline cleanup.
- Note/hold/splash/cover pools are prewarmed; the rain shader drops one far-detail layer on Mali-G31; camera blend buffers and per-note shaders are lazy.
- Freeplay, Story, Character Select, title/Newgrounds attribution, judgement/combo popups, and HUD have square-screen layout adjustments.
- Results code isolates missing optional mod character metadata/art and falls back to safe default assets/music.
- Haptics use Lime/SDL rumble with a Preferences option and safe capability/error handling.

## Startup crash diagnostics and package layout

- Boot checkpoints now distinguish InitState/cache work from TitleState creation and title-intro startup.
- The FNF crash handler now preserves a fatal-error flag; Main exits nonzero after an uncaught/critical crash instead of masking it as a normal `Sys.exit(0)`.
- The PortMaster launcher forwards newly created `logs/crash*.log` reports into `conf/fnf-runtime.log` and records memory/kernel crash evidence.
- CI now has an ARM64 Xvfb startup smoke test that must reach `TitleState.startIntro`. This is a Linux software-rendered smoke test, not a KMSDRM/Mali hardware test.
- The PortMaster ZIP must have exactly the manifest layout: launcher at archive root plus the `fnfslice/` game directory. It excludes proprietary assets; users supply the official 0.8.6 `assets/` directory.

## Still not honestly hardware-verified

- Startup on the actual R36T Max KMSDRM/GLES2 stack.
- The previously reported Mommy Mearest/song and Results crashes.
- Real-device frame pacing, song loading, input feel, rumble, LED timing/presets, and final visual alignment.
- These are not to be marked fixed solely because the source compiles or an Xvfb smoke test passes. Preserve the runtime logs so a device failure can be traced to its actual crash report instead of a misleading zero exit status.

---

# R36T Max port: commit reassessment

This branch is based on the last CI-successful build, `e136a93` (workflow run #100). It does not rewrite or delete published history.

## Earlier work

| Build / commit | Decision | Reason |
|---|---|---|
| #95 `ada28297` | Retain as baseline | Last earlier device-oriented baseline reported as CI-successful. |
| #96 `29e01e18` | Do not treat as independently validated | Workflow was cancelled. Its loading-screen changes are inherited only through the #100 baseline. |
| #97 `04004241` | Superseded | The isolated 1.30x camera zoom did not distinguish square-canvas compensation from artistic zoom. Replaced by the independent factors in the new camera patch. |
| #98 `5dfe5a5a` | Do not treat as independently validated; replace scale value | CI stopped in patch application: the Save.hx Middle Scroll default anchor matched twice. Its Middle Scroll implementation is present in the #100 baseline; its 1.15x lane scale is superseded by 1.25x in this branch. |
| #99 `6c05aad1` | Do not treat as independently validated; lifecycle fix superseded | CI stopped at the same Save.hx anchor before compilation. Its finite splash/end-animation changes are present in the #100 baseline; the new lifecycle patch makes hold-cover cleanup idempotent and null-safe. |
| #100 `e136a93a` | Retain as build baseline, not as device validation | CI succeeded, but the R36T Max test still reported stutter, small HUD, ineffective perceived zoom, and Game Over crashes. |

The #98/#99 failures were **patch-application failures**, not compiler failures. The exact log was: `Save.hx (Middle Scroll save default): expected one anchor, found 2`. #100 repaired the ambiguous anchor and produced the successful CI baseline.

## New focused commits

| Commit | Responsibility |
|---|---|
| `44e5ea6b` | Make NoteHoldCover cleanup idempotent; detach the hold-note reference safely and guard animation callbacks. |
| `665bbbbe` | Separate square-canvas compensation from the requested 1.30x artistic zoom, including Camera Zoom events. |
| `fa62baed` | Increase both gameplay strumline scales to 1.25x while retaining the separate player/opponent layout and Middle Scroll preference. |
| `24ceafd1` | Reuse judgement and combo sprites rather than rebuilding and destroying them for every note hit. |
| `209fbd92` | Enlarge Freeplay capsule groups and Story level titles on square displays; scale the Freeplay hit target with its visuals. |
| `0b0d6929` | Scale health bar, score text, and health icons independently of gameplay lanes. |
| `dc73732c` | Keep HXCPP pointer/stack diagnostics in debug builds, not release builds, to remove their documented release overhead. |

## Validation policy

A successful CI build proves only that the source patches apply and the ARM64 package compiles. It does not prove frame pacing, visual composition, input hitboxes, or video playback on the R36T Max. The latest cumulative build run must pass before this branch is considered compile-validated; device behavior must be tested separately.
