#!/bin/bash
XDG_DATA_HOME=${XDG_DATA_HOME:-$HOME/.local/share}

if [ -d "/opt/system/Tools/PortMaster/" ]; then
  controlfolder="/opt/system/Tools/PortMaster"
elif [ -d "/opt/tools/PortMaster/" ]; then
  controlfolder="/opt/tools/PortMaster"
elif [ -d "$XDG_DATA_HOME/PortMaster/" ]; then
  controlfolder="$XDG_DATA_HOME/PortMaster"
else
  controlfolder="/roms/ports/PortMaster"
fi

source "$controlfolder/control.txt"
[ -f "${controlfolder}/mod_${CFW_NAME}.txt" ] && source "${controlfolder}/mod_${CFW_NAME}.txt"
get_controls

GAMEDIR="/$directory/ports/fnfslice"
GAME_DIR="$GAMEDIR"
CONFDIR="$GAME_DIR/conf"
mkdir -p "$CONFDIR" "$GAME_DIR/mods"

if [ ! -d "$GAME_DIR/assets" ]; then
  echo "Missing official FNF assets. Copy the 0.8.6 Linux assets folder into:"
  echo "$GAME_DIR/assets"
  pm_finish
  exit 1
fi

cd "$GAME_DIR" || {
  pm_finish
  exit 1
}

export XDG_DATA_HOME="$CONFDIR"
export XDG_CONFIG_HOME="$CONFDIR"
export SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"

# R36T Max ArkOS4Clone exposes the joystick RGB ring through mcu_led.
# The utility accepts named Breathing_* modes; "Flow" and "OFF" are invalid.
MCU_LED_BIN="$(command -v mcu_led 2>/dev/null || true)"
export FNF_MCU_LED_BIN="$MCU_LED_BIN"
if [ -z "$MCU_LED_BIN" ] && [ -x "/usr/local/bin/mcu_led" ]; then
  MCU_LED_BIN="/usr/local/bin/mcu_led"
fi

if [ -n "$MCU_LED_BIN" ]; then
  if ! "$MCU_LED_BIN" Breathing_Cyan >/dev/null 2>&1; then
    echo "[FNF] Could not set R36T Max RGB mode to Breathing_Cyan."
  fi
else
  echo "[FNF] RGB controller utility not found; leaving system LED mode unchanged."
fi

pm_platform_helper "$GAME_DIR/Funkin"
./run_fnf.sh

pm_finish
