extends SceneTree
## Drives the real scene with real mouse and key events, without staging delays.
##   Godot --headless --path . --fixed-fps 60 --script tests/table.gd
const D = preload("res://game/duel.gd")
const C = preload("res://game/cards.gd")
const M = preload("res://game/match.gd")
var table
var failures := 0
var checks := 0
var clicks := 0


func _initialize() -> void:
	_run.call_deferred()


func check(good: bool, note: String) -> void:
	checks += 1
	if not good:
		failures += 1
		if failures < 25:
			printerr("Failed: ", note)


func frames(n := 1) -> void:
	for k in n:
		await process_frame


func point(at: Vector2) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = at
	motion.global_position = at
	root.push_input(motion, true)
	await frames()


func click(control: Control) -> void:
	var at := control.get_global_transform_with_canvas() * (control.size * 0.5)
	await point(at)
	for down in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.position = at
		e.global_position = at
		e.pressed = down
		root.push_input(e, true)
	clicks += 1
	await frames(2)


func key(code: Key) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.keycode = code
		e.pressed = down
		root.push_input(e, true)
	await frames(2)


func settle() -> void:
	for k in 400:
		if not table.busy:
			return
		await frames()
	check(false, "table stayed busy")


func _run() -> void:
	table = load("res://table.tscn").instantiate()
	table.skip_title = true
	table.persist = false
	table.set_instant(true)
	root.add_child(table)
	await settle()
	await frames(3)
	await _opening()
	await _keyboard()
	await _full_match()
	await _restart_guard()
	await _practice()
	await _practice_by_keys()
	await _forecast_words()
	await _ring()
	await _replay()
	await _every_card()
	await _rematches()
	print("%d checks, %d simulated clicks, %d failures" % [checks, clicks, failures])
	table.queue_free()
	await frames(2)
	quit(int(failures > 0))


## Section 5 of the brief, by mouse: hover, cancel, then play.
func _opening() -> void:
	await table.new_duel(31)
	await settle()
	for i in 3:
		var at: Vector2 = table.world.camera.unproject_position(table.world.island_point(i))
		check(table.hud.buttons[i].get_global_rect().has_point(at - table.hud.offset), "island %d outside its hit area" % i)
	check(table.world.crews[0][0].id == "ray" and table.world.crews[1][0].id == "ram", "opening crews")
	var clean: Dictionary = table.s.duplicate(true)
	await click(table.hud.card_buttons[0])
	check(table.selected == 0, "select Cloudburst")
	await point(table.hud.buttons[1].get_global_rect().get_center() + table.hud.offset)
	check(table.target == 1, "hovering aims at Crown")
	var p = table.preview_state()
	check(p != null and D.strike(p, 0, 0) == 3 and D.strike(p, 1, 0) == 2, "preview forecasts Shoal")
	check(table.s == clean, "preview changes nothing")
	await key(KEY_ESCAPE)
	check(table.selected == -1 and table.s == clean, "escape cancels for free")
	await click(table.hud.card_buttons[0])
	await click(table.hud.card_buttons[0])
	check(table.selected == -1 and table.s == clean, "second click cancels")
	await click(table.hud.card_buttons[0])
	await click(table.hud.buttons[1])
	check(table.s.wet == [false, true, true] and table.s.energy[0] == 2, "Cloudburst floods Crown")
	await click(table.hud.card_buttons[0])
	await click(table.hud.buttons[0])
	check(table.s.sites[0][0] and table.s.energy[0] == 0 and D.strike(table.s, 0, 0) == 4, "Signal Spire on Shoal")
	check(table.history.size() == 2, "two moves logged")
	var spent: Dictionary = table.s.duplicate(true)
	await click(table.hud.card_buttons[0])
	check(table.selected == -1 and table.s == spent and table.detail.contains("energy"), "unaffordable card explains itself")
	await click(table.hud.commit_button)
	await settle()
	check(table.s.round == 2 and table.s.light == [0, 3], "round one ends 0 to 3")
	var clash := ""
	for line in table.history:
		if line.begins_with("R1|Clash"):
			clash = line
	check(clash.contains("Stormray -3, Ember Ram -3") and not clash.contains("broken"), "both Shoal crews take 3 and survive")
	check(table.s.side == 0 and table.s.commits == 1, "rival led round two")


func _keyboard() -> void:
	await table.new_duel(31)
	await settle()
	var clean: Dictionary = table.s.duplicate(true)
	await key(KEY_1)
	check(table.selected == 0, "1 selects")
	await key(KEY_W)
	check(table.target == 1 and table.s == clean, "first W only previews")
	await key(KEY_W)
	check(table.s.wet[1], "second W plays")
	await key(KEY_A)
	check(table.shaping == 0 and not table.s.units[0][0].shaped, "first A previews Shape")
	await key(KEY_A)
	check(table.s.units[0][0].shaped and table.s.wet[0], "second A shapes")
	await key(KEY_H)
	check(table.hud.is_open(), "H opens rules")
	var before: Dictionary = table.s.duplicate(true)
	await key(KEY_1)
	await click(table.hud.buttons[0])
	check(table.selected == -1 and table.s == before, "an open panel blocks the board")
	await key(KEY_ESCAPE)
	check(not table.hud.is_open(), "escape closes rules")
	await key(KEY_L)
	check(table.hud.is_open(), "L opens the log")
	await key(KEY_L)
	check(not table.hud.is_open(), "L closes the log")
	await key(KEY_ENTER)
	await settle()
	check(table.s.round == 2, "Enter commits")


func _full_match() -> void:
	for seed_value in [5, 6, 7]:
		await table.new_duel(seed_value)
		await settle()
		for r in 12:
			if table.s.winner != D.LIVE:
				break
			for k in 8:
				var move := D.choose(table.s, 0)
				if move.is_empty():
					break
				if move[0] >= 0:
					await click(table.hud.card_buttons[move[0]])
					await click(table.hud.buttons[move[1]])
				else:
					await click(table.hud.shapes[move[1]])
			await click(table.hud.commit_button)
			await settle()
			_scene_matches()
		check(table.s.winner != D.LIVE and table.hud.is_open(), "match %d ends on the result" % seed_value)
		var again = M.replay(JSON.parse_string(JSON.stringify(table.duel.record())))
		check(again != null and again.state == table.s, "record %d replays to the same state" % seed_value)
	for code in [KEY_H, KEY_L, KEY_ESCAPE]:
		await key(code)
		check(table.hud.top_panel() == "result", "no key takes the result away")
	await key(KEY_ENTER)
	await settle()
	check(table.s.round == 1 and table.s.light == [0, 0] and table.s.winner == D.LIVE, "Enter starts a rematch")
	table.hud.open("log", {"log": []})
	table.hud.open("result", {"winner": 0})
	await key(KEY_ENTER)
	check(not table.hud.is_open() and table.s.round == 1, "Enter also works with the log underneath")


func _scene_matches() -> void:
	for p in 2:
		for i in 3:
			var u: Dictionary = table.s.units[p][i]
			var c = table.world.crews[p][i]
			check((c == null) == u.is_empty() and (c == null or c.id == u.id), "scene differs at %d,%d" % [p, i])
			check((table.world.spires[p][i] != null) == table.s.sites[p][i], "spire differs at %d,%d" % [p, i])


func _restart_guard() -> void:
	await table.new_duel(9)
	await settle()
	await click(table.hud.card_buttons[0])
	await click(table.hud.buttons[1])
	var kept: Dictionary = table.s.duplicate(true)
	table._on_menu("new")
	await frames(2)
	check(table.hud.is_open() and table.s == kept, "restart asks first")
	table._on_menu("close")
	await frames(2)
	check(not table.hud.is_open() and table.s == kept, "declining keeps the duel")


func _practice() -> void:
	table.practice()
	await frames(4)
	await settle()
	check(table.mode == "practice" and table.tutor.waiting(), "practice opens with a note")
	await key(KEY_ENTER)
	await click(table.hud.card_buttons[1])
	check(table.selected == -1, "practice holds other cards")
	await click(table.hud.card_buttons[0])
	await point(table.hud.buttons[1].get_global_rect().get_center() + table.hud.offset)
	await frames(3)
	await click(table.hud.buttons[1])
	check(table.s.wet[1], "practice Cloudburst")
	await frames(3)
	await click(table.hud.card_buttons[0])
	await click(table.hud.buttons[0])
	check(table.s.sites[0][0], "practice spire")
	await frames(3)
	table.commit_turn()
	await frames(6)
	check(table.tutor.waiting(), "practice pauses on the reversal")
	await key(KEY_ENTER)
	await frames(3)
	table.press_island(0)
	await frames(3)
	table.press_island(1)
	await frames(3)
	await key(KEY_ENTER)
	await settle()
	check(table.s.round == 2 and table.s.light == [0, 3], "practice reaches round two")
	table._on_menu("skip")
	await frames(3)
	check(not table.gate.is_valid() and table.can_act(), "skip frees the table")


## The whole lesson without a mouse, including changing one's mind.
func _practice_by_keys() -> void:
	table.settings.practiced = false
	table.practice()
	await frames(4)
	await settle()
	for code in [KEY_ENTER, KEY_1]:
		await key(code)
		await frames(2)
	for undo in [KEY_ESCAPE, KEY_1]:
		await key(undo)
		await frames(2)
	await key(KEY_A)
	check(table.selected == 0 and table.shaping == -1, "the lesson keeps the card in hand")
	await key(KEY_W)
	await frames(3)
	await key(KEY_W)
	await frames(3)
	check(table.s.wet[1], "keys pour the Cloudburst")
	for code in [KEY_1, KEY_Q, KEY_Q]:
		await key(code)
	await frames(3)
	check(table.s.sites[0][0], "keys raise the spire")
	await key(KEY_ENTER)
	await frames(6)
	await key(KEY_ENTER)
	await frames(3)
	await key(KEY_Q)
	await frames(3)
	await key(KEY_W)
	await frames(3)
	check(table.tutor.waiting(), "W answers the question about the lighthouse")
	table._on_menu("settings")
	await frames(2)
	check(table.hud._sheets.z_index > table.hud._coach.z_index, "a panel lies over the lesson")
	await click(table.hud._panels.settings.primary)
	check(not table.hud.is_open(), "and its buttons can be pressed")
	await key(KEY_ENTER)
	await settle()
	await frames(3)
	check(table.s.round == 2 and table.settings.practiced, "the lesson counts once the table is free")
	var move := D.choose(table.s, 0)
	table.act(move[0], move[1])
	await frames(3)
	check(not table.tutor.waiting() and not table.hud._coach.visible, "playing on ends the lesson")
	var round_now: int = table.s.round
	await key(KEY_ENTER)
	await settle()
	check(table.s.round == round_now + 1, "and Enter commits at once")


## The words under a pointed card name every creature it changes.
func _forecast_words() -> void:
	await table.new_duel(3)
	table.s.wet = [false, false, true]
	table.s.units = [[D.crew("fox"), {}, D.crew("owl")], [{}, {}, {}]]
	table.s.hands[0] = ["swap", "rain", "rain", "rain"]
	table.stage.reset(table.s)
	table.select_card(0)
	table.aim(2)
	check(table.detail.contains("Dune Fox 3 to 1") and table.detail.contains("Mist Owl 3 to 1"), "Crosswind names both: " + table.detail)
	check(not table.hud.plates[0][2].summary.contains("falls") and not table.hud.plates[0][0].summary.contains("falls"), "nobody falls by moving")
	table.press_island(2)
	await settle()
	check(table.history[-1].contains("3 to 1"), "and the log tells it: " + table.history[-1])
	table.s.wet = [false, false, false]
	table.s.units = [[D.crew("turtle"), {}, {}], [D.crew("beetle"), {}, {}]]
	table.s.hands[0] = ["rain", "rain"]
	table.s.energy = [3, 3]
	table.stage.reset(table.s)
	table.select_card(0)
	table.aim(0)
	check(table.detail.contains("Reef Shell gains guard") and table.detail.contains("Kiln Beetle loses guard"), "guard is named: " + table.detail)
	table.cancel()


## Every button can be reached and pressed without a mouse.
func _ring() -> void:
	table._on_menu("title")
	await frames(3)
	var ring = table.hud.cursor
	await key(KEY_TAB)
	check(ring.visible and ring.at == table.hud._panels.title.primary, "the ring starts on Play")
	var seen := {}
	for k in 40:
		seen[ring.at] = true
		await key(KEY_TAB)
	for n in table.hud._panels.title.find_children("*", "Button", true, false):
		check(seen.has(n) or n.disabled or not n.is_visible_in_tree(), "Tab never reaches a button on the title")
	table._on_menu("settings")
	await frames(2)
	var low: bool = table.settings.low
	var loud: float = table.settings.music
	var panel = table.hud._panels.settings
	for k in 20:
		await key(KEY_TAB)
		if ring.at == panel.quality.keys[0 if low else 1]:
			await key(KEY_ENTER)
		if ring.at == panel.music:
			await key(KEY_LEFT)
			break
	check(table.settings.low != low and table.settings.music < loud, "settings change by key")
	check(table.hud.portrait.low == table.settings.low, "the porthole follows the picture setting")
	table._on_menu("quality", low)
	table._on_menu("music", loud)
	await key(KEY_ESCAPE)
	check(table.hud.top_panel() == "title", "Escape goes back to the title")
	await key(KEY_H)
	check(table.hud.top_panel() == "rules", "H opens the rules from the title")
	await key(KEY_H)
	await point(Vector2(400, 300))
	await point(Vector2(420, 320))
	check(not ring.visible, "the mouse puts the ring away")
	table._on_menu("friend")
	await frames(2)
	for code in [KEY_H, KEY_L, KEY_ENTER]:
		await key(code)
		check(table.hud.top_panel() == "online", "letters and Enter leave the friend panel open")
	await key(KEY_ESCAPE)
	check(table.hud.top_panel() == "title", "Escape leaves it")
	await table.new_duel(1)


func _replay() -> void:
	var rec: Dictionary = table.duel.record()
	check(M.replay(rec) != null, "partial duel replays")
	rec.rules = 1
	check(M.replay(rec) == null, "other rules are refused")


func _every_card() -> void:
	await table.new_duel(3)
	await settle()
	for id in C.LIST:
		table.s.hands[0] = [id, id, id, id]
		if C.LIST[id].kind == "crew":
			for i in 3:
				table.s.units[0][i] = D.crew(id)
				table.s.units[1][i] = D.crew(id)
		table.stage.reset(table.s)
		await frames(2)
		_labels_fit(table.hud.card_buttons[0], id)
		if C.LIST[id].kind == "crew":
			check(table.world.crews[0][0].id == id, "missing model " + id)
			for clip in ["idle", "summon", "attack", "hit", "guard", "rise", "wilt", "shape", "rest", "ko", "win", "look"]:
				check(table.world.crews[0][0].anim.has_animation(clip), "%s lacks %s" % [id, clip])


func _labels_fit(root_control: Control, what: String) -> void:
	for n in root_control.find_children("*", "Label", true, false):
		if not n.is_visible_in_tree() or n.text == "":
			continue
		var need: Vector2 = n.get_minimum_size() if n.autowrap_mode == TextServer.AUTOWRAP_OFF \
				else Vector2(0, n.get_line_count() * n.get_line_height())
		check(need.x <= n.size.x + 1.5 and need.y <= n.size.y + 1.5, "text overflows on %s: %s" % [what, n.text])


func _rematches() -> void:
	await table.new_duel(1)
	await settle()
	await frames(5)
	var base := _count()
	for k in 20:
		await table.new_duel(k)
		await settle()
		await click(table.hud.commit_button)
		await settle()
	await table.new_duel(1)
	await settle()
	await frames(120)
	var after := _count()
	check(after <= base + 6, "nodes grew from %d to %d over 20 rematches" % [base, after])
	print("Nodes before %d, after 20 rematches %d" % [base, after])


func _count() -> int:
	return root.find_children("*", "", true, false).size()
