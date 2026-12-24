extends SceneTree
## Drives the interface with real mouse events and checks every signal it promises.
##   Godot --headless --path . --quit-after 4000 --script tests/tools/harness_hud_input.gd
const States = preload("res://tests/tools/harness_hud_states.gd")
const D = preload("res://game/duel.gd")
var hud
var heard: Array = []
var bad := 0
var done := 0
var s: Dictionary
var sel := -1


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	done += 1
	if not ok:
		bad += 1
		printerr("FAILED ", what, "   heard ", heard)


func move(at: Vector2) -> void:
	var e := InputEventMouseMotion.new()
	e.position = at
	e.button_mask = MOUSE_BUTTON_MASK_LEFT if _down else 0
	root.push_input(e, true)
	await process_frame


var _down := false
func button(at: Vector2, down: bool) -> void:
	_down = down
	var e := InputEventMouseButton.new()
	e.button_index = MOUSE_BUTTON_LEFT
	e.position = at
	e.pressed = down
	e.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
	root.push_input(e, true)
	await process_frame


func click(c: Control) -> void:
	await click_at(c.get_global_rect().get_center())


func click_at(at: Vector2) -> void:
	heard.clear()
	await move(at)
	await button(at, true)
	await button(at, false)


func got(entry: Array) -> bool:
	return entry in heard


func redraw() -> void:
	hud.show_state(States.view(s, {"selected": sel}))


func _run() -> void:
	root.size = Vector2i(1440, 900)
	var cam: Camera3D = load("res://tests/tools/studio.gd").game_camera()
	root.add_child(cam)
	hud = load("res://view/hud/hud.gd").new()
	root.add_child(hud)
	hud.setup(cam)
	for one in ["card_pressed", "card_hovered", "card_left", "island_hovered", "island_left", "island_pressed",
			"shape_hovered", "shape_left", "shape_pressed"]:
		hud.connect(one, func(k): heard.append([one, k]))
	hud.commit_pressed.connect(func(): heard.append(["commit_pressed"]))
	hud.menu.connect(func(a, v): heard.append(["menu", a, v]))
	# The smallest table that could sit behind the interface.
	hud.card_pressed.connect(func(k): sel = -1 if sel == k else k; redraw())
	s = States.opening()
	redraw()
	await process_frame
	await process_frame

	# Resting controls.
	for j in 4:
		await click(hud.card_buttons[j])
		check(got(["card_hovered", j]) and got(["card_pressed", j]) and sel == j, "card %d" % j)
	await click(hud.card_buttons[3])
	check(sel == -1, "second click cancels")
	for i in 3:
		await click(hud.buttons[i])
		check(got(["island_hovered", i]) and got(["island_pressed", i]), "island %d" % i)
	check(got(["island_left", 1]), "island left")
	await click(hud.shapes[0])
	check(got(["shape_hovered", 0]) and got(["shape_pressed", 0]) and not got(["island_pressed", 0]), "shape")
	await click(hud.commit_button)
	check(got(["commit_pressed"]) and got(["shape_left", 0]), "commit")
	for id in ["log", "rules", "settings", "new"]:
		await click(hud.menu_buttons[id])
		check(got(["menu", id, null]), "menu " + id)
	await move(hud.menu_buttons.log.get_global_rect().get_center())
	check(hud._tip.visible, "tooltip shows")

	# A plate must not swallow a click meant for the island beneath it.
	await click_at(hud.plates[1][0].get_global_rect().get_center())
	check(got(["island_pressed", 0]), "click through crew plate")
	await click_at(hud.headers[0].get_global_rect().get_center())
	check(heard.is_empty() or not got(["island_pressed", 0]), "header is inert")

	# Open panels take everything beneath them. Closed ones take nothing.
	for id in ["rules", "log", "settings", "confirm", "result", "title"]:
		hud.open(id)
		check(hud.is_open(), id + " open")
		await process_frame
		for under in [hud.card_buttons[1], hud.buttons[2], hud.commit_button, hud.menu_buttons.log, hud.shapes[0]]:
			await click(under)
			for h in heard:
				# Losing the pointer to a panel is news worth having; anything else is a leak.
				check(h[0] == "menu" or h[0].ends_with("_left"), "%s leaks %s" % [id, h])
			hud.close()
			hud.open(id)
		hud.close()
		check(not hud.is_open(), id + " closed")
		# Straight after closing, while it still fades, the table must already answer.
		await click(hud.buttons[1])
		check(got(["island_pressed", 1]), "table answers after " + id)

	# Buttons inside panels.
	hud.open("title")
	await create_timer(0.3).timeout
	var t = hud._panels.title
	await click(t.primary)
	check(got(["menu", "play", null]), "title play")
	await click(t.level.keys[2])
	check(got(["menu", "level", "storm"]), "level storm")
	if t.packs[0].choices.size() > 1:
		await click(t.packs[0]._next)
		check(heard.any(func(h): return h[0] == "menu" and h[1] == "pack"), "pack step")
	hud.open("settings")
	await create_timer(0.3).timeout
	var p = hud._panels.settings
	await click(p.motion.keys[1])
	check(got(["menu", "motion", true]), "motion")
	await click(p.quality.keys[1])
	check(got(["menu", "quality", true]), "quality")
	await click_at(p.music.get_global_rect().position + Vector2(20, 22))
	check(got(["menu", "music", 0.0]), "music off")
	await click(p.sfx)
	check(heard.any(func(h): return h[0] == "menu" and h[1] == "sfx" and absf(h[2] - 0.5) < 0.03), "effects half")
	await click(p.primary)
	check(got(["menu", "close", null]) and hud.top_panel() == "title", "settings returns to title")
	hud.close()
	hud.open("result", {"winner": 1, "light": [4, 8], "rounds": 6})
	await create_timer(0.3).timeout
	var r = hud._panels.result
	for pair in [["Rematch", "play"], ["Watch replay", "replay"], ["Title", "title"]]:
		for c in r.page.get_children():
			if c is Button and c.row.plain() == pair[0]:
				await click(c)
				check(got(["menu", pair[1], null]), "result " + pair[1])
	hud.close()

	# Closing twice from one press must not take the title with it.
	hud.menu.connect(func(a, _v): if a == "close": hud.close(), CONNECT_REFERENCE_COUNTED)
	hud.open("title")
	hud.open("rules")
	await create_timer(0.3).timeout
	for c in hud._panels.rules.page.get_children():
		if c is Button:
			await click(c)
	check(hud.top_panel() == "title", "close closes one panel")
	hud.close()

	# The tutorial note leaves its target alive and never covers it.
	await create_timer(0.2).timeout
	for target in [hud.card_buttons[0], hud.card_buttons[3], hud.commit_button, hud.shapes[0], hud.menu_buttons.new,
			hud.headers[0], hud.headers[1], hud.headers[2], hud.plates[0][0], hud.plates[1][0], hud.buttons[0], hud.buttons[1], hud.buttons[2],
			hud.score, hud.status, hud.hand.cards[1]]:
		var aim: Rect2 = target.get_global_rect()
		hud.coach("The rival's Ember Ram strikes harder on dry ground. Flood an island far from it and watch its number fall.", aim, "Next")
		await process_frame
		var note: Rect2 = hud._coach.note.get_global_rect()
		check(not note.intersects(aim), "note covers target %s" % target.name)
		check(Rect2(0, 0, 1440, 900).encloses(note), "note leaves the screen %s %s" % [note, aim])
		var tip: Vector2 = hud._coach.arrow.position + hud._coach.arrow.dir * hud._coach.arrow.reach
		check(aim.grow(9).get_center().distance_to(tip) < aim.size.length() and not aim.has_point(tip), "pointer aims at the target")
	hud.coach("Pick up Cloudburst.", hud.card_buttons[0].get_global_rect(), "Next")
	sel = -1
	await click(hud.card_buttons[0])
	check(got(["card_pressed", 0]), "coach leaves its target clickable")
	for c in hud._coach.note.get_children():
		if c is Button:
			await click(c)
			check(got(["menu", "skip" if c.row.plain() == "Skip" else "next", null]), "coach button " + c.row.plain())
	hud.coach_off()

	# While something plays out, clicks reach the table so it can hurry.
	hud.show_state(States.view(s, {"busy": true}))
	for under in [hud.card_buttons[1], hud.buttons[2], hud.commit_button]:
		await click(under)
		check(heard.filter(func(h): return h[0].ends_with("_pressed")).is_empty(), "busy table ignores %s" % [heard])
	hud.coach("Which island is worth 2 light? Press it.", hud.headers_rect())
	await click(hud.buttons[1])
	check(got(["island_pressed", 1]), "a note can ask for an island while the table is busy")
	hud.coach_off()
	await click(hud.buttons[1])
	check(not got(["island_pressed", 1]), "and lets go of it again")
	hud.show_state(States.view(s))
	hud.coach("Press Crown to pour.", hud.buttons[1].get_global_rect())
	hud.show_state(States.view(s, {"busy": true}))
	check(not hud._coach.visible, "an instruction steps aside once the move begins")
	hud.coach("Which island is worth 2 light? Press it.", hud.headers_rect(), "")
	check(hud._coach.note.get_global_rect().position.y > 600.0, "a question about the board leaves the islands clear")
	hud.coach_off()
	hud.show_state(States.view(s, {"busy": true, "mode": "replay", "phase": "rival"}))
	await click(hud.commit_button)
	check(got(["menu", "skip", null]) and not got(["commit_pressed"]), "replay can be skipped")

	hud.show_state(States.view(s, {"phase": "over"}))
	await click(hud.commit_button)
	check(got(["menu", "play", null]), "play again after a result")
	hud.show_state(States.view(s, {"phase": "rival", "message": "Clash", "detail": "Both sides strike."}))
	check(hud.status.note.text == "" and hud.status.detail.text == "", "stale heading is dropped")
	redraw()

	# Escape on a panel over the title peels one layer.
	hud.open("title")
	hud.open("settings")
	for key in [KEY_ESCAPE]:
		var e := InputEventKey.new()
		e.keycode = key
		e.pressed = true
		root.push_input(e, true)
		await process_frame
	check(hud.top_panel() == "title", "escape returns to the title")
	hud.open("rules")
	hud.close(true)
	check(not hud.is_open(), "close all")
	await create_timer(0.2).timeout

	# Dragging a card onto an island is the same as pressing both.
	sel = -1
	redraw()
	await create_timer(0.3).timeout
	heard.clear()
	var from: Vector2 = hud.card_buttons[0].get_global_rect().get_center()
	await move(from)
	await button(from, true)
	await move(from + Vector2(0, -30))
	await move(Vector2(720, 380))
	check(sel == 0 and got(["island_hovered", 1]), "drag selects and previews")
	await button(Vector2(720, 380), false)
	check(got(["island_pressed", 1]) and heard.count(["card_pressed", 0]) == 1, "drop plays")
	sel = -1
	redraw()
	heard.clear()
	await move(from)
	await button(from, true)
	await move(from + Vector2(0, -30))
	await move(Vector2(60, 700))
	await button(Vector2(60, 700), false)
	check(sel == -1 and not heard.any(func(h): return h[0] == "island_pressed"), "drop on nothing cancels")

	# Hit areas.
	var small := []
	_sizes(hud, small)
	check(small.is_empty(), "controls under 40 px: %s" % [small])

	# Every card fits, in every slot, and nothing outlives its moment.
	var before := Performance.get_monitor(Performance.OBJECT_NODE_COUNT)
	for k in 12:
		hud.pop(k % 2, k % 3, "+1 strike", "up")
		hud.banner("Round %d" % k, "You lead", "you")
		hud.throw_card(k % 4, "rain", Vector2(700, 300))
		hud.rival_card(["shape", "swap", "beetle"][k % 3], Vector2(300 + k * 60, 300))
		redraw()
	hud.deal(4)
	await create_timer(2.6).timeout
	check(Performance.get_monitor(Performance.OBJECT_NODE_COUNT) <= before, "left over nodes %d > %d" % [Performance.get_monitor(Performance.OBJECT_NODE_COUNT), before])
	for on in [true, false]:
		hud.set_still(on)
		hud.throw_card(0, "rain", Vector2(700, 300))
		check(hud.rival_card("fox", Vector2(300, 300)) > 0.9, "reveal lasts long enough to read")
		hud.deal(4)
		hud.pop(0, 0, "+1 strike", "up")
		hud.banner("Round 2", "", "")
		await create_timer(2.0).timeout
	print("HUD INPUT ", done, " checks, ", bad, " failures")
	quit(int(bad > 0))


func _sizes(n: Node, out: Array) -> void:
	for c in n.get_children():
		if (c is BaseButton) and (c.size.x < 40 or c.size.y < 40):
			out.append([c.get_parent().name, c.size])
		_sizes(c, out)
