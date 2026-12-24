#!/bin/sh
# Puts Godot on a Linux build machine, checked against the published checksums.
#   deploy/get-godot.sh [--templates]    # the export templates too, 1.2 GB
set -e
VERSION="${VERSION:-4.7.2}"
BASE="https://github.com/godotengine/godot/releases/download/$VERSION-stable"
WORK="$(mktemp -d)"
cd "$WORK"
curl -fsSLO "$BASE/SHA512-SUMS.txt"
fetch() {
	curl -fsSLO --retry 3 "$BASE/$1"
	grep " $1\$" SHA512-SUMS.txt | sha512sum -c -
}
fetch "Godot_v$VERSION-stable_linux.x86_64.zip"
unzip -q "Godot_v$VERSION-stable_linux.x86_64.zip"
sudo install -m 755 "Godot_v$VERSION-stable_linux.x86_64" /usr/local/bin/godot
if [ "$1" = --templates ]; then
	fetch "Godot_v$VERSION-stable_export_templates.tpz"
	DIR="$HOME/.local/share/godot/export_templates/$VERSION.stable"
	mkdir -p "$DIR"
	unzip -qj "Godot_v$VERSION-stable_export_templates.tpz" templates/macos.zip \
		templates/windows_release_x86_64.exe templates/windows_release_x86_64_console.exe templates/version.txt -d "$DIR"
fi
cd /
rm -rf "$WORK"
godot --version
