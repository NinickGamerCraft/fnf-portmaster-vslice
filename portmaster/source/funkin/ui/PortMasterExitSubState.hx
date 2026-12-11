package funkin.ui;

import flixel.FlxG;
import flixel.FlxSprite;
import flixel.util.FlxColor;
import funkin.Paths;
import funkin.audio.FunkinSound;
import funkin.graphics.FunkinSprite;

/**
 * PortMaster exit confirmation, opened by pressing Start + Select twice.
 * Defaults to NO so an accidental chord cannot close the game.
 */
class PortMasterExitSubState extends MusicBeatSubState
{
  public static var isOpen:Bool = false;

  var selected:Int = 1;
  var yesText:AtlasText;
  var noText:AtlasText;

  override public function create():Void
  {
    super.create();
    isOpen = true;

    // Reuse the game's menu background and bitmap font for a native FNF-style prompt.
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
    add(yesText);
    add(noText);

    updateSelection();
  }

  override public function update(elapsed:Float):Void
  {
    super.update(elapsed);

    if (controls.UI_LEFT_P || controls.UI_RIGHT_P || controls.UI_UP_P || controls.UI_DOWN_P)
    {
      selected = 1 - selected;
      updateSelection();
      FunkinSound.playOnce(Paths.sound('scrollMenu'), 0.4);
    }

    if (controls.ACCEPT_P)
    {
      FunkinSound.playOnce(Paths.sound('confirmMenu'), 0.7);
      if (selected == 0)
      {
        Sys.exit(0);
      }
      else
      {
        close();
      }
    }
    else if (controls.BACK_P)
    {
      close();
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
