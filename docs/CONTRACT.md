# How the pieces meet

A living miniature archipelago on a lighthouse keeper's chart table at night: three floating islands, six
creatures, and weather whose effects travel visibly across the board. This file says how the parts of the
game talk to each other. Read it before changing one of them.

## Technical frame
- Godot 4.7.2, Forward+, GDScript with TABS, typed where natural.
- Models come from Blender 5.2 scripts: `blender --background --python art/creatures/ray.py`.
- Target: 60 fps on a fanless MacBook Air M3 (16 GB) at 1440x900. Budgets: crew 8k tris each, one island 45k tris all in,
  table and props 60k tris, whole scene under 350 draw calls, 1 transparent water surface per island, textures at most
  2048 px. Merge meshes and share materials. Real-time lights: the two directionals in `view/lighting.gd` plus at most
  three small omni/spot lights without shadows in the whole scene.
- No plugins and nothing fetched at run time. The network is used only by `net/` for tables with a friend. Fonts are in
  `assets/fonts`; use the `view/look.gd` helpers.
- Shared constants (palette, anchors, camera, fonts) live in `view/look.gd`.
- Board space: Godot Y up. The player sits at +Z, the camera looks down 39 degrees from +Z. Island centres X = -5.22, 0, 5.22.
  Island ground is y = 0, footprint an ellipse of about rx 2.25, rz 2.95. Table top is y = -1.55; islands hover above it.
- On screen (1440x900) the board occupies roughly y 90..600. The hand covers y 615..900.

## Working rules
- The rules engine decides, the stage performs. Nothing in `view/` may change an outcome.
- To look at a piece alone: `godot --path . --resolution 64x64 --quit-after 1500 --script tests/tools/studio.gd -- res://tests/tools/harness_crew.gd`
  renders it at 1440x900 and saves pictures to `_shots/`. Headless Godot cannot render.
- Run `godot --headless --path . --import` once after adding assets. Never run two imports in one folder at once.
- Comments are short and explain why.

## Events from the rules engine (`game/duel.gd`)
Every mutator appends read-only dictionaries to its `out` array, in order:
`play{side,card,slot,island}` `summon{side,island,id}` `site{side,island}` `weather{side,island,wet,cause}` `shape{side,island,id}`
`damage{side,island,id,amount,blocked,hp,cause}` `heal{side,island,id,amount,hp}` `move{side,from,to,id,other}`
`stat{side,island,id,source,strike:[a,b],armor:[a,b]}` `knockout{side,island,id,cause}` `commit{side}` `clash{round}`
`exchange{island,ids,strike,damage,blocked,hp}` `score{island,side,value,contested}` `round{round,leader}` `beacon{from,to}`
`rest{side,island,id}` `draw{side,count}` `end{winner,light}`. Key name for the type is `kind`.
`D.refusal(s,p,slot,i)` gives the plain reason an action is illegal. `D.forecast(s)` gives who would take each island now.

## Module interfaces

### Creatures: `art/creatures/<id>.py` -> `assets/models/<id>.glb`, `<id>_albedo.png`, `<id>_mask.png`, `art/source/<id>.blend`
Use `art/creatures/kit.py`; `ray.py` is the finished reference for structure, quality and clip timing.
Clips, exact names and lengths: `idle` loop 2.4-4 s with a blink, `summon` 0.6, `attack` 0.6 (anticipate to 0.12, CONTACT AT 0.30,
settled by 0.6), `hit` 0.45, `guard` 0.5, `rise` 0.9 (gains power), `wilt` 0.9 (loses power), `shape` 0.95 (release at 0.42, ends
in the first pose of `rest`), `rest` loop 3-4 s, `ko` 0.5, `win` about 1.1, `look` about 2.0 (idle fidget).
Body motion only: the game moves the piece across the island itself. Everything but idle/rest starts and ends on the first idle pose
(ko and shape end where they end). Feet stay planted at Z = 0 in idle, rest, hit and guard.

### Island: `view/island.gd` (extends Node3D)
`setup(index)`, `set_wet(wet: bool, from: Vector3, animate: bool)` where `from` is the island-local point the change spreads from and the
change takes 0.6 s, `set_holder(owner: int, animate: bool)` lights the island's lanterns (-1 neutral warm dim, 0 mint, 1 coral),
`ripple(at: Vector3, strength: float)` a reaction ring on water or a dust puff on sand, `set_calm(amount: float)` 0..1 damps ambient motion,
`set_low(low: bool)` cheaper mode, `set_still(still: bool)` reduced motion (state changes become a plain 0.2 s fade).

### Table set: `view/table_set.gd` (extends Node3D)
Builds the chart table, props, lamp, moths and drifting cloud shadow. `set_calm(amount)`, `set_low(low)`, `set_still(still)`.
`view/beacon.gd`: `rise(animate)`, `sink(animate)`; a brass lighthouse with a turning beam, base radius at most 0.36, height about 1.5.
`view/spire.gd`: `setup(side)`, `place(animate)`, `pulse()`; a Signal Spire in the seat colour, base radius at most 0.26, height about 1.25.

### HUD: `view/hud/hud.gd` (extends CanvasLayer)
Signals: `card_pressed(slot)`, `card_hovered(slot)`, `card_left(slot)`, `island_hovered(i)`, `island_left(i)`, `island_pressed(i)`, `shape_hovered(i)`, `shape_left(i)`,
`shape_pressed(i)`, `commit_pressed`, `menu(action: String, value)` with actions `rules` `log` `settings` `new` `title` `play` `practice` `replay` `skip`
`next` `motion` `quality` `music` `sfx` `level` `pack` `rival_pack` `restart_yes` `close`.
Methods: `setup(camera: Camera3D)`, `show_state(v: Dictionary)` full idempotent redraw, `pop(side, island, text, tone)` floating delta over a crew
(tones `up down damage heal guard ko`), `score_point(side) -> Vector2`, `tick_score(side, total)`, `throw_card(slot, id, to: Vector2) -> float`
(card leaves the hand toward a screen point, returns seconds until it lands), `rival_card(id, to: Vector2) -> float`, `deal(count)`,
`banner(title, subtitle, tone)`, `open(panel, data := {})` / `close()` / `is_open() -> bool` for `title rules log settings confirm result`,
`coach(text, target: Rect2, button := "")` / `coach_off()` for the tutorial bubble, `set_still(still)`.
`v` keys: `s` live state, `p` preview state or null, `selected` slot or -1, `target` hovered island or -1, `busy`, `phase` (`you rival clash over`),
`message`, `detail`, `log` Array[String], `settings` Dictionary, `packs`.
Public nodes for tests: `card_buttons[4]`, `buttons[3]` (island hit areas), `shapes[3]`, `commit_button`, `plates[side][island]`.

### Sound: `view/sound.gd` (extends Node)
`play(cue: String, pitch := 1.0, pan := 0.0, volume_db := 0.0)`, `mood(name)` with `title calm tense victory defeat off` crossfading music layers,
`set_levels(sfx: float, music: float)` 0..1, `duck(seconds)`. Silent and safe when running headless.
Cues: `ui_hover ui_click ui_open ui_close card_lift card_drop card_play deal summon call_ray call_ram call_turtle call_fox call_owl call_beetle
flood dry pulse_0 pulse_1 pulse_2 stat_up stat_down shape spire bolt_fall bolt_hit heal wind lunge impact impact_heavy guard ko mote_1 mote_2 beacon
round commit refuse rival victory defeat draw`.

### Rival: `game/rival.gd` (extends RefCounted, static functions)
`next(s: Dictionary, p: int, level: String) -> Array` gives `[slot, island]` or `[]` to commit. Levels `apprentice` (exactly `D.choose`), `keeper`, `storm`.
