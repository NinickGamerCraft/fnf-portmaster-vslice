# PortMaster video playback investigation

## Confirmed dependency chain

- FNF 0.8.6 pins `hxvlc` 2.3.0 in `hmm.json`.
- FNF's native cutscene path uses `FunkinVideoSprite`, which is backed by `hxvlc`.
- `hxvlc` is a Haxe/OpenFL wrapper around **libVLC**. Its Linux documentation requires the distro's VLC packages (including `libvlc-dev` and `libvlccore-dev` on Debian-family systems).
- The Linux section of the hxvlc extension does not bundle VLC or its plugins. Enabling `FEATURE_VIDEO_PLAYBACK` alone is therefore not a complete PortMaster runtime solution.
- The pinned assets submodule (`9300719cb261d23f72344807055be6d109c9949c`) contains the cutscene files under `videos/videos/`. Its `encoding_info.txt` recommends H.265/x265 video and AAC audio. That file describes encoding, not a Linux compile driver or a PortMaster runtime package.

## Stable-build decision

Keep `-DNO_FEATURE_VIDEO_PLAYBACK` in the stable ARM64 build and keep the CI check that rejects an accidental `libvlc` dependency. Removing the define without supplying the complete runtime would produce a binary that may compile but cannot reliably start video on ArkOS.

## Requirements for a separate video experiment

A video-enabled artifact must be isolated from the stable artifact and must:

1. Build the pinned hxvlc 2.3.0 against ARM64 libVLC development headers/libraries.
2. Bundle the matching ARM64 libVLC, libvlccore, VLC plugin modules, and every non-system transitive dependency required by those modules.
3. Set a package-local `LD_LIBRARY_PATH` and `VLC_PLUGIN_PATH` without changing the stable launch path.
4. Verify that the bundled plugin set includes the demuxers and H.265/AAC decoders required by the pinned videos.
5. Test actual video rendering, audio synchronization, memory use, and decode performance on the R36T Max.

Do not merge an experimental video binary into the default package until those runtime checks pass. The stable package remains playable without cutscenes in the meantime.
