#!/usr/bin/env python3
"""Apply only low-risk PortMaster runtime defaults to pinned FNF 0.8.6.

This deliberately preserves upstream asset preloading and LoadingState behavior.
The only changes disable verbose console/file tracing, which upstream documents
as a substantial performance cost. Gameplay timing and input bindings remain
unchanged. On square displays, only camGame expands; camHUD and the original
logical gameplay layout remain fixed.
"""
from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
project = root / "project.hxp"

if not project.is_file():
    raise SystemExit(f"Pinned FNF project.hxp not found: {project}")

source = project.read_text()

patches = (
    (
        "    FEATURE_LOG_TRACE.apply(this, true);",
        "    FEATURE_LOG_TRACE.apply(this, false); // PortMaster: avoid trace overhead.",
    ),
    (
        "    FEATURE_DEBUG_FILE_LOGGING.apply(this, FEATURE_DEBUG_FUNCTIONS.isEnabled(this));",
        "    FEATURE_DEBUG_FILE_LOGGING.apply(this, false); // PortMaster: avoid file I/O overhead.",
    ),
)

for original, replacement in patches:
    if replacement in source:
        continue
    count = source.count(original)
    if count != 1:
        raise SystemExit(
            f"Unexpected pinned project.hxp: expected one occurrence of {original!r}, found {count}"
        )
    source = source.replace(original, replacement, 1)

for _, replacement in patches:
    if source.count(replacement) != 1:
        raise SystemExit(f"PortMaster runtime patch verification failed: {replacement}")

if "FEATURE_LOG_TRACE.apply(this, true);" in source:
    raise SystemExit("Verbose trace logging remains enabled.")
if "FEATURE_DEBUG_FILE_LOGGING.apply(this, FEATURE_DEBUG_FUNCTIONS.isEnabled(this));" in source:
    raise SystemExit("Debug file logging policy was not replaced.")

project.write_text(source)

playstate = root / "source/funkin/play/PlayState.hx"
if not playstate.is_file():
    raise SystemExit(f"Pinned FNF PlayState.hx not found: {playstate}")
source = playstate.read_text()

# Keep the 16:9 HUD overlay untouched. Expand only the stage/character camera
# to a square viewport, revealing more world above and below the original
# composition. The negative viewport Y cancels FullScreenScaleMode's centered
# letterbox offset; FlxG.width/height are never changed.
camera_anchor = "    camTransition = new FunkinCamera('playStateCamTransition');"
camera_patch = """    camTransition = new FunkinCamera('playStateCamTransition');

    #if PORTMASTER_SQUARE_VIEW
    if (FlxG.stage.stageWidth == FlxG.stage.stageHeight)
    {
      final extraHeight:Int = FlxG.width - FlxG.height;
      camGame.setSize(FlxG.width, FlxG.height + extraHeight);
      camGame.setPosition(0, -extraHeight / 2);
    }
    #end"""
if camera_patch not in source:
    if source.count(camera_anchor) != 1:
        raise SystemExit("Unexpected PlayState.hx: camera initialization anchor is not unique.")
    source = source.replace(camera_anchor, camera_patch, 1)
if source.count(camera_patch) != 1:
    raise SystemExit("Square camera expansion patch verification failed.")
if "camHUD.setSize" in camera_patch or "FlxG.height =" in camera_patch:
    raise SystemExit("Square view patch must not modify the HUD or logical game dimensions.")

playstate.write_text(source)
print("PortMaster low-overhead defaults applied.")
print("Square display: camGame expanded; camHUD and FlxG logical dimensions preserved.")
