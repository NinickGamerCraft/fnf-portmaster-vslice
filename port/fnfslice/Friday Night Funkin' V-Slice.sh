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

# R36T Max ArkOS4Clone exposes its joystick RGB ring through the mcu_led backend.
# Follow ArkOS4Clone's own LedControl implementation: detect LED_TYPE=mcu_led,
# enable GPIO 65, then invoke mcu_led with the required privileges.
MCU_LED_BIN="$(command -v mcu_led 2>/dev/null || true)"
if [ -z "$MCU_LED_BIN" ] && [ -x "/usr/bin/mcu_led" ]; then
  MCU_LED_BIN="/usr/bin/mcu_led"
fi
if [ -z "$MCU_LED_BIN" ] && [ -x "/usr/local/bin/mcu_led" ]; then
  MCU_LED_BIN="/usr/local/bin/mcu_led"
fi

LED_TYPE=""
if [ -x "/usr/local/bin/console_detect" ]; then
  LED_TYPE="$(/usr/local/bin/console_detect -s 2>/dev/null | sed -n 's/^LED_TYPE=//p' | head -n 1)"
fi

if [ "$LED_TYPE" = "mcu_led" ] && [ -n "$MCU_LED_BIN" ]; then
  export FNF_MCU_LED_BIN="$MCU_LED_BIN"
  unset FNF_MCU_LED_SUDO FNF_MCU_LED_ROOT
  if command -v sudo >/dev/null 2>&1; then
    if sudo -n sh -c 'GPIO_NUM=65; GPIO_DIR="/sys/class/gpio/gpio$GPIO_NUM"; [ -d "$GPIO_DIR" ] || echo "$GPIO_NUM" > /sys/class/gpio/export; echo out > "$GPIO_DIR/direction"; echo 1 > "$GPIO_DIR/value"' >/dev/null 2>&1 &&
       sudo -n "$MCU_LED_BIN" Breathing_Cyan >/dev/null 2>&1; then
      echo "[FNF] R36T Max RGB ring initialized (mcu_led / Breathing_Cyan)."
      export FNF_MCU_LED_SUDO=1
    else
      echo "[FNF] R36T Max RGB initialization failed; continuing without LED feedback."
      unset FNF_MCU_LED_BIN FNF_MCU_LED_SUDO FNF_MCU_LED_ROOT
    fi
  elif [ "$(id -u)" -eq 0 ]; then
    GPIO_NUM=65
    GPIO_DIR="/sys/class/gpio/gpio$GPIO_NUM"
    [ -d "$GPIO_DIR" ] || echo "$GPIO_NUM" > /sys/class/gpio/export 2>/dev/null || true
    echo out > "$GPIO_DIR/direction" 2>/dev/null || true
    echo 1 > "$GPIO_DIR/value" 2>/dev/null || true
    if "$MCU_LED_BIN" Breathing_Cyan >/dev/null 2>&1; then
      export FNF_MCU_LED_ROOT=1
    else
      unset FNF_MCU_LED_BIN FNF_MCU_LED_SUDO FNF_MCU_LED_ROOT
    fi
  else
    echo "[FNF] mcu_led detected but no non-interactive privilege helper is available."
    unset FNF_MCU_LED_BIN FNF_MCU_LED_SUDO FNF_MCU_LED_ROOT
  fi
else
  unset FNF_MCU_LED_BIN FNF_MCU_LED_SUDO FNF_MCU_LED_ROOT
  echo "[FNF] No compatible mcu_led hardware detected; leaving other handhelds unchanged."
fi

pm_platform_helper "$GAME_DIR/Funkin"
./run_fnf.sh

pm_finish
