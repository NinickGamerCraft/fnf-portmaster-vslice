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
