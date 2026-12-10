#!/usr/bin/env python3
"""Apply conservative PortMaster runtime defaults to pinned FNF 0.8.6.

Keep default/shared assets ready for InitState, but load song/stage libraries
asynchronously. Skip the disabled video library and cache the selected note
style during the loading screen. Also disable verbose trace/file logging.
Gameplay timing, input bindings, and rendering code remain unchanged.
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
        '    addAssetLibrary("shared", shouldEmbed, shouldPreload);',
        '    addAssetLibrary("shared", shouldEmbed, true); // PortMaster: InitState.initialCache requires shared.',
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
if '    addAssetLibrary("shared", shouldEmbed, true); // PortMaster: InitState.initialCache requires shared.' not in source:
    raise SystemExit("The shared asset library must remain preloaded for InitState.initialCache.")
if "this.window.fullscreen = false;" in source:
    raise SystemExit("PortMaster desktop fullscreen override was not applied.")
if source.index("this.window.width = 0;") < source.index("this.window.width = 1280;"):
    raise SystemExit("Native fullscreen width must override the 1280px desktop default.")
if source.index("this.window.height = 0;") < source.index("this.window.height = 720;"):
    raise SystemExit("Native fullscreen height must override the 720px desktop default.")
if "PRELOAD_ALL.apply(this, !isWeb());" not in source:
    raise SystemExit("Unexpected upstream PRELOAD_ALL policy; refusing async loading patch.")

project.write_text(source)

loading = root / "source/funkin/ui/transition/LoadingState.hx"
if not loading.is_file():
    raise SystemExit(f"Pinned FNF LoadingState.hx not found: {loading}")
source = loading.read_text()

# PortMaster disables native video playback, so project.hxp does not register
# a videos library. The async loader must not request a library that is absent.
old_videos = "      checkLibrary('videos');"
new_videos = "      #if FEATURE_VIDEO_PLAYBACK\n      checkLibrary('videos');\n      #end"
if new_videos not in source:
    if source.count(old_videos) != 1:
        raise SystemExit("Unexpected LoadingState.hx: videos library check is not unique.")
    source = source.replace(old_videos, new_videos, 1)
if source.count(new_videos) != 1:
    raise SystemExit("Conditional videos-library patch verification failed.")

# Pre-cache the selected note style while the loading screen is visible.
anchor = """  function onLoad():Void
  {
    // Stop the instrumental."""
injected = """  function onLoad():Void
  {
    #if NO_PRELOAD_ALL
    if (playParams != null && !(playParams.minimalMode ?? false))
    {
      var chart = playParams.targetSong.getDifficulty(
        playParams.targetDifficulty ?? Constants.DEFAULT_DIFFICULTY,
        playParams.targetVariation ?? Constants.DEFAULT_VARIATION
      );
      if (chart != null)
      {
        var style = NoteStyleRegistry.instance.fetchEntry(chart.noteStyle ?? '');
        if (style == null) style = NoteStyleRegistry.instance.fetchDefault();
        funkin.FunkinMemory.cacheNoteStyle(style);
      }
    }
    #end

    // Stop the instrumental."""
if injected not in source:
    if source.count(anchor) != 1:
        raise SystemExit("Unexpected LoadingState.hx: onLoad anchor is not unique.")
    source = source.replace(anchor, injected, 1)
if source.count(injected) != 1:
    raise SystemExit("Async note-style preload patch verification failed.")

loading.write_text(source)

strumline = root / "source/funkin/play/notes/Strumline.hx"
if not strumline.is_file():
    raise SystemExit(f"Pinned FNF Strumline.hx not found: {strumline}")
source = strumline.read_text()

# NoteSplash and NoteHoldCover constructors build animation/frame metadata lazily.
# Prewarm the player's pools during PlayState setup, not on the first hit/hold.
splash_anchor = """    this.noteSplashes.zIndex = 50;
    this.add(this.noteSplashes);"""
splash_patch = """    this.noteSplashes.zIndex = 50;
    this.add(this.noteSplashes);

    #if PORTMASTER_GLES2
    if (isPlayer)
    {
      if (noteStyle.isNoteSplashEnabled())
      {
        for (_ in 0...NOTE_SPLASH_CAP)
        {
          var splash = new NoteSplash(noteStyle);
          splash.kill();
          this.noteSplashes.add(splash);
        }
      }
      if (noteStyle.isHoldNoteCoverEnabled())
      {
        for (_ in 0...KEY_COUNT)
        {
          var cover = new NoteHoldCover(noteStyle);
          cover.exists = false;
          cover.active = false;
          cover.visible = false;
          this.noteHoldCovers.add(cover);
        }
      }
    }
    #end"""
if splash_patch not in source:
    if source.count(splash_anchor) != 1:
        raise SystemExit("Unexpected Strumline.hx: note-effect pool anchor is not unique.")
    source = source.replace(splash_anchor, splash_patch, 1)
if source.count(splash_patch) != 1:
    raise SystemExit("Player note-effect pool prewarm patch verification failed.")

strumline.write_text(source)
print("PortMaster runtime defaults applied.")
print("default/shared preload at boot; songs/stages load asynchronously; video check guarded.")
print("player note-splash and hold-cover pools prewarmed before gameplay.")
