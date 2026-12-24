extends Node3D
## The match controller: input, turn order, settings, log, practice and replay.
## Intent goes to the match, the match answers with events, the stage performs
## them, and the HUD is redrawn from whatever the stage has shown so far.
const D = preload("res://game/duel.gd")
const Cards = preload("res://game/cards.gd")
const Match = preload("res://game/match.gd")
const Rival = preload("res://game/rival.gd")
const Look = preload("res://view/look.gd")
const Seat = preload("res://net/seat.gd")
const Online = preload("res://view/online.gd")
const SETTINGS_PATH := "user://settings.cfg"
const RECORD_PATH := "user://last_duel.json"
const LEVELS := ["apprentice", "keeper", "storm"]

var world = preload("res://view/world.gd").new()
var stage = preload("res://view/stage.gd").new()
var hud = preload("res://view/hud/hud.gd").new()
var sound = preload("res://view/sound.gd").new()
var tutor = preload("res://view/tutor.gd").new()
var online = Online.new()

var duel
## Live rules state of the current duel.
var s: Dictionary:
	get:
		return duel.state
var mode := "title" # title, duel, practice, online, replay
var selected := -1
var target := -1
var shaping := -1
var busy := false
var message := ""
var detail := ""
var history: Array[String] = []
## Optional filter used by practice: gate.call(kind, slot, island) -> bool.
var gate := Callable()
var settings := {
	"still": false, "low": false, "shots": true, "music": 0.7, "sfx": 0.8,
	"level": "apprentice", "pack": "keeper", "rival_pack": "keeper", "practiced": false,
	"name": "", "server": "",
}
## Set before adding to the tree.
var skip_title := false
var persist := not "--trial" in OS.get_cmdline_user_args()

var _epoch := 0
var _refused := ""
var _slow := 0.0
var _scale := 1.0


func _ready() -> void:
	_load_settings()
	for n in [world, sound, stage, hud, tutor]:
		add_child(n)
	stage.world = world
	stage.hud = hud
	stage.sound = sound
	tutor.table = self
	online.table = self
	add_child(online)
	hud.setup(world.camera)
	hud.portrait.watch(world.keeper)
	hud.rival_poked.connect(poke_rival)
	hud.emoted.connect(_emote)
	stage.changed.connect(refresh)
	hud.card_pressed.connect(select_card)
	hud.card_hovered.connect(func(_j): if can_act(): sound.play("ui_hover"))
	hud.island_hovered.connect(aim)
	hud.island_left.connect(func(i): if target == i: aim(-1))
	hud.island_pressed.connect(press_island)
	hud.shape_hovered.connect(aim_shape)
	hud.shape_left.connect(func(i): if shaping == i: aim_shape(-1))
	hud.shape_pressed.connect(shape)
	hud.commit_pressed.connect(commit_turn)
	hud.menu.connect(_on_menu)
	get_window().size_changed.connect(_fit_resolution)
	_apply_settings()
	duel = Match.new(randi())
	stage.reset(s)
	if skip_title:
		world.rig.title(false)
		new_duel()
	else:
		_show_title(true)
	if "--trial" in OS.get_cmdline_user_args():
		add_child(load("res://view/trial.gd").new(self))


# --- starting and leaving --------------------------------------------------

func _show_title(first := false) -> void:
	mode = "title"
	busy = true
	hud.close(true)
	hud.cinema(false)
	hud.subtitle.hush()
	refresh()
	world.lighting.settle()
	world.rig.leave(0.8)
	world.rig.title(true, 0.0 if first else 1.8)
	world.keeper.react("nod")
	hud.open("title", {"settings": settings, "packs": Cards.PACKS, "replay": not _saved().is_empty()})
	sound.mood("title")


## Stops whatever is being performed so another duel can begin cleanly. Returns the
## number of this start: once `_epoch` has moved past it, a newer one has taken over.
func _halt() -> int:
	_epoch += 1
	var run := _epoch
	_ponder(false)
	gate = Callable()
	tutor.stop()
	hud.coach_off()
	if stage.running:
		stage.abort()
		Engine.time_scale = 8.0
		while stage.running:
			await get_tree().process_frame
	Engine.time_scale = 1.0
	stage.instant = _always_instant
	return run


var _always_instant := false


## Tests run without staging. Results must match staged play exactly.
func set_instant(on: bool) -> void:
	_always_instant = on
	stage.instant = on


func new_duel(seed_value := -1) -> void:
	online.leave()
	var run: int = await _begin("duel", seed_value, [settings.pack, settings.rival_pack])
	if run == _epoch:
		await _advance(run)


func practice() -> void:
	online.leave()
	if await _begin("practice", 7, ["keeper", "keeper"]) != _epoch:
		return
	busy = false
	refresh()
	tutor.start()


## Returns the number of this start, or -1 when a newer one overtook it.
func _begin(p_mode: String, seed_value: int, packs: Array, made = null) -> int:
	var run: int = await _halt()
	if run != _epoch:
		return -1
	var from_title: bool = world.rig._title > 0.5
	hud.cinema(from_title and p_mode in ["duel", "online"] and world.rig.can_shoot() and not stage.instant)
	hud.close(true)
	hud.subtitle.hush()
	mode = p_mode
	history.clear()
	selected = -1
	target = -1
	shaping = -1
	busy = true
	duel = made if made else Match.new(randi() if seed_value < 0 else seed_value, packs)
	hud.rival_name = online.friend if mode == "online" else "Brannock"
	message = "Your turn"
	detail = "Cloudburst on Crown changes both creatures on Shoal. Point at it to see." if packs[0] == "keeper" \
			else Cards.PACKS[packs[0]].get("text", "")
	# A friend speaks for themself.
	stage.mute = mode in ["practice", "online"]
	stage.reset(s, not stage.instant)
	world.lighting.settle()
	world.keeper.react("nod")
	world.keeper.look_home()
	sound.mood("calm")
	world.rig.home()
	if stage.instant:
		world.rig.snap()
	elif from_title:
		await _greet(run)
	elif world.rig.away():
		stage.rival("", "rematch")
		world.rig.leave(0.9)
		await _sleep(0.9)
	if run != _epoch:
		return -1
	if not stage.instant and mode != "replay":
		hud.deal(s.hands[0].size())
		sound.play("deal")
	return run


## The rival says good evening, then the camera rises over the table.
func _greet(run: int) -> void:
	if world.rig.can_shoot() and mode in ["duel", "online"]:
		hud.cinema(true)
		world.rig.face_rival(1.3)
		await _sleep(1.0)
		if run != _epoch:
			return
		stage.rival("nod", "greet")
		if mode == "online":
			hud.say("sits down across from you.")
		await _sleep(1.7)
		if run != _epoch:
			return
		world.rig.title(false)
		world.rig.leave(1.3)
		await _sleep(0.9)
		if run == _epoch:
			hud.cinema(false)
			await _sleep(0.4)
	else:
		await _sleep(world.rig.title(false, 2.0))


func _sleep(seconds: float) -> void:
	await get_tree().create_timer(seconds, false).timeout


# --- input -----------------------------------------------------------------

func can_act() -> bool:
	return not busy and not hud.is_open() and (mode in ["duel", "practice"] or (mode == "online" and online.can_send())) \
			and s.side == 0 and s.winner == D.LIVE


func _allowed(kind: String, slot: int, island: int) -> bool:
	return not gate.is_valid() or gate.call(kind, slot, island)


func select_card(slot: int) -> void:
	if not can_act() or slot < 0 or slot >= s.hands[0].size() or not _allowed("select", slot, -1):
		return
	shaping = -1
	target = -1
	if selected == slot:
		cancel()
		return
	var d: Dictionary = Cards.LIST[s.hands[0][slot]]
	var open := []
	var reason := ""
	for i in 3:
		var no := D.refusal(s, 0, slot, i)
		if no == "":
			open.append(i)
		elif reason == "":
			reason = no
	if open.is_empty():
		selected = -1
		_refuse(reason if d.cost > s.energy[0] else "%s has no target right now. %s" % [d.name, reason])
		return
	selected = slot
	message = d.name
	detail = "Choose an outlined island. Point at one to see what would change."
	sound.play("card_lift")
	refresh()


func cancel() -> void:
	if selected >= 0 or shaping >= 0:
		sound.play("card_drop")
	selected = -1
	target = -1
	shaping = -1
	_prompt()
	refresh()


## Preview only. Nothing is spent until the island is pressed.
func aim(i: int) -> void:
	if i == target:
		return
	target = i
	if i >= 0:
		shaping = -1
	if can_act():
		# His eyes follow your card.
		if i >= 0 and selected >= 0:
			world.keeper.look_toward(world.island_point(i))
		else:
			world.keeper.look_home()
	if can_act() and selected >= 0:
		_describe_aim()
	refresh()


func aim_shape(i: int) -> void:
	if i == shaping:
		return
	shaping = i
	if can_act():
		if i >= 0:
			_describe_aim()
		elif selected < 0:
			_prompt()
	refresh()


func press_island(i: int) -> void:
	tutor.island_pressed(i)
	if selected >= 0:
		target_card(i)
	else:
		_touch(i)


## The board answers a curious finger: creatures look up, water rings, sand puffs.
func _touch(i: int) -> void:
	if not can_act():
		return
	var local: Vector3 = world.touch_point(i, get_viewport().get_mouse_position())
	if local == Vector3.INF:
		return
	var c = world.crew_near(i, local)
	if c != null:
		if c.anim.current_animation != "look":
			c.perform("look")
		sound.play("call_" + c.id, 1.0, stage.PAN[i], -5.0)
		world.islands[i].ripple(c.home, 0.4)
	else:
		world.islands[i].ripple(local, 0.8)
		sound.play("card_drop", 1.2, stage.PAN[i], -8.0)
	world.knock(i, 0.35)


func poke_rival() -> void:
	if mode == "title" or hud.is_open() or stage.running:
		return
	stage._quiet = 0.0
	stage.rival("grumble", "poke")


func target_card(i: int) -> void:
	if not can_act() or selected < 0 or not _allowed("play", selected, i):
		return
	var no := D.refusal(s, 0, selected, i)
	if no != "":
		_refuse(no)
		return
	act(selected, i)


func shape(i: int) -> void:
	if not can_act() or not _allowed("shape", D.SHAPE, i):
		return
	var no := D.refusal(s, 0, D.SHAPE, i)
	if no != "":
		_refuse(no)
		return
	act(D.SHAPE, i)


func _refuse(reason: String) -> void:
	message = "Not possible"
	detail = reason
	sound.play("refuse")
	refresh()


func act(slot: int, i: int) -> void:
	if mode == "online":
		_ask_referee()
		online.act(slot, i)
		return
	var run := _epoch
	_idle = 0.0
	var before: Dictionary = s.duplicate(true)
	var events: Array = duel.act(0, slot, i)
	if events.is_empty():
		return
	busy = true
	selected = -1
	target = -1
	shaping = -1
	_tell(events, before)
	await stage.present(events, s)
	if run != _epoch:
		return
	busy = false
	if not _can_do_anything():
		detail += "  Nothing left to play. Commit when ready."
	refresh()


func _can_do_anything() -> bool:
	for slot in range(-1, s.hands[0].size()):
		for i in 3:
			if D.legal(s, 0, slot, i):
				return true
	return false


func commit_turn() -> void:
	if not can_act() or not _allowed("commit", -1, -1):
		return
	if mode == "online":
		_ask_referee()
		online.commit()
		return
	busy = true
	selected = -1
	target = -1
	shaping = -1
	var run := _epoch
	await stage.present(duel.commit(0), s)
	if run == _epoch:
		await _advance(run)


# --- online ----------------------------------------------------------------

## True once the friend's turn has been announced.
var _theirs := false


## Hands off the table until the referee answers.
func _ask_referee() -> void:
	busy = true
	selected = -1
	target = -1
	shaping = -1
	refresh()


func online_deal(guest, packs: Array, resumed: bool) -> void:
	if resumed and mode == "online":
		# Back after a dropped line: put the board where it is now, without a show.
		await _halt()
		hud.close(true)
		hud.cinema(false)
		world.rig.home()
		world.rig.snap()
		duel = guest
		stage.reset(s)
		return
	await _begin("online", 0, packs, guest)


func online_move(events: Array, view: Dictionary) -> void:
	_ponder(false)
	var before: Dictionary = s.duplicate(true)
	duel.state = view
	match str(events[0].kind):
		"play":
			_tell(events, before)
		"clash":
			message = "Clash"
			detail = "Both sides strike at the same moment."
	await stage.present(events, s)
	if events[0].kind == "clash":
		_tell_clash(events, before)
	elif events[0].kind == "round":
		_theirs = false


## Everything heard so far has been shown. Whose move is it?
func online_ready() -> void:
	if mode != "online":
		return
	world.rig.home()
	if s.winner != D.LIVE:
		if hud.top_panel() != "result":
			_finish()
		return
	_idle = 0.0
	if s.light.max() >= 6 or s.round >= 9:
		sound.mood("tense")
	var mine: bool = s.side == 0
	busy = not mine
	if mine:
		_theirs = false
		_prompt()
		if not _can_do_anything():
			detail += "  Nothing left to play. Commit when ready."
	else:
		if not _theirs:
			_theirs = true
			sound.play("rival")
			message = "%s's turn" % online.friend
			detail = "%s plays first this round." % online.friend if s.commits == 0 else "Reading the weather..."
		_ponder(true)
	refresh()


func online_refused(why: String) -> void:
	busy = s.side != 0
	_refuse(why)


func online_left(live: bool, why: String) -> void:
	if mode == "online" and live and s.winner == D.LIVE:
		busy = true
		_ponder(false)
		message = "%s left the table" % online.friend if why == "" else "The duel was cut short"
		detail = "The light is yours." if why == "" else why
		refresh()
		hud.open("result", {"winner": 0 if why == "" else D.DRAW, "light": s.light.duplicate(), "round": s.round, "title": message,
				"line": detail, "replay": false, "friend": online.friend, "ask": "", "settings": settings})
	else:
		online_changed()


## The friend voted, dropped or came back: anything on screen about them may be stale.
func online_changed() -> void:
	if hud.top_panel() == "result" and online.seated():
		hud.open("result", _verdict())
	refresh()


func _emote(id: String) -> void:
	if mode == "online" and online.can_send():
		online.emote(id)
		sound.play("ui_click")


func keep_record(rec: Dictionary) -> void:
	_last = rec
	if persist:
		var f := FileAccess.open(RECORD_PATH, FileAccess.WRITE)
		if f:
			f.store_string(JSON.stringify(rec))


# --- turn order ------------------------------------------------------------

## Runs everything that is not the player's decision until it is their turn again.
func _advance(run: int) -> void:
	busy = true
	while run == _epoch and s.winner == D.LIVE and s.side != 0:
		match s.side:
			1:
				await _rival_turn(run)
			2:
				message = "Clash"
				detail = "Both sides strike at the same moment."
				var before: Dictionary = s.duplicate(true)
				var events: Array = duel.clash()
				await stage.present(events, s)
				if run != _epoch:
					return
				_tell_clash(events, before)
			3:
				await stage.present(duel.next_round(), s)
	if run != _epoch:
		return
	world.rig.home()
	if s.winner != D.LIVE:
		await _finish()
		return
	busy = false
	_idle = 0.0
	_prompt()
	if s.light.max() >= 6 or s.round >= 9:
		sound.mood("tense")
	refresh()


func _prompt() -> void:
	message = "Your turn"
	if s.commits == 0:
		detail = "You play first this round. %s is worth 2 light." % Cards.NAMES[D.beacon(s)]
	else:
		detail = "%s has committed. You have the last word before the clash." % (online.friend if mode == "online" else "The rival")


func _rival_turn(run: int) -> void:
	message = "Rival's turn"
	detail = "Reading the weather..." if s.commits == 1 else "The rival plays first this round."
	sound.play("rival")
	_ponder(true)
	refresh()
	await stage.wait(0.45)
	for guard_count in 12:
		var move: Array = await _think()
		if run != _epoch:
			return
		if move.is_empty():
			break
		_ponder(false)
		var before: Dictionary = s.duplicate(true)
		var events: Array = duel.act(1, move[0], move[1])
		if events.is_empty():
			push_error("Rival chose an illegal move %s" % str(move))
			break
		_tell(events, before)
		await stage.present(events, s)
		if run != _epoch:
			return
		if mode == "practice":
			await tutor.rival_moved(events)
			if run != _epoch:
				return
		_ponder(true)
		await stage.wait(0.3)
	_ponder(false)
	await stage.present(duel.commit(1), s)


func _ponder(on: bool) -> void:
	world.keeper.think(on)
	hud.portrait.attend(on)


## Searches on a worker thread so the table never hitches while the rival thinks.
func _think() -> Array:
	var level: String = "apprentice" if mode == "practice" else settings.level
	var view: Dictionary = s.duplicate(true)
	if stage.instant:
		return Rival.next(view, 1, level)
	var box := [[]]
	var id := WorkerThreadPool.add_task(func(): box[0] = Rival.next(view, 1, level))
	while not WorkerThreadPool.is_task_completed(id):
		await get_tree().process_frame
	WorkerThreadPool.wait_for_task_completion(id)
	return box[0]


func _finish() -> void:
	var run := _epoch
	if mode in ["duel", "practice"]:
		keep_record(duel.record())
	tutor.stop()
	hud.coach_off()
	var w: int = s.winner
	message = ["%s polishes the great lens" % hud.rival_name, "You polish the great lens tonight", "You polish half the lens each"][w]
	detail = "%d to %d after %d rounds." % [s.light[0], s.light[1], s.round]
	sound.mood(["victory", "defeat", "draw"][w] if w < 2 else "calm")
	if w == 2:
		sound.play("draw")
	refresh()
	if not stage.instant:
		await _sleep(0.5)
	if run != _epoch:
		return
	busy = false
	hud.open("result", _verdict())


func _verdict() -> Dictionary:
	var out := {"winner": s.winner, "light": s.light.duplicate(), "round": s.round,
		"title": message, "detail": detail, "rival": hud.rival_name, "replay": mode != "replay" and not _saved().is_empty(), "settings": settings}
	# The title is in the island's own words. This line says who won in plain ones.
	out.line = "%s after %d round%s." % [["You win", "%s wins" % hud.rival_name, "A draw"][clampi(s.winner, 0, 2)],
			s.round, "" if s.round == 1 else "s"]
	if online.seated():
		out.friend = online.friend
		if online.gone:
			out.line += " %s has left the table." % online.friend
			out.ask = ""
		elif online.asked():
			out.ask = "Waiting for %s" % online.friend
			out.asked = true
		elif online.wants_more:
			out.line += " %s wants another duel." % online.friend
	return out


# --- replay ----------------------------------------------------------------

## The last finished duel, or nothing if there is none these rules can play back.
func _saved() -> Dictionary:
	if _last.is_empty() and persist and FileAccess.file_exists(RECORD_PATH):
		# A damaged file is no news worth an error. There is simply nothing to watch.
		var file := JSON.new()
		if file.parse(FileAccess.get_file_as_string(RECORD_PATH)) == OK and file.data is Dictionary:
			_last = file.data
	if _last.is_empty():
		return {}
	var m = Match.replay(_last)
	return _last if m != null and m.state.winner != D.LIVE else {}


var _last := {}


func replay_last() -> void:
	var rec := _saved()
	if rec.is_empty():
		return
	# An online duel is watched from the seat it was played from.
	var seat := int(rec.get("seat", 0))
	var real := Match.new(int(rec.seed), rec.packs)
	var run: int = await _begin("replay", 0, rec.packs, Online.Guest.new(Seat.state(real.state, seat, true)))
	if run != _epoch:
		return
	hud.rival_name = str(rec.get("friend", "Brannock"))
	var show := func(events: Array) -> Array:
		duel.state = Seat.state(real.state, seat, true)
		return Seat.events(events, seat, true)
	for a in rec.actions:
		if run != _epoch:
			return
		if s.side == 3:
			await stage.present(show.call(real.next_round()), s)
			if run != _epoch:
				return
		var before: Dictionary = s.duplicate(true)
		var events: Array
		if a.type == "commit":
			events = show.call(real.commit(int(a.side)))
		else:
			events = show.call(real.act(int(a.side), int(a.slot), int(a.island)))
			_tell(events, before)
		await stage.present(events, s)
		if run != _epoch:
			return
		await stage.wait(0.35)
		if s.side == 2:
			before = s.duplicate(true)
			message = "Clash"
			events = show.call(real.clash())
			await stage.present(events, s)
			if run != _epoch:
				return
			_tell_clash(events, before)
	stage.instant = _always_instant
	await _finish()


# --- words -----------------------------------------------------------------

## Names the cause and every remote effect, for the message line and the log.
func _tell(events: Array, before: Dictionary) -> void:
	var play: Dictionary = events[0]
	var who: String = "You" if play.side == 0 else (online.friend if mode == "online" else "Rival")
	var where: String = Cards.NAMES[play.island]
	var title: String = "Shape" if play.card == "shape" else Cards.LIST[play.card].name
	message = "%s  ·  %s on %s" % [who, title, where]
	var parts: Array[String] = []
	for e in events:
		match e.kind:
			"weather":
				parts.append("%s %s" % [where, "floods" if e.wet else "dries"])
			"shape":
				parts.append("%s gives up its strike" % Cards.LIST[e.id].name)
			"site":
				parts.append("the spire stays, +1 strike here")
			"damage":
				parts.append("%s takes %d" % [Cards.LIST[e.id].name, e.amount])
			"heal":
				parts.append("%s heals %d" % [Cards.LIST[e.id].name, e.amount])
			"knockout":
				parts.append("%s is broken" % Cards.LIST[e.id].name)
			"move":
				parts.append("%s moves to %s" % [Cards.LIST[e.id].name, Cards.NAMES[e.to]])
			"summon":
				parts.append("strike %d, health %d" % [D.strike(s, e.side, e.island), Cards.LIST[e.id].hp])
			"stat":
				var d: int = e.strike[1] - e.strike[0]
				var g: int = e.armor[1] - e.armor[0]
				var spot: String = "" if e.island == play.island else " on " + Cards.NAMES[e.island]
				if d != 0:
					parts.append("%s%s %d to %d" % [Cards.LIST[e.id].name, spot, e.strike[0], e.strike[1]])
				if g != 0:
					parts.append("%s%s %s guard" % [Cards.LIST[e.id].name, spot, "gains" if g > 0 else "loses"])
	detail = _sentence(parts)
	# The log keeps its own two sides: a friend may be called anything, even "Clash".
	history.append("R%d|%s|%s on %s|%s" % [before.round, "You" if play.side == 0 else "Rival", title, where, detail])


func _tell_clash(events: Array, before: Dictionary) -> void:
	var parts: Array[String] = []
	for e in events:
		match e.kind:
			"exchange":
				parts.append("%s: %s %d, %s %d" % [Cards.NAMES[e.island], Cards.LIST[e.ids[0]].name, -e.damage[0],
						Cards.LIST[e.ids[1]].name, -e.damage[1]])
			"knockout":
				parts.append("%s broken" % Cards.LIST[e.id].name)
			"score":
				if e.side >= 0:
					parts.append("%s +%d %s" % [Cards.NAMES[e.island], e.value, "you" if e.side == 0 else "rival"])
	history.append("R%d|Clash|%d to %d|%s" % [before.round, s.light[0], s.light[1], _sentence(parts)])


func _sentence(parts: Array[String]) -> String:
	if parts.is_empty():
		return ""
	var t := "; ".join(parts) + "."
	return t[0].to_upper() + t.substr(1)


## What the aimed action would do, in words, computed on a copy.
func _describe_aim() -> void:
	var slot := D.SHAPE if shaping >= 0 else selected
	var i := shaping if shaping >= 0 else target
	if i < 0:
		if selected >= 0:
			message = Cards.LIST[s.hands[0][selected]].name
			detail = "Choose an outlined island. Point at one to see what would change."
		return
	var no := D.refusal(s, 0, slot, i)
	if no != "":
		detail = no
		return
	var t: Dictionary = s.duplicate(true)
	var title: String = "Shape" if slot < 0 else Cards.LIST[s.hands[0][slot]].name
	D.play(t, 0, slot, i)
	var parts: Array[String] = []
	for j in 3:
		for p in 2:
			var k := D.lands_on(s, 0, slot, i, j) if p == 0 else j
			if s.units[p][j].is_empty() or t.units[p][k].is_empty():
				continue
			var who: String = Cards.LIST[s.units[p][j].id].name
			if D.strike(s, p, j) != D.strike(t, p, k):
				parts.append("%s %d to %d" % [who, D.strike(s, p, j), D.strike(t, p, k)])
			if D.armor(s, p, j) != D.armor(t, p, k):
				parts.append("%s %s guard" % [who, "gains" if D.armor(t, p, k) > D.armor(s, p, j) else "loses"])
	var now := D.forecast(s)
	var then := D.forecast(t)
	for j in 3:
		if now[j] != then[j]:
			parts.append("%s goes to %s" % [Cards.NAMES[j], ["you", "the rival", "nobody"][then[j]]])
	message = "%s on %s" % [title, Cards.NAMES[i]]
	detail = _sentence(parts) if not parts.is_empty() else "No other piece changes."


# --- HUD -------------------------------------------------------------------

func preview_state():
	if not can_act():
		return null
	var slot := D.SHAPE if shaping >= 0 else selected
	var i := shaping if shaping >= 0 else target
	if i < 0 or (slot < 0 and shaping < 0) or not D.legal(s, 0, slot, i):
		return null
	var t: Dictionary = s.duplicate(true)
	D.play(t, 0, slot, i)
	return t


func phase() -> String:
	if s.winner != D.LIVE and stage.shown.get("winner", D.LIVE) != D.LIVE:
		return "over"
	match stage.shown.get("side", 0):
		0:
			return "you"
		1:
			return "rival"
	return "clash"


func refresh() -> void:
	if duel == null or stage.shown.is_empty():
		return
	hud.show_state({
		"s": stage.shown, "p": preview_state(), "selected": selected, "target": target, "shaping": shaping,
		"busy": busy, "phase": phase(), "mode": mode, "message": message, "detail": detail, "log": history,
		"settings": settings, "packs": Cards.PACKS,
	})


func _on_menu(action: String, value = null) -> void:
	match action:
		"play" when online.seated() and hud.top_panel() != "title":
			sound.play("ui_click")
			online.again()
			online_changed()
		"restart_yes" when mode == "online":
			sound.play("ui_click")
			_on_menu("title")
		"play", "restart_yes":
			sound.play("ui_click")
			new_duel()
		"friend":
			sound.play("ui_open")
			online.panel()
		"online_open":
			sound.play("ui_click")
			online.open_table(value == "near")
		"online_join":
			sound.play("ui_click")
			online.join(str(value))
		"online_cancel":
			sound.play("ui_close")
			online.leave()
			online.panel()
		"online_name", "online_server":
			settings[action.trim_prefix("online_")] = str(value).strip_edges()
			_save_settings()
		"new":
			sound.play("ui_click")
			if mode == "online" and s.winner == D.LIVE and not online.gone:
				hud.open("confirm", {"friend": online.friend})
			elif mode in ["duel", "practice"] and s.winner == D.LIVE and not duel.actions.is_empty():
				hud.open("confirm")
			else:
				new_duel()
		"title":
			sound.play("ui_click")
			online.leave()
			if await _halt() == _epoch:
				_show_title()
		"practice":
			sound.play("ui_click")
			practice()
		"replay":
			sound.play("ui_click")
			replay_last()
		"rules", "log", "settings":
			sound.play("ui_open")
			hud.open(action, {"log": history, "settings": settings, "packs": Cards.PACKS})
		"close":
			sound.play("ui_close")
			if hud.top_panel() == "online":
				online.leave()
			hud.close()
		"next":
			sound.play("ui_click")
			tutor.next()
		"skip":
			sound.play("ui_click")
			if mode == "replay":
				stage.instant = true
			else:
				tutor.skip()
		"motion":
			settings.still = not settings.still if value == null else bool(value)
		"quality":
			settings.low = not settings.low if value == null else bool(value)
		"shots":
			settings.shots = not settings.shots if value == null else bool(value)
		"music", "sfx":
			settings[action] = float(value)
		"level", "pack", "rival_pack":
			settings[action] = str(value)
			sound.play("ui_click")
	if action in ["motion", "shots", "quality", "music", "sfx", "level", "pack", "rival_pack"]:
		_apply_settings()
		_save_settings()
	refresh()


func _unhandled_input(event: InputEvent) -> void:
	# A click or Space while something is playing hurries it along.
	if event is InputEventMouseButton and event.pressed and busy and stage.running:
		Engine.time_scale = 3.0
		get_viewport().set_input_as_handled()


func _unhandled_key_input(event: InputEvent) -> void:
	if not event.pressed or event.echo:
		return
	var key: Key = event.keycode
	var enter := key in [KEY_ENTER, KEY_KP_ENTER]
	match hud.top_panel():
		"":
			pass
		"title":
			if enter:
				hud.press_primary()
			elif key == KEY_H:
				_on_menu("rules")
			return
		"result":
			# It holds the only ways on, so no key may take it away.
			if enter:
				hud.press_primary()
			return
		"online":
			# Letters belong to the code. Leaving by accident would close the table.
			if enter:
				hud.press_primary()
			elif key == KEY_ESCAPE:
				_on_menu("close")
			return
		_:
			if key in [KEY_ESCAPE, KEY_H, KEY_L]:
				_on_menu("close")
			return
	match key:
		KEY_1, KEY_2, KEY_3, KEY_4:
			select_card(key - KEY_1)
		KEY_Q, KEY_W, KEY_E:
			_key_island([KEY_Q, KEY_W, KEY_E].find(key))
		KEY_A, KEY_S, KEY_D:
			_key_shape([KEY_A, KEY_S, KEY_D].find(key))
		KEY_ENTER, KEY_KP_ENTER:
			if tutor.waiting():
				tutor.next()
			else:
				commit_turn()
		KEY_SPACE:
			if stage.running:
				Engine.time_scale = 3.0
		KEY_ESCAPE:
			if can_act():
				cancel()
		KEY_Z, KEY_X, KEY_C, KEY_V:
			_emote(["cheer", "laugh", "shock", "grumble"][[KEY_Z, KEY_X, KEY_C, KEY_V].find(key)])
		KEY_H:
			_on_menu("rules")
		KEY_L:
			_on_menu("log")


## The first press previews, the same key again plays. Keyboard and touch get the
## same forecast that hovering gives a mouse.
func _key_island(i: int) -> void:
	# Practice may ask about an island while nothing can be played.
	tutor.island_pressed(i)
	if not can_act():
		return
	if selected < 0:
		press_island(i)
		return
	if target == i:
		press_island(i)
		return
	aim(i)
	if D.legal(s, 0, selected, i):
		message += "  ·  press %s again to play" % "QWE"[i]
		refresh()


func _key_shape(i: int) -> void:
	if not can_act() or not _allowed("shape", D.SHAPE, i):
		return
	if shaping == i or D.refusal(s, 0, D.SHAPE, i) != "":
		shape(i)
		return
	selected = -1
	target = -1
	aim_shape(i)
	message += "  ·  press %s again to confirm" % "ASD"[i]
	refresh()


# --- settings and performance ----------------------------------------------

func _apply_settings() -> void:
	world.set_still(settings.still)
	world.set_low(settings.low)
	world.rig.shots = settings.shots
	stage.still = settings.still
	hud.set_still(settings.still)
	hud.portrait.low = settings.low
	sound.set_levels(settings.sfx, settings.music)
	_scale = 1.0
	_fit_resolution()


## Caps 3D pixels on Retina and very large windows; the interface stays native.
func _fit_resolution() -> void:
	var vp := get_viewport()
	if DisplayServer.get_name() == "headless":
		return
	var pixels: float = float(get_window().size.y)
	var cap := 720.0 if settings.low else 1080.0
	vp.scaling_3d_scale = clampf(cap / maxf(pixels, 1.0), 0.4, 1.0) * _scale
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR if vp.scaling_3d_scale < 0.99 else Viewport.SCALING_3D_MODE_BILINEAR
	vp.msaa_3d = Viewport.MSAA_DISABLED if settings.low else Viewport.MSAA_2X


## Seconds the player has been thinking. After a while he clears his throat, once.
var _idle := 0.0


func _process(delta: float) -> void:
	if can_act() and selected < 0 and mode == "duel":
		var was := _idle
		_idle += delta
		if was < 38.0 and _idle >= 38.0:
			stage.rival("grumble", "idle")
	# Stop hurrying once the table is quiet.
	if Engine.time_scale > 1.0 and not stage.running:
		Engine.time_scale = 1.0
	# If the machine heats up and frames stay long, trade a little 3D resolution.
	var real := delta / maxf(Engine.time_scale, 0.01)
	_slow = lerpf(_slow, 1.0 if real > 0.0195 else 0.0, minf(real * 0.5, 0.2))
	if _slow > 0.75 and _scale > 0.65:
		_scale -= 0.12
		_slow = 0.0
		_fit_resolution()


func _load_settings() -> void:
	var f := ConfigFile.new()
	if not persist or f.load(SETTINGS_PATH) != OK:
		return
	for k in settings:
		var v = f.get_value("game", k, settings[k])
		if typeof(v) == typeof(settings[k]):
			settings[k] = v
	for k in ["music", "sfx"]:
		settings[k] = clampf(settings[k], 0.0, 1.0) if is_finite(settings[k]) else 0.7
	if not settings.level in LEVELS:
		settings.level = "apprentice"
	for k in ["pack", "rival_pack"]:
		if not Cards.PACKS.has(settings[k]):
			settings[k] = "keeper"


func _save_settings() -> void:
	if not persist:
		return
	var f := ConfigFile.new()
	for k in settings:
		f.set_value("game", k, settings[k])
	f.save(SETTINGS_PATH)
