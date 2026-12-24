#!/bin/sh
# Runs the test suites, some side by side, and says plainly which failed.
#   tests/run.sh            # everything
#   tests/run.sh rules net  # only these. They need no imported assets.
# Godot ends with success even when a script does not load, so the result line decides.
cd "$(dirname "$0")/.." || exit 1
GODOT="${GODOT:-/Applications/Godot.app/Contents/MacOS/Godot}"
[ -x "$GODOT" ] || GODOT="$(command -v godot)"
OUT="$(mktemp -d)"
trap 'rm -rf "$OUT"' EXIT

one() {
	case "$1" in
		rules | net) set -- "$1" "tests/$1.gd" ;;
		table | online) set -- "$1" "tests/$1.gd" --fixed-fps 60 ;;
		opening | restart | duel-[0-3]) set -- "$1" tests/tools/play_live.gd --fixed-fps 60 ;;
		*) echo "FAIL  $1  there is no such suite"; touch "$OUT/failed"; return ;;
	esac
	name="$1"; script="$2"; shift 2
	part=""
	[ "$script" = tests/tools/play_live.gd ] && part="-- $(echo "$name" | tr '-' ' ')"
	# shellcheck disable=SC2086
	"$GODOT" --headless --path . "$@" --script "$script" $part > "$OUT/$name" 2>&1
	if grep -qE '(, 0 failures|: 0 problems)' "$OUT/$name" && ! grep -qE 'SCRIPT ERROR|Parse Error' "$OUT/$name"; then
		echo "ok    $name  $(grep -E '0 failures|0 problems' "$OUT/$name" | tail -1)"
	else
		echo "FAIL  $name"
		grep -vE '^$|^Godot Engine' "$OUT/$name" | tail -40
		touch "$OUT/failed"
	fi
}

[ $# -gt 0 ] || set -- rules net table online opening restart duel-0 duel-1 duel-2 duel-3
running=0
for suite in "$@"; do
	one "$suite" &
	running=$((running + 1))
	if [ "$running" -ge "${JOBS:-3}" ]; then wait; running=0; fi
done
wait
[ ! -e "$OUT/failed" ]
