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
    (
        """    if (isDesktop())
    {
      this.window.orientation = Orientation.LANDSCAPE;
      this.window.fullscreen = false;
      this.window.resizable = true;
      this.window.vsync = false;
    }""",
        """    if (isDesktop())
    {
      this.window.orientation = Orientation.LANDSCAPE;
      // PortMaster KMSDRM uses a fullscreen surface at the native display size.
      this.window.fullscreen = true;
      this.window.resizable = false;
      this.window.borderless = true;
      this.window.width = 0;
      this.window.height = 0;
      this.window.vsync = false;
    }""",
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
if "this.window.fullscreen = false;" in source:
    raise SystemExit("PortMaster desktop fullscreen override was not applied.")
if source.index("this.window.width = 0;") < source.index("this.window.width = 1280;"):
    raise SystemExit("Native fullscreen width must override the 1280px desktop default.")
if source.index("this.window.height = 0;") < source.index("this.window.height = 720;"):
    raise SystemExit("Native fullscreen height must override the 720px desktop default.")
if "this.window.fullscreen = true;" not in source:
    raise SystemExit("PortMaster fullscreen configuration was not applied.")

project.write_text(source)

playstate = root / "source/funkin/play/PlayState.hx"
if not playstate.is_file():
    raise SystemExit(f"Pinned FNF PlayState.hx not found: {playstate}")
source = playstate.read_text()

# Keep the 16:9 HUD overlay untouched. Expand only the stage/character camera
# to a square viewport, revealing more world above and below the original
# composition. The negative viewport Y cancels FullScreenScaleMode's centered
# letterbox offset; FlxG.width/height are never changed.
camera_anchor = "    camGame = new FunkinCamera('playStateCamGame');"
camera_patch = """    #if PORTMASTER_SQUARE_VIEW
    final isSquareDisplay:Bool = FlxG.stage.stageWidth == FlxG.stage.stageHeight;
    final gameCameraHeight:Int = isSquareDisplay ? FlxG.width : FlxG.height;
    final gameCameraY:Int = isSquareDisplay ? Std.int((FlxG.height - FlxG.width) / 2) : 0;
    #else
    final gameCameraHeight:Int = FlxG.height;
    final gameCameraY:Int = 0;
    #end
    camGame = new FunkinCamera('playStateCamGame', 0, gameCameraY, FlxG.width, gameCameraHeight);"""
if camera_patch not in source:
    if source.count(camera_anchor) != 1:
        raise SystemExit("Unexpected PlayState.hx: game camera constructor anchor is not unique.")
    source = source.replace(camera_anchor, camera_patch, 1)
if source.count(camera_patch) != 1:
    raise SystemExit("Square camera constructor patch verification failed.")
if "camGame.setSize" in source or "camHUD.setSize" in source:
    raise SystemExit("Square camera must be sized in the constructor so internal render targets match.")

playstate.write_text(source)
print("PortMaster low-overhead defaults applied.")
print("Square display: camGame expanded; camHUD and FlxG logical dimensions preserved.")
