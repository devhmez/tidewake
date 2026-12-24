#!/bin/sh
# Builds the Mac and Windows games into build/. Needs Godot's export templates.
#   deploy/build.sh                       # players type a server address themselves
#   deploy/build.sh play.example.com      # that address is filled in for them
set -e
cd "$(dirname "$0")/.."
GODOT="${GODOT:-/Applications/Godot.app/Contents/MacOS/Godot}"
[ -x "$GODOT" ] || GODOT="$(command -v godot)"
STAGE=build/stage
mkdir -p "$STAGE"
# A separate copy, because builds need both texture families and playing needs only one.
rsync -a --delete --exclude .git --exclude .github --exclude .godot --exclude build --exclude _shots --exclude art ./ "$STAGE/"
if [ -n "$1" ]; then printf '%s' "$1" > "$STAGE/net/home.txt"; fi
printf '\n[rendering]\ntextures/vram_compression/import_s3tc_bptc=true\ntextures/vram_compression/import_etc2_astc=true\n' >> "$STAGE/project.godot"
mkdir -p "$STAGE/build"
"$GODOT" --headless --path "$STAGE" --import
"$GODOT" --headless --path "$STAGE" --export-release macOS build/Tidewake-mac.zip
"$GODOT" --headless --path "$STAGE" --export-release Windows build/Tidewake.exe
(cd "$STAGE/build" && zip -q -9 Tidewake-windows.zip Tidewake.exe)
mv "$STAGE/build/Tidewake-mac.zip" "$STAGE/build/Tidewake-windows.zip" build/
rm -rf "$STAGE"
ls -lh build/*.zip
