# Current continuation status — 2026-12-11

> This section supersedes the older checkpoint notes below. Do not treat commit #100 as the current code state.

## Active branch and build state

- Repository: `NinickGamerCraft/fnf-portmaster-vslice`
- Active branch: `fix/r36tmax-polish-after-148`
- Upstream FNF source remains pinned to `ee9d492becfc1178b2c80487167d09a880f90146` (V-Slice 0.8.6).
- Build #169 / Actions run `48867782171`: **success**.
- Builds triggered by intermediate commits #170 and #171 were superseded/cancelled by later pushes.
- Build #172 / Actions run `48871838123`: compiling the current code snapshot. This is the build to inspect before claiming the latest changes compile.
- CI compilation is not a substitute for testing on the R36T Max. No hardware validation should be claimed until the user tests the package.

## Device and compatibility target

- Primary target: R36T Max, ArkOS4Clone, square 720x720 display, ARM64, Mali GPU.
- Preserve safe feature detection and no-op behavior on devices without the R36T Max RGB MCU or rumble support (including R36S/R36H).
- Avoid per-frame shell commands, LED updates, or expensive logging. Keep hardware work off the render thread.

## Confirmed face-button intent

- Menus must retain the normal game mapping: A confirms and B backs out.
- Note lanes alone use the hardware correction: A/B and X/Y are swapped for note input.
- The SDL GO-Super X/Y normalization is global; Freeplay menu actions that use X/Y are compensated by the existing one-time UI migration.
- A new V3 note migration was added in the latest code to cover NOTE_UP/NOTE_LEFT, while V2 already covers NOTE_DOWN/NOTE_RIGHT. A follow-up V4 migration is still recommended to restore legacy ACCEPT/BACK saved bindings even when the old V1 flag is absent.
- Migrations must be one-time and must not rewrite custom multi-button bindings.

## RGB palette and hardware limitation

The requested software palette is:

| Event / lane | RGB |
| --- | --- |
| Left | `#9147D8` |
| Down | `#55D5F2` |
| Up | `#27BFA8` |
| Right | `#EF668C` |
| Miss | `#49205F` |

- Exact RGB values remain in the SDL gamepad LED path for controllers that expose `SDL_GameControllerSetLED`.
- The R36T Max joystick ring is exposed by ArkOS4Clone as `LED_TYPE=mcu_led`, not as the gamepad's SDL LED.
- The upstream ArkOS4Clone EmulationStation implementation enables GPIO 65, then runs `sudo mcu_led <preset>`. The launcher/runtime fixes now follow that initialization and privilege path, with detection so unsupported handhelds are left untouched.
- The `mcu_led` utility exposes named presets (Purple, Blue, Cyan, Red, Breathing_*, etc.), not arbitrary RGB values. Therefore the R36T Max ring can only approximate the exact hex palette through the documented interface unless the MCU protocol is separately reverse-engineered. Do not claim exact hex output from `mcu_led`.
- Sustain feedback should last for the charted hold duration, with a timer/token approach rather than a per-frame LED loop.

## Gameplay and UI status to verify

- Note splash scale/position and sustain-trail geometry need to match the note-style/receptor scale.
- Hold-cover/sustain splash must always exit after the hold; keep a bounded fallback lifetime if the normal end event is missed.
- Haptics should use Lime gamepad rumble, be exposed in Preferences, and be safely ignored on devices without rumble. Respect PortMaster's `DEVICE_HAS_RUMBLE` capability when available and guard unsupported calls.
- HUD scale, Freeplay layout/scale, Newgrounds attribution/logo spacing, and Story Mode LevelProp vertical offsets still require R36T Max visual validation.
- Some songs reportedly fail to load; inspect `conf/fnf-runtime.log` for library/audio load errors before assuming the Result screen is broken.
- ResultState and song-end logging already exist. If a completed song does not open results, use the runtime log to identify whether `moveToResultsScreen`, ResultState construction, or ResultState.create was reached.
- Current frame-hitch telemetry logs only frames above 80 ms; consider lowering the threshold (with throttling) to capture 30 FPS menu frames and smaller gameplay stutters.

## Recent commits after #169

The active branch includes focused commits for:
- Completing X/Y note-lane defaults and a one-time saved-binding migration.
- Initializing the R36T Max MCU LED through GPIO 65 and the ArkOS privilege path.
- Invoking the detected MCU LED backend from the worker thread.
- Scaling sustain-trail custom geometry instead of relying on FlxSprite.scale.

## Next actions

1. Inspect build #172 result and fix any compile errors before adding more changes.
2. Add a one-time migration that restores stock A-confirm/B-back menu bindings for legacy saves, independent of the old V1 flag.
3. Make LED feedback duration-aware for sustains; add safe rumble capability checks and exception handling.
4. Correct splash scaling to include the note-style receptor scale; add a bounded hold-cover fallback.
5. Improve Freeplay/HUD/title/story layout and frame-hitch telemetry.
6. Add non-blocking diagnostics for failed song audio/library loads, then use device logs to diagnose songs and ResultState.
7. Rebuild, then ask for a real R36T Max test. Never describe a CI-only result as hardware-tested.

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
