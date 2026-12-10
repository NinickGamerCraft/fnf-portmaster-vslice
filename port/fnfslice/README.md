# Friday Night Funkin' V-Slice — PortMaster

This is an experimental AArch64/KMSDRM build for compatible Linux handhelds.

## Install the official assets

The package intentionally excludes proprietary game assets.

1. Obtain the official Friday Night Funkin' 0.8.6 Linux release.
2. Copy its complete `assets` directory into the nested `fnfslice` directory beside the `Funkin` executable.
3. Launch **Friday Night Funkin' V-Slice** from PortMaster.

The EmulationStation metadata uses the official title logo at `fnfslice/assets/preload/images/logoBumpin.png`; it appears after the assets are copied.

## Notes

- Targeted at AArch64 handhelds using KMSDRM/GLES2.
- Native video playback/cutscenes are disabled.
- The GO-Super SDL X/Y mapping is normalized by the runtime launcher.
- This local package does not include a screenshot because official artwork is not redistributed. A 640x480 screenshot and device testing are still required before any official PortMaster submission.
