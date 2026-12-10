#!/usr/bin/env python3
"""Apply conservative PortMaster-only runtime defaults to pinned FNF 0.8.6."""
from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
project = root / "project.hxp"
loading = root / "source/funkin/ui/transition/LoadingState.hx"

if not project.is_file() or not loading.is_file():
    raise SystemExit("Expected pinned FNF project.hxp and LoadingState.hx.")

# Disable upstream's high-volume trace logging; keep error/file logging intact.
source = project.read_text()
old = "    FEATURE_LOG_TRACE.apply(this, true);"
new = "    FEATURE_LOG_TRACE.apply(this, false); // PortMaster: avoid trace overhead."
if new not in source:
    if source.count(old) != 1:
        raise SystemExit("Unexpected project.hxp: FEATURE_LOG_TRACE anchor is not unique.")
    source = source.replace(old, new, 1)
if source.count(new) != 1:
    raise SystemExit("Trace logging patch verification failed.")
if "FEATURE_DEBUG_FILE_LOGGING.apply(this, FEATURE_DEBUG_FUNCTIONS.isEnabled(this));" not in source:
    raise SystemExit("Unexpected debug file logging policy; refusing patch.")
project.write_text(source)

# NO_PRELOAD_ALL makes LoadingState asynchronously load song audio and the
# shared/stage libraries before entering PlayState. Upstream's async branch
# omitted note-style pre-caching, so restore it while the loading screen is up.
source = loading.read_text()
anchor = """  function onLoad():Void
  {
    // Stop the instrumental."""
injected = """  function onLoad():Void
  {
    #if NO_PRELOAD_ALL
    // Keep note textures out of the first gameplay frames on low-power devices.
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

print("Validated PortMaster trace and asynchronous song-loading patches.")
