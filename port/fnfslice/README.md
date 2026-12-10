# Friday Night Funkin' V-Slice — PortMaster

This is an experimental AArch64/KMSDRM build for compatible Linux handhelds.

## Install the official assets

The package intentionally excludes proprietary game assets.

1. Obtain the official Friday Night Funkin' 0.8.6 Linux release.
2. Copy its complete `assets` directory into the nested `fnfslice` directory beside the `Funkin` executable.
3. Launch **Friday Night Funkin' V-Slice** from PortMaster.

The EmulationStation metadata uses the official title-logo asset at `fnfslice/assets/preload/images/logoBumpin.png`; it appears after the assets are copied.

## Mods

Polymod support is enabled. Put compatible mod folders in `fnfslice/mods`, beside the `Funkin` executable. The launcher creates this directory automatically.

## Notes

- Targeted at AArch64 handhelds using KMSDRM/GLES2.
- The default game framerate cap is 60 FPS; unlocked framerate defaults off.
- Advanced blend modes use the lightweight native path on PortMaster; some visual blending may be simplified to avoid expensive shader compositing.
- Native video playback/cutscenes are disabled.
- Desktop debug/editor menus, Newgrounds online integration, Discord RPC, screenshots and drag/drop are disabled to reduce unused code and assets; Polymod mods remain enabled.
- The GO-Super SDL X/Y mapping is normalized by the runtime launcher.
- This local package does not include a screenshot because official artwork is not redistributed. A 640x480 screenshot and device testing are still required before any official PortMaster submission.
