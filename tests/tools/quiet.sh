#!/bin/sh
# Renders on the graphics card without a window, a Dock icon or a sound (macOS).
#   tests/tools/quiet.sh --fixed-fps 30 --resolution 1440x900 --script tests/tools/film.gd -- clash 6
# In this mode Godot expects an editor on the other end of a socket, so one is played by
# a few lines of Python that listen, report script errors and answer nothing.
cd "$(dirname "$0")/../.." || exit 1
GODOT="${GODOT:-/Applications/Godot.app/Contents/MacOS/Godot}"
FOUND="$(mktemp)"
python3 - "$FOUND" <<'P' &
import re, socket, sys
s = socket.socket()
s.bind(("127.0.0.1", 0))
s.listen(1)
open(sys.argv[1], "w").write(str(s.getsockname()[1]))
c, _ = s.accept()
tail = b""
while True:
    got = c.recv(65536)
    if not got:
        break
    if b"debug_enter" in tail + got:
        # A script error. Say what it was and hang up, or Godot waits for an answer.
        for line in re.findall(rb"[\x20-\x7e]{8,}", tail + got):
            if b"res://" in line or b"rror" in line or b"nvalid" in line:
                print("  engine:", line.decode()[:300], flush=True)
        c.close()
        break
    tail = got[-400:]
P
EAR=$!
trap 'kill $EAR 2>/dev/null; wait $EAR 2>/dev/null; rm -f "$FOUND"' EXIT
while [ ! -s "$FOUND" ]; do sleep 0.05; done
"$GODOT" --audio-driver Dummy --embedded --remote-debug "tcp://127.0.0.1:$(cat "$FOUND")" --path . "$@"
