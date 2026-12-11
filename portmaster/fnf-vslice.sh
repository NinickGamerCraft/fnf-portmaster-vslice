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

# One predictable directory: /roms/ports/fnf-vslice/
GAMEDIR="/$directory/ports/fnf-vslice"
GAME_DIR="$GAMEDIR"
CONFDIR="$GAME_DIR/conf"
mkdir -p "$CONFDIR" "$GAME_DIR/mods"

for required in Funkin run_fnf.sh ld-aarch64.so glibc/libc.so.6; do
  if [ ! -e "$GAME_DIR/$required" ]; then
    echo "Missing FNF runtime file: $GAME_DIR/$required"
    pm_finish
    exit 1
  fi
done

if [ ! -d "$GAME_DIR/assets" ]; then
  echo "Missing official FNF 0.8.6 assets."
  echo "Copy the official Linux assets folder to:"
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

pm_platform_helper "$GAME_DIR/Funkin"
./run_fnf.sh
game_status=$?

pm_finish
exit "$game_status"
