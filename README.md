# Tidewake

[![Tests](https://github.com/devhmez/tidewake/actions/workflows/test.yml/badge.svg)](https://github.com/devhmez/tidewake/actions/workflows/test.yml)

A living world on a tabletop: a 3D card duel in Godot 4.7 for desktop, alone or against a friend online.

**[Download for Mac and Windows](https://github.com/devhmez/tidewake/releases/latest)**

![A cloud floods the middle island, creatures far away grow stronger, and two of them clash](docs/media/flood-and-clash.webp)

Two lighthouse keepers send small weather spirits onto three floating islands. Flood one island and
creatures at the other end of the table change strength while you watch. After both of you commit, crews
that share an island clash, and whoever stands alone collects the light.

| | |
|---|---|
| ![Brannock Tull, the rival, behind his fan of cards](docs/media/title.jpg) | ![Six creatures on three islands during a duel](docs/media/board.jpg) |
| ![A ray and a ram square up on a flooded island](docs/media/clash.jpg) | ![An owl facing a fox above a tiny village](docs/media/owl.jpg) |

- Twelve cards, three packs, and a rival with three levels who never sees your hand.
- Point before you play: every number that would change is shown first.
- Online duels where the server holds the cards, dropped lines come back, and the puffin across the table
  makes your friend's faces.
- Mouse or keyboard for everything, reduced motion, and a lighter picture mode.

Every model, texture, sound and line of music is original and generated from scripts in `art/`.
Nothing is downloaded at build or run time.

## Play

You need [Godot 4.7](https://godotengine.org/download) or newer, the standard edition.

- **Mac.** Put Godot in Applications, then double-click `Play Tidewake.command`.
- **Windows and Linux.** Open `project.godot` in Godot and press F5, or run `godot --path .` in this folder.

The first launch prepares the pictures and models, about three minutes on a MacBook Air M3. Later ones start at once.

**Goal.** Reach 8 light, or lead after round 10. A crew that is alone on an island after the clash earns
1 light, or 2 where the lighthouse stands. You each get 3 energy a round. Who plays first swaps every round.
New here? Choose **Practice**: a short guided round you can skip at any time.

**With a friend.** Choose **Play a friend**. On the same Wi-Fi one of you opens a table and reads out its code.
Over the internet you both need a small server: see `docs/ONLINE.md`.

| Input | Action |
|---|---|
| Click a card, then an island | Play it. Point at the island first to see what would change. |
| 1 to 4 | Pick a card |
| Q W E | Preview on the left, middle, right island. Same key again plays it. |
| A S D | Preview Shape on that island. Same key again confirms. |
| Enter | Commit your turn, or start again after a result |
| H, L | Rules, duel log |
| Space or a click | Hurry an animation along |
| Z X C V | Cheer, laugh, gasp or grumble at a friend |
| Tab, arrows, Enter | Reach any button or setting without a mouse |
| Escape | Cancel or close |

## Test

```sh
tests/run.sh            # everything, under a minute
tests/run.sh rules net  # only the rules and the network
```

| Suite | Checks |
|---|---|
| `rules` | Every rule, events, records and replays, that the rival cannot peek |
| `table` | Mouse, keyboard, practice, rematches, leftovers |
| `opening`, `restart`, `duel-0` to `duel-3` | Full staging never drifts from the rules, at any setting |
| `net` | Hidden hands, cheating, dropped lines, strangers |
| `online` | Two whole tables against each other |

Two more tools, with `GODOT="/Applications/Godot.app/Contents/MacOS/Godot"`:

```sh
"$GODOT" --headless --path . --script tests/balance.gd                    # rival levels and packs, about a minute
"$GODOT" --path . --resolution 1440x900 --script tests/tools/bench.gd     # frame times, needs a real window
```

A built game checks itself with `Tidewake --headless -- --trial`: it plays a duel, opens a table for a friend and
reports. No download is released before that has passed on a Mac and on Windows.

Six crews, six spires and three clashes at once, measured on a MacBook Air M3 with 16 GB:

| Window | High | Low |
|---|---:|---:|
| 1440 × 900 | 119 fps (display limit 120) | 120 fps |
| 2940 × 1912, full screen on Retina | 78 fps | 120 fps |

It is played on macOS. Every test also passes on Linux, and the built Windows game plays a whole duel by itself, but nobody has looked at it on a Windows screen yet.

## Where things live

| Path | Responsibility |
|---|---|
| `game/cards.gd` | Card and pack definitions. Never holds mutable state. |
| `game/duel.gd` | Every rule. Pure functions on a state dictionary, reporting read-only events. |
| `game/match.gd` | One duel: state, seed and accepted actions. Records replay to the same result. |
| `game/rival.gd` | The three rival levels. They see public information only. |
| `net/referee.gd`, `seat.gd` | The one real duel of an online table, and what each player may see of it. |
| `net/server.gd`, `client.gd`, `wire.gd` | Tables, codes, reconnects, limits. |
| `deploy/` | A server in a container, and the scripts that build the Mac and Windows games. |
| `view/table.gd` | Input, turn order, settings, log, replay. |
| `view/online.gd` | Seats an online duel at the same table. |
| `view/stage.gd` | Turns rule events into a performance. Cannot change an outcome. |
| `view/world.gd` | The 3D scene. `sync(state)` puts it in any state at once. |
| `view/island.gd`, `crew.gd`, `beacon.gd`, `spire.gd`, `table_set.gd`, `fx.gd`, `camera_rig.gd`, `lighting.gd` | The pieces of that scene. |
| `view/hud/` | Interface: cards, plates, panels, practice notes. |
| `view/sound.gd` | Cues and layered music. |
| `view/look.gd` | Palette, board layout, camera and fonts in one place. |
| `art/` | Blender and synthesis scripts, plus editable `.blend` sources. Godot ignores this folder. |

To rebuild an asset, run its script, for example:

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --python art/creatures/ray.py
```

How modules talk: `docs/CONTRACT.md`. Balance: `docs/BALANCE.md`.
Fonts: Cormorant Garamond and Montserrat, SIL Open Font License, see `assets/fonts/LICENSE-OFL.txt`.
Code and assets: MIT, see `LICENSE`.
