#!/bin/sh
# Double-click to play. Imports the assets on the first run.
cd "$(dirname "$0")" || exit 1
GODOT="${GODOT:-/Applications/Godot.app/Contents/MacOS/Godot}"
[ -x "$GODOT" ] || GODOT="$(command -v godot)"
if [ -z "$GODOT" ]; then
	echo "Godot 4.7 or newer is needed: https://godotengine.org"
	exit 1
fi
# Import on the first run, and again whenever an asset or shader has changed.
STAMP=.godot/imported/.play_stamp
if [ ! -f "$STAMP" ] || [ -n "$(find assets shaders project.godot -newer "$STAMP" ! -name '*.import' -print -quit)" ]; then
	"$GODOT" --headless --path . --import && touch "$STAMP"
fi
exec "$GODOT" --path .
