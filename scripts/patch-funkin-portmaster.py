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
        "    FEATURE_DEBUG_DISPLAY.apply(this, false); // PortMaster: no debug overlay.",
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

# Keep shared assets ready for InitState; load song/stage libraries on demand.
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

    // Stop the instrumental."""
if loading_injected not in source:
    if source.count(loading_anchor) != 1:
        raise SystemExit("Unexpected LoadingState.hx: onLoad anchor is not unique.")
    source = source.replace(loading_anchor, loading_injected, 1)
if source.count(loading_injected) != 1:
    raise SystemExit("Async note-style preload patch verification failed.")
loading.write_text(source)

# Give square KMSDRM displays a square logical canvas. The stage camera is
# zoomed separately in PlayState so this does not expand the visible world.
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

zoom_anchor = """    currentCameraZoom = stageZoom;
    FlxG.camera.zoom = currentCameraZoom;"""
zoom_patch = """    currentCameraZoom = stageZoom;
    #if PORTMASTER_SQUARE_VIEW
    currentCameraZoom *= FlxG.height / FlxG.initialHeight;
    #end
    FlxG.camera.zoom = currentCameraZoom;"""
if zoom_patch not in source:
    if source.count(zoom_anchor) != 1:
        raise SystemExit("Unexpected PlayState.hx: resetCameraZoom anchor is not unique.")
    source = source.replace(zoom_anchor, zoom_patch, 1)
if source.count(zoom_patch) != 1:
    raise SystemExit("Square stage-camera zoom patch verification failed.")

target_zoom_anchor = "    var targetZoom = zoom * (direct ? FlxCamera.defaultZoom : stageZoom);"
target_zoom_patch = """    var targetZoom = zoom * (direct ? FlxCamera.defaultZoom : stageZoom);
    #if PORTMASTER_SQUARE_VIEW
    targetZoom *= FlxG.height / FlxG.initialHeight;
    #end"""
if target_zoom_patch not in source:
    if source.count(target_zoom_anchor) != 1:
        raise SystemExit("Unexpected PlayState.hx: camera zoom target anchor is not unique.")
    source = source.replace(target_zoom_anchor, target_zoom_patch, 1)
if source.count(target_zoom_patch) != 1:
    raise SystemExit("Camera-event zoom multiplier patch verification failed.")
playstate.write_text(source)

# Reflow gameplay lanes to FNF's compact mobile arrangement on square handhelds.
source = playstate.read_text()
strum_anchor = """    #if mobile
    if (Preferences.controlsScheme == FunkinHitboxControlSchemes.Arrows && !ControlsHandler.hasExternalInputDevice)
    {
      initNoteHitbox();
    }
    #end"""
strum_patch = """    #if mobile
    if (Preferences.controlsScheme == FunkinHitboxControlSchemes.Arrows && !ControlsHandler.hasExternalInputDevice)
    {
      initNoteHitbox();
    }
    #elseif PORTMASTER_SQUARE_VIEW
    // Use only the mobile strumline geometry; do not compile touch-only pause/hitbox code.
    initPortMasterStrumlineLayout();
    #end"""
if strum_patch not in source:
    if source.count(strum_anchor) != 1:
        raise SystemExit("Unexpected PlayState.hx: mobile strumline layout anchor is not unique.")
    source = source.replace(strum_anchor, strum_patch, 1)
helper_anchor = "  #if mobile\n  function initNoteHitbox()"
portmaster_helper_patch = """  #if PORTMASTER_SQUARE_VIEW
  function initPortMasterStrumlineLayout():Void
  {
    // Match the official mobile lane scale/spacing without importing its
    // touch controls, pause button, or mobile-only hitbox state.
    final amplification:Float = (FlxG.width / FlxG.height) / (FlxG.initialWidth / FlxG.initialHeight);
    final playerStrumlineScale:Float = ((FlxG.height / FlxG.width) * 1.95) * amplification;
    final playerNoteSpacing:Float = ((FlxG.height / FlxG.width) * 2.8) * amplification;

    playerStrumline.strumlineScale.set(playerStrumlineScale, playerStrumlineScale);
    playerStrumline.setNoteSpacing(playerNoteSpacing);
    @:nullSafety(Off)
    for (strum in playerStrumline)
    {
      strum.width *= 2;
    }
    opponentStrumline.enterMiniMode(0.4 * amplification);

    playerStrumline.x = (FlxG.width - playerStrumline.width) / 2 + Constants.STRUMLINE_X_OFFSET;
    playerStrumline.y = (FlxG.height - playerStrumline.height) * 0.95 - Constants.STRUMLINE_Y_OFFSET;
    if (currentChart?.noteStyle == 'pixel') playerStrumline.y -= 10;

    opponentStrumline.y = Constants.STRUMLINE_Y_OFFSET * 0.3;
    opponentStrumline.x -= 30;
  }
  #end

  #if mobile
  function initNoteHitbox()"""
if portmaster_helper_patch not in source:
    if source.count(helper_anchor) != 1:
        raise SystemExit("Unexpected PlayState.hx: mobile layout helper anchor is not unique.")
    source = source.replace(helper_anchor, portmaster_helper_patch, 1)
health_anchor_1 = """    final isDownscroll:Bool = #if mobile (Preferences.controlsScheme == FunkinHitboxControlSchemes.Arrows
      && !ControlsHandler.hasExternalInputDevice)
      || #end Preferences.downscroll;"""
health_anchor_2 = """      final isDownscroll:Bool = #if mobile (Preferences.controlsScheme == FunkinHitboxControlSchemes.Arrows
        && !ControlsHandler.hasExternalInputDevice)
        || #end Preferences.downscroll;"""
health_patch_1 = """    final isDownscroll:Bool =
    #if PORTMASTER_SQUARE_VIEW
      true;
    #else
      #if mobile (Preferences.controlsScheme == FunkinHitboxControlSchemes.Arrows
        && !ControlsHandler.hasExternalInputDevice)
        || #end Preferences.downscroll;
    #end"""
health_patch_2 = """      final isDownscroll:Bool =
      #if PORTMASTER_SQUARE_VIEW
        true;
      #else
        #if mobile (Preferences.controlsScheme == FunkinHitboxControlSchemes.Arrows
          && !ControlsHandler.hasExternalInputDevice)
          || #end Preferences.downscroll;
      #end"""
if health_patch_1 not in source or health_patch_2 not in source:
    if source.count(health_anchor_1) != 1 or source.count(health_anchor_2) != 1:
        raise SystemExit("Unexpected PlayState.hx: HUD downscroll expressions changed.")
    source = source.replace(health_anchor_1, health_patch_1, 1)
    source = source.replace(health_anchor_2, health_patch_2, 1)
if source.count(strum_patch) != 1 or source.count(portmaster_helper_patch) != 1 or source.count(helper_anchor) != 1 or source.count(health_patch_1) != 1 or source.count(health_patch_2) != 1:
    raise SystemExit("PortMaster mobile-style gameplay HUD patch verification failed.")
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
    if (isPlayer)
    {
      // Reuse note and hold sprites instead of constructing them during the chart.
      for (_ in 0...8)
      {
        var note = new NoteSprite(noteStyle);
        note.kill();
        this.notes.add(note);
      }
      for (_ in 0...4)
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

print("PortMaster runtime defaults and async preload safeguards applied.")
print("Square displays: square logical UI canvas; stage camera zoom-crops the 16:9 world.")
print("Camera blend buffers are lazy; player note/hold/effect pools are prewarmed; note HSV shaders are lazy.")
print("Title, main menu, options, Freeplay transitions, and results receive square-screen positioning.")
