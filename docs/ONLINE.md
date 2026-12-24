# Playing online

## For players

Choose **Play a friend** on the title screen.

- **On the same Wi-Fi.** One of you opens a table and reads out the seven letters. The other types them. No
  server is involved: the game that opened the table runs it. macOS may ask whether Tidewake may accept
  connections. Allow it, or nobody can sit down.
- **Online.** Both of you need the same server address in the Server field, unless your copy came with one.
  One opens a table and reads out six letters.

The four small faces beside the porthole (or Z X C V) make the puffin on your friend's side of the table
react. If a line drops, the table is held for two minutes and the duel continues where it was.

## Running a server

Rules run on the server, so it is the game itself without a window:

```sh
godot --headless --path . --script net/serve.gd -- 8787
```

For a permanent one, `deploy/` has a Dockerfile and a compose file that contain only `game/` and `net/`.
Put a web server with a certificate in front of it. With Caddy that is:

```
play.example.com {
	reverse_proxy 127.0.0.1:8787
}
```

A reload of Caddy drops every open line. Tables survive that, and `stream_close_delay 10m` inside `reverse_proxy`
avoids it.

Players type `play.example.com`. To bake the address into a build, write it into `net/home.txt` before
exporting. That file is ignored by git.

With the settings in `deploy/` it keeps nothing on disk and logs only when tables open and close. No names, codes or
addresses are written.

## How it works

One JSON object per WebSocket text frame. `net/wire.gd` lists the limits.

| From a player | Meaning |
|---|---|
| `open`, `join`, `resume` | First message. Carries the protocol number and a fingerprint of rules, cards and packs. |
| `act` | Play a slot on an island, or commit. Names the last update the player has seen. |
| `emote`, `again` | A gesture, a vote for a rematch. |

| From the server | Meaning |
|---|---|
| `seat` | Your code and a private token for coming back. |
| `deal` | A whole table as you may see it. Sent at the start and after `resume`. |
| `move` | The events of one action and the state after it. |
| `over` | The full record, sent only once nothing is left to hide. |
| `away`, `back`, `left`, `no`, `error` | The other player's line, a refusal, a reason. |

- **Authority.** `net/referee.gd` holds the only real duel and applies `game/duel.gd`, the same file solo play
  uses. A client only sends intents. Refused ones change nothing.
- **Hidden hands.** `net/seat.gd` turns the duel to face each player and blanks the other hand and both decks
  before anything is sent. The seed stays on the server until the duel ends.
- **Late clicks.** An action made on a board that has since changed is refused.
- **Reconnects.** A dropped client dials again with its token and receives the table as it is now.
- **Versions.** Different rules, cards or packs mean a clear refusal, never a silent mismatch.
- **Strangers.** Frames, rates, tables and wrong guesses per connection are limited. Unknown input ends the connection.
  A full server gives up tables nobody has joined and whose opener is away. Nothing limits one address yet, so someone
  holding hundreds of connections open could still crowd others out.

A player who hosts on the same Wi-Fi runs the referee in their own game. The interface never shows them more
than their seat allows, but a modified copy could look. For play with strangers, use a server.

## Test

```sh
tests/run.sh net online     # views, referee, cheating, sockets, and two whole tables against each other
```

Against a server that is really running, with a dropped line on each side in the middle of the duel:

```sh
godot --headless --path . --fixed-fps 60 --script tests/tools/far.gd -- play.example.com
```
