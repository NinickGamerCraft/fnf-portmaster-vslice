#!/usr/bin/env python3
"""Apply only low-risk PortMaster runtime defaults to pinned FNF 0.8.6.

Keep shared assets preloaded and load song/stage libraries on demand. Square displays use
an actual square logical UI canvas while the stage camera crops the original
16:9 world view. Camera blend buffers are allocated only when a fallback blend
shader is really needed; player note/hold pools are prewarmed and per-note HSV shaders are lazy-created to avoid first-hit spikes.
"""
from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
project = root / "project.hxp"

if not project.is_file():
    raise SystemExit(f"Pinned FNF project.hxp not found: {project}")

# Some PortMaster-specific patches are intentionally authored near their feature
# definitions below; make the strict patch helper available before those calls.
def portmaster_patch_file(relative_path, original, replacement, label):
    path = root / relative_path
    if not path.is_file():
        raise SystemExit(f"Missing {relative_path} for {label}")
    text = path.read_text()
    if replacement not in text:
        count = text.count(original)
        if count != 1:
            raise SystemExit(f"Unexpected {relative_path} ({label}): expected one anchor, found {count}")
        text = text.replace(original, replacement, 1)
    if text.count(replacement) != 1:
        raise SystemExit(f"Verification failed for {relative_path} ({label})")
    path.write_text(text)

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
        '    addAssetLibrary("shared", false, false); // PortMaster: register shared metadata lazily; do not preload the library.',
        (
            '    addAssetPath("assets/shared", "assets", "shared", ["*"], exclude, shouldEmbed, "assets");',
            '    addAssetPath("assets/shared", "assets", "shared", ["*"], exclude, false, "assets"); // PortMaster: load shared assets on demand.',
        ),
    ),
    (
        "    FEATURE_DEBUG_FUNCTIONS.apply(this, isDebug() || GITHUB_BUILD.isEnabled(this));",
        "    FEATURE_DEBUG_FUNCTIONS.apply(this, false); // PortMaster: release handheld build.",
    ),
    (
        "    FEATURE_RESULTS_DEBUG.apply(this, isDebug() || GITHUB_BUILD.isEnabled(this));",
        "    FEATURE_RESULTS_DEBUG.apply(this, false); // PortMaster: no result debug overlay.",
    ),
    (
        "    FEATURE_DISCORD_RPC.apply(this, isDesktop() && !FEATURE_DEBUG_FUNCTIONS.isEnabled(this));",
        "    FEATURE_DISCORD_RPC.apply(this, false); // PortMaster: no desktop Discord client.",
    ),
    (
        "    FEATURE_NEWGROUNDS.apply(this, true);",
        "    FEATURE_NEWGROUNDS.apply(this, false); // PortMaster: offline handheld build.",
    ),
    (
        "    FEATURE_DEBUG_MENU.apply(this, !(isWeb() || isMobile()));",
        "    FEATURE_DEBUG_MENU.apply(this, false); // PortMaster: no debug menu.",
    ),
    (
        "    FEATURE_ANIMATION_EDITOR.apply(this, !(isWeb() || isMobile()));",
        "    FEATURE_ANIMATION_EDITOR.apply(this, false); // PortMaster: no editor UI.",
    ),
    (
        "    FEATURE_CHART_EDITOR.apply(this, !(isWeb() || isMobile()));",
        "    FEATURE_CHART_EDITOR.apply(this, false); // PortMaster: no editor UI.",
    ),
    (
        "    FEATURE_STAGE_EDITOR.apply(this, !(isWeb() || isMobile()));",
        "    FEATURE_STAGE_EDITOR.apply(this, false); // PortMaster: no editor UI.",
    ),
    (
        "    FEATURE_SCREENSHOTS.apply(this, isDesktop());",
        "    FEATURE_SCREENSHOTS.apply(this, false); // PortMaster: desktop screenshot API unavailable.",
    ),
    (
        "    FEATURE_FILE_DROP.apply(this, !isMobile());",
        "    FEATURE_FILE_DROP.apply(this, false); // PortMaster: no desktop drag/drop.",
    ),
    (
        "    FEATURE_DEBUG_DISPLAY.apply(this, !isMobile() || FEATURE_DEBUG_FUNCTIONS.isEnabled(this));",
        "    FEATURE_DEBUG_DISPLAY.apply(this, true); // PortMaster: expose the built-in FPS/debug display option.",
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
if '    addAssetLibrary("shared", false, false); // PortMaster: register shared metadata lazily; do not preload the library.' not in source:
    raise SystemExit("The shared asset library must be registered lazily for PortMaster.")
if "PRELOAD_ALL.apply(this, !isWeb());" not in source:
    raise SystemExit("Unexpected upstream PRELOAD_ALL policy; refusing async loading patch.")
if "this.window.fullscreen = false;" in source:
    raise SystemExit("PortMaster desktop fullscreen override was not applied.")
if source.index("this.window.width = 0;") < source.index("this.window.width = 1280;"):
    raise SystemExit("Native fullscreen width must override the 1280px desktop default.")
if source.index("this.window.height = 0;") < source.index("this.window.height = 720;"):
    raise SystemExit("Native fullscreen height must override the 720px desktop default.")
if "this.window.fullscreen = true;" not in source:
    raise SystemExit("PortMaster fullscreen configuration was not applied.")

project.write_text(source)

# Emit release-safe boot checkpoints. The upstream trace feature is disabled on
# PortMaster, so these Sys.println breadcrumbs locate startup crashes without
# enabling verbose tracing or adding per-frame I/O.
portmaster_patch_file(
    "source/funkin/InitState.hx",
    """  override public function create():Void
  {
    // Setup a bunch of important Flixel stuff.""",
    """  override public function create():Void
  {
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] shared library manifest load begin');
    openfl.utils.Assets.loadLibrary('shared').onComplete(function(_)
    {
      Sys.println('[PortMaster][Boot] shared library manifest load complete');
      initializePortMasterGame();
    }).onError(function(error:Dynamic)
    {
      Sys.println('[PortMaster][Boot][FATAL] shared library manifest load failed: ' + Std.string(error));
      Sys.exit(1);
    });
    #else
    initializePortMasterGame();
    #end
  }

  function initializePortMasterGame():Void
  {
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] InitState.create begin');
    #end
    // Setup a bunch of important Flixel stuff.""",
    "load shared manifest before core initialization without preloading all shared assets"
)
portmaster_patch_file(
    "source/funkin/InitState.hx",
    """    setupShit();

    // Load player options from save data.""",
    """    setupShit();
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] setupShit complete');
    #end

    // Load player options from save data.""",
    "log core setup completion"
)
portmaster_patch_file(
    "source/funkin/InitState.hx",
    """    PlayerSettings.init();

    startGame();""",
    """    PlayerSettings.init();
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] preferences and controls ready');
    #end

    startGame();
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] startGame dispatched');
    #end""",
    "log preferences and initial state dispatch"
)
portmaster_patch_file(
    "source/funkin/InitState.hx",
    """    trace('Parsing game data...');""",
    """    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] parsing registries begin');
    #end
    trace('Parsing game data...');""",
    "log registry parsing start"
)
portmaster_patch_file(
    "source/funkin/InitState.hx",
    """    CharacterDataParser.loadCharacterCache();

    NoteKindManager.initialize();""",
    """    CharacterDataParser.loadCharacterCache();
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] registries and character cache ready');
    #end

    NoteKindManager.initialize();""",
    "log registry and character cache completion"
)
portmaster_patch_file(
    "source/funkin/InitState.hx",
    """    ModuleHandler.callOnCreate();

    funkin.input.Cursor.hide();""",
    """    ModuleHandler.callOnCreate();
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] module callbacks ready');
    #end

    funkin.input.Cursor.hide();""",
    "log module initialization completion"
)
portmaster_patch_file(
    "source/funkin/InitState.hx",
    """    funkin.FunkinMemory.initialCache();
    #end""",
    """    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] initial asset cache begin');
    #end
    funkin.FunkinMemory.initialCache();
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] initial asset cache complete');
    #end
    #end""",
    "log initial cache boundaries"
)

# Add a second startup boundary after InitState: this distinguishes failures in
# the loading cache from failures while the title screen initializes and starts.
portmaster_patch_file(
    "source/funkin/ui/title/TitleState.hx",
    """  override public function create():Void
  {
    super.create();""",
    """  override public function create():Void
  {
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] TitleState.create begin');
    #end
    super.create();""",
    "log title screen state entry"
)
portmaster_patch_file(
    "source/funkin/ui/title/TitleState.hx",
    """  function startIntro():Void
  {
    if (!initialized || FlxG.sound.music == null) playMenuMusic();""",
    """  function startIntro():Void
  {
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] title intro begin');
    #end
    if (!initialized || FlxG.sound.music == null) playMenuMusic();""",
    "log title intro and menu music startup"
)

# FNF's desktop onExit handler unconditionally calls Sys.exit(0). Its
# uncaught/critical crash handlers close the window, which routes through that
# callback and masks fatal startup exceptions as successful exits. Preserve the
# crash state so PortMaster and CI can distinguish a fatal error from a normal quit.
portmaster_patch_file(
    "source/funkin/util/logging/CrashHandler.hx",
    "  public static final LOG_FOLDER = 'logs';",
    """  public static var didCrash(default, null):Bool = false;
  public static function markCrash():Void
  {
    didCrash = true;
  }
  public static final LOG_FOLDER = 'logs';""",
    "expose fatal crash state to the application exit handler"
)
portmaster_patch_file(
    "source/funkin/util/logging/CrashHandler.hx",
    """  static function onUncaughtError(error:UncaughtErrorEvent):Void
  {
    try""",
    """  static function onUncaughtError(error:UncaughtErrorEvent):Void
  {
    didCrash = true;
    try""",
    "mark uncaught exceptions as fatal before logging"
)
portmaster_patch_file(
    "source/funkin/util/logging/CrashHandler.hx",
    """  static function onCriticalError(message:String):Void
  {
    try""",
    """  static function onCriticalError(message:String):Void
  {
    didCrash = true;
    try""",
    "mark critical runtime failures before logging"
)
portmaster_patch_file(
    "source/Main.hx",
    "      Sys.exit(0);",
    "      Sys.exit(CrashHandler.didCrash ? 1 : 0);",
    "preserve nonzero exit status for fatal game errors"
)
portmaster_patch_file(
    "source/Main.hx",
    "    var context = stage.window.context.type;",
    """    var context = stage.window.context.type;
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] renderer context=' + Std.string(context));
    #end""",
    "log actual graphics context before renderer validation"
)
portmaster_patch_file(
    "source/Main.hx",
    """      WindowUtil.showError('Failed to initialize $tech', desc);
      System.exit(1);""",
    """      #if PORTMASTER_GLES2
      Sys.println('[PortMaster][Boot][FATAL] ' + desc);
      CrashHandler.markCrash();
      #else
      WindowUtil.showError('Failed to initialize $tech', desc);
      #end
      System.exit(1);""",
    "avoid blocking error dialogs on PortMaster and preserve fatal exit"
)

# The #242 startup smoke reached Main.init() and created an OpenGL ES context,
# but never reached InitState.create(). Add boundaries around Main.setupGame()
# so the next CI run identifies the exact constructor or setup call that stalls.
portmaster_patch_file(
    "source/Main.hx",
    """    // Load mods to override assets.
    // TODO: Replace with loadEnabledMods() once the user can configure the mod list.
    funkin.modding.PolymodHandler.loadAllMods();""",
    """    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] mod loading begin');
    #end
    // Load mods to override assets.
    // TODO: Replace with loadEnabledMods() once the user can configure the mod list.
    funkin.modding.PolymodHandler.loadAllMods();
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] mod loading complete');
    #end""",
    "trace mod loading startup boundary"
)
portmaster_patch_file(
    "source/Main.hx",
    """    setupGame();
  }

  /**
   * The debug display""",
    """    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] Main.init setupGame begin');
    #end
    setupGame();
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] Main.init setupGame complete');
    #end
  }

  /**
   * The debug display""",
    "trace Main.init setupGame boundary"
)
portmaster_patch_file(
    "source/Main.hx",
    """  function setupGame():Void
  {
    #if FEATURE_HAXEUI""",
    """  function setupGame():Void
  {
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] setupGame begin');
    #end
    #if FEATURE_HAXEUI""",
    "trace setupGame entry"
)
portmaster_patch_file(
    "source/Main.hx",
    """    Save.load();

    #if hxvlc""",
    """    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] Save.load begin');
    #end
    Save.load();
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] Save.load complete');
    #end

    #if hxvlc""",
    "trace save loading boundary"
)
portmaster_patch_file(
    "source/Main.hx",
    """    WindowUtil.setVSyncMode(funkin.Preferences.vsyncMode);

    // Force a `FunkinCamera`""",
    """    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] VSync setup begin');
    #end
    WindowUtil.setVSyncMode(funkin.Preferences.vsyncMode);
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] VSync setup complete');
    #end

    // Force a `FunkinCamera`""",
    "trace VSync setup boundary"
)
portmaster_patch_file(
    "source/Main.hx",
    """    untyped FlxG.cameras = new funkin.graphics.FunkinCameraFrontEnd();

    var framerate:Int""",
    """    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] camera frontend begin');
    #end
    untyped FlxG.cameras = new funkin.graphics.FunkinCameraFrontEnd();
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] camera frontend complete');
    #end

    var framerate:Int""",
    "trace camera frontend construction"
)
portmaster_patch_file(
    "source/Main.hx",
    """    var game:FlxGame = new FlxGame(gameWidth, gameHeight, initialState, framerate, framerate, skipSplash,
      (FlxG.stage.window.fullscreen || Preferences.autoFullscreen));""",
    """    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] FlxGame construction begin');
    #end
    var game:FlxGame = new FlxGame(gameWidth, gameHeight, initialState, framerate, framerate, skipSplash,
      (FlxG.stage.window.fullscreen || Preferences.autoFullscreen));
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] FlxGame construction complete');
    #end""",
    "trace FlxGame construction boundary"
)
portmaster_patch_file(
    "source/Main.hx",
    """    addChild(game);

    #if FEATURE_DEBUG_FUNCTIONS""",
    """    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] adding FlxGame to stage');
    #end
    addChild(game);
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Boot] FlxGame attached to stage');
    #end

    #if FEATURE_DEBUG_FUNCTIONS""",
    "trace Flixel stage attachment boundary"
)

# Keep shared assets ready for InitState; load song/stage libraries on demand."
# Cache the selected note style while the loading screen is visible.
loading = root / "source/funkin/ui/transition/LoadingState.hx"
if not loading.is_file():
    raise SystemExit(f"Pinned LoadingState.hx not found: {loading}")
source = loading.read_text()

old_videos = "      checkLibrary('videos');"
new_videos = "      #if FEATURE_VIDEO_PLAYBACK\n      checkLibrary('videos');\n      #end"
if new_videos not in source:
    if source.count(old_videos) != 1:
        raise SystemExit("Unexpected LoadingState.hx: videos library check is not unique.")
    source = source.replace(old_videos, new_videos, 1)
if source.count(new_videos) != 1:
    raise SystemExit("Conditional videos-library patch verification failed.")

loading_anchor = """  function onLoad():Void
  {
    // Stop the instrumental."""
loading_injected = """  function onLoad():Void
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

    #if PORTMASTER_GLES2
    // Decode the default pause track during loading rather than on the first pause.
    funkin.FunkinMemory.cacheSound(Paths.music('breakfast/breakfast'));
    #end

    // Stop the instrumental."""
if loading_injected not in source:
    if source.count(loading_anchor) != 1:
        raise SystemExit("Unexpected LoadingState.hx: onLoad anchor is not unique.")
    source = source.replace(loading_anchor, loading_injected, 1)
if source.count(loading_injected) != 1:
    raise SystemExit("Async note-style preload patch verification failed.")

# PortMaster's next release will provide its own loading presentation. For this
# build, keep the asynchronous asset loading but suppress the upstream 16:9
# loading artwork/bar, which overflows the square screen.
loading_visual_anchor = """    var bg:FunkinSprite = new FunkinSprite().makeSolidColor(FlxG.width, FlxG.height, 0xFFcaff4d);
    add(bg);

    funkay.setGraphicSize(0, FlxG.height);"""
loading_visual_patch = """    var bg:FunkinSprite = new FunkinSprite().makeSolidColor(FlxG.width, FlxG.height, 0xFFcaff4d);
    add(bg);

    #if PORTMASTER_SQUARE_VIEW
    bg.visible = false;
    #end

    funkay.setGraphicSize(0, FlxG.height);"""
if loading_visual_patch not in source:
    if source.count(loading_visual_anchor) != 1:
        raise SystemExit("Unexpected LoadingState.hx: loading background anchor is not unique.")
    source = source.replace(loading_visual_anchor, loading_visual_patch, 1)

loading_art_anchor = """    add(funkay);
    funkay.scrollFactor.set();"""
loading_art_patch = """    add(funkay);
    #if PORTMASTER_SQUARE_VIEW
    funkay.visible = false;
    #end
    funkay.scrollFactor.set();"""
if loading_art_patch not in source:
    if source.count(loading_art_anchor) != 1:
        raise SystemExit("Unexpected LoadingState.hx: loading artwork anchor is not unique.")
    source = source.replace(loading_art_anchor, loading_art_patch, 1)

loading_bar_anchor = """    add(loadBar);

    initSongsManifest()"""
loading_bar_patch = """    add(loadBar);
    #if PORTMASTER_SQUARE_VIEW
    loadBar.visible = false;
    #end

    initSongsManifest()"""
if loading_bar_patch not in source:
    if source.count(loading_bar_anchor) != 1:
        raise SystemExit("Unexpected LoadingState.hx: loading bar anchor is not unique.")
    source = source.replace(loading_bar_anchor, loading_bar_patch, 1)

if source.count(loading_visual_patch) != 1 or source.count(loading_art_patch) != 1 or source.count(loading_bar_patch) != 1:
    raise SystemExit("Square loading-visual suppression patch verification failed.")
loading.write_text(source)

# Give square KMSDRM displays a square logical canvas. The gameplay camera
# keeps its native zoom and naturally reveals more vertical stage space.
scale_mode = root / "source/funkin/ui/FullScreenScaleMode.hx"
if not scale_mode.is_file():
    raise SystemExit(f"Pinned FullScreenScaleMode.hx not found: {scale_mode}")
source = scale_mode.read_text()
scale_anchor = """    untyped FlxG.width = FlxG.initialWidth;
    untyped FlxG.height = FlxG.initialHeight;

    updateGameSize(Width, Height);"""
scale_patch = """    untyped FlxG.width = FlxG.initialWidth;
    untyped FlxG.height = FlxG.initialHeight;

    #if PORTMASTER_SQUARE_VIEW
    if (FlxG.stage != null && FlxG.stage.stageWidth == FlxG.stage.stageHeight)
    {
      untyped FlxG.height = FlxG.width;
    }
    #end

    updateGameSize(Width, Height);"""
if scale_patch not in source:
    if source.count(scale_anchor) != 1:
        raise SystemExit("Unexpected FullScreenScaleMode.hx: onMeasureInstant anchor is not unique.")
    source = source.replace(scale_anchor, scale_patch, 1)
if source.count(scale_patch) != 1:
    raise SystemExit("Square logical canvas patch verification failed.")
scale_mode.write_text(source)

playstate = root / "source/funkin/play/PlayState.hx"
if not playstate.is_file():
    raise SystemExit(f"Pinned FNF PlayState.hx not found: {playstate}")
source = playstate.read_text()

cutout_anchor = """    camCutouts.setPosition((FlxG.width - FlxG.initialWidth) / 2, (FlxG.height - FlxG.initialHeight) / 2);
    camCutouts.setSize(FlxG.initialWidth, FlxG.initialHeight);"""
cutout_patch = """    #if PORTMASTER_SQUARE_VIEW
    camCutouts.setPosition(0, 0);
    camCutouts.setSize(FlxG.width, FlxG.height);
    #else
    camCutouts.setPosition((FlxG.width - FlxG.initialWidth) / 2, (FlxG.height - FlxG.initialHeight) / 2);
    camCutouts.setSize(FlxG.initialWidth, FlxG.initialHeight);
    #end"""
if cutout_patch not in source:
    if source.count(cutout_anchor) != 1:
        raise SystemExit("Unexpected PlayState.hx: camera cutout anchor is not unique.")
    source = source.replace(cutout_anchor, cutout_patch, 1)
if source.count(cutout_patch) != 1:
    raise SystemExit("Square cutout-camera patch verification failed.")

# Keep the square logical canvas and apply the requested moderate gameplay
# zoom only on square PortMaster displays. Stage zoom remains untouched elsewhere.
camera_zoom_anchor = """  public function resetCameraZoom():Void
  {
    if (isMinimalMode) return;
    // Apply camera zoom level from stage data.
    currentCameraZoom = stageZoom;"""
camera_zoom_patch = """  public function resetCameraZoom():Void
  {
    if (isMinimalMode) return;
    // Apply only the requested 1.30x artistic zoom; do not multiply by the canvas ratio.
    #if PORTMASTER_SQUARE_VIEW
    currentCameraZoom = Math.min(stageZoom * 1.30, 1.30);
    #else
    currentCameraZoom = stageZoom;
    #end"""
if camera_zoom_patch not in source:
    if source.count(camera_zoom_anchor) != 1:
        raise SystemExit("Unexpected PlayState.hx: resetCameraZoom anchor is not unique.")
    source = source.replace(camera_zoom_anchor, camera_zoom_patch, 1)
if source.count(camera_zoom_patch) != 1:
    raise SystemExit("Square gameplay camera zoom patch verification failed.")

# Camera Zoom events can overwrite resetCameraZoom during a song. Apply the
# same independent square-canvas and artistic factors to direct and stage events.
target_zoom_anchor = "    var targetZoom = zoom * (direct ? FlxCamera.defaultZoom : stageZoom);"
target_zoom_patch = """    var targetZoom = zoom * (direct ? FlxCamera.defaultZoom : stageZoom);
    #if PORTMASTER_SQUARE_VIEW
    targetZoom *= 1.30;
    targetZoom = Math.min(targetZoom, 1.30);
    #end"""
if target_zoom_patch not in source:
    if source.count(target_zoom_anchor) != 1:
        raise SystemExit("Unexpected PlayState.hx: camera zoom event anchor is not unique.")
    source = source.replace(target_zoom_anchor, target_zoom_patch, 1)
if source.count(target_zoom_patch) != 1:
    raise SystemExit("Square camera zoom event verification failed.")
playstate.write_text(source)

# Avoid allocating three full-size intermediate render targets for every camera.
# The fallback blend path creates them lazily only when a blend mode needs it.
camera = root / "source/funkin/graphics/FunkinCamera.hx"
if not camera.is_file():
    raise SystemExit(f"Pinned FunkinCamera.hx not found: {camera}")
source = camera.read_text()
fields_anchor = """  var _blendRenderTexture:RenderTexture;
  var _backgroundRenderTexture:RenderTexture;
  var _cameraTexture:FixedBitmapData;"""
fields_patch = """  var _blendRenderTexture:Null<RenderTexture> = null;
  var _backgroundRenderTexture:Null<RenderTexture> = null;
  var _cameraTexture:Null<FixedBitmapData> = null;"""
if fields_patch not in source:
    if source.count(fields_anchor) != 1:
        raise SystemExit("Unexpected FunkinCamera.hx: render-target fields are not unique.")
    source = source.replace(fields_anchor, fields_patch, 1)

alloc_anchor = """    _backgroundRenderTexture = new RenderTexture(this.width, this.height);
    _blendRenderTexture = new RenderTexture(this.width, this.height);

    _cameraMatrix = new FlxMatrix();
    _cameraTexture = FixedBitmapData.create(this.width, this.height);"""
alloc_patch = """    _cameraMatrix = new FlxMatrix();"""
if alloc_patch not in source:
    if source.count(alloc_anchor) != 1:
        raise SystemExit("Unexpected FunkinCamera.hx: eager render-target allocation block is not unique.")
    source = source.replace(alloc_anchor, alloc_patch, 1)

draw_anchor = "  override function drawPixels(?frame:FlxFrame"
draw_patch = "  @:nullSafety(Off)\n  override function drawPixels(?frame:FlxFrame"
if draw_patch not in source:
    if source.count(draw_anchor) != 1:
        raise SystemExit("Unexpected FunkinCamera.hx: drawPixels method anchor is not unique.")
    source = source.replace(draw_anchor, draw_patch, 1)

blend_anchor = """    if (shouldUseShader)
    {
      if (crossCameraBlending)"""
blend_patch = """    if (shouldUseShader)
    {
      if (_cameraTexture == null) _cameraTexture = FixedBitmapData.create(this.width, this.height);
      if (_blendRenderTexture == null) _blendRenderTexture = new RenderTexture(this.width, this.height);
      if (_backgroundRenderTexture == null) _backgroundRenderTexture = new RenderTexture(this.width, this.height);

      if (crossCameraBlending)"""
if blend_patch not in source:
    if source.count(blend_anchor) != 1:
        raise SystemExit("Unexpected FunkinCamera.hx: shader fallback anchor is not unique.")
    source = source.replace(blend_anchor, blend_patch, 1)

destroy_anchor = """  override function destroy():Void
  {
    super.destroy();

    _blendRenderTexture.destroy();
    _backgroundRenderTexture.destroy();

    _cameraTexture.dispose();
  }"""
destroy_patch = """  @:nullSafety(Off)
  override function destroy():Void
  {
    super.destroy();

    if (_blendRenderTexture != null) _blendRenderTexture.destroy();
    if (_backgroundRenderTexture != null) _backgroundRenderTexture.destroy();
    if (_cameraTexture != null) _cameraTexture.dispose();
  }"""
if destroy_patch not in source:
    if source.count(destroy_anchor) != 1:
        raise SystemExit("Unexpected FunkinCamera.hx: destroy method anchor is not unique.")
    source = source.replace(destroy_anchor, destroy_patch, 1)
if source.count(fields_patch) != 1 or source.count(blend_patch) != 1 or source.count(destroy_patch) != 1:
    raise SystemExit("Lazy FunkinCamera buffer patch verification failed.")
camera.write_text(source)

# Keep the shader-required INVERT mode, but avoid the expensive full-screen
# advanced-blend shader composite on the low-power PortMaster GLES2 backend.
source = camera.read_text()
blend_mode_anchor = "    var shouldUseShader:Bool = (!hasKhronosExtension && KHR_BLEND_MODES.contains(blend)) || SHADER_REQUIRED_BLEND_MODES.contains(blend);"
blend_mode_patch = """    #if PORTMASTER_GLES2
    var shouldUseShader:Bool = SHADER_REQUIRED_BLEND_MODES.contains(blend);
    #else
    var shouldUseShader:Bool = (!hasKhronosExtension && KHR_BLEND_MODES.contains(blend)) || SHADER_REQUIRED_BLEND_MODES.contains(blend);
    #end"""
if blend_mode_patch not in source:
    if source.count(blend_mode_anchor) != 1:
        raise SystemExit("Unexpected FunkinCamera.hx: advanced blend shader selector is not unique.")
    source = source.replace(blend_mode_anchor, blend_mode_patch, 1)
if source.count(blend_mode_patch) != 1:
    raise SystemExit("PortMaster lite blend-shader patch verification failed.")
camera.write_text(source)

# Prewarm the player's six splash slots and four hold-cover slots before the
# first hit/hold. This avoids constructors and atlas setup during gameplay.
strumline = root / "source/funkin/play/notes/Strumline.hx"
if not strumline.is_file():
    raise SystemExit(f"Pinned Strumline.hx not found: {strumline}")
source = strumline.read_text()
splash_anchor = """    this.noteSplashes.zIndex = 50;
    this.add(this.noteSplashes);"""
splash_patch = """    this.noteSplashes.zIndex = 50;
    this.add(this.noteSplashes);

    #if PORTMASTER_GLES2
    // Prewarm both lanes; opponent notes otherwise allocate during gameplay.
    for (_ in 0...24)
    {
      var note = new NoteSprite(noteStyle);
      note.kill();
      this.notes.add(note);
    }
    for (_ in 0...12)
    {
      var hold = new SustainTrail(0, 0, noteStyle);
      hold.kill();
      this.holdNotes.add(hold);
    }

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
    #end"""
if splash_patch not in source:
    if source.count(splash_anchor) != 1:
        raise SystemExit("Unexpected Strumline.hx: note-effect pool anchor is not unique.")
    source = source.replace(splash_anchor, splash_patch, 1)
if source.count(splash_patch) != 1:
    raise SystemExit("Player note-effect pool prewarm patch verification failed.")
strumline.write_text(source)

# NoteSprite instances are frequently created for chart notes, but most notes never
# need HSV color adjustment. Allocate the shader only for the rare note that uses it.
notesprite = root / "source/funkin/play/notes/NoteSprite.hx"
if not notesprite.is_file():
    raise SystemExit(f"Pinned NoteSprite.hx not found: {notesprite}")
source = notesprite.read_text()

def patch_once(text, original, replacement, label):
    count = text.count(original)
    if count != 1:
        raise SystemExit(f"Unexpected NoteSprite.hx ({label}): expected one anchor, found {count}")
    return text.replace(original, replacement, 1)

source = patch_once(source, "  var hsvShader:HSVShader;", "  var hsvShader:Null<HSVShader>;", "nullable shader field")
source = patch_once(source, "    this.hsvShader = new HSVShader();", "    this.hsvShader = null;", "lazy shader constructor")
source = patch_once(source, """  public function desaturate():Void
  {
    this.hsvShader.saturation = 0.2;
    this.shader = this.hsvShader;
  }""", """  public function desaturate():Void
  {
    var shader:HSVShader = this.hsvShader ?? new HSVShader();
    this.hsvShader = shader;
    shader.saturation = 0.2;
    this.shader = shader;
  }""", "lazy desaturation")
source = patch_once(source, """  public function setHue(hue:Float):Void
  {
    this.hsvShader.hue = hue;
    if (hue != 1.0) this.shader = this.hsvShader;
  }""", """  public function setHue(hue:Float):Void
  {
    if (hue != 1.0)
    {
      var shader:HSVShader = this.hsvShader ?? new HSVShader();
      this.hsvShader = shader;
      shader.hue = hue;
      this.shader = shader;
    }
    else if (this.hsvShader != null)
    {
      this.hsvShader.hue = 1.0;
    }
  }""", "lazy hue shader")
source = patch_once(source, """    this.shader = null;
    this.hsvShader.hue = 1.0;
    this.hsvShader.saturation = 1.0;
    this.hsvShader.value = 1.0;""", """    this.shader = null;
    if (this.hsvShader != null)
    {
      this.hsvShader.hue = 1.0;
      this.hsvShader.saturation = 1.0;
      this.hsvShader.value = 1.0;
    }""", "nullable shader reset")
notesprite.write_text(source)

# Main menu already lays out its menu items from FlxG.height. Make its background
# cover the expanded square canvas without distorting the source image.
main_menu = root / "source/funkin/ui/mainmenu/MainMenuState.hx"
if not main_menu.is_file():
    raise SystemExit(f"Pinned MainMenuState.hx not found: {main_menu}")
source = main_menu.read_text()
menu_bg_anchor = """    bg.setGraphicSize(Std.int(FlxG.width * 1.2));
    bg.updateHitbox();"""
menu_bg_patch = """    bg.setGraphicSize(Std.int(FlxG.width * 1.2));
    #if PORTMASTER_SQUARE_VIEW
    if (FlxG.height > FlxG.initialHeight) bg.setGraphicSize(0, Std.int(FlxG.height * 1.2));
    #end
    bg.updateHitbox();"""
if menu_bg_patch not in source:
    if source.count(menu_bg_anchor) != 1:
        raise SystemExit("Unexpected MainMenuState.hx: background scaling anchor is not unique.")
    source = source.replace(menu_bg_anchor, menu_bg_patch, 1)
if source.count(menu_bg_patch) != 1:
    raise SystemExit("Main menu square background patch verification failed.")
main_menu.write_text(source)

# Options is a full-screen menu too; scale its 16:9 background by height on square displays.
options = root / "source/funkin/ui/options/OptionsState.hx"
if not options.is_file():
    raise SystemExit(f"Pinned OptionsState.hx not found: {options}")
source = options.read_text()
options_bg_anchor = """    menuBG.setGraphicSize(Std.int(FlxG.width * 1.1));
    menuBG.updateHitbox();"""
options_bg_patch = """    menuBG.setGraphicSize(Std.int(FlxG.width * 1.1));
    #if PORTMASTER_SQUARE_VIEW
    if (FlxG.height > FlxG.initialHeight) menuBG.setGraphicSize(0, Std.int(FlxG.height * 1.1));
    #end
    menuBG.updateHitbox();"""
if options_bg_patch not in source:
    if source.count(options_bg_anchor) != 1:
        raise SystemExit("Unexpected OptionsState.hx: menu background anchor is not unique.")
    source = source.replace(options_bg_anchor, options_bg_patch, 1)
if source.count(options_bg_patch) != 1:
    raise SystemExit("Options menu square background patch verification failed.")
options.write_text(source)

# Freeplay-to-character-select transitions must originate at the square viewport edge,
# not the old 16:9 y=720 boundary.
freeplay = root / "source/funkin/ui/freeplay/FreeplayState.hx"
if not freeplay.is_file():
    raise SystemExit(f"Pinned FreeplayState.hx not found: {freeplay}")
source = freeplay.read_text()
old_gradient = "new FlxSprite(0, 720).loadGraphic(Paths.image('freeplay/transitionGradient'))"
new_gradient = "new FlxSprite(0, FlxG.height).loadGraphic(Paths.image('freeplay/transitionGradient'))"
if old_gradient in source:
    if source.count(old_gradient) != 2:
        raise SystemExit("Unexpected FreeplayState.hx: transition gradient count changed.")
    source = source.replace(old_gradient, new_gradient)
old_scale = "transitionGradient.scale.set(1280, 1);"
if old_scale in source:
    if source.count(old_scale) != 2:
        raise SystemExit("Unexpected FreeplayState.hx: transition scale count changed.")
    source = source.replace(old_scale, "transitionGradient.scale.set(FlxG.width, 1);")
old_move = """exitMoversCharSel.set([transitionGradient], {
      y: -720,"""
new_move = """exitMoversCharSel.set([transitionGradient], {
      y: -FlxG.height,"""
if old_move in source:
    if source.count(old_move) != 2:
        raise SystemExit("Unexpected FreeplayState.hx: transition movement count changed.")
    source = source.replace(old_move, new_move)
if source.count(new_gradient) != 2 or source.count(new_move) != 2:
    raise SystemExit("Freeplay square transition patch verification failed.")
freeplay.write_text(source)

# Center the original 16:9 results composition vertically on the square canvas.
results = root / "source/funkin/play/ResultState.hx"
if not results.is_file():
    raise SystemExit(f"Pinned ResultState.hx not found: {results}")
source = results.read_text()
results_anchor = """    FlxG.cameras.setDefaultDrawTarget(cameraEverything, true);
    this.camera = cameraEverything;"""
results_patch = """    FlxG.cameras.setDefaultDrawTarget(cameraEverything, true);
    this.camera = cameraEverything;

    #if PORTMASTER_SQUARE_VIEW
    final portmasterResultOffset:Float = (FlxG.height - FlxG.initialHeight) * 0.5;
    cameraEverything.scroll.y = -portmasterResultOffset;
    cameraScroll.scroll.y = -portmasterResultOffset;
    clearPercentSmall.scrollFactor.set();
    rankBg.scrollFactor.set();
    #end"""
if results_patch not in source:
    if source.count(results_anchor) != 1:
        raise SystemExit("Unexpected ResultState.hx: results camera setup anchor is not unique.")
    source = source.replace(results_anchor, results_patch, 1)
if source.count(results_patch) != 1:
    raise SystemExit("Results vertical-centering patch verification failed.")
results.write_text(source)

# Shift only the fixed title logo and character artwork. Elements positioned
# relative to FlxG.height (such as the prompt text) already adapt to the square UI.
title = root / "source/funkin/ui/title/TitleState.hx"
if not title.is_file():
    raise SystemExit(f"Pinned TitleState.hx not found: {title}")
source = title.read_text()
title_logo_anchor = """    gfDance.shader = swagShader.shader;

    add(logoBl);
    add(gfDance);"""
title_logo_patch = """    gfDance.shader = swagShader.shader;

    #if PORTMASTER_SQUARE_VIEW
    if (FlxG.height > FlxG.initialHeight)
    {
      final portmasterTitleYOffset:Float = (FlxG.height - FlxG.initialHeight) * 0.5;
      logoBl.y += portmasterTitleYOffset;
      gfDance.y += portmasterTitleYOffset;
    }
    #end

    add(logoBl);
    add(gfDance);"""
if title_logo_patch not in source:
    if source.count(title_logo_anchor) != 1:
        raise SystemExit("Unexpected TitleState.hx: logo/GF positioning anchor is not unique.")
    source = source.replace(title_logo_anchor, title_logo_patch, 1)
if source.count(title_logo_patch) != 1:
    raise SystemExit("Title artwork square-positioning patch verification failed.")
title.write_text(source)


# Keep the Newgrounds attribution and its logo on separate rows on square screens.
portmaster_patch_file(
    "source/funkin/ui/title/TitleState.hx",
    "    ngSpr = new FunkinSprite(0, FlxG.height * 0.52);",
    """    var portmasterNewgroundsY:Float = FlxG.height * 0.52;
    #if PORTMASTER_SQUARE_VIEW
    portmasterNewgroundsY = FlxG.height * 0.63;
    #end
    ngSpr = new FunkinSprite(0, portmasterNewgroundsY);""",
    "separate Newgrounds intro logo from attribution text"
)
portmaster_patch_file(
    "source/funkin/ui/title/TitleState.hx",
    "      money.y += (i * 60) + 200;",
    """      money.y += (i * 60) + 200;
      #if PORTMASTER_SQUARE_VIEW
      money.y -= 32;
      #end""",
    "raise title attribution text on square screens"
)
portmaster_patch_file(
    "source/funkin/ui/title/TitleState.hx",
    "    coolText.y += (textGroup.length * 60) + 200;",
    """    coolText.y += (textGroup.length * 60) + 200;
    #if PORTMASTER_SQUARE_VIEW
    coolText.y -= 32;
    #end""",
    "raise title intro text on square screens"
)

# The intro text can contain a variable number of credit rows. Position the
# Newgrounds logo below the actual text bounds instead of relying on one fixed
# Y coordinate that overlaps on longer credit variants.
portmaster_patch_file(
    "source/funkin/ui/title/TitleState.hx",
    "  function createCoolText(textArray:Array<String>):Void",
    """  function updatePortMasterNewgroundsLayout():Void
  {
    #if PORTMASTER_SQUARE_VIEW
    if (ngSpr == null || textGroup == null) return;
    var textBottom:Float = 0;
    for (member in textGroup.members)
    {
      if (member == null || !Std.isOfType(member, AtlasText)) continue;
      var creditLine:AtlasText = cast member;
      textBottom = Math.max(textBottom, creditLine.y + creditLine.height);
    }
    ngSpr.y = Math.max(FlxG.height * 0.63, textBottom + 24);
    #end
  }

  function createCoolText(textArray:Array<String>):Void""",
    "position Newgrounds logo from live credit text bounds"
)
portmaster_patch_file(
    "source/funkin/ui/title/TitleState.hx",
    "      textGroup.add(money);",
    "      textGroup.add(money);\n      updatePortMasterNewgroundsLayout();",
    "reflow Newgrounds logo after credit rows"
)
portmaster_patch_file(
    "source/funkin/ui/title/TitleState.hx",
    "    textGroup.add(coolText);",
    "    textGroup.add(coolText);\n    updatePortMasterNewgroundsLayout();",
    "reflow Newgrounds logo after additional credit text"
)


# Reflow the menu content into the vertical center of square handheld displays.
# Keep the artwork dimensions and original layout proportions; only translate
# the existing 16:9 compositions into the additional vertical space.
story = root / "source/funkin/ui/story/StoryMenuState.hx"
if not story.is_file():
    raise SystemExit(f"Pinned StoryMenuState.hx not found: {story}")
source = story.read_text()
story_create_anchor = "  override function create():Void\n  {\n    super.create();"
story_create_patch = """  inline function getPortMasterSquareYOffset():Float
  {
    #if PORTMASTER_SQUARE_VIEW
    return Math.max(0, (FlxG.height - FlxG.initialHeight) * 0.5);
    #else
    return 0;
    #end
  }

  override function create():Void
  {
    super.create();"""
if story_create_patch not in source:
    if source.count(story_create_anchor) != 1:
        raise SystemExit("Unexpected StoryMenuState.hx: create anchor is not unique.")
    source = source.replace(story_create_anchor, story_create_patch, 1)
for original, replacement, label in (
    ("new FunkinSprite(levelBackground.x, getPortMasterSquareYOffset()).makeSolidColor", "new FunkinSprite(levelBackground.x, 0).makeSolidColor", "story black background"),
    ("tracklistText = new FlxText(0, levelBackground.x + levelBackground.height + 100, 0, 'Tracks', 32);",
     "tracklistText = new FlxText(0, levelBackground.x + levelBackground.height + 100 + getPortMasterSquareYOffset(), 0, 'Tracks', 32);", "story track list"),
    ("leftDifficultyArrow = new FlxSprite(FlxG.width - (useNotch ? (FullScreenScaleMode.gameNotchSize.x) + 410 : 410), 480);",
     "leftDifficultyArrow = new FlxSprite(FlxG.width - (useNotch ? (FullScreenScaleMode.gameNotchSize.x) + 410 : 410), 480 + getPortMasterSquareYOffset());", "story difficulty arrows"),
    ("levelBackground.y = 56;", "levelBackground.y = 56 + getPortMasterSquareYOffset();", "story background y"),
    ("levelTitles.members[currentIndex].targetY = 480;", """#if PORTMASTER_SQUARE_VIEW
levelTitles.members[currentIndex].targetY = FlxG.height * 0.5;
#else
levelTitles.members[currentIndex].targetY = 480;
#end""", "story selected title"),
    ("      if (levelProps.members[ind] != prop) levelProps.replace(levelProps.members[ind], prop) ?? levelProps.add(prop);",
     """      // buildProps reuses existing LevelProp objects and reapplies propData,
      // which resets y to the source offset. Always derive the square position
      // from propData instead of offsetting only newly-created props.
      if (prop.propData != null) prop.y = prop.propData.offsets[1] + getPortMasterSquareYOffset();
      if (levelProps.members[ind] != prop) levelProps.replace(levelProps.members[ind], prop) ?? levelProps.add(prop);""", "story level props"),
):
    if replacement not in source:
        count = source.count(original)
        expected = 2 if label == "story background y" else 1
        if count != expected:
            raise SystemExit(f"Unexpected StoryMenuState.hx ({label}): expected {expected} anchors, found {count}")
        source = source.replace(original, replacement)
if source.count("levelBackground.y = 56 + getPortMasterSquareYOffset();") != 2:
    raise SystemExit("Story background square-offset verification failed.")
if source.count("levelTitles.members[currentIndex].targetY = FlxG.height * 0.5;") != 1:
    raise SystemExit("Story title square-offset verification failed.")
story.write_text(source)

portmaster_patch_file(
    "source/funkin/ui/story/LevelProp.hx",
    "import funkin.play.stage.Bopper;",
    "import flixel.FlxG;\nimport funkin.play.stage.Bopper;",
    "import FlxG for stable Story prop placement"
)
portmaster_patch_file(
    "source/funkin/ui/story/LevelProp.hx",
    "    this.y = propData.offsets[1];",
    """    this.y = propData.offsets[1];
    #if PORTMASTER_SQUARE_VIEW
    this.y += Math.max(0, (FlxG.height - FlxG.initialHeight) * 0.5);
    #end""",
    "preserve square vertical offset when LevelProp reapplies data"
)

# Freeplay's song capsules, difficulty selector and difficulty dots use fixed
# 16:9 Y coordinates. Translate their groups together so hitboxes and animations
# move with the visible UI rather than changing each sprite's scale.
freeplay = root / "source/funkin/ui/freeplay/FreeplayState.hx"
source = freeplay.read_text()
freeplay_groups_anchor = """    grpCapsules = new SongItemGroup();
    grpDifficulties = new FlxTypedSpriteGroup<DifficultySprite>(-300, 80);

    difficultyDots = new FlxTypedSpriteGroup<DifficultyDot>(DEFAULT_DOTS_GROUP_POS[0], DEFAULT_DOTS_GROUP_POS[1]);"""
freeplay_groups_patch = """    grpCapsules = new SongItemGroup();
    grpDifficulties = new FlxTypedSpriteGroup<DifficultySprite>(-300, 80);

    #if PORTMASTER_SQUARE_VIEW
    grpDifficulties.y += Math.max(0, (FlxG.height - FlxG.initialHeight) * 0.5);
    grpDifficulties.scale.set(1.10, 1.10);
    #end

    difficultyDots = new FlxTypedSpriteGroup<DifficultyDot>(DEFAULT_DOTS_GROUP_POS[0], DEFAULT_DOTS_GROUP_POS[1]);
    #if PORTMASTER_SQUARE_VIEW
    difficultyDots.y += Math.max(0, (FlxG.height - FlxG.initialHeight) * 0.5);
    difficultyDots.scale.set(1.10, 1.10);
    #end"""
if freeplay_groups_patch not in source:
    if source.count(freeplay_groups_anchor) != 1:
        raise SystemExit("Unexpected FreeplayState.hx: menu group construction anchor is not unique.")
    source = source.replace(freeplay_groups_anchor, freeplay_groups_patch, 1)
if source.count(freeplay_groups_patch) != 1:
    raise SystemExit("Freeplay group square-offset verification failed.")
freeplay.write_text(source)

# SongMenuItem keeps its own hitbox outside the visual child transform. Apply
# the square Y offset to intendedY itself so the capsule, target position and
# input hitbox all stay aligned.
song_item = root / "source/funkin/ui/freeplay/SongMenuItem.hx"
if not song_item.is_file():
    raise SystemExit(f"Pinned SongMenuItem.hx not found: {song_item}")
source = song_item.read_text()
if "import flixel.FlxG;" not in source:
    if source.count("import flixel.FlxSprite;") != 1:
        raise SystemExit("Unexpected SongMenuItem.hx: FlxSprite import anchor is not unique.")
    source = source.replace("import flixel.FlxSprite;", "import flixel.FlxSprite;\nimport flixel.FlxG;", 1)
song_y_anchor = """  public function intendedY(index:Float):Float
  {
    return (index * ((capsule.height * realScaled) + 10)) + 120;
  }"""
song_y_patch = """  public function intendedY(index:Float):Float
  {
    var intendedY:Float = (index * ((capsule.height * realScaled * scale.y * 0.92) + 8)) + 120;
    #if PORTMASTER_SQUARE_VIEW
    intendedY += Math.max(0, (FlxG.height - FlxG.initialHeight) * 0.5);
    #end
    return intendedY;
  }"""
if song_y_patch not in source:
    if source.count(song_y_anchor) != 1:
        raise SystemExit("Unexpected SongMenuItem.hx: intendedY anchor is not unique.")
    source = source.replace(song_y_anchor, song_y_patch, 1)
if source.count(song_y_patch) != 1:
    raise SystemExit("SongMenuItem square Y/hitbox alignment patch verification failed.")
song_item.write_text(source)

# Add low-overhead lifecycle breadcrumbs around game-over transitions. These
# traces do not alter state behavior; the launcher persists stdout/stderr so
# a native crash can be correlated with the last completed transition.
game_over = root / "source/funkin/play/GameOverSubState.hx"
if not game_over.is_file():
    raise SystemExit(f"Pinned GameOverSubState.hx not found: {game_over}")
source = game_over.read_text()
source = patch_once(source, """  override public function create():Void
  {
    if (instance != null)""", """  override public function create():Void
  {
    Sys.println('[PortMaster][GameOver] create begin');
    if (instance != null)""", "game-over create breadcrumb")
source = patch_once(source, """    parentPlayState = cast _parentState;

    //
    // Set up the visuals""", """    parentPlayState = cast _parentState;
    Sys.println('[PortMaster][GameOver] parent state attached');

    //
    // Set up the visuals""", "game-over parent breadcrumb")
source = patch_once(source, """    new FlxTimer().start(1, function(tmr:FlxTimer)
    {
      canInput = true;
    });""", """    new FlxTimer().start(1, function(tmr:FlxTimer)
    {
      canInput = true;
      Sys.println('[PortMaster][GameOver] input enabled');
    });""", "game-over input timer breadcrumb")
source = patch_once(source, """    if (!hasStartedAnimation)
    {
      hasStartedAnimation = true;""", """    if (!hasStartedAnimation)
    {
      hasStartedAnimation = true;
      Sys.println('[PortMaster][GameOver] first death animation start');""", "game-over animation breadcrumb")
source = patch_once(source, """        var resetPlaying = function(pixel:Bool = false)
        {
          // ...close the GameOverSubState.""", """        var resetPlaying = function(pixel:Bool = false)
        {
          Sys.println('[PortMaster][GameOver] reset callback pixel=' + pixel);
          // ...close the GameOverSubState.""", "game-over reset breadcrumb")
source = patch_once(source, """  override public function destroy():Void
  {
    super.destroy();
    if (gameOverMusic != null)""", """  override public function destroy():Void
  {
    Sys.println('[PortMaster][GameOver] destroy');
    super.destroy();
    if (gameOverMusic != null)""", "game-over destroy breadcrumb")
game_over.write_text(source)

playstate = root / "source/funkin/play/PlayState.hx"
source = playstate.read_text()
source = patch_once(source, """  function moveToGameOver():Void
  {
    // Reset and update a bunch of values in advance for the transition back from the game over substate.""", """  function moveToGameOver():Void
  {
    Sys.println('[PortMaster][GameOver] PlayState moveToGameOver begin');
    // Reset and update a bunch of values in advance for the transition back from the game over substate.""", "playstate game-over entry breadcrumb")
source = patch_once(source, """    openSubState(gameOverSubState);
  }

  function processSongEvents():Void""", """    openSubState(gameOverSubState);
    Sys.println('[PortMaster][GameOver] substate opened');
  }

  function processSongEvents():Void""", "playstate game-over opened breadcrumb")
playstate.write_text(source)


# Record state teardown and menu-exit boundaries. This helps distinguish a
# crash inside the transition callback from one during PlayState destruction.
playstate = root / "source/funkin/play/PlayState.hx"
source = playstate.read_text()
source = patch_once(source, """  override public function destroy():Void
  {
    performCleanup();""", """  override public function destroy():Void
  {
    Sys.println('[PortMaster][PlayState] destroy begin');
    performCleanup();""", "playstate destroy breadcrumb")
source = patch_once(source, """  override public function close():Void
  {
    criticalFailure = true; // Stop game updates.""", """  override public function close():Void
  {
    Sys.println('[PortMaster][PlayState] close begin');
    criticalFailure = true; // Stop game updates.""", "playstate close breadcrumb")
source = patch_once(source, """  function performCleanup():Void
  {
    // If the camera is being tweened, stop it.""", """  function performCleanup():Void
  {
    Sys.println('[PortMaster][PlayState] cleanup begin');
    // If the camera is being tweened, stop it.""", "playstate cleanup begin breadcrumb")
source = patch_once(source, """    // Clear the static reference to this state.
    instance = null;
  }""", """    // Clear the static reference to this state.
    instance = null;
    Sys.println('[PortMaster][PlayState] cleanup end');
  }""", "playstate cleanup end breadcrumb")
playstate.write_text(source)

pause = root / "source/funkin/play/PauseSubState.hx"
source = pause.read_text()
source = patch_once(source, """    {text: 'Exit to Menu', callback: quitToMenu},
  ];

  /**
   * Pause menu entries for when the game is paused in the Chart Editor preview.""", """    {text: 'Exit to Menu', callback: quitToMenu},
    #if PORTMASTER_GLES2
    {text: 'Quit Game', callback: quitGame},
    #end
  ];

  /**
   * Pause menu entries for when the game is paused in the Chart Editor preview.""", "add FNF-styled PortMaster quit entry")
source = patch_once(source, """  static function quitToMenu(state:PauseSubState):Void
  {""", """  #if PORTMASTER_GLES2
  static function quitGame(state:PauseSubState):Void
  {
    Sys.println('[PortMaster][Pause] open FNF quit confirmation');
    if (!funkin.ui.PortMasterExitSubState.isOpen)
    {
      state.openSubState(new funkin.ui.PortMasterExitSubState());
    }
  }
  #end

  static function quitToMenu(state:PauseSubState):Void
  {""", "add PortMaster quit-game action")
source = patch_once(source, """  static function quitToMenu(state:PauseSubState):Void
  {
    state.allowInput = false;""", """  static function quitToMenu(state:PauseSubState):Void
  {
    Sys.println('[PortMaster][Pause] quitToMenu begin');
    state.allowInput = false;""", "pause exit breadcrumb")
source = patch_once(source, """  static function resume(state:PauseSubState):Void
  {
    // Resume a paused video if it exists.""", """  static function resume(state:PauseSubState):Void
  {
    Sys.println('[PortMaster][Pause] resume');
    // Resume a paused video if it exists.""", "pause resume breadcrumb")
pause.write_text(source)


# PortMaster square gameplay controls: persist Middle Scroll and scale both
# receptor/note lanes together. This is deliberately separate from mobile input.
def portmaster_patch_file(relative_path, original, replacement, label):
    path = root / relative_path
    if not path.is_file():
        raise SystemExit(f"Missing {relative_path} for {label}")
    text = path.read_text()
    if replacement not in text:
        count = text.count(original)
        if count != 1:
            raise SystemExit(f"Unexpected {relative_path} ({label}): expected one anchor, found {count}")
        text = text.replace(original, replacement, 1)
    if text.count(replacement) != 1:
        raise SystemExit(f"Verification failed for {relative_path} ({label})")
    path.write_text(text)

portmaster_patch_file(
    "source/funkin/save/Save.hx",
    """        // Reasonable defaults.
        framerate: #if mobile refreshRate #else 60 #end,
        naughtyness: true,
        downscroll: false,""",
    """        // Reasonable defaults.
        framerate: #if mobile refreshRate #else 60 #end,
        naughtyness: true,
        downscroll: false,
        middleScroll: false,""",
    "Middle Scroll save default"
)
portmaster_patch_file(
    "source/funkin/save/Save.hx",
    "  var downscroll:Bool;",
    "  var downscroll:Bool;\n\n  /** Whether the player strumline is centered and the opponent receptors are minimized. */\n  var middleScroll:Bool;",
    "Middle Scroll save schema"
)
portmaster_patch_file(
    "source/funkin/Preferences.hx",
    """  static function set_downscroll(value:Bool):Bool
  {
    var save:Save = Save.instance;
    save.options.downscroll = value;
    Save.system.flush();
    return value;
  }""",
    """  static function set_downscroll(value:Bool):Bool
  {
    var save:Save = Save.instance;
    save.options.downscroll = value;
    Save.system.flush();
    return value;
  }

  /** Whether the player strumline is centered on square PortMaster displays. */
  public static var middleScroll(get, set):Bool;

  static function get_middleScroll():Bool
  {
    return Save?.instance?.options?.middleScroll ?? false;
  }

  static function set_middleScroll(value:Bool):Bool
  {
    var save:Save = Save.instance;
    save.options.middleScroll = value;
    Save.system.flush();
    return value;
  }""",
    "Middle Scroll preference accessors"
)
portmaster_patch_file(
    "source/funkin/ui/options/PreferencesMenu.hx",
    """    createPrefItemCheckbox('Downscroll', 'When enabled, notes move downwards toward the strumline at the bottom of the screen.', function(value:Bool):Void
    {
      Preferences.downscroll = value;
    },
      Preferences.downscroll, #if mobile ControlsHandler.hasExternalInputDevice
      || Preferences.controlsScheme != FunkinHitboxControlSchemes.Arrows #end);""",
    """    createPrefItemCheckbox('Downscroll', 'When enabled, notes move downwards toward the strumline at the bottom of the screen.', function(value:Bool):Void
    {
      Preferences.downscroll = value;
    },
      Preferences.downscroll, #if mobile ControlsHandler.hasExternalInputDevice
      || Preferences.controlsScheme != FunkinHitboxControlSchemes.Arrows #end);
    #if PORTMASTER_SQUARE_VIEW
    createPrefItemCheckbox('middlescroll', 'Center the player notes and minimize the opponent receptors on square PortMaster screens.', function(value:Bool):Void
    {
      Preferences.middleScroll = value;
    }, Preferences.middleScroll);
    #end""",
    "Middle Scroll in-game option"
)
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    playerStrumline.y = Preferences.downscroll ? FlxG.height - playerStrumline.height - Constants.STRUMLINE_Y_OFFSET - noteStyle.getStrumlineOffsets()[1] : Constants.STRUMLINE_Y_OFFSET;

    playerStrumline.zIndex = 1001;""",
    """    playerStrumline.y = Preferences.downscroll ? FlxG.height - playerStrumline.height - Constants.STRUMLINE_Y_OFFSET - noteStyle.getStrumlineOffsets()[1] : Constants.STRUMLINE_Y_OFFSET;

    #if PORTMASTER_SQUARE_VIEW
    playerStrumline.strumlineScale.set(1.5, 1.5);
    playerStrumline.setNoteSpacing(0.95);
    playerStrumline.y = Preferences.downscroll
      ? FlxG.height * 0.80 - playerStrumline.height - noteStyle.getStrumlineOffsets()[1]
      : FlxG.height * 0.16 + noteStyle.getStrumlineOffsets()[1];
    if (Preferences.middleScroll)
    {
      playerStrumline.x = (FlxG.width - playerStrumline.width) * 0.5;
    }
    #end

    playerStrumline.zIndex = 1001;""",
    "square player strumline scale and vertical placement"
)
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    opponentStrumline.y = Preferences.downscroll ? FlxG.height - opponentStrumline.height - Constants.STRUMLINE_Y_OFFSET - noteStyle.getStrumlineOffsets()[1] : Constants.STRUMLINE_Y_OFFSET;

    opponentStrumline.zIndex = 1000;""",
    """    opponentStrumline.y = Preferences.downscroll ? FlxG.height - opponentStrumline.height - Constants.STRUMLINE_Y_OFFSET - noteStyle.getStrumlineOffsets()[1] : Constants.STRUMLINE_Y_OFFSET;

    #if PORTMASTER_SQUARE_VIEW
    opponentStrumline.strumlineScale.set(1.5, 1.5);
    opponentStrumline.setNoteSpacing(0.95);
    opponentStrumline.y = Preferences.downscroll
      ? FlxG.height * 0.80 - opponentStrumline.height - noteStyle.getStrumlineOffsets()[1]
      : FlxG.height * 0.16 + noteStyle.getStrumlineOffsets()[1];
    if (Preferences.middleScroll)
    {
      opponentStrumline.enterMiniMode(0.42);
      opponentStrumline.x = Constants.STRUMLINE_X_OFFSET;
    }
    #end

    opponentStrumline.zIndex = 1000;""",
    "square opponent strumline scale and middle-scroll layout"
)

# The square lanes remain side-by-side in Classic mode; enlarged arrows use tighter spacing.


# Some custom note-style assets mark splash/hold-cover clips as looping.
# These effects are transient gameplay feedback, so force their active clips
# to finish and let the existing onFinish handlers recycle the sprites.
portmaster_patch_file(
    "source/funkin/play/notes/NoteSplash.hx",
    """    if (animation.curAnim == null) return;

    // Vary the speed of the animation a bit.""",
    """    if (animation.curAnim == null) return;
    animation.curAnim.looped = false;

    // Vary the speed of the animation a bit.""",
    "force note splash animations to finish"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """  public function playEnd():Void
  {
    var direction:NoteDirection = holdNote.noteDirection;
    glow.animation.play('holdCoverEnd${direction.colorName.toTitleCase()}');
  }""",
    """  public function playEnd():Void
  {
    if (holdNote == null || glow == null) return;
    var direction:NoteDirection = holdNote.noteDirection;
    glow.animation.play('holdCoverEnd${direction.colorName.toTitleCase()}', true);
    if (glow.animation.curAnim != null) glow.animation.curAnim.looped = false;
  }""",
    "guard hold cover end animation and finish it"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """  override public function kill():Void
  {
    super.kill();

    this.visible = false;

    holdNote.cover = null;

    if (glow != null) glow.visible = false;
    if (sparks != null) sparks.visible = false;
  }""",
    """  override public function kill():Void
  {
    super.kill();

    this.visible = false;

    var previousHoldNote:SustainTrail = holdNote;
    holdNote = null;
    if (previousHoldNote != null && previousHoldNote.cover == this)
    {
      previousHoldNote.cover = null;
    }

    if (glow != null) glow.visible = false;
    if (sparks != null) sparks.visible = false;
  }""",
    "make hold cover cleanup idempotent"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """  public function playStart():Void
  {
    glow.setPosition(this.x, this.y);
    var direction:NoteDirection = holdNote.noteDirection;""",
    """  public function playStart():Void
  {
    if (holdNote == null || glow == null) return;
    glow.setPosition(this.x, this.y);
    var direction:NoteDirection = holdNote.noteDirection;""",
    "guard detached hold cover start"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """  public function playContinue():Void
  {
    var direction:NoteDirection = holdNote.noteDirection;""",
    """  public function playContinue():Void
  {
    if (holdNote == null || glow == null) return;
    var direction:NoteDirection = holdNote.noteDirection;""",
    "guard detached hold cover loop"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """  public function onAnimationFinished(animationName:String):Void
  {
    if (animationName.startsWith('holdCoverStart'))""",
    """  public function onAnimationFinished(animationName:String):Void
  {
    if (holdNote == null) return;
    if (animationName.startsWith('holdCoverStart'))""",
    "ignore callbacks after hold cover release"
)

# Reuse judgement and combo sprites instead of rebuilding/destroying them on every hit.
# This removes repeated sprite/texture setup from the gameplay hot path; fade tweens
# remain unchanged so the original visual timing is preserved.
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    """  var offsets:Array<Int> = [0, 0];""",
    """  var offsets:Array<Int> = [0, 0];
  var judgementPools:Map<String, Array<FunkinSprite>> = new Map();
  var comboPools:Map<Int, Array<FunkinSprite>> = new Map();""",
    "popup sprite pools"
)
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    """  override public function new(noteStyle:NoteStyle)
  {
    super();

    this.noteStyle = noteStyle;
  }""",
    """  override public function new(noteStyle:NoteStyle)
  {
    super();

    this.noteStyle = noteStyle;
  }

  function obtainJudgementSprite(rating:String):Null<FunkinSprite>
  {
    var pool = judgementPools.get(rating);
    if (pool == null)
    {
      pool = [];
      judgementPools.set(rating, pool);
    }

    for (sprite in pool)
    {
      if (!sprite.exists)
      {
        FlxTween.cancelTweensOf(sprite);
        sprite.revive();
        sprite.alpha = 1;
        sprite.velocity.set(0, 0);
        sprite.acceleration.set(0, 0);
        sprite.drag.set(0, 0);
        return sprite;
      }
    }

    var sprite = noteStyle.buildJudgementSprite(rating);
    if (sprite != null)
    {
      pool.push(sprite);
      add(sprite);
    }
    return sprite;
  }

  function obtainComboSprite(digit:Int):Null<FunkinSprite>
  {
    var pool = comboPools.get(digit);
    if (pool == null)
    {
      pool = [];
      comboPools.set(digit, pool);
    }

    for (sprite in pool)
    {
      if (!sprite.exists)
      {
        FlxTween.cancelTweensOf(sprite);
        sprite.revive();
        sprite.alpha = 1;
        sprite.velocity.set(0, 0);
        sprite.acceleration.set(0, 0);
        sprite.drag.set(0, 0);
        return sprite;
      }
    }

    var sprite = noteStyle.buildComboNumSprite(digit);
    if (sprite != null)
    {
      pool.push(sprite);
      add(sprite);
    }
    return sprite;
  }""",
    "popup sprite pool acquisition"
)
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    "var rating:Null<FunkinSprite> = noteStyle.buildJudgementSprite(daRating);",
    "var rating:Null<FunkinSprite> = obtainJudgementSprite(daRating);",
    "reuse judgement sprites"
)
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    "    add(rating);",
    "    // Sprite is already attached to the group by obtainJudgementSprite().",
    "avoid duplicate judgement group insertion"
)
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    """        remove(rating, true);
        rating.destroy();""",
    """        rating.kill();""",
    "retain judgement sprites for reuse"
)
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    "var numScore:Null<FunkinSprite> = noteStyle.buildComboNumSprite(digit);",
    "var numScore:Null<FunkinSprite> = obtainComboSprite(digit);",
    "reuse combo digit sprites"
)
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    "      add(numScore);",
    "      // Sprite is already attached to the group by obtainComboSprite().",
    "avoid duplicate combo group insertion"
)
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    """          remove(numScore, true);
          numScore.destroy();""",
    """          numScore.kill();""",
    "retain combo sprites for reuse"
)

# Enlarge Freeplay capsules and Story level titles independently from the stage camera.
# Keep the separate Freeplay hit target aligned with the transformed visual group.
portmaster_patch_file(
    "source/funkin/ui/freeplay/SongMenuItem.hx",
    """  public function new(x:Float, y:Float)
  {
    super(x, y);

    capsule = new FlxSprite();""",
    """  public function new(x:Float, y:Float)
  {
    super(x, y);

    #if PORTMASTER_SQUARE_VIEW
    this.scale.set(1.15, 1.15);
    #end

    capsule = new FlxSprite();""",
    "square Freeplay capsule group scale"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/SongMenuItem.hx",
    """    theActualHitbox.x = x + 100;
    theActualHitbox.y = y + 20;

    super.update(elapsed);""",
    """    theActualHitbox.x = x + (100 * scale.x);
    theActualHitbox.y = y + (20 * scale.y);
    theActualHitbox.width = Math.round((capsule.width / 1.4) * scale.x);
    theActualHitbox.height = Math.round((capsule.height / 1.4) * scale.y);

    super.update(elapsed);""",
    "align Freeplay hitbox with scaled capsule group"
)
portmaster_patch_file(
    "source/funkin/ui/story/LevelTitle.hx",
    """  function buildLevelTitle():Void
  {
    title = level.buildTitleGraphic();
    add(title);
  }""",
    """  function buildLevelTitle():Void
  {
    title = level.buildTitleGraphic();
    #if PORTMASTER_SQUARE_VIEW
    title.scale.set(1.30, 1.30);
    title.updateHitbox();
    #end
    add(title);
  }""",
    "square Story level title scale"
)
portmaster_patch_file(
    "source/funkin/ui/story/LevelTitle.hx",
    """    lock = new FlxSprite(0, 0).loadGraphic(Paths.image('storymenu/ui/lock'));
    lock.x = title.x + title.width + LOCK_PAD;""",
    """    lock = new FlxSprite(0, 0).loadGraphic(Paths.image('storymenu/ui/lock'));
    #if PORTMASTER_SQUARE_VIEW
    lock.scale.set(1.30, 1.30);
    lock.updateHitbox();
    #end
    lock.x = title.x + title.width + LOCK_PAD;""",
    "square Story lock scale"
)

# Scale the health bar, score text and both health icons as one aligned HUD unit.
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    var healthBarYPos:Float = isDownscroll ? FlxG.height * 0.1 : FlxG.height * 0.9;

    healthBarBG.y = healthBarYPos;""",
    """    var healthBarYPos:Float = isDownscroll ? FlxG.height * 0.1 : FlxG.height * 0.9;

    var portmasterHudScale:Float = 1.0;
    #if PORTMASTER_SQUARE_VIEW
    portmasterHudScale = 1.40;
    healthBarBG.scale.set(portmasterHudScale, portmasterHudScale);
    healthBarBG.updateHitbox();
    healthBar.scale.set(portmasterHudScale, portmasterHudScale);
    scoreText.scale.set(portmasterHudScale, portmasterHudScale);
    #end

    healthBarBG.y = healthBarYPos;""",
    "scale square health HUD together"
)
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    healthBar.x = healthBarBG.x + 4;
    healthBar.y = healthBarBG.y + 4;""",
    """    healthBar.x = healthBarBG.x + (4 * portmasterHudScale);
    healthBar.y = healthBarBG.y + (4 * portmasterHudScale);""",
    "align scaled health fill"
)
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    scoreText.x = healthBarBG.x + healthBarBG.width - 190;
    scoreText.y = healthBarBG.y + 30;""",
    """    scoreText.x = healthBarBG.x + healthBarBG.width - (190 * portmasterHudScale);
    scoreText.y = healthBarBG.y + (30 * portmasterHudScale);""",
    "align scaled score text"
)
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """      iconP2 = new HealthIcon('dad', 1);
      iconP2.y = healthBar.y - (iconP2.height / 2);""",
    """      iconP2 = new HealthIcon('dad', 1);
      #if PORTMASTER_SQUARE_VIEW
      iconP2.scale.set(1.25, 1.25);
      iconP2.updateHitbox();
      #end
      iconP2.y = healthBar.y - (iconP2.height / 2);""",
    "scale opponent health icon"
)
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """      iconP1 = new HealthIcon('bf', 0);
      iconP1.y = healthBar.y - (iconP1.height / 2);""",
    """      iconP1 = new HealthIcon('bf', 0);
      #if PORTMASTER_SQUARE_VIEW
      iconP1.scale.set(1.25, 1.25);
      iconP1.updateHitbox();
      #end
      iconP1.y = healthBar.y - (iconP1.height / 2);""",
    "scale player health icon"
)


# The square HUD uses a moderate, shared scale so bar, fill, score and icons remain aligned.
# Their previous 1.2/1.6 multipliers made the HUD oversized on the square display.

# Upstream enables pointer validation and stack-trace metadata unconditionally.
# Keep these diagnostics in debug builds, but omit their documented runtime cost in release.
portmaster_patch_file(
    "project.hxp",
    """    // Enable stack trace tracking. Good for debugging but has a (minor) performance impact.
    setHaxedef("HXCPP_CHECK_POINTER");
    setHaxedef("HXCPP_STACK_LINE");
    setHaxedef("HXCPP_STACK_TRACE");
    setHaxedef("hscriptPos");""",
    """    // Keep detailed runtime diagnostics in debug builds only. PortMaster release builds
    // prioritize frame consistency and memory headroom; the Game Over lifecycle is guarded.
    if (isDebug())
    {
      setHaxedef("HXCPP_CHECK_POINTER");
      setHaxedef("HXCPP_STACK_LINE");
      setHaxedef("HXCPP_STACK_TRACE");
      setHaxedef("hscriptPos");
    }""",
    "release runtime diagnostics overhead"
)

print("PortMaster runtime defaults and async preload safeguards applied.")
print("Square displays: square logical UI canvas; native stage zoom reveals additional vertical scene space.")
print("Camera blend buffers are lazy; player note/hold/effect pools are prewarmed; note HSV shaders are lazy.")
print("Title, main menu, story, Freeplay, options, transitions, and results receive square-screen positioning.")


# Square-screen refinements: stage asset prewarm, note visuals, exit confirmation, and diagnostics.


# Keep incoming notes and sustain trails at their NoteStyle-authored scale.
# The previous 1.10 multiplier made colored chart notes visibly oversized.

# Restart a pooled splash even when it is asked to play the same animation again.
portmaster_patch_file(
    "source/funkin/play/notes/NoteSplash.hx",
    "    this.playAnimation('splash${direction.nameUpper}${variant}');",
    "    this.playAnimation('splash${direction.nameUpper}${variant}', true);",
    "restart reused note splash animation"
)

# Prevent a delayed holdCoverStart callback from switching a released hold back
# into its infinite continuation animation.
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    "  var sparks:FlxSprite;",
    "  var sparks:FlxSprite;\n  var isEnding:Bool = false;",
    "track hold-cover ending state"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """    if (holdNote == null || glow == null) return;
    glow.setPosition(this.x, this.y);""",
    """    if (holdNote == null || glow == null) return;
    isEnding = false;
    glow.setPosition(this.x, this.y);""",
    "reset hold-cover ending state"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """    if (holdNote == null || glow == null) return;
    var direction:NoteDirection = holdNote.noteDirection;
    glow.animation.play('holdCover${direction.colorName.toTitleCase()}');""",
    """    if (isEnding || holdNote == null || glow == null) return;
    var direction:NoteDirection = holdNote.noteDirection;
    glow.animation.play('holdCover${direction.colorName.toTitleCase()}');""",
    "prevent hold loop after release"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """    if (holdNote == null || glow == null) return;
    var direction:NoteDirection = holdNote.noteDirection;
    glow.animation.play('holdCoverEnd${direction.colorName.toTitleCase()}', true);""",
    """    if (holdNote == null || glow == null) return;
    isEnding = true;
    var direction:NoteDirection = holdNote.noteDirection;
    glow.animation.play('holdCoverEnd${direction.colorName.toTitleCase()}', true);""",
    "mark hold-cover end before animation"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    "    if (animationName.startsWith('holdCoverStart'))",
    "    if (animationName.startsWith('holdCoverStart') && !isEnding)",
    "ignore delayed hold-cover start callback"
)

# Increase Freeplay's actual capsule/label scale; FlxSpriteGroup.scale alone
# does not resize every child sprite in this layout.
portmaster_patch_file(
    "source/funkin/ui/freeplay/SongMenuItem.hx",
    "  public var realScaled:Float = 0.8;",
    "  public var realScaled:Float = 0.9;",
    "Freeplay capsule and song-title scale"
)

# Add a shared square offset to Freeplay's auxiliary labels and DJ.
portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    """  override function create():Void
  {
    super.create();""",
    """  inline function getPortMasterSquareYOffset():Float
  {
    #if PORTMASTER_SQUARE_VIEW
    return Math.max(0, (FlxG.height - FlxG.initialHeight) * 0.5);
    #else
    return 0;
    #end
  }

  override function create():Void
  {
    super.create();""",
    "Freeplay square offset helper"
)
for original, replacement, label in (
    ("fpScoreDisplay = new FreeplayScore(FlxG.width - (FullScreenScaleMode.gameNotchSize.x + 353), 60, 7, 100, styleData);",
     """fpScoreDisplay = new FreeplayScore(FlxG.width - (FullScreenScaleMode.gameNotchSize.x + 353), 60 + getPortMasterSquareYOffset(), 7, 100, styleData);
     #if PORTMASTER_SQUARE_VIEW
     fpScoreDisplay.scale.set(1.10, 1.10);
     fpScoreDisplay.x -= 35;
     #end""", "Freeplay score display"),
    ("letterSort = new LetterSort((CUTOUT_WIDTH * SONGS_POS_MULTI) + 400, 75);",
     """letterSort = new LetterSort((CUTOUT_WIDTH * SONGS_POS_MULTI) + 400, 75 + getPortMasterSquareYOffset());
     #if PORTMASTER_SQUARE_VIEW
     letterSort.scale.set(1.10, 1.10);
     #end""", "Freeplay letter sort"),
    ("txtCompletion = new AtlasText(FlxG.width - (FullScreenScaleMode.gameNotchSize.x + 95), 87, '69', AtlasFont.FREEPLAY_CLEAR);",
     """txtCompletion = new AtlasText(FlxG.width - (FullScreenScaleMode.gameNotchSize.x + 95), 87 + getPortMasterSquareYOffset(), '69', AtlasFont.FREEPLAY_CLEAR);
     #if PORTMASTER_SQUARE_VIEW
     txtCompletion.scale.set(1.10, 1.10);
     txtCompletion.x -= 8;
     #end""", "Freeplay completion label"),
    ("ostName = new FlxText(8 - FullScreenScaleMode.gameNotchSize.x, 8, FlxG.width - 8 - 8, Constants.DEFAULT_OST_NAME, 48);",
     """ostName = new FlxText(8 - FullScreenScaleMode.gameNotchSize.x, 8 + getPortMasterSquareYOffset(), FlxG.width - 8 - 8, Constants.DEFAULT_OST_NAME, 48);
     #if PORTMASTER_SQUARE_VIEW
     ostName.scale.set(1.10, 1.10);
     #end""", "Freeplay OST label"),
    ("charSelectHint = new FlxText(-40, 18, FlxG.width - 8 - 8, 'Press [ LOL ] to change characters', 32);",
     """charSelectHint = new FlxText(-40, 18 + getPortMasterSquareYOffset(), FlxG.width - 8 - 8, 'Press [ LOL ] to change characters', 32);
     #if PORTMASTER_SQUARE_VIEW
     charSelectHint.scale.set(1.10, 1.10);
     #end""", "Freeplay character hint"),
    ("createFreeplayDJ((CUTOUT_WIDTH * DJ_POS_MULTI) + 640, 366, currentCharacterId);",
     "createFreeplayDJ((CUTOUT_WIDTH * DJ_POS_MULTI) + 640, 366 + getPortMasterSquareYOffset(), currentCharacterId);", "Freeplay DJ position"),
):
    portmaster_patch_file("source/funkin/ui/freeplay/FreeplayState.hx", original, replacement, label)

# SongMenuItem.intendedY is already centered by the earlier square hitbox patch.
portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    "    var topLeftCornerText:FlxText = new FlxText(Math.max(FullScreenScaleMode.gameNotchSize.x, 8), 8, 0, 'FREEPLAY', 48);",
    "    var topLeftCornerText:FlxText = new FlxText(Math.max(FullScreenScaleMode.gameNotchSize.x, 8), 8 + getPortMasterSquareYOffset(), 0, 'FREEPLAY', 48);",
    "center Freeplay title header"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    "    freeplayTxtBg.x = topLeftCornerText.x - 8;",
    """    freeplayTxtBg.x = topLeftCornerText.x - 8;
    freeplayTxtBg.y = topLeftCornerText.y - 8;""",
    "align Freeplay title background"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    "    freeplayArrow = new FlxText(Math.max(FullScreenScaleMode.gameNotchSize.x, 8), 8, 0, '<---', 48);",
    "    freeplayArrow = new FlxText(Math.max(FullScreenScaleMode.gameNotchSize.x, 8), 8 + getPortMasterSquareYOffset(), 0, '<---', 48);",
    "center Freeplay header arrow"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    "    var fnfHighscoreSpr:FlxSprite = new FlxSprite(FlxG.width - (FullScreenScaleMode.gameNotchSize.x + 420), 70);",
    """    var fnfHighscoreSpr:FlxSprite = new FlxSprite(FlxG.width - (FullScreenScaleMode.gameNotchSize.x + 420), 70 + getPortMasterSquareYOffset());
    #if PORTMASTER_SQUARE_VIEW
    fnfHighscoreSpr.scale.set(1.10, 1.10);
    fnfHighscoreSpr.updateHitbox();
    fnfHighscoreSpr.x -= 32;
    #end""",
    "center and enlarge Freeplay high score graphic"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    "    var clearBoxSprite:FlxSprite = new FlxSprite(FlxG.width - (FullScreenScaleMode.gameNotchSize.x + 115), 65).loadGraphic(Paths.image('freeplay/clearBox'));",
    """    var clearBoxSprite:FlxSprite = new FlxSprite(FlxG.width - (FullScreenScaleMode.gameNotchSize.x + 115), 65 + getPortMasterSquareYOffset()).loadGraphic(Paths.image('freeplay/clearBox'));
    #if PORTMASTER_SQUARE_VIEW
    clearBoxSprite.scale.set(1.10, 1.10);
    clearBoxSprite.updateHitbox();
    clearBoxSprite.x -= 10;
    #end""",
    "center and enlarge Freeplay clear box"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/AlbumRoll.hx",
    "import flixel.group.FlxSpriteGroup;",
    """import flixel.FlxG;
import flixel.group.FlxSpriteGroup;""",
    "import FlxG for square AlbumRoll placement"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/AlbumRoll.hx",
    """  public function new()
  {
    super();

    newAlbumArt = FunkinSprite.createTextureAtlas((FlxG.width + -360) - FullScreenScaleMode.gameNotchSize.x, 220, "freeplay/albumRoll/freeplayAlbum");""",
    """  inline function getPortMasterSquareYOffset():Float
  {
    #if PORTMASTER_SQUARE_VIEW
    return Math.max(0, (FlxG.height - FlxG.initialHeight) * 0.5);
    #else
    return 0;
    #end
  }

  public function new()
  {
    super();

    newAlbumArt = FunkinSprite.createTextureAtlas((FlxG.width + -360) - FullScreenScaleMode.gameNotchSize.x, 220 + getPortMasterSquareYOffset(), "freeplay/albumRoll/freeplayAlbum");""",
    "center Freeplay album art"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/AlbumRoll.hx",
    "    difficultyStars = new DifficultyStars((FlxG.width - 330) - FullScreenScaleMode.gameNotchSize.x, 209);",
    "    difficultyStars = new DifficultyStars((FlxG.width - 330) - FullScreenScaleMode.gameNotchSize.x, 209 + getPortMasterSquareYOffset());",
    "center Freeplay album difficulty stars"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/AlbumRoll.hx",
    "    albumTitle = FunkinSprite.createSparrow((FlxG.width - 355) - FullScreenScaleMode.gameNotchSize.x, 500, assetKey);",
    "    albumTitle = FunkinSprite.createSparrow((FlxG.width - 355) - FullScreenScaleMode.gameNotchSize.x, 500 + getPortMasterSquareYOffset(), assetKey);",
    "center Freeplay album title"
)
# Transition gradients are already positioned from FlxG.height by the earlier Freeplay layout patch.

# Story header labels follow the same centered content band.
portmaster_patch_file(
    "source/funkin/ui/story/StoryMenuState.hx",
    "scoreText = new FlxText(Math.max(FullScreenScaleMode.gameNotchSize.x, 10), 10, 0, 'HIGH SCORE: 42069420');",
    "scoreText = new FlxText(Math.max(FullScreenScaleMode.gameNotchSize.x, 10), 10 + getPortMasterSquareYOffset(), 0, 'HIGH SCORE: 42069420');",
    "Story score label position"
)
portmaster_patch_file(
    "source/funkin/ui/story/StoryMenuState.hx",
    "levelTitleText = new FlxText(Math.max((FlxG.width * 0.7), FlxG.width - FullScreenScaleMode.gameNotchSize.x), 10, 0, 'LEVEL 1');",
    "levelTitleText = new FlxText(Math.max((FlxG.width * 0.7), FlxG.width - FullScreenScaleMode.gameNotchSize.x), 10 + getPortMasterSquareYOffset(), 0, 'LEVEL 1');",
    "Story level label position"
)

# Center the title intro credit sequence on square screens.
portmaster_patch_file(
    "source/funkin/ui/title/TitleState.hx",
    "      money.y += (i * 60) + 200;",
    """      #if PORTMASTER_SQUARE_VIEW
      money.y += (FlxG.height * 0.5) - 60 + (i * 60);
      #else
      money.y += (i * 60) + 200;
      #end""",
    "center title intro credit text"
)
portmaster_patch_file(
    "source/funkin/ui/title/TitleState.hx",
    "    coolText.y += (textGroup.length * 60) + 200;",
    """    #if PORTMASTER_SQUARE_VIEW
    coolText.y += (FlxG.height * 0.5) - 60 + (textGroup.length * 60);
    #else
    coolText.y += (textGroup.length * 60) + 200;
    #end""",
    "center title intro additional text"
)
portmaster_patch_file(
    "source/funkin/ui/title/TitleState.hx",
    "    ngSpr.screenCenter(X);",
    """    ngSpr.screenCenter(X);
    #if PORTMASTER_SQUARE_VIEW
    var portmasterMaxLogoHeight:Float = FlxG.height * 0.30;
    if (ngSpr.height > portmasterMaxLogoHeight)
    {
      var portmasterLogoScale:Float = portmasterMaxLogoHeight / ngSpr.height;
      ngSpr.scale.set(ngSpr.scale.x * portmasterLogoScale, ngSpr.scale.y * portmasterLogoScale);
      ngSpr.updateHitbox();
    }
    ngSpr.screenCenter(X);
    ngSpr.y = Math.max(0, FlxG.height - ngSpr.height - 24);
    #end""",
    "separate Newgrounds logo from attribution text on square screens"
)

# Shift the preferences list into the square canvas instead of leaving it at y=30.
portmaster_patch_file(
    "source/funkin/ui/options/PreferencesMenu.hx",
    """    createPrefItems();
    createPrefDescription();

    camFollow = new FlxObject(FlxG.width / 2, 0, 140, 70);""",
    """    createPrefItems();
    createPrefDescription();

    #if PORTMASTER_SQUARE_VIEW
    var portmasterOptionsYOffset:Float = (FlxG.height - FlxG.initialHeight) * 0.5;
    for (item in items.members) if (item != null) item.y += portmasterOptionsYOffset;
    for (item in preferenceItems.members) if (item != null) item.y += portmasterOptionsYOffset;
    #end

    camFollow = new FlxObject(FlxG.width / 2, 0, 140, 70);""",
    "square preferences list position"
)

# Throttled hitch telemetry across gameplay and the slowest menus.
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """  override public function update(elapsed:Float):Void
  {
    if (criticalFailure) return;""",
    """  override public function update(elapsed:Float):Void
  {
    #if PORTMASTER_GLES2
    if (subState == null) funkin.util.PortMasterPerf.logSlowFrame('gameplay', elapsed, currentSong == null ? 'unknown' : currentSong.id);
    #end

    if (criticalFailure) return;""",
    "log throttled gameplay frame hitches"
)
portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """  override function update(elapsed:Float):Void
  {
    maskShaderDifficulty.swagSprX = difficulty.x;""",
    """  override function update(elapsed:Float):Void
  {
    #if PORTMASTER_GLES2
    funkin.util.PortMasterPerf.logSlowFrame('results', elapsed);
    #end
    maskShaderDifficulty.swagSprX = difficulty.x;""",
    "log throttled results frame hitches"
)
portmaster_patch_file(
    "source/funkin/play/PauseSubState.hx",
    """  override public function update(elapsed:Float):Void
  {
    super.update(elapsed);""",
    """  override public function update(elapsed:Float):Void
  {
    #if PORTMASTER_GLES2
    funkin.util.PortMasterPerf.logSlowFrame('pause', elapsed);
    #end
    super.update(elapsed);""",
    "log throttled pause frame hitches"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    """  override function update(elapsed:Float):Void
  {
    super.update(elapsed);""",
    """  override function update(elapsed:Float):Void
  {
    #if PORTMASTER_GLES2
    funkin.util.PortMasterPerf.logSlowFrame('freeplay', elapsed);
    #end
    super.update(elapsed);""",
    "log throttled Freeplay frame hitches"
)
portmaster_patch_file(
    "source/funkin/ui/story/StoryMenuState.hx",
    """  override function update(elapsed:Float):Void
  {
    Conductor.instance.update();""",
    """  override function update(elapsed:Float):Void
  {
    #if PORTMASTER_GLES2
    funkin.util.PortMasterPerf.logSlowFrame('story', elapsed);
    #end
    Conductor.instance.update();""",
    "log throttled Story Mode frame hitches"
)
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    var res:ResultState = new ResultState({""",
    """    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Results] opening results substate');
    #end
    var res:ResultState = new ResultState({""",
    "log Results transition start"
)
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    openSubState(res);
  }""",
    """    openSubState(res);
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Results] results substate opened');
    #end
  }""",
    "log Results transition completion"
)
portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """  public function new(params:ResultsStateParams)
  {
    super();""",
    """  public function new(params:ResultsStateParams)
  {
    super();
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Results] constructor');
    #end""",
    "log Results constructor"
)
portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """  override function create():Void
  {
    if (FlxG.sound.music != null) FlxG.sound.music.stop();""",
    """  override function create():Void
  {
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Results] create begin');
    #end
    if (FlxG.sound.music != null) FlxG.sound.music.stop();""",
    "log Results create"
)

# FNF-style exit confirmation dialog; the default selection is NO.
exit_dialog = root / "source/funkin/ui/PortMasterExitSubState.hx"
exit_dialog.parent.mkdir(parents=True, exist_ok=True)
exit_dialog.write_text("""package funkin.ui;

import flixel.FlxG;
import flixel.FlxSprite;
import flixel.util.FlxColor;
import funkin.Paths;
import funkin.audio.FunkinSound;
import funkin.graphics.FunkinSprite;
import funkin.ui.AtlasText.AtlasFont;

class PortMasterExitSubState extends MusicBeatSubState
{
  public static var isOpen:Bool = false;

  var selected:Int = 1;
  var inputUnlockTime:Float = 0;
  var yesText:AtlasText;
  var noText:AtlasText;

  override public function create():Void
  {
    super.create();
    isOpen = true;
    inputUnlockTime = haxe.Timer.stamp() + 0.25;

    var background = new FlxSprite(0, 0);
    background.loadGraphic(Paths.image('menuBG'));
    background.setGraphicSize(FlxG.width, FlxG.height);
    background.updateHitbox();
    background.scrollFactor.set();
    background.alpha = 0.34;
    add(background);

    var shade = new FlxSprite(0, 0);
    shade.makeGraphic(FlxG.width, FlxG.height, FlxColor.BLACK);
    shade.scrollFactor.set();
    shade.alpha = 0.76;
    add(shade);

    var panel = new FunkinSprite(0, 0);
    panel.makeSolidColor(Std.int(FlxG.width * 0.84), Std.int(FlxG.height * 0.30), 0xFF242424);
    panel.scrollFactor.set();
    panel.screenCenter();
    add(panel);

    var prompt = new AtlasText(0, panel.y + panel.height * 0.22, 'QUIT THE GAME?', AtlasFont.BOLD);
    prompt.screenCenter(X);
    add(prompt);

    yesText = new AtlasText(0, panel.y + panel.height * 0.62, 'YES', AtlasFont.BOLD);
    noText = new AtlasText(0, panel.y + panel.height * 0.62, 'NO', AtlasFont.BOLD);
    yesText.x = panel.x + panel.width * 0.25 - yesText.width * 0.5;
    noText.x = panel.x + panel.width * 0.75 - noText.width * 0.5;

    // Use one top-most camera for the whole dialog overlay. This avoids the
    // gameplay world/HUD/other camera stack drawing the modal multiple times.
    var overlayCamera = FlxG.cameras.list.length > 0
      ? FlxG.cameras.list[FlxG.cameras.list.length - 1]
      : FlxG.camera;
    background.cameras = [overlayCamera];
    shade.cameras = [overlayCamera];
    panel.cameras = [overlayCamera];
    prompt.cameras = [overlayCamera];
    yesText.cameras = [overlayCamera];
    noText.cameras = [overlayCamera];

    add(yesText);
    add(noText);
    updateSelection();
  }

  override public function update(elapsed:Float):Void
  {
    super.update(elapsed);
    if (haxe.Timer.stamp() < inputUnlockTime) return;
    if (controls.UI_LEFT_P || controls.UI_RIGHT_P || controls.UI_UP_P || controls.UI_DOWN_P)
    {
      selected = 1 - selected;
      updateSelection();
      FunkinSound.playOnce(Paths.sound('scrollMenu'), 0.4);
    }
    if (controls.BACK_P)
    {
      close();
      return;
    }
    if (controls.ACCEPT_P)
    {
      FunkinSound.playOnce(Paths.sound('confirmMenu'), 0.7);
      if (selected == 0)
      {
        var ledBinary:String = Sys.getEnv('FNF_MCU_LED_BIN') ?? '';
        if (ledBinary != '')
        {
          if (Sys.getEnv('FNF_MCU_LED_ROOT') == '1') Sys.command(ledBinary, ['OFF']);
          else if (Sys.getEnv('FNF_MCU_LED_SUDO') == '1') Sys.command('sudo', ['-n', ledBinary, 'OFF']);
        }
        Sys.exit(0);
      }
      else close();
    }
  }

  function updateSelection():Void
  {
    yesText.alpha = selected == 0 ? 1.0 : 0.55;
    noText.alpha = selected == 1 ? 1.0 : 0.55;
  }

  override public function close():Void
  {
    isOpen = false;
    super.close();
  }

  override public function destroy():Void
  {
    isOpen = false;
    super.destroy();
  }
}
""")

portmaster_patch_file(
    "source/funkin/util/plugins/EvacuateDebugPlugin.hx",
    "import flixel.FlxBasic;",
    "import flixel.FlxBasic;\nimport flixel.FlxG;\nimport flixel.input.gamepad.FlxGamepadInputID;",
    "import global exit chord gamepad symbols"
)

portmaster_patch_file(
    "source/funkin/util/plugins/EvacuateDebugPlugin.hx",
    """  public function new()
  {
    super();
  }""",
    """  public function new()
  {
    super();
  }

  var exitChordWasDown:Bool = false;""",
    "exit chord input state"
)
portmaster_patch_file(
    "source/funkin/util/plugins/EvacuateDebugPlugin.hx",
    """  override public function update(elapsed:Float):Void
  {
    super.update(elapsed);

    if (FlxG.keys.justPressed.F4)""",
    """  override public function update(elapsed:Float):Void
  {
    super.update(elapsed);

    #if PORTMASTER_GLES2
    var gamepad = FlxG.gamepads.lastActive;
    // Select + Start, or the dedicated FN/Guide button + Start.
    var exitModifierDown:Bool = gamepad != null && (gamepad.pressed.BACK || gamepad.pressed.GUIDE);
    var exitChordDown:Bool = gamepad != null && gamepad.pressed.START && exitModifierDown;
    if (exitChordDown && !exitChordWasDown)
    {
      if (FlxG.state != null && !funkin.ui.PortMasterExitSubState.isOpen)
      {
        var exitDialog = new funkin.ui.PortMasterExitSubState();
        if (FlxG.state.subState != null) FlxG.state.subState.openSubState(exitDialog);
        else FlxG.state.openSubState(exitDialog);
      }
    }
    exitChordWasDown = exitChordDown;
    #end

    if (FlxG.keys.justPressed.F4)""",
    "single Select or FN plus Start exit confirmation"
)

print("PortMaster refinements applied: selective stage prewarm, square HUD/lanes/menus, FPS option, hitch logs, and exit confirmation.")


# Reflow remaining vertical menus into the centered square viewport.
portmaster_patch_file(
    "source/funkin/play/PauseSubState.hx",
    "        var yPos:Float = 70 * entryIndex + 30;",
    """        var yPos:Float = 70 * entryIndex + 30;
        #if PORTMASTER_SQUARE_VIEW
        yPos += (FlxG.height - FlxG.initialHeight) * 0.5;
        #end""",
    "square pause menu placement"
)
portmaster_patch_file(
    "source/funkin/ui/options/ControlsMenu.hx",
    "    var y = deviceList == null ? 30 : 120;",
    """    var y:Float = deviceList == null ? 30 : 120;
    #if PORTMASTER_SQUARE_VIEW
    y += (FlxG.height - FlxG.initialHeight) * 0.5;
    #end""",
    "square controls menu placement"
)
portmaster_patch_file(
    "source/funkin/ui/options/OptionsState.hx",
    "    var item = items.createItem(0, 100 + items.length * 100, name, BOLD, callback);",
    """    var itemY:Float = 100 + items.length * 100;
    #if PORTMASTER_SQUARE_VIEW
    itemY += (FlxG.height - FlxG.initialHeight) * 0.5;
    #end
    var item = items.createItem(0, itemY, name, BOLD, callback);""",
    "square options root menu placement"
)


# Character texture atlases are separate from the stage library. In particular,
# the base GF Animate Atlas is in shared:characters/gf, so stage-only preloading
# leaves it and similar character assets to upload during gameplay.
portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    "import funkin.data.notestyle.NoteStyleRegistry;",
    "import funkin.data.notestyle.NoteStyleRegistry;\nimport funkin.data.character.CharacterData.CharacterDataParser;",
    "character data parser import"
)
portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """      checkLibrary(stageDirectory);
      checkLibrary('tutorial');""",
    """      checkLibrary(stageDirectory);

      // Character libraries may differ from the stage library.
      if (playParams != null)
      {
        var characterChart = playParams.targetSong.getDifficulty(
          playParams.targetDifficulty ?? Constants.DEFAULT_DIFFICULTY,
          playParams.targetVariation ?? Constants.DEFAULT_VARIATION
        );
        if (characterChart != null && characterChart.characters != null)
        {
          var characterIds = [
            characterChart.characters.player,
            characterChart.characters.girlfriend,
            characterChart.characters.opponent
          ];
          var requestedLibraries:Array<String> = [];
          for (characterId in characterIds)
          {
            if (characterId == null || characterId == '') continue;
            var characterData = CharacterDataParser.fetchCharacterData(characterId);
            if (characterData == null) continue;
            var library = Paths.getLibrary(characterData.assetPath);
            if (library != 'preload' && library != 'shared' && library != stageDirectory && !requestedLibraries.contains(library))
            {
              requestedLibraries.push(library);
              checkLibrary(library, true);
            }
            for (animation in characterData.animations)
            {
              if (animation.assetPath == null || animation.assetPath == '') continue;
              var animationLibrary = Paths.getLibrary(animation.assetPath);
              if (animationLibrary != 'preload' && animationLibrary != 'shared' && animationLibrary != stageDirectory
                && !requestedLibraries.contains(animationLibrary))
              {
                requestedLibraries.push(animationLibrary);
                checkLibrary(animationLibrary, true);
              }
            }
          }
        }
      }
      checkLibrary('tutorial');""",
    "load selected character asset libraries"
)

portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """      var callback = callbacks?.add('song:' + path);
      Assets.loadSound(path).onComplete(function(_)
      {
        if (callback != null) callback();
      });""",
    """      var callback = callbacks?.add('song:' + path);
      var songLoadFuture = Assets.loadSound(path);
      songLoadFuture.onComplete(function(_)
      {
        if (callback != null) callback();
      });
      songLoadFuture.onError(function(error)
      {
        Sys.println('[PortMaster][Loading][ERROR] failed song audio asset ' + path + ': ' + Std.string(error));
        if (callback != null) callback();
      });""",
    "log failed song audio loads and release the loading callback"
)
portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    "  function checkLibrary(library:String):Void",
    "  function checkLibrary(library:String, optional:Bool = false):Void",
    "allow optional character libraries to fail without aborting song load"
)
portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """      if (!LimeAssets.libraryPaths.exists(library)) throw 'Missing library: ' + library;""",
    """      if (library == null || library == '')
      {
        if (optional)
        {
          Sys.println('[PortMaster][Loading][WARN] optional character library missing: ' + library);
          return;
        }
        Sys.println('[PortMaster][Loading][ERROR] required library missing: ' + library);
        throw 'Missing library: ' + library;
      }""",
    "distinguish optional character libraries from required stage libraries"
)
portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """      var callback = callbacks?.add('library:' + library);
      Assets.loadLibrary(library).onComplete(function(_)
      {
        if (callback != null) callback();
      });""",
    """      var callback = callbacks?.add('library:' + library);
      var libraryLoadFuture = Assets.loadLibrary(library);
      libraryLoadFuture.onComplete(function(_)
      {
        if (callback != null) callback();
      });
      libraryLoadFuture.onError(function(error)
      {
        Sys.println('[PortMaster][Loading][ERROR] failed library ' + library + ': ' + Std.string(error));
        if (callback != null) callback();
      });""",
    "log failed library loads and release the loading callback"
)



# Defer selected character and stage texture warming until LoadingState.onLoad().
# checkLibrary() is asynchronous: the old create()-time cache ran before libraries
# finished loading, so OpenFLAssets.exists/cacheTexture silently missed assets.
portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """  function onLoad():Void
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

    #if PORTMASTER_GLES2
    // Decode the default pause track during loading rather than on the first pause.
    funkin.FunkinMemory.cacheSound(Paths.music('breakfast/breakfast'));
    #end

    // Stop the instrumental.""",
    """  function onLoad():Void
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

    #if PORTMASTER_GLES2
    // Decode the default pause track during loading rather than on the first pause.
    funkin.FunkinMemory.cacheSound(Paths.music('breakfast/breakfast'));
    #end

    #if PORTMASTER_GLES2
    var portmasterPreloadStarted:Float = haxe.Timer.stamp();
    Sys.println('[PortMaster][Preload] begin ' + (playParams?.targetSong?.id ?? 'unknown'));
    try
    {
      preloadPortMasterAssets();
      Sys.println('[PortMaster][Preload] completed in ' + Math.round((haxe.Timer.stamp() - portmasterPreloadStarted) * 1000) + 'ms');
    }
    catch (preloadError:Dynamic)
    {
      // Prewarming is an optimization only. A missing optional stage/character
      // texture must never prevent the selected song from starting.
      Sys.println('[PortMaster][Preload] skipped after error: ' + Std.string(preloadError));
    }
    #end

    // Stop the instrumental.""",
    "defer gameplay prewarm until all asset libraries are ready"
)
portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """  static var stageDirectory:String = "shared";""",
    """  #if PORTMASTER_GLES2
  function preloadPortMasterAssets():Void
  {
    if (playParams == null || playParams.targetSong == null) return;

    var chart = playParams.targetSong.getDifficulty(
      playParams.targetDifficulty ?? Constants.DEFAULT_DIFFICULTY,
      playParams.targetVariation ?? Constants.DEFAULT_VARIATION
    );
    if (chart == null) return;

    // Resolve unqualified Paths.image/Paths.sound calls against this song's stage library.
    Paths.setCurrentLevel(stageDirectory);
    var preloadStart:Float = haxe.Timer.stamp();
    var warmedCharacterAssets:Array<String> = [];

    if (chart.characters != null)
    {
      var characterIds = [
        chart.characters.player,
        chart.characters.girlfriend,
        chart.characters.opponent
      ];
      for (characterId in characterIds)
      {
        if (characterId == null || characterId == '') continue;
        var characterData = CharacterDataParser.fetchCharacterData(characterId);
        if (characterData == null)
        {
          Sys.println('[PortMaster][Preload] character data missing: ' + characterId);
          continue;
        }

        var assetEntries:Array<Dynamic> = [{path: characterData.assetPath, renderType: characterData.renderType}];
        for (animation in characterData.animations)
        {
          if (animation.assetPath != null && animation.assetPath != '')
          {
            var animationRenderType = animation.renderType;
            if (animationRenderType == null || animationRenderType == '') animationRenderType = characterData.renderType;
            assetEntries.push({path: animation.assetPath, renderType: animationRenderType});
          }
        }

        for (entry in assetEntries)
        {
          var assetKey:String = entry.path;
          if (assetKey == null || assetKey == '' || warmedCharacterAssets.contains(assetKey)) continue;
          warmedCharacterAssets.push(assetKey);

          var hasExplicitLibrary:Bool = assetKey.indexOf(':') >= 0;
          var assetLibrary:Null<String> = hasExplicitLibrary ? Paths.getLibrary(assetKey) : null;
          var assetPath:String = Paths.stripLibrary(assetKey);
          if (entry.renderType == 'animateatlas' || entry.renderType == 'multianimateatlas')
          {
            var atlasPath:String = '';
            if (hasExplicitLibrary)
            {
              atlasPath = Paths.animateAtlas(assetPath, assetLibrary);
            }
            else
            {
              var stageAtlasPath = Paths.animateAtlas(assetPath, stageDirectory);
              var sharedAtlasPath = Paths.animateAtlas(assetPath, 'shared');
              if (OpenFLAssets.exists(stageAtlasPath + '/Animation.json')) atlasPath = stageAtlasPath;
              else if (OpenFLAssets.exists(sharedAtlasPath + '/Animation.json')) atlasPath = sharedAtlasPath;
              else atlasPath = Paths.animateAtlas(assetPath);
            }

            var animationJson = atlasPath + '/Animation.json';
            var spriteMapJson = atlasPath + '/spritemap1.json';
            var spriteMapPng = atlasPath + '/spritemap1.png';
            if (OpenFLAssets.exists(animationJson)) OpenFLAssets.getText(animationJson);
            if (OpenFLAssets.exists(spriteMapJson)) OpenFLAssets.getText(spriteMapJson);
            if (OpenFLAssets.exists(spriteMapPng))
            {
              var characterAtlasBitmap = OpenFLAssets.getBitmapData(spriteMapPng, true);
              if (characterAtlasBitmap != null && FlxG.stage != null && FlxG.stage.context3D != null)
              {
                characterAtlasBitmap.getTexture(FlxG.stage.context3D);
              }
              else
              {
                Sys.println('[PortMaster][Preload] atlas bitmap loaded without active GLES context: ' + spriteMapPng);
              }
            }
            else
            {
              Sys.println('[PortMaster][Preload] character atlas missing after library load: ' + spriteMapPng);
            }
          }
          else
          {
            var imageKey = hasExplicitLibrary ? Paths.image(assetPath, assetLibrary) : Paths.image(assetPath);
            funkin.FunkinMemory.cacheTexture(imageKey);
            Sys.println('[PortMaster][Preload] warmed character texture ' + imageKey);
          }
        }
      }
    }

    var stageEntry = funkin.data.stage.StageRegistry.instance.fetchEntry(chart.stage ?? Constants.DEFAULT_STAGE);
    var stageData = stageEntry?._data;
    var stageAssetCount:Int = 0;
    var warmedStageProps:Array<String> = [];
    if (stageData != null)
    {
      for (prop in stageData.props)
      {
        if (prop.assetPath == null || prop.assetPath == '' || prop.assetPath.startsWith('#')) continue;
        if (warmedStageProps.contains(prop.assetPath)) continue;
        warmedStageProps.push(prop.assetPath);

        var hasExplicitLibrary:Bool = prop.assetPath.indexOf(':') >= 0;
        var assetLibrary:String = hasExplicitLibrary ? Paths.getLibrary(prop.assetPath) : stageDirectory;
        var assetPath:String = Paths.stripLibrary(prop.assetPath);
        if (prop.animType == 'animateatlas')
        {
          var atlasPath = Paths.animateAtlas(assetPath, assetLibrary);
          var animationJson = atlasPath + '/Animation.json';
          var spriteMapJson = atlasPath + '/spritemap1.json';
          var spriteMapPng = atlasPath + '/spritemap1.png';
          if (OpenFLAssets.exists(animationJson)) OpenFLAssets.getText(animationJson);
          if (OpenFLAssets.exists(spriteMapJson)) OpenFLAssets.getText(spriteMapJson);
          if (OpenFLAssets.exists(spriteMapPng))
          {
            var stageAtlasBitmap = OpenFLAssets.getBitmapData(spriteMapPng, true);
            if (stageAtlasBitmap != null && FlxG.stage != null && FlxG.stage.context3D != null)
            {
              stageAtlasBitmap.getTexture(FlxG.stage.context3D);
            }
          }
        }
        else
        {
          var imageKey = Paths.image(assetPath, assetLibrary);
          funkin.FunkinMemory.cacheTexture(imageKey);
        }
        stageAssetCount++;
      }
    }
    else
    {
      Sys.println('[PortMaster][Preload] stage data unavailable: ' + chart.stage);
    }

    // Scripted stages may declare dynamic textures and one-shot sounds.
    if (stageEntry != null)
    {
      for (stageAssetPath in stageEntry.fetchAssetPaths())
      {
        if (stageAssetPath == null || stageAssetPath == '') continue;
        if (!OpenFLAssets.exists(stageAssetPath))
        {
          Sys.println('[PortMaster][Preload] declared stage asset missing after library load: ' + stageAssetPath);
          continue;
        }
        if (stageAssetPath.endsWith('.ogg') || stageAssetPath.endsWith('.mp3') || stageAssetPath.endsWith('.wav'))
        {
          funkin.FunkinMemory.cacheSound(stageAssetPath);
          stageAssetCount++;
        }
        else if (stageAssetPath.endsWith('.png') || stageAssetPath.endsWith('.jpg') || stageAssetPath.endsWith('.jpeg'))
        {
          funkin.FunkinMemory.cacheTexture(stageAssetPath);
          stageAssetCount++;
        }
      }
    }

    Sys.println('[PortMaster][Preload] completed after library loads: '
      + warmedCharacterAssets.length + ' character assets, ' + stageAssetCount
      + ' stage assets in ' + Math.round((haxe.Timer.stamp() - preloadStart) * 1000) + 'ms');
  }
  #end

  static var stageDirectory:String = "shared";""",
    "preload selected characters and scripted stage assets after asynchronous library completion"
)

# Freeplay's difficulty controls and hit target also need the square offset.
portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    """    diffSelRight = new DifficultySelector((CUTOUT_WIDTH * DJ_POS_MULTI) + 325, grpDifficulties.y - 10, true, controls, styleData, uiStateMachine);
  }""",
    """    diffSelRight = new DifficultySelector((CUTOUT_WIDTH * DJ_POS_MULTI) + 325, grpDifficulties.y - 10, true, controls, styleData, uiStateMachine);

    #if PORTMASTER_SQUARE_VIEW
    diffSelLeft.scale.set(1.10, 1.10);
    diffSelRight.scale.set(1.10, 1.10);
    var portmasterFreeplayYOffset:Float = getPortMasterSquareYOffset();
    // The difficulty and dot groups were already shifted at construction.
    // Only these standalone selectors need the square offset here.
    diffSelLeft.y += portmasterFreeplayYOffset;
    diffSelRight.y += portmasterFreeplayYOffset;
    #end
  }""",
    "Freeplay difficulty controls square vertical placement"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    """    super.create();

    FlxG.state.persistentUpdate = false;""",
    """    super.create();

    #if FEATURE_TOUCH_CONTROLS
    #if PORTMASTER_SQUARE_VIEW
    capsuleHitbox.y += getPortMasterSquareYOffset();
    #end
    #end

    FlxG.state.persistentUpdate = false;""",
    "Freeplay capsule hitbox square vertical placement"
)


# Some atlas clips can ignore their non-looping flag when recycled. Add a
# frame-count-derived lifetime as a fallback so a note splash can never persist.
portmaster_patch_file(
    "source/funkin/play/notes/NoteSplash.hx",
    """class NoteSplash extends FlxSprite
{""",
    """class NoteSplash extends FlxSprite
{
  var portmasterSplashElapsed:Float = 0;
  var portmasterSplashLifetime:Float = 0;
  var portmasterSplashActive:Bool = false;""",
    "finite splash lifetime fields"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteSplash.hx",
    """    animation.curAnim.frameRate = splashFramerate + FlxG.random.int(-splashFramerateVariance, splashFramerateVariance);

    // Center the animation""",
    """    animation.curAnim.frameRate = splashFramerate + FlxG.random.int(-splashFramerateVariance, splashFramerateVariance);
    portmasterSplashElapsed = 0;
    portmasterSplashLifetime = Math.min(1.25, Math.max(0.15, (animation.curAnim.numFrames / Math.max(animation.curAnim.frameRate, 1)) + 0.25));
    portmasterSplashActive = true;

    // Center the animation""",
    "start finite splash lifetime"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteSplash.hx",
    """  public function onAnimationFinished(animationName:String):Void
  {
    // *lightning* *zap* *crackle*
    this.kill();
  }""",
    """  override public function update(elapsed:Float):Void
  {
    super.update(elapsed);
    if (portmasterSplashActive && exists)
    {
      portmasterSplashElapsed += elapsed;
      if (portmasterSplashElapsed >= portmasterSplashLifetime)
      {
        portmasterSplashActive = false;
        kill();
      }
    }
  }

  public function onAnimationFinished(animationName:String):Void
  {
    portmasterSplashActive = false;
    // *lightning* *zap* *crackle*
    this.kill();
  }""",
    "guarantee finite splash cleanup"
)


# Keep camera zoom events and beat bops from exceeding the requested 1.30x
# stage zoom on square screens. This is a final cap, not an extra multiplier.
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """      var zoomPlusBop = currentCameraZoom * cameraBopMultiplier;
      if (!debugUnbindCameraZoom) FlxG.camera.zoom = zoomPlusBop;""",
    """      var zoomPlusBop = currentCameraZoom * cameraBopMultiplier;
      #if PORTMASTER_SQUARE_VIEW
      zoomPlusBop = Math.min(zoomPlusBop, 1.30);
      #end
      if (!debugUnbindCameraZoom) FlxG.camera.zoom = zoomPlusBop;""",
    "cap final square camera zoom at 1.30x"
)


# Stage scripts expose fetchAssetPaths() for assets that are created dynamically
# or played as one-shot SFX. Preload those too, not only JSON stage props.


# Reassert the selected stage library before resolving its props. This protects
# stage-local assets when a menu or character lookup changed Paths.currentLevel.
portmaster_patch_file(
    "source/funkin/play/stage/Stage.hx",
    """  function buildStage():Void
  {
    log('Building stage "${this.id}" for display...');""",
    """  function buildStage():Void
  {
    if (_data.directory != null && _data.directory != '')
    {
      Paths.setCurrentLevel(_data.directory);
    }
    log('Building stage "${this.id}" for display...');""",
    "restore stage library before resolving stage props"
)

# Guns' tank clouds live in week7, and the stage script must tolerate a missing
# tankRolling prop instead of dereferencing null during retry.
portmaster_patch_file(
    "assets/preload/scripts/stages/tankmanBattlefield.hxc",
    "Paths.image('tankClouds')",
    "Paths.image('tankClouds', 'week7')",
    "resolve Tankman Battlefield clouds from week7"
)
portmaster_patch_file(
    "assets/preload/scripts/stages/tankmanBattlefield.hxc",
    "  var clouds:FlxTiledSprite;",
    """  var clouds:FlxTiledSprite;

  override function fetchAssetPaths():Array<String>
  {
    var results:Array<String> = super.fetchAssetPaths();
    results.push(Paths.image('tankClouds', 'week7'));
    return results;
  }""",
    "preload dynamically created Tankman clouds"
)
portmaster_patch_file(
    "assets/preload/scripts/stages/tankmanBattlefield.hxc",
    "  var tankX:Float = 400;",
    "  var tankX:Float = 400;\n  var missingTankRollingLogged:Bool = false;",
    "track missing tank prop diagnostic"
)
portmaster_patch_file(
    "assets/preload/scripts/stages/tankmanBattlefield.hxc",
    """    var tankRolling = getNamedProp('tankRolling');
    tankRolling.angle = tankAngle - 90 + 15;""",
    """    var tankRolling = getNamedProp('tankRolling');
    if (tankRolling == null)
    {
      if (!missingTankRollingLogged)
      {
        Sys.println('[PortMaster][Guns] Missing tankRolling stage prop; tank movement skipped to prevent a crash.');
        missingTankRollingLogged = true;
      }
      return;
    }
    tankRolling.angle = tankAngle - 90 + 15;""",
    "guard Guns tank movement when stage prop is unavailable"
)

# A recycled NoteSplash must be active again. If the selected animation is
# missing, kill the sprite immediately rather than leaving an immortal instance.
portmaster_patch_file(
    "source/funkin/play/notes/NoteSplash.hx",
    "    this.playAnimation('splash${direction.nameUpper}${variant}', true);",
    """    this.revive();
    this.active = true;
    this.visible = true;
    this.playAnimation('splash${direction.nameUpper}${variant}', true);""",
    "reactivate recycled note splash"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteSplash.hx",
    "    if (animation.curAnim == null) return;",
    """    if (animation.curAnim == null)
    {
      portmasterSplashActive = false;
      kill();
      return;
    }""",
    "kill splash when requested animation is unavailable"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteSplash.hx",
    """  override public function update(elapsed:Float):Void
  {""",
    """  override public function kill():Void
  {
    portmasterSplashActive = false;
    super.kill();
  }

  override public function update(elapsed:Float):Void
  {""",
    "reset splash lifetime when pooled sprite is killed"
)

# Keep ratings and combo digits positioned relative to the original 16:9 play
# area, centered in the square canvas. Their original physics/tween timings stay
# untouched; long frame stalls are addressed by the loading fixes above.
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    "    rating.y = (FlxG.camera.height * 0.45 - 60);",
    """    #if PORTMASTER_SQUARE_VIEW
    rating.y = (FlxG.initialHeight * 0.45 - 60) + ((FlxG.height - FlxG.initialHeight) * 0.5);
    #else
    rating.y = (FlxG.camera.height * 0.45 - 60);
    #end""",
    "center judgement popup in square playfield"
)
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    "      numScore.y = (FlxG.camera.height * 0.44);",
    """      #if PORTMASTER_SQUARE_VIEW
      numScore.y = (FlxG.initialHeight * 0.44) + ((FlxG.height - FlxG.initialHeight) * 0.5);
      #else
      numScore.y = (FlxG.camera.height * 0.44);
      #end""",
    "center combo digits in square playfield"
)


# SustainTrail renders custom vertices from graphicWidth/graphicHeight, not FlxSprite.scale.
# Apply the receptor's note-style scale to those actual geometry values so hold bars
# retain the same thickness as their matching notes on the square handheld layout.
portmaster_patch_file(
    "source/funkin/play/notes/SustainTrail.hx",
    "  var zoom:Float = 1;",
    "  var zoom:Float = 1;\n  var portmasterBaseZoom:Float = 1.0;",
    "store unscaled sustain-trail zoom"
)
portmaster_patch_file(
    "source/funkin/play/notes/SustainTrail.hx",
    "    zoom *= noteStyle.fetchHoldNoteScale();",
    "    zoom *= noteStyle.fetchHoldNoteScale();\n    portmasterBaseZoom = zoom;",
    "capture base sustain-trail zoom after note-style setup"
)
portmaster_patch_file(
    "source/funkin/play/notes/SustainTrail.hx",
    "  function getBaseScrollSpeed()",
    """  public function setPortMasterStrumlineScale(scaleX:Float, scaleY:Float):Void
  {
    if (graphic == null) return;
    // Hold sprites are pooled. Reapply from the original note-style zoom
    // instead of multiplying the previous note's scale on every reuse.
    zoom = portmasterBaseZoom * scaleX;
    graphicWidth = graphic.width / 8 * zoom;
    // sustainLength is assigned before this call and rebuilds graphicHeight.
    graphicHeight *= scaleY;
    updateHitbox();
    updateClipping();
  }

  function getBaseScrollSpeed()""",
    "scale pooled sustain geometry without cumulative zoom"
)
portmaster_patch_file(
    "source/funkin/play/notes/Strumline.hx",
    """      holdNoteSprite.sustainLength = note.length;
      holdNoteSprite.missedNote = false;""",
    """      holdNoteSprite.sustainLength = note.length;
      // Apply after sustainLength is assigned: SustainTrail builds custom
      // vertices from graphicWidth/graphicHeight rather than FlxSprite.scale.
      var portmasterHoldStyleScale:Float = noteKindStyle.getStrumlineScale();
      holdNoteSprite.setPortMasterStrumlineScale(
        portmasterHoldStyleScale * strumlineScale.x,
        portmasterHoldStyleScale * strumlineScale.y
      );
      holdNoteSprite.missedNote = false;""",
    "scale sustain trail custom geometry after length initialization"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteSplash.hx",
    """  var portmasterSplashActive:Bool = false;""",
    """  var portmasterSplashActive:Bool = false;
  var portmasterSplashBaseScaleX:Float = 1.0;
  var portmasterSplashBaseScaleY:Float = 1.0;""",
    "remember base note splash scale"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteSplash.hx",
    """    setupSplashGraphic(noteStyle);

    this.animation.onFinish.add(this.onAnimationFinished);""",
    """    setupSplashGraphic(noteStyle);
    portmasterSplashBaseScaleX = scale.x;
    portmasterSplashBaseScaleY = scale.y;

    this.animation.onFinish.add(this.onAnimationFinished);""",
    "capture note splash style scale"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteSplash.hx",
    """  public function play(direction:NoteDirection, ?variant:Int):Void
  {""",
    """  public function setPortMasterStrumlineScale(scaleX:Float, scaleY:Float):Void
  {
    scale.set(portmasterSplashBaseScaleX * scaleX, portmasterSplashBaseScaleY * scaleY);
    updateHitbox();
  }

  public function play(direction:NoteDirection, ?variant:Int):Void
  {""",
    "scale note splash to strumline"
)
portmaster_patch_file(
    "source/funkin/play/notes/Strumline.hx",
    """    if (splash != null)
    {
      splash.play(direction);""",
    """    if (splash != null)
    {
      var portmasterSplashStyleScale:Float = noteStyle.getStrumlineScale();
      splash.setPortMasterStrumlineScale(
        portmasterSplashStyleScale * strumlineScale.x,
        portmasterSplashStyleScale * strumlineScale.y
      );
      splash.play(direction);""",
    "align note splash scale with receptors"
)


# Throttled frame telemetry for gameplay and menu/state transitions.
perf_helper = root / "source/funkin/util/PortMasterPerf.hx"
perf_helper.parent.mkdir(parents=True, exist_ok=True)
perf_helper.write_text("""package funkin.util;

class PortMasterPerf
{
  #if PORTMASTER_GLES2
  static var lastLogByScene:Map<String, Float> = new Map<String, Float>();
  #end

  public static function logSlowFrame(scene:String, elapsed:Float, ?detail:String):Void
  {
    #if PORTMASTER_GLES2
    if (elapsed < 0.025) return;

    var now:Float = haxe.Timer.stamp();
    var previous:Null<Float> = lastLogByScene.get(scene);
    if (previous != null && now - previous < 0.5) return;

    lastLogByScene.set(scene, now);
    var suffix:String = (detail == null || detail == '') ? '' : ' | ' + detail;
    Sys.println('[PortMaster][Frame] ' + scene + ' slow frame ' + Math.round(elapsed * 1000) + 'ms' + suffix);
    #end
  }
}
""")

# R36T Max RGB feedback: use exact RGB through Lime when the controller supports
# SDL GameControllerSetLED, and named mcu_led presets as a safe hardware fallback.
led_helper = root / "source/funkin/util/PortMasterLed.hx"
led_helper.parent.mkdir(parents=True, exist_ok=True)
led_helper.write_text("""package funkin.util;

import funkin.play.notes.NoteDirection;
import funkin.save.Save;
#if PORTMASTER_GLES2
import sys.FileSystem;
import sys.thread.Lock;
import sys.thread.Mutex;
import sys.thread.Thread;
#end

private typedef PortMasterLedRequest =
{
  var mode:String;
}

interface PortMasterLedBackend
{
  public function isAvailable():Bool;
  public function setPreset(preset:String):Bool;
}

class NullPortMasterLedBackend implements PortMasterLedBackend
{
  public function new() {}
  public function isAvailable():Bool return false;
  public function setPreset(preset:String):Bool return false;
}

#if PORTMASTER_GLES2
class McuPortMasterLedBackend implements PortMasterLedBackend
{
  final binary:String;
  final useRoot:Bool;
  final useSudo:Bool;

  public function new(binary:String, useRoot:Bool, useSudo:Bool)
  {
    this.binary = binary;
    this.useRoot = useRoot;
    this.useSudo = useSudo;
  }

  public function isAvailable():Bool
  {
    return binary != '' && FileSystem.exists(binary) && (useRoot || useSudo);
  }

  public function setPreset(preset:String):Bool
  {
    if (!isAvailable()) return false;
    var status:Int = useRoot ? Sys.command(binary, [preset]) : Sys.command('sudo', ['-n', binary, preset]);
    return status == 0;
  }
}
#end

class PortMasterLed
{
  static var initialized:Bool = false;
  static var available:Bool = false;
  static var enabled:Bool = false;
  static var feedbackMode:String = 'dynamic';
  static var backend:PortMasterLedBackend = new NullPortMasterLedBackend();

  #if PORTMASTER_GLES2
  static var workerStarted:Bool = false;
  static var pending:Array<PortMasterLedRequest> = [];
  static var mutex:Mutex = new Mutex();
  static var wake:Lock = new Lock();
  static var resetToken:Int = 0;
  static var idleTimer:Null<haxe.Timer> = null;
  static var titleBeatIndex:Int = 0;
  static var loadingTimer:Null<haxe.Timer> = null;
  static var lastNotePulseTime:Float = -1;
  static var lastNotePulseDuration:Float = 240;
  #end

  public static function initialize():Void
  {
    if (initialized) return;
    initialized = true;

    #if PORTMASTER_GLES2
    var binary:String = Sys.getEnv('FNF_MCU_LED_BIN') ?? '';
    backend = new McuPortMasterLedBackend(
      binary,
      Sys.getEnv('FNF_MCU_LED_ROOT') == '1',
      Sys.getEnv('FNF_MCU_LED_SUDO') == '1'
    );
    available = backend.isAvailable();

    var options:Dynamic = Save.instance.getModOptions('portmaster');
    if (available && Reflect.field(options, 'dynamicRgbInitialized') != true)
    {
      Reflect.setField(options, 'dynamicRgbEnabled', true);
      Reflect.setField(options, 'dynamicRgbInitialized', true);
      Save.instance.setModOptions('portmaster', options);
    }
    enabled = available && Reflect.field(options, 'dynamicRgbEnabled') != false;
    var savedMode:Dynamic = Reflect.field(options, 'dynamicRgbMode');
    feedbackMode = savedMode == 'whiteBeat' ? 'whiteBeat' : 'dynamic';
    if (available) Sys.println('[PortMaster][LED] backend=mcu_led enabled=' + enabled + ' mode=' + feedbackMode);
    else Sys.println('[PortMaster][LED] no supported backend; Null backend active');
    #end
  }

  public static function isAvailable():Bool
  {
    initialize();
    return available;
  }

  public static function isEnabled():Bool
  {
    initialize();
    return available && enabled;
  }

  public static function getModeKey():String
  {
    initialize();
    return feedbackMode == 'whiteBeat' ? 'White Beat' : 'Dynamic Colors';
  }

  public static function setMode(mode:String):Void
  {
    initialize();
    #if PORTMASTER_GLES2
    if (!available) return;
    feedbackMode = mode == 'whiteBeat' ? 'whiteBeat' : 'dynamic';
    var options:Dynamic = Save.instance.getModOptions('portmaster');
    Reflect.setField(options, 'dynamicRgbMode', feedbackMode);
    Save.instance.setModOptions('portmaster', options);
    if (enabled)
    {
      cancelIdleTimer();
      enqueue({mode: 'OFF'});
    }
    #end
  }

  public static function setEnabled(value:Bool):Void
  {
    initialize();
    if (!available) return;

    enabled = value;
    var options:Dynamic = Save.instance.getModOptions('portmaster');
    Reflect.setField(options, 'dynamicRgbEnabled', value);
    Reflect.setField(options, 'dynamicRgbInitialized', true);
    Save.instance.setModOptions('portmaster', options);

    if (value) enqueue({mode: 'OFF'});
    else
    {
      stopLoadingPulse();
      cancelIdleTimer();
      enqueue({mode: 'OFF'}, true);
    }
  }

  #if PORTMASTER_GLES2
  static function enqueue(request:PortMasterLedRequest, force:Bool = false):Void
  {
    initialize();
    if (!available || (!enabled && !force)) return;

    if (!workerStarted)
    {
      workerStarted = true;
      Thread.create(workerLoop);
    }

    mutex.acquire();
    var shouldWake:Bool = pending.length == 0;
    if (request.mode == 'OFF')
    {
      // An explicit clear supersedes every queued color transition.
      pending.splice(0, pending.length);
    }
    else if (pending.length >= 12)
    {
      pending.shift();
    }
    pending.push(request);
    mutex.release();
    if (shouldWake) wake.release();
  }

  static function scheduleReset(durationMs:Float, resetMode:String):Void
  {
    if (!isEnabled()) return;

    mutex.acquire();
    resetToken++;
    var token:Int = resetToken;
    if (idleTimer != null) idleTimer.stop();

    idleTimer = haxe.Timer.delay(function()
    {
      mutex.acquire();
      var shouldWakeReset:Bool = false;
      if (token == resetToken)
      {
        resetToken++;
        idleTimer = null;
        shouldWakeReset = pending.length == 0;
        // A reset to OFF supersedes queued colors; sustain restoration stays ordered.
        if (resetMode == 'OFF' || pending.length >= 12) pending.splice(0, pending.length);
        pending.push({mode: resetMode});
      }
      mutex.release();
      if (shouldWakeReset) wake.release();
    }, Std.int(Math.max(80, durationMs)));
    mutex.release();
  }

  static function cancelIdleTimer():Void
  {
    mutex.acquire();
    resetToken++;
    if (idleTimer != null)
    {
      idleTimer.stop();
      idleTimer = null;
    }
    mutex.release();
  }

  static function workerLoop():Void
  {
    var lastMode:String = '';
    var lastAppliedAt:Float = 0;
    var lastFailure:String = '';
    while (true)
    {
      wake.wait();
      // Drain the bounded FIFO before sleeping again. A single-slot mailbox
      // silently overwrote fast note/beat/OFF transitions and left stale colors.
      while (true)
      {
        mutex.acquire();
        var request:Null<PortMasterLedRequest> = pending.length > 0 ? pending.shift() : null;
        mutex.release();
        if (request == null) break;
        var requestTime:Float = haxe.Timer.stamp();
      // Reassert occasionally in case ArkOS or another service changed the MCU
      // state behind our back; avoid spawning mcu_led for every same-color note.
      if (request.mode == lastMode && requestTime - lastAppliedAt < 0.35) continue;

      var succeeded:Bool = backend.setPreset(request.mode);
      var fallbackModes:Array<String> = switch (request.mode)
      {
        case 'Breathing_White': ['White', 'Breathing_Red_Green_Blue'];
        case 'Breathing_Orange': ['Orange', 'Breathing_Red_Green'];
        case 'Breathing_Cyan': ['Cyan', 'Breathing_Green_Blue'];
        case 'Breathing_Purple': ['Purple', 'Breathing_Red_Blue'];
        case 'Breathing_Blue': ['Blue'];
        case 'Breathing_Red': ['Red'];
        case 'Breathing_Green': ['Green'];
        default: request.mode.indexOf('Breathing_') == 0 ? [request.mode.substr('Breathing_'.length)] : [];
      };
      if (!succeeded)
      {
        for (fallbackMode in fallbackModes)
        {
          if (backend.setPreset(fallbackMode))
          {
            succeeded = true;
            Sys.println('[PortMaster][LED] using preset alias ' + fallbackMode + ' for ' + request.mode);
            break;
          }
        }
      }

      if (succeeded)
      {
        lastMode = request.mode;
        lastAppliedAt = haxe.Timer.stamp();
        lastFailure = '';
      }
      else
      {
        // Never leave a stale color glowing when a requested preset is unknown.
        if (request.mode != 'OFF' && backend.setPreset('OFF'))
        {
          lastMode = 'OFF';
          lastAppliedAt = haxe.Timer.stamp();
        }
        if (lastFailure != request.mode)
        {
          Sys.println('[PortMaster][LED] preset failed; cleared LED: ' + request.mode);
          lastFailure = request.mode;
        }
        }
      }
    }
  }

  static function pulse(mode:String, durationMs:Float, resetMode:String = 'OFF'):Void
  {
    if (!isEnabled()) return;
    enqueue({mode: mode});
    scheduleReset(Math.max(70, durationMs), resetMode);
  }
  #end

  public static function note(direction:NoteDirection, durationMs:Float = 0):Void
  {
    #if PORTMASTER_GLES2
    var pulseDuration:Float = Math.max(240, durationMs + 120);
    var now:Float = haxe.Timer.stamp();
    var isChord:Bool = lastNotePulseTime >= 0 && now - lastNotePulseTime <= 0.008;
    if (isChord) pulseDuration = Math.max(pulseDuration, lastNotePulseDuration);
    lastNotePulseTime = now;
    lastNotePulseDuration = pulseDuration;
    if (feedbackMode == 'whiteBeat' || isChord)
    {
      pulse('White', pulseDuration);
      return;
    }
    switch (direction)
    {
      case LEFT: pulse('Purple', pulseDuration);
      case DOWN: pulse('Cyan', pulseDuration);
      case UP: pulse('Green', pulseDuration);
      case RIGHT: pulse('Red', pulseDuration);
    }
    #end
  }

  public static function miss():Void
  {
    #if PORTMASTER_GLES2
    var now:Float = haxe.Timer.stamp();
    var isChord:Bool = lastNotePulseTime >= 0 && now - lastNotePulseTime <= 0.008;
    var duration:Float = isChord ? Math.max(260, lastNotePulseDuration) : 260;
    // The miss pulse and sustain restoration were handled above.
    #end
  }

  static function beatPulseDuration(maxDurationMs:Float):Float
  {
    #if PORTMASTER_GLES2
    var beatMs:Float = funkin.Conductor.instance.stepLengthMs * 4;
    return Math.max(70, Math.min(maxDurationMs, beatMs * 0.62));
    #else
    return maxDurationMs;
    #end
  }

  public static function menuBeat():Void
  {
    #if PORTMASTER_GLES2
    pulse('Orange', beatPulseDuration(140));
    #end
  }

  public static function previewBeat():Void
  {
    #if PORTMASTER_GLES2
    pulse(feedbackMode == 'whiteBeat' ? 'White' : 'Orange', beatPulseDuration(140));
    #end
  }

  public static function songBeat():Void
  {
    #if PORTMASTER_GLES2
    if (feedbackMode == 'whiteBeat') pulse('White', beatPulseDuration(140));
    #end
  }

  public static function titleBeat():Void
  {
    #if PORTMASTER_GLES2
    if (!isEnabled()) return;
    // The title screen always cycles the three requested colors, regardless
    // of the selected in-song feedback mode.
    var colors:Array<String> = ['Purple', 'Blue', 'White'];
    var color:String = colors[titleBeatIndex % colors.length];
    titleBeatIndex++;
    pulse(color, beatPulseDuration(160));
    #end
  }

  public static function loadingBeat():Void
  {
    #if PORTMASTER_GLES2
    pulse('White', 150);
    #end
  }

  public static function startLoadingPulse():Void
  {
    #if PORTMASTER_GLES2
    if (!isEnabled()) return;
    stopLoadingPulse();
    pulse('White', 180);
    loadingTimer = new haxe.Timer(420);
    loadingTimer.run = function()\n    {\n      pulse('White', 180);\n    };
    #end
  }

  public static function stopLoadingPulse():Void
  {
    #if PORTMASTER_GLES2
    if (loadingTimer != null)
    {
      loadingTimer.stop();
      loadingTimer = null;
    }
    #end
  }

  public static function confirm():Void
  {
    #if PORTMASTER_GLES2
    pulse('White', 180);
    #end
  }

  public static function selection():Void
  {
    // Cursor movement is intentionally silent; confirm() owns white flashes.
  }

  public static function idle():Void
  {
    #if PORTMASTER_GLES2
    stopLoadingPulse();
    if (!isEnabled()) return;
    cancelIdleTimer();
    enqueue({mode: 'OFF'});
    #end
  }

  public static function turnOff():Void
  {
    #if PORTMASTER_GLES2
    initialize();
    if (!available) return;
    stopLoadingPulse();
    cancelIdleTimer();
    enqueue({mode: 'OFF'}, true);
    #end
  }
}
""")

portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    "import funkin.play.notes.NoteVibrationsHandler;",
    "import funkin.play.notes.NoteVibrationsHandler;\n#if PORTMASTER_GLES2\nimport funkin.util.PortMasterLed;\n#end",
    "import reactive PortMaster RGB LED controller"
)
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """        if (!isBotPlayMode)
        {
          // Judge the miss.""",
    """        if (!isBotPlayMode)
        {
          #if PORTMASTER_GLES2
          PortMasterLed.miss();
          #end
          // Judge the miss.""",
    "reactive RGB LED on missed notes"
)
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    playerStrumline.hitNote(note, !event.isComboBreak);
    if (event.doesNotesplash)""",
    """    playerStrumline.hitNote(note, !event.isComboBreak);
    #if PORTMASTER_GLES2
    PortMasterLed.note(note.noteData.getDirection(), note.length);
    #end
    if (event.doesNotesplash)""",
    "reactive RGB LED on successful note hits"
)
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """  override public function destroy():Void
  {
    Sys.println('[PortMaster][PlayState] destroy begin');
    performCleanup();""",
    """  override public function destroy():Void
  {
    #if PORTMASTER_GLES2
    PortMasterLed.idle();
    #end
    Sys.println('[PortMaster][PlayState] destroy begin');
    performCleanup();""",
    "restore idle RGB LED when leaving gameplay"
)

portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    // Calling event.cancelEvent() skips animations and penalties. Neat!
    if (event.eventCanceled) return;

    health += event.healthChange;""",
    """    // Calling event.cancelEvent() skips animations and penalties. Neat!
    if (event.eventCanceled) return;

    #if PORTMASTER_GLES2
    // Wrong-direction presses are real ghost misses too, not just notes left behind.
    PortMasterLed.miss();
    #end

    health += event.healthChange;""",
    "reactive RGB feedback for wrong-direction ghost misses"
)

portmaster_patch_file(
    "source/funkin/ui/options/PreferencesMenu.hx",
    """    createPrefItemPercentage('Strumline Background'""",
    """    #if PORTMASTER_GLES2
    funkin.util.PortMasterLed.initialize();
    createPrefItemCheckbox('Dynamic RGB Console Colors',
      'Enable reactive console LED colors for note hits, misses, menu beats, loading, confirmations, and Game Over.',
      function(value:Bool):Void
      {
        funkin.util.PortMasterLed.setEnabled(value);
      },
      funkin.util.PortMasterLed.isEnabled(),
      funkin.util.PortMasterLed.isAvailable());
    #end
    createPrefItemPercentage('Strumline Background'""",
    "Dynamic RGB Console Colors preference"
)

# Reuse FNF's existing note-vibration handler through Lime's SDL gamepad rumble API.
# This avoids the Android/iOS-only extension-haptics library on Linux handhelds.
portmaster_patch_file(
    "source/funkin/util/HapticUtil.hx",
    """    #if FEATURE_HAPTICS
    if (!HapticUtil.hapticsAvailable) return;

    final hapticsModes:Array<HapticsMode> = targetHapticsModes ?? [HapticsMode.ALL];
    if (!hapticsModes.contains(Preferences.hapticsMode)) return;

    final amplitudeValue = (amplitude * Preferences.hapticsIntensityMultiplier).clamp(0, Constants.MAX_VIBRATION_AMPLITUDE);

    if (period > 0)
    {
      final durations:Array<Float> = [];
      final amplitudes:Array<Float> = [];
      final sharpnesses:Array<Float> = [];

      final durationPeriod:Float = period / 2;

      for (i in 0...Math.ceil(duration / durationPeriod))
      {
        durations[i] = durationPeriod;
        amplitudes[i] = amplitudeValue;
        sharpnesses[i] = sharpness;
      }

      Haptic.vibratePattern(durations, amplitudes, sharpnesses);
    }
    else
    {
      Haptic.vibrateOneShot(duration, amplitudeValue, sharpness);
    }
    #end""",
    """    #if FEATURE_HAPTICS
    if (!HapticUtil.hapticsAvailable) return;

    final hapticsModes:Array<HapticsMode> = targetHapticsModes ?? [HapticsMode.ALL];
    if (!hapticsModes.contains(Preferences.hapticsMode)) return;

    final amplitudeValue = (amplitude * Preferences.hapticsIntensityMultiplier).clamp(0, Constants.MAX_VIBRATION_AMPLITUDE);

    if (period > 0)
    {
      final durations:Array<Float> = [];
      final amplitudes:Array<Float> = [];
      final sharpnesses:Array<Float> = [];
      final durationPeriod:Float = period / 2;
      for (i in 0...Math.ceil(duration / durationPeriod))
      {
        durations[i] = durationPeriod;
        amplitudes[i] = amplitudeValue;
        sharpnesses[i] = sharpness;
      }
      Haptic.vibratePattern(durations, amplitudes, sharpnesses);
    }
    else
    {
      Haptic.vibrateOneShot(duration, amplitudeValue, sharpness);
    }
    #elseif PORTMASTER_GLES2
    if (!HapticUtil.hapticsAvailable) return;

    final hapticsModes:Array<HapticsMode> = targetHapticsModes ?? [HapticsMode.ALL];
    if (!hapticsModes.contains(Preferences.hapticsMode)) return;

    final amplitudeValue:Float = (amplitude * Preferences.hapticsIntensityMultiplier).clamp(0, Constants.MAX_VIBRATION_AMPLITUDE);
    for (pad in lime.ui.Gamepad.devices)
    {
      // SDL rumble is asynchronous and does not block the render/audio thread.
      // A 25ms floor makes short mobile-style note pulses perceptible on ERM motors.
      final durationMs:Int = Std.int(Math.max(25, duration * 1000));
      try
      {
        pad.rumble(amplitudeValue, amplitudeValue, durationMs);
      }
      catch (error:Dynamic)
      {
        // Some handhelds expose a gamepad but no force-feedback endpoint.
      }
      break;
    }
    #end""",
    "route PortMaster haptics through Lime SDL rumble"
)
portmaster_patch_file(
    "source/funkin/util/HapticUtil.hx",
    """    #if FEATURE_HAPTICS
    if (Preferences.hapticsMode != HapticsMode.NONE) return true;
    #end

    return false;""",
    """    #if FEATURE_HAPTICS
    if (Preferences.hapticsMode != HapticsMode.NONE) return true;
    #elseif PORTMASTER_GLES2
    if (Sys.getEnv('DEVICE_HAS_RUMBLE') == 'N') return false;
    if (Preferences.hapticsMode != HapticsMode.NONE)
    {
      for (pad in lime.ui.Gamepad.devices) return true;
    }
    #end

    return false;""",
    "detect connected PortMaster rumble gamepad"
)
portmaster_patch_file(
    "source/funkin/ui/options/PreferencesMenu.hx",
    "#if FEATURE_HAPTICS\n    createPrefItemEnum('Haptics'",
    "#if (FEATURE_HAPTICS || PORTMASTER_GLES2)\n    createPrefItemEnum('Haptics'",
    "expose PortMaster haptics preference"
)


# Results screen: reuse clipping rectangles instead of draining FlxRect's pool
# every rendered frame. The previous draw() allocated one rectangle per frame
# plus one per visible clear-percent digit, with no matching put().
portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """  override function draw():Void
  {
    super.draw();

    songName.clipRect = FlxRect.get(Math.max(0, 520 - songName.x), 0, FlxG.width, songName.height);
    clearPercentSmall.forEachAlive(spr -> spr.clipRect = FlxRect.get(Math.max(0, 520 - spr.x), 0, FlxG.width, spr.height));

    // PROBABLY SHOULD FIX MEMORY FREE OR WHATEVER THE PUT() FUNCTION DOES !!!! FEELS LIKE IT STUTTERS!!!

    // if (songName != null && songName.frame != null)
    // maskShaderSongName.frameUV = songName.frame.uv;
  }""",
    """  override function draw():Void
  {
    super.draw();

    // Keep one rectangle per sprite and mutate it in place. FlxSprite's
    // clipRect setter rounds the supplied rectangle but retains that object.
    var songClipRect:FlxRect = songName.clipRect;
    if (songClipRect == null) songClipRect = new FlxRect();
    songClipRect.set(Math.max(0, 520 - songName.x), 0, FlxG.width, songName.height);
    songName.clipRect = songClipRect;

    clearPercentSmall.forEachAlive(spr ->
    {
      var digitClipRect:FlxRect = spr.clipRect;
      if (digitClipRect == null) digitClipRect = new FlxRect();
      digitClipRect.set(Math.max(0, 520 - spr.x), 0, FlxG.width, spr.height);
      spr.clipRect = digitClipRect;
    });
  }""",
    "reuse results clipping rectangles"
)

# Preserve the upstream results cameras and their constructor initializers.
# The allocation-free clipRect reuse above remains enabled.


# A hold-cover's continuation animation is intentionally looping while the
# sustain is held. On release, however, some atlases omit a valid end clip or
# report a looping end clip. Bound that release animation and always recycle it.
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    "  var isEnding:Bool = false;",
    """  var isEnding:Bool = false;
  var portmasterHoldEndActive:Bool = false;
  var portmasterHoldEndElapsed:Float = 0;
  var portmasterHoldEndLifetime:Float = 0;
  var portmasterHoldCoverActive:Bool = false;
  var portmasterHoldCoverElapsed:Float = 0;
  var portmasterHoldCoverLifetime:Float = 0;""",
    "track finite hold-cover release animation"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """  override public function update(elapsed):Void
  {
    super.update(elapsed);
  }""",
    """  override public function update(elapsed):Void
  {
    super.update(elapsed);

    if (portmasterHoldCoverActive && !isEnding && exists)
    {
      // The cover must never outlive its pooled sustain note. This also handles
      // early releases and missed holds when an atlas omits its end animation.
      if (holdNote == null || !holdNote.exists || !holdNote.alive || holdNote.missedNote
        || (holdNote.hitNote && holdNote.sustainLength <= 0))
      {
        portmasterHoldCoverActive = false;
        this.kill();
        return;
      }

      portmasterHoldCoverElapsed += elapsed;
      if (portmasterHoldCoverElapsed >= portmasterHoldCoverLifetime)
      {
        // Safety watchdog: use the same finite end transition instead of
        // abruptly killing or leaving a looping hold cover behind.
        playEnd();
        return;
      }
    }

    if (portmasterHoldEndActive && exists)
    {
      portmasterHoldEndElapsed += elapsed;
      if (glow == null || glow.animation.curAnim == null || portmasterHoldEndElapsed >= portmasterHoldEndLifetime)
      {
        portmasterHoldEndActive = false;
        this.kill();
      }
    }
  }""",
    "guarantee finite hold-cover release"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """    isEnding = false;
    glow.setPosition(this.x, this.y);""",
    """    isEnding = false;
    portmasterHoldEndActive = false;
    portmasterHoldEndElapsed = 0;
    portmasterHoldCoverActive = true;
    portmasterHoldCoverElapsed = 0;
    var portmasterHoldDuration:Float = holdNote == null ? 0 : holdNote.fullSustainLength;
    portmasterHoldCoverLifetime = Math.max(0.75, (portmasterHoldDuration / 1000) + 0.75);
    glow.setPosition(this.x, this.y);""",
    "reset finite hold-cover release on reuse"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """  public function playEnd():Void
  {
    if (holdNote == null || glow == null) return;
    isEnding = true;
    var direction:NoteDirection = holdNote.noteDirection;
    glow.animation.play('holdCoverEnd${direction.colorName.toTitleCase()}', true);
    if (glow.animation.curAnim != null) glow.animation.curAnim.looped = false;
  }""",
    """  public function playEnd():Void
  {
    if (isEnding || !exists || holdNote == null || glow == null) return;
    isEnding = true;
    portmasterHoldCoverActive = false;
    portmasterHoldEndActive = true;
    portmasterHoldEndElapsed = 0;

    var direction:NoteDirection = holdNote.noteDirection;
    var endAnimationName:String = 'holdCoverEnd${direction.colorName.toTitleCase()}';
    glow.animation.play(endAnimationName, true);

    if (glow.animation.curAnim == null || glow.animation.curAnim.name != endAnimationName)
    {
      portmasterHoldEndActive = false;
      this.kill();
      return;
    }

    glow.animation.curAnim.looped = false;
    portmasterHoldEndLifetime = Math.min(1.0, Math.max(0.12, (glow.animation.curAnim.numFrames / Math.max(glow.animation.curAnim.frameRate, 1)) + 0.25));
  }""",
    "bound hold-cover end animation and kill missing clips"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """  override public function kill():Void
  {
    super.kill();""",
    """  override public function kill():Void
  {
    portmasterHoldCoverActive = false;
    portmasterHoldEndActive = false;
    super.kill();""",
    "cancel hold-cover fallback timers on kill"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """  override public function revive():Void
  {
    super.revive();""",
    """  override public function revive():Void
  {
    super.revive();
    isEnding = false;
    portmasterHoldEndActive = false;
    portmasterHoldEndElapsed = 0;
    portmasterHoldCoverActive = false;
    portmasterHoldCoverElapsed = 0;
    portmasterHoldCoverLifetime = 0;""",
    "reset hold-cover timers when pooled sprite revives"
)


# The GO-Super SDL mapping deliberately keeps the gameplay lane inputs as
# reported by the device. Correct only menu-facing face-button actions once,
# and persist that migration so later user rebinds are never overwritten.
portmaster_patch_file(
    "source/funkin/input/Controls.hx",
    "import flixel.math.FlxPoint;",
    "import flixel.math.FlxPoint;\nimport funkin.save.Save;",
    "import save support for one-time PortMaster UI binding migration"
)
portmaster_patch_file(
    "source/funkin/input/Controls.hx",
    """  public function addGamepadWithSaveData(id:Int, ?padData:Dynamic):Void
  {
    gamepadsAdded.push(id);

    fromSaveData(padData, Gamepad(id));
  }""",
    """  function portmasterSwapDefaultSavedBinding(data:Dynamic, control:Control, from:FlxGamepadInputID, to:FlxGamepadInputID):Void
  {
    if (data == null) return;
    var fieldName:String = control.getName();
    var inputs:Array<Int> = Reflect.field(data, fieldName);
    // Only migrate the untouched stock default. A custom user binding is sacred.
    if (inputs != null && inputs.length == 1 && inputs[0] == from)
    {
      Reflect.setField(data, fieldName, [to]);
    }
  }

  public function addGamepadWithSaveData(id:Int, ?padData:Dynamic):Void
  {
    gamepadsAdded.push(id);

    #if PORTMASTER_SQUARE_VIEW
    var portmasterOptions:Dynamic = Save.instance.getModOptions("portmaster");
    if (Reflect.field(portmasterOptions, "uiFaceButtonMigrationV1") != true)
    {
      // The launcher normalizes the device's X/Y SDL labels. Compensate only
      // Freeplay's face-button actions so the menus retain their stock behavior.
      portmasterSwapDefaultSavedBinding(padData, Control.FREEPLAY_FAVORITE, Y, X);
      portmasterSwapDefaultSavedBinding(padData, Control.FREEPLAY_CHAR_SELECT, X, Y);

      if (padData != null) Save.instance.setControls(0, Gamepad(id), cast padData);
      Reflect.setField(portmasterOptions, "uiFaceButtonMigrationV1", true);
      Save.instance.setModOptions("portmaster", portmasterOptions);
    }

    // V2 corrects the earlier migration that accidentally changed menu
    // confirm/back to B/A. It also swaps A/B for note lanes only. Migrate
    // untouched stock bindings once; never overwrite a custom binding.
    if (Reflect.field(portmasterOptions, "noteFaceButtonMigrationV2") != true)
    {
      if (Reflect.field(portmasterOptions, "uiFaceButtonMigrationV1") == true)
      {
        portmasterSwapDefaultSavedBinding(padData, Control.ACCEPT, B, A);
        portmasterSwapDefaultSavedBinding(padData, Control.BACK, A, B);
        portmasterSwapDefaultSavedBinding(padData, Control.CUTSCENE_ADVANCE, B, A);
      }

      portmasterSwapDefaultSavedBinding(padData, Control.NOTE_DOWN, A, B);
      portmasterSwapDefaultSavedBinding(padData, Control.NOTE_RIGHT, B, A);

      if (padData != null) Save.instance.setControls(0, Gamepad(id), cast padData);
      Reflect.setField(portmasterOptions, "noteFaceButtonMigrationV2", true);
      Save.instance.setModOptions("portmaster", portmasterOptions);
    }

    // V3 completes the four-lane face-button remap and repairs legacy menu
    // saves even when V2's migration flag was already persisted by an older build.
    if (Reflect.field(portmasterOptions, "noteFaceButtonMigrationV3") != true)
    {
      portmasterSwapDefaultSavedBinding(padData, Control.NOTE_UP, Y, X);
      portmasterSwapDefaultSavedBinding(padData, Control.NOTE_LEFT, X, Y);

      if (Reflect.field(portmasterOptions, "uiFaceButtonMigrationV1") == true)
      {
        portmasterSwapDefaultSavedBinding(padData, Control.ACCEPT, B, A);
        portmasterSwapDefaultSavedBinding(padData, Control.BACK, A, B);
        portmasterSwapDefaultSavedBinding(padData, Control.CUTSCENE_ADVANCE, B, A);
      }

      if (padData != null) Save.instance.setControls(0, Gamepad(id), cast padData);
      Reflect.setField(portmasterOptions, "noteFaceButtonMigrationV3", true);
      Save.instance.setModOptions("portmaster", portmasterOptions);
    }

    if (Reflect.field(portmasterOptions, "noteFaceButtonMigrationV4") != true)
    {
      // Repair legacy menu bindings even when the old V1 flag was never saved.
      // Only the helper's single-value default bindings are changed.
      portmasterSwapDefaultSavedBinding(padData, Control.ACCEPT, B, A);
      portmasterSwapDefaultSavedBinding(padData, Control.BACK, A, B);
      portmasterSwapDefaultSavedBinding(padData, Control.CUTSCENE_ADVANCE, B, A);

      // Apply the hardware correction to all four note lanes, once.
      portmasterSwapDefaultSavedBinding(padData, Control.NOTE_UP, Y, X);
      portmasterSwapDefaultSavedBinding(padData, Control.NOTE_LEFT, X, Y);
      portmasterSwapDefaultSavedBinding(padData, Control.NOTE_DOWN, A, B);
      portmasterSwapDefaultSavedBinding(padData, Control.NOTE_RIGHT, B, A);

      if (padData != null) Save.instance.setControls(0, Gamepad(id), cast padData);
      Reflect.setField(portmasterOptions, "noteFaceButtonMigrationV4", true);
      Save.instance.setModOptions("portmaster", portmasterOptions);
    }
    #end

    fromSaveData(padData, Gamepad(id));
  }""",
    "apply one-time UI-only GO-Super face-button migration"
)
portmaster_patch_file(
    "source/funkin/input/Controls.hx",
    """      case Control.FREEPLAY_FAVORITE:
        [Y]; // Back (i.e. Select)""",
    """      case Control.FREEPLAY_FAVORITE:
        #if PORTMASTER_SQUARE_VIEW
        [X];
        #else
        [Y];
        #end // Back (i.e. Select)""",
    "PortMaster default Freeplay favorite button"
)
portmaster_patch_file(
    "source/funkin/input/Controls.hx",
    """      case Control.FREEPLAY_CHAR_SELECT:
        [X];""",
    """      case Control.FREEPLAY_CHAR_SELECT:
        #if PORTMASTER_SQUARE_VIEW
        [Y];
        #else
        [X];
        #end""",
    "PortMaster default Freeplay character select button"
)
portmaster_patch_file(
    "source/funkin/input/Controls.hx",
    """      case Control.NOTE_UP:
        [DPAD_UP, Y, LEFT_STICK_DIGITAL_UP, RIGHT_STICK_DIGITAL_UP];""",
    """      case Control.NOTE_UP:
        #if PORTMASTER_SQUARE_VIEW
        [DPAD_UP, X, LEFT_STICK_DIGITAL_UP, RIGHT_STICK_DIGITAL_UP];
        #else
        [DPAD_UP, Y, LEFT_STICK_DIGITAL_UP, RIGHT_STICK_DIGITAL_UP];
        #end""",
    "swap X/Y only for square PortMaster note input"
)
portmaster_patch_file(
    "source/funkin/input/Controls.hx",
    """      case Control.NOTE_LEFT:
        [DPAD_LEFT, X, LEFT_STICK_DIGITAL_LEFT, RIGHT_STICK_DIGITAL_LEFT];""",
    """      case Control.NOTE_LEFT:
        #if PORTMASTER_SQUARE_VIEW
        [DPAD_LEFT, Y, LEFT_STICK_DIGITAL_LEFT, RIGHT_STICK_DIGITAL_LEFT];
        #else
        [DPAD_LEFT, X, LEFT_STICK_DIGITAL_LEFT, RIGHT_STICK_DIGITAL_LEFT];
        #end""",
    "swap X/Y only for square PortMaster note input"
)
portmaster_patch_file(
    "source/funkin/input/Controls.hx",
    """      case Control.NOTE_DOWN:
        [DPAD_DOWN, A, LEFT_STICK_DIGITAL_DOWN, RIGHT_STICK_DIGITAL_DOWN];""",
    """      case Control.NOTE_DOWN:
        #if PORTMASTER_SQUARE_VIEW
        [DPAD_DOWN, B, LEFT_STICK_DIGITAL_DOWN, RIGHT_STICK_DIGITAL_DOWN];
        #else
        [DPAD_DOWN, A, LEFT_STICK_DIGITAL_DOWN, RIGHT_STICK_DIGITAL_DOWN];
        #end""",
    "swap A/B only for square PortMaster note input"
)
portmaster_patch_file(
    "source/funkin/input/Controls.hx",
    """      case Control.NOTE_RIGHT:
        [DPAD_RIGHT, B, LEFT_STICK_DIGITAL_RIGHT, RIGHT_STICK_DIGITAL_RIGHT];""",
    """      case Control.NOTE_RIGHT:
        #if PORTMASTER_SQUARE_VIEW
        [DPAD_RIGHT, A, LEFT_STICK_DIGITAL_RIGHT, RIGHT_STICK_DIGITAL_RIGHT];
        #else
        [DPAD_RIGHT, B, LEFT_STICK_DIGITAL_RIGHT, RIGHT_STICK_DIGITAL_RIGHT];
        #end""",
    "swap A/B only for square PortMaster note input"
)


# Judgement ratings and combo digits are too small on the square handheld panel.
# Scale pooled sprites once at creation so reuse does not compound the multiplier.
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    """    var sprite = noteStyle.buildJudgementSprite(rating);
    if (sprite != null)
    {
      pool.push(sprite);""",
    """    var sprite = noteStyle.buildJudgementSprite(rating);
    if (sprite != null)
    {
      #if PORTMASTER_SQUARE_VIEW
      sprite.scale.set(sprite.scale.x * 1.25, sprite.scale.y * 1.25);
      sprite.updateHitbox();
      #end
      pool.push(sprite);""",
    "increase judgement rating size once"
)
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    """    var sprite = noteStyle.buildComboNumSprite(digit);
    if (sprite != null)
    {
      pool.push(sprite);""",
    """    var sprite = noteStyle.buildComboNumSprite(digit);
    if (sprite != null)
    {
      #if PORTMASTER_SQUARE_VIEW
      sprite.scale.set(sprite.scale.x * 1.25, sprite.scale.y * 1.25);
      sprite.updateHitbox();
      #end
      pool.push(sprite);""",
    "increase combo digit size once"
)
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    "      numScore.x = (FlxG.width * 0.507) - (36 * daLoop) - 65;",
    "      numScore.x = (FlxG.width * 0.507) - (42 * daLoop) - 65;",
    "space enlarged combo digits"
)


# The upstream preStateSwitch hook purges all cached assets immediately before
# PlayState starts. That ran AFTER preloadPortMasterAssets(), deleting the
# textures we had just warmed and forcing a full GC at the worst possible time.
# Move the purge to LoadingState's async manifest callback, before song/stage
# libraries and audio are loaded, then preserve the new cache for gameplay.
portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """    initSongsManifest().onComplete(function(lib)
    {
      callbacks = new MultiCallback(onLoad);""",
    """    initSongsManifest().onComplete(function(lib)
    {
      #if PORTMASTER_GLES2
      // Clear the previous menu/song caches before loading the new song.
      funkin.FunkinMemory.clearFreeplay();
      funkin.FunkinMemory.purgeCache(true);
      #end

      callbacks = new MultiCallback(onLoad);""",
    "purge previous cache before loading the next song"
)
portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """      FlxG.signals.preStateSwitch.addOnce(function()
      {
        funkin.FunkinMemory.clearFreeplay();
        funkin.FunkinMemory.purgeCache(true);
      });""",
    """      FlxG.signals.preStateSwitch.addOnce(function()
      {
        #if !PORTMASTER_GLES2
        funkin.FunkinMemory.clearFreeplay();
        funkin.FunkinMemory.purgeCache(true);
        #end
      });""",
    "preserve warmed PortMaster textures at PlayState transition"
)


# Follow-up polish based on R36T Max on-device feedback.
# Keep all face-button remapping in gameplay lanes; menus retain stock labels.
portmaster_patch_file(
    "source/funkin/input/Controls.hx",
    """    var portmasterOptions:Dynamic = Save.instance.getModOptions("portmaster");
    if (Reflect.field(portmasterOptions, "uiFaceButtonMigrationV1") != true)""",
    """    var portmasterOptions:Dynamic = Save.instance.getModOptions("portmaster");
    // Remember whether an older build already swapped these two UI bindings.
    var portmasterHadLegacyUiSwap:Bool = Reflect.field(portmasterOptions, "uiFaceButtonMigrationV1") == true;
    if (Reflect.field(portmasterOptions, "uiFaceButtonMigrationV1") != true)""",
    "detect legacy UI face-button migration before repairing it"
)
portmaster_patch_file(
    "source/funkin/input/Controls.hx",
    """      // The launcher normalizes the device's X/Y SDL labels. Compensate only
      // Freeplay's face-button actions so the menus retain their stock behavior.
      portmasterSwapDefaultSavedBinding(padData, Control.FREEPLAY_FAVORITE, Y, X);
      portmasterSwapDefaultSavedBinding(padData, Control.FREEPLAY_CHAR_SELECT, X, Y);""",
    """      // UI buttons now remain at their stock X/Y labels. Only note lanes are swapped.
      // Existing saves from the older migration are repaired in V5 below.""",
    "stop swapping X/Y in Freeplay UI actions"
)
portmaster_patch_file(
    "source/funkin/input/Controls.hx",
    """      Reflect.setField(portmasterOptions, "noteFaceButtonMigrationV4", true);
      Save.instance.setModOptions("portmaster", portmasterOptions);
    }
    #end

    fromSaveData(padData, Gamepad(id));""",
    """      Reflect.setField(portmasterOptions, "noteFaceButtonMigrationV4", true);
      Save.instance.setModOptions("portmaster", portmasterOptions);
    }

    // V5 restores stock X/Y menu actions for saves touched by the legacy V1
    // migration, while leaving custom bindings and all four note-lane swaps intact.
    if (Reflect.field(portmasterOptions, "noteFaceButtonMigrationV5") != true)
    {
      if (portmasterHadLegacyUiSwap)
      {
        portmasterSwapDefaultSavedBinding(padData, Control.FREEPLAY_FAVORITE, X, Y);
        portmasterSwapDefaultSavedBinding(padData, Control.FREEPLAY_CHAR_SELECT, Y, X);
      }

      if (padData != null) Save.instance.setControls(0, Gamepad(id), cast padData);
      Reflect.setField(portmasterOptions, "noteFaceButtonMigrationV5", true);
      Save.instance.setModOptions("portmaster", portmasterOptions);
    }
    #end

    fromSaveData(padData, Gamepad(id));""",
    "repair legacy X/Y UI bindings without touching note-only remap"
)
portmaster_patch_file(
    "source/funkin/input/Controls.hx",
    """      case Control.FREEPLAY_FAVORITE:
        #if PORTMASTER_SQUARE_VIEW
        [X];
        #else
        [Y];
        #end // Back (i.e. Select)""",
    """      case Control.FREEPLAY_FAVORITE:
        [Y]; // Back (i.e. Select)""",
    "restore stock Y binding for Freeplay favorite"
)
portmaster_patch_file(
    "source/funkin/input/Controls.hx",
    """      case Control.FREEPLAY_CHAR_SELECT:
        #if PORTMASTER_SQUARE_VIEW
        [Y];
        #else
        [X];
        #end""",
    """      case Control.FREEPLAY_CHAR_SELECT:
        [X];""",
    "restore stock X binding for Freeplay character selection"
)

# Connect the already-defined LED beat presets to actual music-driven states.
portmaster_patch_file(
    "source/funkin/ui/title/TitleState.hx",
    """    if (!super.beatHit()) return false;

    if (!skippedIntro)""",
    """    if (!super.beatHit()) return false;
    #if PORTMASTER_GLES2
    funkin.util.PortMasterLed.titleBeat();
    #end

    if (!skippedIntro)""",
    "sync title RGB sequence to every beat"
)
portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """    if (!super.beatHit()) return false;

    danceLeft = !danceLeft;""",
    """    if (!super.beatHit()) return false;
    #if PORTMASTER_GLES2
    funkin.util.PortMasterLed.loadingBeat();
    #end

    danceLeft = !danceLeft;""",
    "sync white loading LED pulses to beats"
)
portmaster_patch_file(
    "source/funkin/ui/mainmenu/MainMenuState.hx",
    """  override function update(elapsed:Float):Void
  {
    super.update(elapsed);

    Conductor.instance.update();""",
    """  override function beatHit():Bool
  {
    if (!super.beatHit()) return false;
    #if PORTMASTER_GLES2
    funkin.util.PortMasterLed.menuBeat();
    #end
    return true;
  }

  override function update(elapsed:Float):Void
  {
    super.update(elapsed);

    Conductor.instance.update();""",
    "sync Main Menu yellow LED pulses to beats"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    """  override function update(elapsed:Float):Void
  {
    #if PORTMASTER_GLES2
    funkin.util.PortMasterPerf.logSlowFrame('freeplay', elapsed);
    #end
    super.update(elapsed);

    Conductor.instance.update(FlxG.sound?.music?.time ?? 0.0);""",
    """  override function beatHit():Bool
  {
    if (!super.beatHit()) return false;
    #if PORTMASTER_GLES2
    funkin.util.PortMasterLed.menuBeat();
    #end
    return true;
  }

  override function update(elapsed:Float):Void
  {
    #if PORTMASTER_GLES2
    funkin.util.PortMasterPerf.logSlowFrame('freeplay', elapsed);
    #end
    super.update(elapsed);

    Conductor.instance.update(FlxG.sound?.music?.time ?? 0.0);""",
    "sync Freeplay yellow LED pulses to beats"
)
portmaster_patch_file(
    "source/funkin/ui/story/StoryMenuState.hx",
    """  override function update(elapsed:Float):Void
  {
    #if PORTMASTER_GLES2
    funkin.util.PortMasterPerf.logSlowFrame('story', elapsed);
    #end
    Conductor.instance.update();""",
    """  override function beatHit():Bool
  {
    if (!super.beatHit()) return false;
    #if PORTMASTER_GLES2
    funkin.util.PortMasterLed.menuBeat();
    #end
    return true;
  }

  override function update(elapsed:Float):Void
  {
    #if PORTMASTER_GLES2
    funkin.util.PortMasterPerf.logSlowFrame('story', elapsed);
    #end
    Conductor.instance.update();""",
    "sync Story Mode yellow LED pulses to beats"
)
portmaster_patch_file(
    "source/funkin/ui/charSelect/CharSelectSubState.hx",
    """  override public function update(elapsed:Float):Void
  {
    super.update(elapsed);

    Conductor.instance.update();""",
    """  override public function beatHit():Bool
  {
    if (!super.beatHit()) return false;
    #if PORTMASTER_GLES2
    funkin.util.PortMasterLed.menuBeat();
    #end
    return true;
  }

  override public function update(elapsed:Float):Void
  {
    super.update(elapsed);

    Conductor.instance.update();""",
    "sync character selection yellow LED pulses to beats"
)
portmaster_patch_file(
    "source/funkin/ui/mainmenu/MainMenuState.hx",
    """    menuItems.onAcceptPress.add(_ ->
    {
      FlxFlicker.flicker(magenta, 1.1, 0.15, false, true);""",
    """    menuItems.onAcceptPress.add(_ ->
    {
      #if PORTMASTER_GLES2
      funkin.util.PortMasterLed.confirm();
      #end
      FlxFlicker.flicker(magenta, 1.1, 0.15, false, true);""",
    "flash console LED on Main Menu selection"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    """    if (controls.ACCEPT_P && uiStateMachine.canInteract())
    {
      currentCapsule.onConfirm();""",
    """    if (controls.ACCEPT_P && uiStateMachine.canInteract())
    {
      #if PORTMASTER_GLES2
      funkin.util.PortMasterLed.confirm();
      #end
      currentCapsule.onConfirm();""",
    "flash console LED on Freeplay selection"
)
portmaster_patch_file(
    "source/funkin/ui/story/StoryMenuState.hx",
    """    if (selectedLevel) return;

    selectedLevel = true;""",
    """    if (selectedLevel) return;

    #if PORTMASTER_GLES2
    funkin.util.PortMasterLed.confirm();
    #end
    selectedLevel = true;""",
    "flash console LED on Story week selection"
)
portmaster_patch_file(
    "source/funkin/ui/charSelect/CharSelectSubState.hx",
    """      if (allowInput && !pressedSelect && (controls.ACCEPT_P || mobileAccept))
      {
        mobileDeny = false;""",
    """      if (allowInput && !pressedSelect && (controls.ACCEPT_P || mobileAccept))
      {
        #if PORTMASTER_GLES2
        funkin.util.PortMasterLed.confirm();
        #end
        mobileDeny = false;""",
    "flash console LED on character selection"
)

# The square character selector needs the same 16:9 content framing as gameplay.
# Shift the camera by the square padding and keep its cursor centered in that
# original content area so visual previews and hit targets remain aligned.
portmaster_patch_file(
    "source/funkin/ui/charSelect/CharSelectSubState.hx",
    """    Conductor.stepHit.add(spamOnStep);
    // FlxG.debugger.track(temp, "tempBG");""",
    """    Conductor.stepHit.add(spamOnStep);
    // FlxG.debugger.track(temp, "tempBG");""",
    "preserve character selector step hook"
)
portmaster_patch_file(
    "source/funkin/ui/charSelect/CharSelectSubState.hx",
    """    camFollow.screenCenter();
    camFollow.y -= 150;""",
    """    camFollow.screenCenter();
    #if PORTMASTER_SQUARE_VIEW
    camFollow.y -= (FlxG.height - FlxG.initialHeight) * 0.5;
    #end
    camFollow.y -= 150;""",
    "center character selector 16:9 composition in square viewport"
)
portmaster_patch_file(
    "source/funkin/ui/charSelect/CharSelectSubState.hx",
    """      cursorLocIntended.y = (cursorFactor * cursorY) + (FlxG.height / 2) - cursors.main.height / 2;""",
    """      cursorLocIntended.y = (cursorFactor * cursorY) +
        #if PORTMASTER_SQUARE_VIEW (FlxG.initialHeight * 0.5) #else (FlxG.height * 0.5) #end
        - cursors.main.height / 2;""",
    "align character selector cursor with square camera frame"
)
portmaster_patch_file(
    "source/funkin/ui/charSelect/CharSelectSubState.hx",
    """    transitionGradient.scale.set(1280, 1);
    transitionGradient.flipY = true;
    transitionGradient.updateHitbox();
    FlxTween.tween(transitionGradient, {y: -720}, 1, {ease: FlxEase.expoOut});""",
    """    transitionGradient.scale.set(FlxG.width, 1);
    transitionGradient.flipY = true;
    transitionGradient.updateHitbox();
    FlxTween.tween(transitionGradient, {y: -FlxG.height}, 1, {ease: FlxEase.expoOut});""",
    "fit character selector transition to full square viewport"
)

# Rebalance Freeplay: larger capsules with a tighter vertical pitch.
portmaster_patch_file(
    "source/funkin/ui/freeplay/SongMenuItem.hx",
    """    var intendedY:Float = (index * ((capsule.height * realScaled * scale.y * 0.92) + 8)) + 120;""",
    """    var intendedY:Float = (index * ((capsule.height * realScaled * scale.y * 0.92) + 6)) + 120;""",
    "compress Freeplay vertical spacing while enlarging capsules"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/SongMenuItem.hx",
    """    this.scale.set(1.15, 1.15);""",
    """    this.scale.set(1.25, 1.25);""",
    "increase Freeplay capsule scale"
)
portmaster_patch_file(
    "source/funkin/ui/freeplay/SongMenuItem.hx",
    """  public var realScaled:Float = 0.9;""",
    """  public var realScaled:Float = 1.10;""",
    "increase Freeplay capsule artwork scale"
)

# Put Story titles above the yellow preview props, then enlarge text just enough
# to read comfortably without pushing the week list outside the viewport.
portmaster_patch_file(
    "source/funkin/ui/story/StoryMenuState.hx",
    """    levelTitles.zIndex = 15;""",
    """    #if PORTMASTER_SQUARE_VIEW
    levelTitles.zIndex = 1200;
    #else
    levelTitles.zIndex = 15;
    #end""",
    "draw Story week titles above preview props"
)
portmaster_patch_file(
    "source/funkin/ui/story/LevelTitle.hx",
    """    title.scale.set(1.30, 1.30);""",
    """    title.scale.set(1.60, 1.60);""",
    "enlarge Story week title artwork"
)
portmaster_patch_file(
    "source/funkin/ui/story/LevelTitle.hx",
    """    lock.scale.set(1.30, 1.30);""",
    """    lock.scale.set(1.60, 1.60);""",
    "enlarge Story week lock icon"
)
portmaster_patch_file(
    "source/funkin/ui/story/StoryMenuState.hx",
    """    tracklistText.setFormat('VCR OSD Mono', 32);""",
    """    tracklistText.setFormat('VCR OSD Mono', 40);""",
    "increase Story tracklist readability"
)
portmaster_patch_file(
    "source/funkin/ui/story/StoryMenuState.hx",
    """    scoreText.setFormat('VCR OSD Mono', 32);""",
    """    scoreText.setFormat('VCR OSD Mono', 40);""",
    "increase Story score label readability"
)
portmaster_patch_file(
    "source/funkin/ui/story/StoryMenuState.hx",
    """    levelTitleText.setFormat('VCR OSD Mono', 32, FlxColor.WHITE, RIGHT);""",
    """    levelTitleText.setFormat('VCR OSD Mono', 40, FlxColor.WHITE, RIGHT);""",
    "increase Story level label readability"
)

# Keep the HUD inside the square panel. Scale it responsively to the available
# width and explicitly center the scaled background before positioning its fill.
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    portmasterHudScale = 1.40;""",
    """    portmasterHudScale = Math.min(1.20, (FlxG.width - 48) / healthBarBG.width);""",
    "fit health HUD within screen width"
)
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    healthBarBG.screenCenter(X);
    healthBarBG.scrollFactor.set(0, 0);""",
    """    healthBarBG.screenCenter(X);
    #if PORTMASTER_SQUARE_VIEW
    healthBarBG.x = Math.max(24, (FlxG.width - healthBarBG.width) * 0.5);
    #end
    healthBarBG.scrollFactor.set(0, 0);""",
    "center scaled health bar inside square viewport"
)
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """      iconP2.scale.set(1.25, 1.25);""",
    """      iconP2.scale.set(1.15, 1.15);""",
    "match opponent health icon to responsive HUD scale"
)
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """      iconP1.scale.set(1.25, 1.25);""",
    """      iconP1.scale.set(1.15, 1.15);""",
    "match player health icon to responsive HUD scale"
)

# Ratings and combo digits should use the HUD camera's actual square height,
# original scale and original spacing; the old 16:9 offset made them drift.
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    """    #if PORTMASTER_SQUARE_VIEW
    rating.y = (FlxG.initialHeight * 0.45 - 60) + ((FlxG.height - FlxG.initialHeight) * 0.5);
    #else
    rating.y = (FlxG.camera.height * 0.45 - 60);
    #end""",
    """    rating.y = (FlxG.camera.height * 0.45 - 60);""",
    "restore camera-relative judgement popup placement"
)
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    """      #if PORTMASTER_SQUARE_VIEW
      numScore.y = (FlxG.initialHeight * 0.44) + ((FlxG.height - FlxG.initialHeight) * 0.5);
      #else
      numScore.y = (FlxG.camera.height * 0.44);
      #end""",
    """      numScore.y = (FlxG.camera.height * 0.44);""",
    "restore camera-relative combo digit placement"
)
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    """    var sprite = noteStyle.buildJudgementSprite(rating);
    if (sprite != null)
    {
      #if PORTMASTER_SQUARE_VIEW
      sprite.scale.set(sprite.scale.x * 1.25, sprite.scale.y * 1.25);
      sprite.updateHitbox();
      #end
      pool.push(sprite);""",
    """    var sprite = noteStyle.buildJudgementSprite(rating);
    if (sprite != null)
    {
      // Preserve upstream judgement scale; only the square HUD camera changes.
      pool.push(sprite);""",
    "remove extra judgement popup scaling"
)
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    """    var sprite = noteStyle.buildComboNumSprite(digit);
    if (sprite != null)
    {
      #if PORTMASTER_SQUARE_VIEW
      sprite.scale.set(sprite.scale.x * 1.25, sprite.scale.y * 1.25);
      sprite.updateHitbox();
      #end
      pool.push(sprite);""",
    """    var sprite = noteStyle.buildComboNumSprite(digit);
    if (sprite != null)
    {
      // Preserve upstream combo digit scale; only the square HUD camera changes.
      pool.push(sprite);""",
    "remove extra combo digit scaling"
)
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    """      numScore.x = (FlxG.width * 0.507) - (42 * daLoop) - 65;""",
    """      numScore.x = (FlxG.width * 0.507) - (36 * daLoop) - 65;""",
    "restore upstream combo digit spacing"
)

print("Applied follow-up fixes: note-only face-button mapping, beat-synced LED scenes, square character selector, and aligned menus/HUD/popups.")


# Stabilize hold-cover lifecycle. Start and end clips are one-shots; the
# sustain clip loops only while the underlying hold note is still alive.
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """    if (isEnding || holdNote == null || glow == null) return;
    var direction:NoteDirection = holdNote.noteDirection;
    glow.animation.play('holdCover${direction.colorName.toTitleCase()}');""",
    """    if (isEnding || holdNote == null || glow == null) return;
    if (!holdNote.alive || holdNote.missedNote || holdNote.sustainLength <= 0)
    {
      playEnd();
      return;
    }
    var direction:NoteDirection = holdNote.noteDirection;
    glow.animation.play('holdCover${direction.colorName.toTitleCase()}', true);
    if (glow.animation.curAnim != null) glow.animation.curAnim.looped = true;""",
    "loop hold-cover animation only while sustain remains active"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """    if (animationName.startsWith('holdCoverStart') && !isEnding)
    {
      playContinue();
    }""",
    """    if (animationName.startsWith('holdCoverStart') && !isEnding)
    {
      if (holdNote.alive && !holdNote.missedNote && holdNote.sustainLength > 0)
      {
        playContinue();
      }
      else
      {
        playEnd();
      }
    }""",
    "prevent delayed start callback from restarting released hold"
)
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """      if (holdNote == null || !holdNote.exists || !holdNote.alive || holdNote.missedNote
        || (holdNote.hitNote && holdNote.sustainLength <= 0))
      {
        portmasterHoldCoverActive = false;
        this.kill();
        return;
      }""",
    """      if (holdNote == null || !holdNote.exists || holdNote.cover != this)
      {
        portmasterHoldCoverActive = false;
        this.kill();
        return;
      }

      // A released, missed, completed, or externally killed hold must enter
      // its one-shot end animation. Never leave the looping cover on a receptor.
      if (!holdNote.alive || holdNote.missedNote || holdNote.sustainLength <= 0)
      {
        playEnd();
        return;
      }""",
    "end completed hold covers instead of leaving a looping glow"
)

# GLES2's results mask shaders are decorative. Avoid compiling two custom
# fragment shaders on the handheld and keep the rest of the results UI intact.
portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """  final maskShaderSongName:LeftMaskShader = new LeftMaskShader();
  final maskShaderDifficulty:LeftMaskShader = new LeftMaskShader();""",
    """  #if !PORTMASTER_GLES2
  final maskShaderSongName:LeftMaskShader = new LeftMaskShader();
  final maskShaderDifficulty:LeftMaskShader = new LeftMaskShader();
  #end""",
    "skip decorative result mask shader construction on GLES2"
)
portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """    songName.shader = maskShaderSongName;
    difficulty.shader = maskShaderDifficulty;

    maskShaderDifficulty.swagMaskX = difficulty.x - 30;""",
    """    #if !PORTMASTER_GLES2
    songName.shader = maskShaderSongName;
    difficulty.shader = maskShaderDifficulty;
    maskShaderDifficulty.swagMaskX = difficulty.x - 30;
    #else
    Sys.println('[PortMaster][Results] using GLES2 shader-free text reveal');
    #end""",
    "disable decorative result text shaders on GLES2"
)
portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """    maskShaderDifficulty.swagSprX = difficulty.x;""",
    """    #if !PORTMASTER_GLES2
    maskShaderDifficulty.swagSprX = difficulty.x;
    #end""",
    "guard results shader updates on GLES2"
)
portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """      var musicPath = getMusicPath(playerCharacter, rank);
      var introMusic:String = Paths.music('$musicPath/$musicPath-intro');""",
    """      var musicPath = getMusicPath(playerCharacter, rank);
      var resultsLoopPath:String = Paths.music('$musicPath/$musicPath');
      if (!Assets.exists(resultsLoopPath))
      {
        Sys.println('[PortMaster][Results] missing character results music ' + resultsLoopPath + '; falling back to resultsNORMAL');
        musicPath = 'resultsNORMAL';
      }
      var introMusic:String = Paths.music('${musicPath}/${musicPath}-intro');""",
    "fallback to default results music when a mod character asset is missing"
)
portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """    super.create();
  }

  override public function destroy():Void""",
    """    super.create();
    #if PORTMASTER_GLES2
    Sys.println('[PortMaster][Results] create complete');
    #end
  }

  override public function destroy():Void""",
    "log completion of results screen creation"
)

# Retry failed audio loads through their owning asset library. This covers
# namespaced mod libraries and alternate instrumentals such as Pico Mixes.
portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """      var songLoadFuture = Assets.loadSound(path);
      songLoadFuture.onComplete(function(_)
      {
        if (callback != null) callback();
      });
      songLoadFuture.onError(function(error)
      {
        Sys.println('[PortMaster][Loading][ERROR] failed song audio asset ' + path + ': ' + Std.string(error));
        if (callback != null) callback();
      });""",
    """      var callbackFinished:Bool = false;
      var finishSongAssetLoad = function():Void
      {
        if (callbackFinished) return;
        callbackFinished = true;
        if (callback != null) callback();
      };

      var retrySongAssetLoad = function(error:Dynamic):Void
      {
        var pathParts:Array<String> = path.split(':');
        var libraryName:String = pathParts.length > 1 ? pathParts[0] : 'songs';
        var symbolPath:String = pathParts[pathParts.length - 1];
        Sys.println('[PortMaster][Loading][WARN] primary audio load failed for ' + path + ': ' + Std.string(error));

        var songAssetLibrary = Assets.getLibrary(libraryName);
        if (songAssetLibrary == null || !songAssetLibrary.exists(symbolPath))
        {
          Sys.println('[PortMaster][Loading][ERROR] audio asset missing in library ' + libraryName + ': ' + symbolPath);
          finishSongAssetLoad();
          return;
        }

        Sys.println('[PortMaster][Loading] retrying audio asset via library ' + libraryName + ':' + symbolPath);
        var libraryLoadFuture = songAssetLibrary.loadSound(symbolPath);
        libraryLoadFuture.onComplete(function(_)
        {
          Sys.println('[PortMaster][Loading] library audio retry succeeded: ' + path);
          finishSongAssetLoad();
        });
        libraryLoadFuture.onError(function(retryError)
        {
          Sys.println('[PortMaster][Loading][ERROR] library audio retry failed for ' + path + ': ' + Std.string(retryError));
          finishSongAssetLoad();
        });
      };

      try
      {
        var songLoadFuture = Assets.loadSound(path);
        songLoadFuture.onComplete(function(_)
        {
          finishSongAssetLoad();
        });
        songLoadFuture.onError(retrySongAssetLoad);
      }
      catch (loadError:Dynamic)
      {
        retrySongAssetLoad(loadError);
      }""",
    "retry mod and alternate instrumental audio through its asset library"
)

# Asset prewarming can happen before a GLES context exists on some devices.
# Keep CPU-side cache preparation, but never dereference a missing context.
portmaster_patch_file(
    "source/funkin/FunkinMemory.hx",
    """    graphic.bitmap?.getTexture(FlxG.stage.context3D); // Just in case that didn't work...""",
    """    if (FlxG.stage != null && FlxG.stage.context3D != null)
    {
      graphic.bitmap?.getTexture(FlxG.stage.context3D); // Just in case that didn't work...
    }""",
    "guard texture upload when GLES context is unavailable"
)

# Capture near-60-FPS frame drops instead of only severe 25ms stalls.
portmaster_patch_file(
    "source/funkin/util/PortMasterPerf.hx",
    """    if (elapsed < 0.025) return;""",
    """    if (elapsed < 0.018) return;""",
    "log frame times that miss the 60 FPS budget"
)

print("Applied hold lifecycle, GLES2 results fallback, mod-audio retry, and texture-context safety.")

portmaster_patch_file(
    "source/funkin/ui/options/PreferencesMenu.hx",
    """    #end
    createPrefItemPercentage('Strumline Background'""",
    """    #end
    #if PORTMASTER_GLES2
    if (funkin.util.PortMasterLed.isAvailable())
    {
      createPrefItemEnum('LED Feedback Mode', 'Dynamic Colors follows notes and holds. White Beat flashes only on song and preview beats.', [
        "Dynamic Colors" => "dynamic",
        "White Beat" => "whiteBeat",
      ], function(key:String, value:String):Void
      {
        funkin.util.PortMasterLed.setMode(value);
      }, funkin.util.PortMasterLed.getModeKey());
    }
    #end
    createPrefItemPercentage('Strumline Background'""",
    "LED Dynamic/White Beat mode selector"
)

portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """    add(loadBar);
    #if PORTMASTER_SQUARE_VIEW
    loadBar.visible = false;
    #end

    initSongsManifest()""",
    """    add(loadBar);
    #if PORTMASTER_SQUARE_VIEW
    loadBar.visible = false;
    #end
    #if PORTMASTER_GLES2
    funkin.util.PortMasterLed.startLoadingPulse();
    #end

    initSongsManifest()""",
    "start white LED oscillation during loading"
)

portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """    // Stop the instrumental.""",
    """    #if PORTMASTER_GLES2
    funkin.util.PortMasterLed.stopLoadingPulse();
    #end
    // Stop the instrumental.""",
    "stop loading LED oscillation when assets finish loading"
)

portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """    cameraScroll.canvas.rotation = -3.8;""",
    """    if (cameraScroll.canvas != null)
    {
      cameraScroll.canvas.rotation = -3.8;
    }
    else
    {
      Sys.println('[PortMaster][Results][WARN] scroll camera canvas unavailable');
    }""",
    "guard results scroll camera canvas before rotation"
)

print("Applied LED stale-color fallback and results camera guard.")

portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """    var diffSpr:String = 'diff_${params?.difficultyId ?? Constants.DEFAULT_DIFFICULTY}';
    difficulty.loadGraphic(Paths.image("resultScreen/" + diffSpr));""",
    """    var diffSpr:String = 'diff_${params?.difficultyId ?? Constants.DEFAULT_DIFFICULTY}';
    var difficultyImagePath:String = Paths.image("resultScreen/" + diffSpr);
    if (!Assets.exists(difficultyImagePath))
    {
      Sys.println('[PortMaster][Results][WARN] missing difficulty art ' + difficultyImagePath + '; using default difficulty art');
      difficultyImagePath = Paths.image('resultScreen/diff_normal');
    }
    difficulty.loadGraphic(difficultyImagePath);""",
    "fallback when a mod difficulty has no results artwork"
)

portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """      if (animData == null) continue;

      if (animData.filter != "both")""",
    """      if (animData == null) continue;

      // Mod characters may omit optional results atlases. Skip missing art
      // instead of letting an optional celebration animation crash Results.
      if (animData.scriptClass == null && (animData.assetPath == null || !Assets.exists(animData.assetPath)))
      {
        Sys.println('[PortMaster][Results][WARN] skipping missing results animation asset ' + Std.string(animData.assetPath));
        continue;
      }

      if (animData.filter != "both")""",
    "skip missing optional mod character results animation assets"
)

print("Applied Results missing-art guards.")

portmaster_patch_file(
    "source/funkin/ui/options/PreferencesMenu.hx",
    """'Dynamic Colors follows notes and holds. White Beat flashes only on song and preview beats.'""",
    """'White Beat flashes only on song and Freeplay preview beats; Dynamic Colors follows notes and holds.'""",
    "clarify white beat mode scope"
)

portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    """  var previewTimers:Array<FlxTimer> = [];""",
    """  var previewTimers:Array<FlxTimer> = [];
  #if PORTMASTER_GLES2
  var portmasterPreviewPlaying:Bool = false;
  #end""",
    "track Freeplay audio preview for LED beat mode"
)

portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    """  public function clearPreviews()
  {
    for (timer in previewTimers)""",
    """  public function clearPreviews()
  {
    #if PORTMASTER_GLES2
    portmasterPreviewPlaying = false;
    #end
    for (timer in previewTimers)""",
    "clear preview LED state when preview audio stops"
)

portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    """    if (curSelected == 0)
    {
      FunkinSound.playMusic('freeplayRandom', {""",
    """    if (curSelected == 0)
    {
      #if PORTMASTER_GLES2
      portmasterPreviewPlaying = true;
      #end
      FunkinSound.playMusic('freeplayRandom', {""",
    "mark random Freeplay preview as active"
)

portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    """      FunkinSound.playMusic(previewSong.id, {""",
    """      #if PORTMASTER_GLES2
      portmasterPreviewPlaying = true;
      #end
      FunkinSound.playMusic(previewSong.id, {""",
    "mark selected Freeplay preview as active"
)

portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    """    funkin.util.PortMasterLed.menuBeat();""",
    """    if (portmasterPreviewPlaying) funkin.util.PortMasterLed.previewBeat();
    else funkin.util.PortMasterLed.menuBeat();""",
    "use white beat mode only while a Freeplay song preview is playing"
)

portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    if (isGamePaused) return false;

    if (generatedMusic)""",
    """    if (isGamePaused) return false;
    #if PORTMASTER_GLES2
    funkin.util.PortMasterLed.songBeat();
    #end

    if (generatedMusic)""",
    "white beat mode follows gameplay BPM"
)

portmaster_patch_file(
    "source/funkin/ui/mainmenu/MainMenuState.hx",
    """  function onMenuItemChange(selected:MenuListItem)
  {
    if (#if mobile""",
    """  function onMenuItemChange(selected:MenuListItem)
  {
    #if PORTMASTER_GLES2
    funkin.util.PortMasterLed.selection();
    #end
    if (#if mobile""",
    "flash white LED when Main Menu selection changes"
)

portmaster_patch_file(
    "source/funkin/ui/freeplay/FreeplayState.hx",
    """    if (curSelected != prevSelected)
    {
      FunkinSound.playOnce(Paths.sound('scrollMenu'), 0.4);
      HapticUtil.vibrate(0, 0.01, 0.5);""",
    """    if (curSelected != prevSelected)
    {
      #if PORTMASTER_GLES2
      funkin.util.PortMasterLed.selection();
      #end
      FunkinSound.playOnce(Paths.sound('scrollMenu'), 0.4);
      HapticUtil.vibrate(0, 0.01, 0.5);""",
    "flash white LED when Freeplay selection changes"
)

portmaster_patch_file(
    "source/funkin/ui/story/StoryMenuState.hx",
    """    if (currentIndex != prevIndex) FunkinSound.playOnce(Paths.sound('scrollMenu'), 0.4);""",
    """    if (currentIndex != prevIndex)
    {
      #if PORTMASTER_GLES2
      funkin.util.PortMasterLed.selection();
      #end
      FunkinSound.playOnce(Paths.sound('scrollMenu'), 0.4);
    }""",
    "flash white LED when Story week selection changes"
)

portmaster_patch_file(
    "source/funkin/ui/story/StoryMenuState.hx",
    """    if (hasChanged)
    {
      buildDifficultySprite();""",
    """    if (hasChanged)
    {
      #if PORTMASTER_GLES2
      funkin.util.PortMasterLed.selection();
      #end
      buildDifficultySprite();""",
    "flash white LED when Story difficulty changes"
)

portmaster_patch_file(
    "source/funkin/ui/charSelect/CharSelectSubState.hx",
    """        holdTmrRight = 0;
        selectSound.play(true);
      }

      if (controls.UI_UP) holdTmrUp += elapsed;""",
    """        holdTmrRight = 0;
        selectSound.play(true);
      }
      #if PORTMASTER_GLES2
      if (controls.UI_UP_P || controls.UI_DOWN_P || controls.UI_LEFT_P || controls.UI_RIGHT_P)
        funkin.util.PortMasterLed.selection();
      #end

      if (controls.UI_UP) holdTmrUp += elapsed;""",
    "flash white LED when Character Select cursor changes"
)

portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    else if (notesInDirection.length == 0)
    {
      // Press a key with no penalty.""",
    """    else if (notesInDirection.length == 0)
    {
      #if PORTMASTER_GLES2
      PortMasterLed.miss();
      #end
      // Press a key with no penalty.""",
    "show LED miss feedback for wrong keys even with ghost tapping enabled"
)

portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    portmasterHudScale = Math.min(1.20, (FlxG.width - 48) / healthBarBG.width);""",
    """    portmasterHudScale = Math.min(1.30, (FlxG.width - 48) / healthBarBG.width);""",
    "slightly enlarge centered health bar and score"
)

portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    iconP1.scale.set(1.15, 1.15);""",
    """    iconP1.scale.set(1.20, 1.20);""",
    "slightly enlarge player health icon"
)

portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    iconP2.scale.set(1.15, 1.15);""",
    """    iconP2.scale.set(1.20, 1.20);""",
    "slightly enlarge opponent health icon"
)

portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """        if (songAssetLibrary == null || !songAssetLibrary.exists(symbolPath))""",
    """        if (songAssetLibrary == null || !songAssetLibrary.exists(symbolPath, cast lime.utils.AssetType.SOUND))""",
    "check audio library assets using the required Lime asset type"
)

portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """        var libraryLoadFuture = songAssetLibrary.loadSound(symbolPath);
        libraryLoadFuture.onComplete(function(_)
        {
          Sys.println('[PortMaster][Loading] library audio retry succeeded: ' + path);
          finishSongAssetLoad();
        });
        libraryLoadFuture.onError(function(retryError)
        {
          Sys.println('[PortMaster][Loading][ERROR] library audio retry failed for ' + path + ': ' + Std.string(retryError));
          finishSongAssetLoad();
        });""",
    """        var libraryLoadFuture = songAssetLibrary.loadAudioBuffer(symbolPath);
        libraryLoadFuture.onComplete(function(buffer)
        {
          if (buffer != null)
          {
            var sound = openfl.media.Sound.fromAudioBuffer(buffer);
            Assets.cache.setSound(path, sound);
            Sys.println('[PortMaster][Loading] library audio retry succeeded: ' + path);
          }
          else
          {
            Sys.println('[PortMaster][Loading][ERROR] library audio retry returned an empty buffer: ' + path);
          }
          finishSongAssetLoad();
        });
        libraryLoadFuture.onError(function(retryError)
        {
          Sys.println('[PortMaster][Loading][ERROR] library audio retry failed for ' + path + ': ' + Std.string(retryError));
          finishSongAssetLoad();
        });""",
    "load mod audio through Lime AudioBuffer and cache the OpenFL Sound"
)

print("Applied follow-up LED, preview, wrong-key, HUD, and audio API fixes.")


# A sustain can be released while its start-cover animation is still playing.
# SustainTrail.kill() starts the end animation, but the delayed start onFinish
# callback used to overwrite it with the looping continuation animation.
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """    if (animationName.startsWith('holdCoverStart') && !isEnding)
    {
      if (holdNote.alive && !holdNote.missedNote && holdNote.sustainLength > 0)
      {
        playContinue();
      }
      else
      {
        playEnd();
      }
    }""",
    """    if (animationName.startsWith('holdCoverStart') && !isEnding)
    {
      // The pooled cover may have been released or reassigned before this
      // one-shot start animation finishes. Never revive a stale continuation.
      if (portmasterHoldCoverActive && holdNote != null && holdNote.exists && holdNote.alive
        && !holdNote.missedNote && holdNote.cover == this)
      {
        if (holdNote.sustainLength > 0) playContinue();
        else playEnd();
      }
      else
      {
        this.kill();
      }
    }""",
    "prevent stale hold-start callbacks after release or pool reuse"
)

portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """    if (animationName.startsWith('holdCoverEnd'))
    {
      // *lightning* *zap* *crackle*""",
    """    if (animationName.startsWith('holdCoverEnd') && isEnding)
    {
      // *lightning* *zap* *crackle*""",
    "ignore stale hold end callbacks"
)


# Force hold-cover start clips to be one-shots. Some custom note-style atlases
# mark the start clip as looping, preventing its onFinish transition forever.
portmaster_patch_file(
    "source/funkin/play/notes/NoteHoldCover.hx",
    """    glow.animation.play('holdCoverStart${direction.colorName.toTitleCase()}');""",
    """    var startAnimationName:String = 'holdCoverStart${direction.colorName.toTitleCase()}';
    glow.animation.play(startAnimationName, true);
    if (glow.animation.curAnim != null && glow.animation.curAnim.name == startAnimationName)
    {
      glow.animation.curAnim.looped = false;
    }
    else
    {
      // If a style omits its start clip, enter the sustain loop directly.
      playContinue();
    }""",
    "force hold-cover start clip to finish and transition"
)


# Game Over uses a solid cyan flash on each actual music beat, then clears.
portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    """  public static function titleBeat():Void
  {""",
    """  public static function gameOverBeat():Void
  {
    #if PORTMASTER_GLES2
    pulse('Cyan', beatPulseDuration(140));
    funkin.util.HapticUtil.vibrate(0, 0.06, 0.65);
    #end
  }

  public static function titleBeat():Void
  {""",
    "add cyan beat pulse for Game Over"
)

portmaster_patch_file(
    "source/funkin/play/GameOverSubState.hx",
    """  var hasStartedAnimation:Bool = false;""",
    """  var hasStartedAnimation:Bool = false;
  #if PORTMASTER_GLES2
  var portmasterLastGameOverBeat:Int = -1;
  #end""",
    "track Game Over music beats for LED feedback"
)

portmaster_patch_file(
    "source/funkin/play/GameOverSubState.hx",
    """      Conductor.instance.update(gameOverMusic.time);""",
    """      Conductor.instance.update(gameOverMusic.time);
      #if PORTMASTER_GLES2
      if (Conductor.instance.currentBeat != portmasterLastGameOverBeat)
      {
        portmasterLastGameOverBeat = Conductor.instance.currentBeat;
        funkin.util.PortMasterLed.gameOverBeat();
      }
      #end""",
    "synchronize Game Over cyan LED pulse with music beats"
)


# White Beat must stay beat-driven even on the loading screen. Keep the
# loading BPM flash inside the same visible OFF window as other beat callbacks,
# and suppress the independent 420ms loading animation in White Beat mode.
portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    "    pulse('White', 150);",
    "    pulse('White', beatPulseDuration(140));",
    "clamp loading BPM pulses to preserve a visible OFF gap"
)
portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    """    if (!isEnabled()) return;
    stopLoadingPulse();""",
    """    if (!isEnabled()) return;
    stopLoadingPulse();""",
    "suppress non-BPM loading flashes in White Beat mode"
)

# Note feedback follows the short boyfriend hit animation, not the sustain's
# chart duration. Passing note.length kept the LED lit for entire long holds.
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    PortMasterLed.note(note.noteData.getDirection(), note.length);""",
    """    PortMasterLed.note(note.noteData.getDirection());""",
    "limit note LED feedback to the hit animation pulse"
)


# Sustain LED feedback is stateful: keep the matching lane color lit for the
# actual BF hold animation, then clear it exactly when the sustain is released
# or completed. Multiple simultaneous holds are tracked independently.
portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    """  static var lastNotePulseDuration:Float = 240;""",
    """  static var lastNotePulseDuration:Float = 240;
  static var activeHoldDirections:Array<NoteDirection> = [];""",
    "track active sustain LED directions"
)

portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    """  public static function note(direction:NoteDirection, durationMs:Float = 0):Void
  {""",
    """  static function holdColor(direction:NoteDirection):String
  {
    return switch (direction)
    {
      case LEFT: 'Purple';
      case DOWN: 'Cyan';
      case UP: 'Green';
      case RIGHT: 'Red';
    };
  }

  static function refreshHoldLed():Void
  {
    if (!isEnabled()) return;
    cancelIdleTimer();
    if (feedbackMode == 'whiteBeat' || activeHoldDirections.length == 0)
    {
      enqueue({mode: 'OFF'});
      return;
    }
    var direction:NoteDirection = activeHoldDirections[activeHoldDirections.length - 1];
    enqueue({mode: holdColor(direction)});
  }

  public static function holdStart(direction:NoteDirection):Void
  {
    #if PORTMASTER_GLES2
    if (!isEnabled()) return;
    activeHoldDirections.push(direction);
    refreshHoldLed();
    #end
  }

  public static function holdEnd(direction:NoteDirection):Void
  {
    #if PORTMASTER_GLES2
    activeHoldDirections.remove(direction);
    refreshHoldLed();
    #end
  }

  public static function note(direction:NoteDirection, durationMs:Float = 0):Void
  {""",
    "keep lane LED active for the lifetime of a held note"
)

portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    """    var pulseDuration:Float = Math.max(240, durationMs + 120);""",
    """    if (feedbackMode == 'whiteBeat') return;
    // Match the short BF hit animation and avoid carrying a tap flash across beats.
    var pulseDuration:Float = Math.min(240, Math.max(150, durationMs));""",
    "avoid short note pulses cancelling active sustain feedback"
)

portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    """    var now:Float = haxe.Timer.stamp();
    var isChord:Bool = lastNotePulseTime >= 0 && now - lastNotePulseTime <= 0.008;
    var duration:Float = isChord ? Math.max(260, lastNotePulseDuration) : 260;""",
    """    if (feedbackMode == 'whiteBeat') return;
    var duration:Float = 190;
    var resetMode:String = activeHoldDirections.length > 0
      ? holdColor(activeHoldDirections[activeHoldDirections.length - 1])
      : 'OFF';
    pulse('Purple', duration, resetMode);""",
    "keep miss flashes from interrupting held-note LEDs"
)

portmaster_patch_file(
    "source/funkin/play/notes/SustainTrail.hx",
    """  public var cover:NoteHoldCover = null;""",
    """  public var cover:NoteHoldCover = null;
  public var portmasterLedActive:Bool = false;""",
    "remember whether a pooled sustain owns an active LED"
)

portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    PortMasterLed.note(note.noteData.getDirection());""",
    """    if (note.isHoldNote && note.holdNoteSprite != null)
    {
      note.holdNoteSprite.portmasterLedActive = true;
      PortMasterLed.holdStart(note.noteData.getDirection());
    }
    else
    {
      PortMasterLed.note(note.noteData.getDirection(), Conductor.instance.stepLengthMs * 1.5);
    }""",
    "tie sustain LED lifetime to the actual held note"
)

portmaster_patch_file(
    "source/funkin/play/notes/Strumline.hx",
    """        if (isPlayer && !isKeyHeld(holdNote.noteDirection))
        {
          // Stopped pressing the hold note.""",
    """        if (isPlayer && !isKeyHeld(holdNote.noteDirection))
        {
          #if PORTMASTER_GLES2
          if (holdNote.portmasterLedActive)
          {
            funkin.util.PortMasterLed.holdEnd(holdNote.noteDirection);
            holdNote.portmasterLedActive = false;
          }
          #end
          // Stopped pressing the hold note.""",
    "turn off sustain LED on early release"
)

portmaster_patch_file(
    "source/funkin/play/notes/Strumline.hx",
    """      else if (holdNote.hitNote && holdNote.sustainLength <= 0)
      {
        if (isPlayer)""",
    """      else if (holdNote.hitNote && holdNote.sustainLength <= 0)
      {
        #if PORTMASTER_GLES2
        if (isPlayer && holdNote.portmasterLedActive)
        {
          funkin.util.PortMasterLed.holdEnd(holdNote.noteDirection);
          holdNote.portmasterLedActive = false;
        }
        #end
        if (isPlayer)""",
    "turn off sustain LED when the hold reaches its final frame"
)

portmaster_patch_file(
    "source/funkin/play/notes/Strumline.hx",
    """      holdNoteSprite.fullSustainLength = note.length;""",
    """      holdNoteSprite.fullSustainLength = note.length;
      holdNoteSprite.portmasterLedActive = false;""",
    "reset sustain LED ownership when a pooled hold is reused"
)


# Do not silently discard chart notes when a slow frame crosses their render
# window. Spawn overdue notes so PlayState.processNotes can judge them as misses.
# Intentional song seeks remain efficient: handleSkippedNotes advances the chart
# cursor directly to the first note inside the current hit window.
portmaster_patch_file(
    "source/funkin/play/notes/Strumline.hx",
    """      if (note.time < songStart || note.time < hitWindowStart)
      {
        // Note is in the past, skip it.
        nextNoteIndex = noteIndex + 1;
        continue;
      }""",
    """      if (note.time < songStart)
      {
        // Notes before the actual song start are not playable.
        nextNoteIndex = noteIndex + 1;
        continue;
      }""",
    "spawn overdue notes instead of silently skipping them after a hitch"
)

portmaster_patch_file(
    "source/funkin/play/notes/Strumline.hx",
    """    // By calling clean(), we remove all existing notes so they can be re-added.
    clean();
    // By setting noteIndex to 0, the next update will skip past all the notes that are in the past.
    nextNoteIndex = 0;""",
    """    // By calling clean(), we remove all existing notes so they can be re-added.
    clean();
    // Seeking is intentional, so skip chart entries that are already outside
    // the hit window. Normal frame hitches do not call this method and overdue
    // notes are spawned for ordinary miss judgement instead of disappearing.
    nextNoteIndex = 0;
    var skipBefore:Float = conductorInUse.songPosition - Constants.HIT_WINDOW_MS;
    while (nextNoteIndex < noteData.length)
    {
      var skippedNote:Null<SongNoteData> = noteData[nextNoteIndex];
      if (skippedNote == null || skippedNote.time < skipBefore)
      {
        nextNoteIndex++;
        continue;
      }
      break;
    }""",
    "preserve seek behavior while recovering notes missed by frame hitches"
)

portmaster_patch_file(
    "source/funkin/play/notes/Strumline.hx",
    """      var note:Null<SongNoteData> = noteData[noteIndex];
      if (note == null) continue; // Note is blank""",
    """      var note:Null<SongNoteData> = noteData[noteIndex];
      if (note == null)
      {
        nextNoteIndex = noteIndex + 1;
        continue;
      } // Note is blank""",
    "advance past blank chart entries without rescanning them every frame"
)


# Clear held-lane state across settings changes and state transitions. A hold
# may be active when the player disables RGB, changes mode, restarts, or exits.
portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    """    if (enabled)
    {
      cancelIdleTimer();
      enqueue({mode: 'OFF'});
    }""",
    """    if (enabled)
    {
      refreshHoldLed();
    }""",
    "preserve active sustain LED when changing feedback mode"
)

portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    """    enabled = value;
    var options:Dynamic = Save.instance.getModOptions('portmaster');""",
    """    enabled = value;
    if (!value) activeHoldDirections = [];
    var options:Dynamic = Save.instance.getModOptions('portmaster');""",
    "clear sustain LED ownership when RGB feedback is disabled"
)

portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    """    stopLoadingPulse();
    if (!isEnabled()) return;
    cancelIdleTimer();
    enqueue({mode: 'OFF'});""",
    """    stopLoadingPulse();
    activeHoldDirections = [];
    if (!isEnabled()) return;
    cancelIdleTimer();
    enqueue({mode: 'OFF'});""",
    "clear stale sustain LED state when leaving gameplay"
)

portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    """    activeHoldDirections.push(direction);
    refreshHoldLed();""",
    """    activeHoldDirections.push(direction);
    refreshHoldLed();""",
    "count overlapping sustains on the same lane independently"
)


portmaster_patch_file(
    "source/funkin/play/notes/Strumline.hx",
    """    for (holdNote in holdNotes.members)
    {
      if (holdNote == null) continue;
      holdNote.kill();
    }""",
    """    for (holdNote in holdNotes.members)
    {
      if (holdNote == null) continue;
      #if PORTMASTER_GLES2
      if (isPlayer && holdNote.portmasterLedActive)
      {
        funkin.util.PortMasterLed.holdEnd(holdNote.noteDirection);
        holdNote.portmasterLedActive = false;
      }
      #end
      holdNote.kill();
    }""",
    "release active sustain LEDs when the strumline is reset or cleaned"
)


# Keep the generated LED helper portable when the optional GLES2 backend is
# compiled out; the handheld build enables it, but desktop builds must remain valid.
portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    """  static function refreshHoldLed():Void
  {
    if (!isEnabled()) return;
    cancelIdleTimer();
    if (feedbackMode == 'whiteBeat' || activeHoldDirections.length == 0)
    {
      enqueue({mode: 'OFF'});
      return;
    }
    var direction:NoteDirection = activeHoldDirections[activeHoldDirections.length - 1];
    enqueue({mode: holdColor(direction)});
  }""",
    """  #if PORTMASTER_GLES2
  static function refreshHoldLed():Void
  {
    if (!isEnabled()) return;
    cancelIdleTimer();
    if (feedbackMode == 'whiteBeat' || activeHoldDirections.length == 0)
    {
      enqueue({mode: 'OFF'});
      return;
    }
    var direction:NoteDirection = activeHoldDirections[activeHoldDirections.length - 1];
    enqueue({mode: holdColor(direction)});
  }
  #end""",
    "guard GLES2-only sustain LED worker access"
)

portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    """    enabled = value;
    if (!value) activeHoldDirections = [];
    var options:Dynamic = Save.instance.getModOptions('portmaster');""",
    """    enabled = value;
    #if PORTMASTER_GLES2
    if (!value) activeHoldDirections = [];
    #end
    var options:Dynamic = Save.instance.getModOptions('portmaster');""",
    "guard optional sustain LED state during settings updates"
)


# Results must remain usable when optional mod character metadata or one result
# atlas is missing/corrupt. Skip only the broken character animation and keep
# score, judgement, difficulty, and navigation available.
portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """    playerCharacterId = PlayerRegistry.instance.getCharacterOwnerId(params.characterId) ?? 'bf';
    playerCharacter = PlayerRegistry.instance.fetchEntry(playerCharacterId);""",
    """    try
    {
      playerCharacterId = PlayerRegistry.instance.getCharacterOwnerId(params.characterId) ?? 'bf';
      playerCharacter = PlayerRegistry.instance.fetchEntry(playerCharacterId);
    }
    catch (characterLookupError:Dynamic)
    {
      Sys.println('[PortMaster][Results][WARN] character lookup failed; using BF: ' + Std.string(characterLookupError));
      playerCharacterId = 'bf';
      playerCharacter = PlayerRegistry.instance.fetchEntry('bf');
    }""",
    "fall back to BF when a mod result character cannot be resolved"
)

portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """    var playerAnimationDatas:Array<PlayerResultsAnimationData> = playerCharacter != null ? playerCharacter.getResultsAnimationDatas(rank) : [];""",
    """    var playerAnimationDatas:Array<PlayerResultsAnimationData> = [];
    try
    {
      if (playerCharacter != null) playerAnimationDatas = playerCharacter.getResultsAnimationDatas(rank);
    }
    catch (resultDataError:Dynamic)
    {
      Sys.println('[PortMaster][Results][WARN] result animation metadata unavailable: ' + Std.string(resultDataError));
    }""",
    "guard invalid mod result animation metadata"
)

portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """      switch (animData.renderType)
      {""",
    """      try
      {
        switch (animData.renderType)
        {""",
    "isolate optional result atlas construction"
)

portmaster_patch_file(
    "source/funkin/play/ResultState.hx",
    """          // Add to the scene.
          add(animation);
      }
    }

    var diffSpr:String""",
    """          // Add to the scene.
          add(animation);
        }
      }
      catch (resultAnimError:Dynamic)
      {
        Sys.println('[PortMaster][Results][WARN] skipped optional result animation ' + animPath + ': ' + Std.string(resultAnimError));
      }
    }

    var diffSpr:String""",
    "continue results screen after an optional animation fails"
)


# The first gameplay frames used to allocate note sprites and splash/hold
# effects on demand. Prebuild small reusable pools in the Strumline constructor
# (before countdown/GO) so dense charts do not pay that allocation cost mid-song.
portmaster_patch_file(
    "source/funkin/play/notes/Strumline.hx",
    """    this.noteSplashes = new FlxTypedSpriteGroup<NoteSplash>(0, 0, NOTE_SPLASH_CAP);
    this.noteSplashes.zIndex = 50;
    this.add(this.noteSplashes);""",
    """    this.noteSplashes = new FlxTypedSpriteGroup<NoteSplash>(0, 0, NOTE_SPLASH_CAP);
    this.noteSplashes.zIndex = 50;
    this.add(this.noteSplashes);

    #if PORTMASTER_GLES2
    var portmasterPoolWarmupStart:Float = haxe.Timer.stamp();
    var warmedNotes:Int = 0;
    var warmedHolds:Int = 0;
    var warmedSplashes:Int = 0;
    var warmedCovers:Int = 0;

    try
    {
      for (i in 0...32)
      {
        var warmNote = new NoteSprite(noteStyle);
        warmNote.kill();
        this.notes.add(warmNote);
        warmedNotes++;
      }
      for (i in 0...8)
      {
        var warmHold = new SustainTrail(0, 0, noteStyle);
        warmHold.kill();
        this.holdNotes.add(warmHold);
        warmedHolds++;
      }
    }
    catch (notePoolError:Dynamic)
    {
      Sys.println('[PortMaster][Prewarm][WARN] note pool warmup was partial: ' + Std.string(notePoolError));
    }

    if (noteStyle.isNoteSplashEnabled())
    {
      try
      {
        for (i in 0...NOTE_SPLASH_CAP)
        {
          var warmSplash = new NoteSplash(noteStyle);
          warmSplash.kill();
          this.noteSplashes.add(warmSplash);
          warmedSplashes++;
        }
      }
      catch (splashPoolError:Dynamic)
      {
        Sys.println('[PortMaster][Prewarm][WARN] splash pool warmup was partial: ' + Std.string(splashPoolError));
      }
    }

    if (noteStyle.isHoldNoteCoverEnabled())
    {
      try
      {
        for (i in 0...4)
        {
          var warmCover = new NoteHoldCover(noteStyle);
          warmCover.kill();
          this.noteHoldCovers.add(warmCover);
          warmedCovers++;
        }
      }
      catch (coverPoolError:Dynamic)
      {
        Sys.println('[PortMaster][Prewarm][WARN] hold-cover pool warmup was partial: ' + Std.string(coverPoolError));
      }
    }

    Sys.println('[PortMaster][Prewarm] strumline pools notes=' + warmedNotes
      + ' holds=' + warmedHolds + ' splashes=' + warmedSplashes + ' covers=' + warmedCovers
      + ' in ' + Math.round((haxe.Timer.stamp() - portmasterPoolWarmupStart) * 1000) + 'ms');
    #end""",
    "prewarm note, hold, splash, and cover pools before GO"
)

# The Philly rain post-process is a full-screen fragment shader. Its four
# DropShadowShader is used by animated character sprites and samples three
# neighboring texels per output pixel just to estimate its AA threshold. On the
# Mali-G31, keep the rim/shadow effect but use a small fixed transition width;
# the center and offset shadow samples remain, while three dependent reads go.
portmaster_patch_file(
    "source/funkin/graphics/shaders/DropShadowShader.hx",
    """      // Used as Difference Based AA.
      // Return value range (0.0, 2.0)
      float lwidth_manual(float center, vec2 uv, vec2 px)
      {
        vec3 p2x1 = getTexRGBA(uv + vec2( 1.0,  0.0) * px).rgb;
        vec3 p1x2 = getTexRGBA(uv + vec2( 0.0,  1.0) * px).rgb;
        vec3 p2x2 = getTexRGBA(uv + vec2( 1.0,  1.0) * px).rgb;

        float right     = getLumaRGB(p2x1);
        float down      = getLumaRGB(p1x2);
        float diagonal  = getLumaRGB(p2x2);

        float dx = abs(right - center);
        float dy = abs(down - center);
        float dd = abs(diagonal - center);

        return ((dx + dy + dd * 0.7) / (1.0 + 1.0 + 0.7)) * 2.0;
      }""",
    """      // PortMaster low-cost AA: avoid three dependent neighbor texture reads
      // on every character pixel. The fixed transition keeps the rim edge soft.
      float lwidth_manual(float center, vec2 uv, vec2 px)
      {
        return 0.035;
      }""",
    "reduce per-pixel DropShadowShader texture fetches on Mali-G31"
)

# independent rain layers dominate avoidable fragment work on Mali-G31; keep
# the three main layers and drop only the finest far-detail layer on PortMaster.
portmaster_patch_file(
    "assets/preload/shaders/rain.frag",
    """\tconst int numLayers = 4;
\tfloat scales[4];
\tscales[0] = 1.0;
\tscales[1] = 1.8;
\tscales[2] = 2.6;
\tscales[3] = 4.8;""",
    """\tconst int numLayers = 3;
\tfloat scales[3];
\tscales[0] = 1.0;
\tscales[1] = 1.8;
\tscales[2] = 2.6;""",
    "reduce full-screen rain shader cost on Mali-G31"
)


# The square layout puts the Story week list directly over the stage preview.
# Keep the list in the left content column; the preview props remain centered.
portmaster_patch_file(
    "source/funkin/ui/story/StoryMenuState.hx",
    """      levelTitleItem.screenCenter(X);
      levelTitles.add(levelTitleItem);""",
    """      levelTitleItem.screenCenter(X);
      #if PORTMASTER_SQUARE_VIEW
      levelTitleItem.x = Math.max(12, (FlxG.width * 0.22) - (levelTitleItem.width * 0.5));
      #end
      levelTitles.add(levelTitleItem);""",
    "separate Story week selection from center preview props"
)

# FlxBar creates its filled graphic after the PortMaster scale is applied.
# Recompute its hitbox and re-anchor the fill against the scaled background.
portmaster_patch_file(
    "source/funkin/play/PlayState.hx",
    """    healthBar.createFilledBar(Constants.COLOR_HEALTH_BAR_RED, Constants.COLOR_HEALTH_BAR_GREEN);""",
    """    healthBar.createFilledBar(Constants.COLOR_HEALTH_BAR_RED, Constants.COLOR_HEALTH_BAR_GREEN);
    #if PORTMASTER_SQUARE_VIEW
    healthBar.updateHitbox();
    healthBar.x = healthBarBG.x + (4 * portmasterHudScale);
    healthBar.y = healthBarBG.y + (4 * portmasterHudScale);
    #end""",
    "align health fill hitbox with scaled health bar frame"
)


# Mods and Pico Mixes can register their song audio in a library that is not
# loaded yet, or use a namespaced library different from the default "songs".
# Search the owning library first, load it if necessary, then fall back through
# the standard game libraries before allowing the transition to continue.
portmaster_patch_file(
    "source/funkin/ui/transition/LoadingState.hx",
    """        var songAssetLibrary = Assets.getLibrary(libraryName);
        if (songAssetLibrary == null || !songAssetLibrary.exists(symbolPath, cast lime.utils.AssetType.SOUND))
        {
          Sys.println('[PortMaster][Loading][ERROR] audio asset missing in library ' + libraryName + ': ' + symbolPath);
          finishSongAssetLoad();
          return;
        }

        Sys.println('[PortMaster][Loading] retrying audio asset via library ' + libraryName + ':' + symbolPath);
        var libraryLoadFuture = songAssetLibrary.loadAudioBuffer(symbolPath);
        libraryLoadFuture.onComplete(function(buffer)
        {
          if (buffer != null)
          {
            var sound = openfl.media.Sound.fromAudioBuffer(buffer);
            Assets.cache.setSound(path, sound);
            Sys.println('[PortMaster][Loading] library audio retry succeeded: ' + path);
          }
          else
          {
            Sys.println('[PortMaster][Loading][ERROR] library audio retry returned an empty buffer: ' + path);
          }
          finishSongAssetLoad();
        });
        libraryLoadFuture.onError(function(retryError)
        {
          Sys.println('[PortMaster][Loading][ERROR] library audio retry failed for ' + path + ': ' + Std.string(retryError));
          finishSongAssetLoad();
        });""",
    """        var libraryCandidates:Array<String> = [libraryName];
        for (fallbackLibrary in ['songs', 'default', 'shared'])
        {
          if (!libraryCandidates.contains(fallbackLibrary)) libraryCandidates.push(fallbackLibrary);
        }

        var loadCandidate:Dynamic = null;
        var tryLibraryAt:Dynamic = null;

        loadCandidate = function(index:Int, candidateLibrary:openfl.utils.AssetLibrary):Void
        {
          if (candidateLibrary == null || !candidateLibrary.exists(symbolPath, cast lime.utils.AssetType.SOUND))
          {
            tryLibraryAt(index + 1);
            return;
          }

          var candidateName:String = libraryCandidates[index];
          Sys.println('[PortMaster][Loading] retrying audio asset via library ' + candidateName + ':' + symbolPath);
          var libraryLoadFuture = candidateLibrary.loadAudioBuffer(symbolPath);
          libraryLoadFuture.onComplete(function(buffer)
          {
            if (buffer != null)
            {
              var sound = openfl.media.Sound.fromAudioBuffer(buffer);
              Assets.cache.setSound(path, sound);
              Sys.println('[PortMaster][Loading] library audio retry succeeded: ' + path + ' via ' + candidateName);
              finishSongAssetLoad();
            }
            else
            {
              Sys.println('[PortMaster][Loading][WARN] empty audio buffer in ' + candidateName + ':' + symbolPath);
              tryLibraryAt(index + 1);
            }
          });
          libraryLoadFuture.onError(function(retryError)
          {
            Sys.println('[PortMaster][Loading][WARN] audio retry failed in ' + candidateName + ':' + symbolPath + ': ' + Std.string(retryError));
            tryLibraryAt(index + 1);
          });
        };

        tryLibraryAt = function(index:Int):Void
        {
          if (index >= libraryCandidates.length)
          {
            Sys.println('[PortMaster][Loading][ERROR] audio asset not found in any candidate library: ' + path);
            finishSongAssetLoad();
            return;
          }

          var candidateName:String = libraryCandidates[index];
          var candidateLibrary = Assets.getLibrary(candidateName);
          if (candidateLibrary != null)
          {
            loadCandidate(index, candidateLibrary);
            return;
          }

          if (candidateName != null && candidateName != '')
          {
            Sys.println('[PortMaster][Loading] loading audio library on demand: ' + candidateName);
            Assets.loadLibrary(candidateName).onComplete(function(loadedLibrary)
            {
              loadCandidate(index, loadedLibrary);
            }).onError(function(libraryError)
            {
              Sys.println('[PortMaster][Loading][WARN] could not load audio library ' + candidateName + ': ' + Std.string(libraryError));
              tryLibraryAt(index + 1);
            });
          }
          else
          {
            tryLibraryAt(index + 1);
          }
        };

        tryLibraryAt(0);""",
    "load mod and Pico Mix audio from the owning library or safe fallbacks"
)


# The character selector has two cursor placement paths: normal movement and
# instant placement when a character is restored. Keep both on the same square
# content center, and keep the camera follow target on that same vertical band.
portmaster_patch_file(
    "source/funkin/ui/charSelect/CharSelectSubState.hx",
    """    if (autoFollow)
    {
      camFollow.screenCenter();
      camFollow.x += cursorX * 10;
      camFollow.y += cursorY * 10;
    }""",
    """    if (autoFollow)
    {
      camFollow.screenCenter();
      #if PORTMASTER_SQUARE_VIEW
      camFollow.y -= (FlxG.height - FlxG.initialHeight) * 0.5;
      #end
      camFollow.x += cursorX * 10;
      camFollow.y += cursorY * 10;
    }""",
    "align character selector camera follow with square cursor"
)

portmaster_patch_file(
    "source/funkin/ui/charSelect/CharSelectSubState.hx",
    """      cursorLocIntended.y = (cursorFactor * cursorY) + (FlxG.height / 2) - cursors.main.height / 2;""",
    """      cursorLocIntended.y = (cursorFactor * cursorY) +
        #if PORTMASTER_SQUARE_VIEW (FlxG.initialHeight * 0.5) #else (FlxG.height * 0.5) #end
        - cursors.main.height / 2;""",
    "align immediate character cursor snap with normal movement"
)


# PopUpStuff is a FlxTypedGroup, so its camera assignment is not inherited by
# each child sprite. Explicitly bind judgement and combo sprites to camHUD;
# otherwise they can render through the world camera and appear offset/duplicated.
portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    """import funkin.play.notes.notestyle.NoteStyle;""",
    """import funkin.play.notes.notestyle.NoteStyle;
import funkin.play.PlayState;""",
    "import the active gameplay HUD camera for popup alignment"
)

portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    """    rating.zIndex = 1000;""",
    """    rating.zIndex = 1000;
    var popupCamera = PlayState.instance == null ? null : PlayState.instance.camHUD;
    if (popupCamera != null) rating.cameras = [popupCamera];
    rating.scrollFactor.set(0, 0);""",
    "bind judgement rating sprite to the HUD camera"
)

portmaster_patch_file(
    "source/funkin/play/components/PopUpStuff.hx",
    """      if (numScore == null) continue;""",
    """      if (numScore == null) continue;
      var popupCamera = PlayState.instance == null ? null : PlayState.instance.camHUD;
      if (popupCamera != null) numScore.cameras = [popupCamera];
      numScore.scrollFactor.set(0, 0);""",
    "bind combo digit sprites to the HUD camera"
)


# A tap on another lane during a sustain should briefly show that lane, then
# restore the active hold color. This keeps note feedback responsive without
# losing ownership of the currently held direction.
portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    """    if (feedbackMode == 'whiteBeat' || isChord)
    {
      pulse('White', pulseDuration);
      return;
    }""",
    """    var resetMode:String = activeHoldDirections.length > 0
      ? holdColor(activeHoldDirections[activeHoldDirections.length - 1])
      : 'OFF';
    if (feedbackMode == 'whiteBeat' || isChord)
    {
      pulse('White', pulseDuration, resetMode);
      return;
    }""",
    "restore active hold after white chord feedback"
)

portmaster_patch_file(
    "source/funkin/util/PortMasterLed.hx",
    """      case LEFT: pulse('Purple', pulseDuration);
      case DOWN: pulse('Cyan', pulseDuration);
      case UP: pulse('Green', pulseDuration);
      case RIGHT: pulse('Red', pulseDuration);""",
    """      case LEFT: pulse('Purple', pulseDuration, resetMode);
      case DOWN: pulse('Cyan', pulseDuration, resetMode);
      case UP: pulse('Green', pulseDuration, resetMode);
      case RIGHT: pulse('Red', pulseDuration, resetMode);""",
    "restore active hold after tap-note lane feedback"
)
