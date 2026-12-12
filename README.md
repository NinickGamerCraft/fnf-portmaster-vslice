# Friday Night Funkin' V-Slice — PortMaster ARM64

Experimental native ARM64 build of Friday Night Funkin' V-Slice 0.8.6 for Linux handhelds, initially targeting the R36T Max / ArkOS with KMSDRM and GLES2.

## Packages

The GitHub Actions artifact contains:

- `fnf-0.8.6-linux-arm64-bundled.tar.gz`: raw game runtime folder.
- `fnfslice.zip`: local PortMaster package with the launcher name **Friday Night Funkin' V-Slice** and EmulationStation metadata.

The game assets are proprietary and are intentionally not redistributed. Copy the `assets` directory from your own official FNF 0.8.6 Linux release into `fnfslice/fnfslice/assets` after installing the PortMaster package.

The EmulationStation image path points to `fnfslice/assets/preload/images/logoBumpin.png`, so the official title-logo asset appears after the user-supplied assets are present. The PortMaster package does not bundle a screenshot or proprietary artwork and is not an official PortMaster repository submission.

## Display layout

On a square KMSDRM display, the game uses a square logical canvas for menus, HUD and results. The gameplay camera is handled separately: it zooms into the original 16:9 world view instead of exposing extra stage space at the bottom. Main menu, title, options background, Freeplay transitions and results are adapted to the square canvas without stretching the game world.

## Performance and compatibility

- Upstream asset preloading remains enabled. The experimental asynchronous preload branch was not merged because its results-screen loading regression has not been ruled out.
- Trace and debug-file logging are disabled.
- FunkinCamera's expensive blend-fallback render buffers are allocated lazily.
- Player note, hold-trail, splash and hold-cover pools are prewarmed to reduce first-hit allocations.
- Per-note HSV shaders are created only when a note actually needs hue/desaturation; normal notes avoid unused shader allocations.
- PortMaster uses native rendering for advanced blend modes instead of the expensive full-screen blend-shader composite; shader-required INVERT remains enabled. A few advanced blend effects may look simpler.
- The GO-Super SDL mapping is normalized for the X/Y face-button order used by this build.
- Polymod mod support remains enabled. The launcher creates `fnfslice/mods`; put compatible mods there, beside the `Funkin` executable.
- The game's default framerate cap is 60 FPS and unlocked framerate defaults off. No artificial audio/input offset is forced; calibrate with the built-in Audio/Visual Offset setting if needed.
- Native video playback/cutscenes remain disabled because the PortMaster runtime does not provide the upstream VLC dependency.

The CI build verifies the ARM64 binaries and launcher syntax. It cannot replace a visual/runtime test on the handheld; the square layout and performance changes still need an on-device confirmation.


## PortMaster runtime feedback and diagnostics

- The R36T Max uses the detected `mcu_led` backend; devices without a verified LED backend use a safe no-op backend.
- `Dynamic RGB Console Colors` can be disabled in Preferences. The LED feedback mode offers lane/dynamic colors or white BPM pulses during gameplay and Freeplay previews.
- LED feedback uses short solid-color pulses (not breathing presets) and clears between beats. Menu beats flash yellow/orange, the title screen cycles purple/blue/white, loading/selection flashes white, Game Over pulses cyan on its music beats, and note-hit pulses are not extended by sustain length.
- Runtime diagnostics (audio fallback, LED preset errors, slow-frame reports, and Results warnings) are written to `fnfslice/conf/fnf-runtime.log` on each launch.
- Only mods compatible with FNF V-Slice 0.8.6 and its Polymod format are supported; mods for other engines are not interchangeable.


## Recent gameplay feedback fixes

- Tap-note RGB feedback uses a short solid-color flash; sustain notes keep their lane color active for the actual held-note interval and clear on release, completion, cleanup, or RGB disable.
- Simultaneous sustains are tracked independently, including overlapping holds on the same lane.
- Notes that become overdue during a normal frame hitch are spawned for the regular miss judgement instead of being silently discarded. Intentional song seeks still advance directly to the appropriate chart position.
