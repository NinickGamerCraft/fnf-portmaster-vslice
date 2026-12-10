# Friday Night Funkin' V-Slice — PortMaster ARM64

Experimental native ARM64 build of Friday Night Funkin' V-Slice 0.8.6 for Linux handhelds, initially targeting the R36T Max / ArkOS with KMSDRM and GLES2.

## Packages

The GitHub Actions artifact contains:

- `fnf-0.8.6-linux-arm64-bundled.tar.gz`: raw game runtime folder.
- `fnfslice.zip`: local PortMaster package with the launcher name **Friday Night Funkin' V-Slice** and EmulationStation metadata.

The game assets are proprietary and are intentionally not redistributed. Copy the `assets` directory from your own official FNF 0.8.6 Linux release into `fnfslice/fnfslice/assets` after installing the PortMaster package.

The EmulationStation image path points to `fnfslice/assets/preload/images/logoBumpin.png`, so the official logo appears after the user-supplied assets are present. The PortMaster package does not bundle a screenshot or proprietary artwork and is not an official PortMaster repository submission.

## Display layout

On a square KMSDRM display, the game uses a square logical canvas for menus, HUD and results. The gameplay camera is handled separately: it zooms into the original 16:9 world view instead of exposing extra stage space at the bottom. The UI is not stretched to fill the square; layout positions are recalculated against the square canvas.

## Performance and compatibility

- Upstream asset preloading remains enabled. The experimental asynchronous preload branch was not merged because its results-screen loading regression has not been ruled out.
- Trace and debug-file logging are disabled.
- FunkinCamera's expensive blend-fallback render buffers are allocated lazily.
- Player note-splash and hold-cover pools are prewarmed to reduce first-hit allocation spikes.
- The GO-Super SDL mapping is normalized for the X/Y face-button order used by this build.
- Native video playback/cutscenes remain disabled because the PortMaster runtime does not provide the upstream VLC dependency.

The CI build verifies the ARM64 binaries and launcher syntax. It cannot replace a visual/runtime test on the handheld; the square layout and performance changes still need an on-device confirmation.
