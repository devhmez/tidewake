extends SceneTree
## Two complete tables in one process, playing each other through a real server.
## What each player sees must stay the exact mirror of what the other sees.
##   Godot --headless --path . --fixed-fps 60 --script tests/online.gd
const D = preload("res://game/duel.gd")
const Seat = preload("res://net/seat.gd")
const Server = preload("res://net/server.gd")
const Wire = preload("res://net/wire.gd")
var checks := 0
var failures := 0
var rng := RandomNumberGenerator.new()


func _initialize() -> void:
	rng.seed = 5
	_run.call_deferred()


func check(good: bool, note: String) -> void:
	checks += 1
	if not good:
		failures += 1
		if failures < 25:
			printerr("Failed: ", note)


func until(good: Callable, seconds := 15.0) -> bool:
	var end := Time.get_ticks_msec() + seconds * 1000.0
	while not good.call():
		if Time.get_ticks_msec() > end:
			return false
		await process_frame
	return true


func make(who: String, at: String):
	var t = load("res://table.tscn").instantiate()
	t.persist = false
	t.set_instant(true)
	root.add_child(t)
	t.settings.name = who
	t.settings.server = at
	return t


## Only what both can see, from one side.
func public(s: Dictionary) -> Dictionary:
	var out := s.duplicate(true)
	out.hands = [s.hands[0].size(), s.hands[1].size()]
	return out


func flipped(s: Dictionary) -> Dictionary:
	return public(Seat.state(s, 1, true))


func quiet(a, b) -> bool:
	return not a.online._working and not b.online._working and a.online._inbox.is_empty() and b.online._inbox.is_empty() \
			and a.online._n == b.online._n


## One decision by whoever may act, through the same calls the mouse makes.
func move(t) -> void:
	var list := []
	for slot in range(-1, t.s.hands[0].size()):
		for i in 3:
			if D.legal(t.s, 0, slot, i):
				list.append([slot, i])
	if list.is_empty() or rng.randf() < 0.25:
		t.commit_turn()
		return
	var m: Array = list[rng.randi() % list.size()]
	if m[0] < 0:
		t.shape(m[1])
	else:
		t.select_card(m[0])
		t.press_island(m[1])


func press(t, code: Key) -> void:
	var e := InputEventKey.new()
	e.keycode = code
	e.pressed = true
	t.hud._unhandled_key_input(e)
	t._unhandled_key_input(e)


## The line goes dead without a goodbye.
func cut(t) -> void:
	t.online.line._ws.close(-1)
	t.online.line._gone(t.online.line._now())


func duel(a, b) -> void:
	for step in 400:
		check(await until(func(): return quiet(a, b)), "both tables settle")
		check(public(a.stage.shown) == flipped(b.stage.shown), "the two tables mirror each other")
		if a.s.winner != D.LIVE:
			break
		check(int(a.can_act()) + int(b.can_act()) == 1, "exactly one of them may act")
		var t = a if a.can_act() else b
		var n: int = t.online._n
		move(t)
		check(not t.can_act(), "no second move before the referee answers")
		check(await until(func(): return t.online._n > n), "the referee answers")
	check(a.s.winner != D.LIVE and a.s.winner == Seat.who(b.s.winner, 1), "one duel, one winner")
	check(await until(func(): return a.hud.top_panel() == "result" and b.hud.top_panel() == "result"), "both see the result")


func _run() -> void:
	Engine.max_fps = 0
	var server = Server.new()
	server.quiet = true
	root.add_child(server)
	server.start(0, "127.0.0.1")
	var at := "127.0.0.1:%d" % server.port()
	var a = make("Ann", at)
	var b = make("Bo", at)
	await process_frame
	a._on_menu("friend")
	check(a.hud.top_panel() == "online", "the panel opens")
	a._on_menu("online_open", "far")
	check(await until(func(): return a.online.state == "waiting"), "a code appears")
	check(a.hud._panels.online._shown == a.online.line.code and a.online.line.code.length() == Wire.CODE_SIZE, "the code is on screen")
	for code in [KEY_H, KEY_L, KEY_ENTER]:
		press(a, code)
	check(a.online.state == "waiting" and server.tables.size() == 1, "no stray key closes a waiting table")
	b._on_menu("friend")
	b._on_menu("online_join", "ZZZZZZ")
	check(await until(func(): return b.online.state == "off"), "a wrong code comes back")
	check(b.hud._panels.online._note.text == "No open table has that code.", "and says why")
	b._on_menu("online_join", a.online.line.code)
	check(await until(func(): return a.mode == "online" and b.mode == "online" and quiet(a, b) and (a.can_act() or b.can_act())), "the duel begins")
	check(a.hud.rival_name == "Bo" and b.hud.rival_name == "Ann", "names are exchanged")
	check(not a.hud.is_open() and not b.hud.is_open(), "nothing covers the table")
	await duel(a, b)
	check(a.history.any(func(l): return l.contains("|Rival|")) and not a.history.any(func(l): return l.contains("|Bo|")), "the log keeps its two sides")

	# A vote survives a dropped line on either end.
	cut(b)
	a._on_menu("play")
	check(await until(func(): return b.online.line.is_live() and b.online.wants_more), "the wish for a rematch arrives")
	cut(a)
	check(await until(func(): return a.online.line.is_live() and quiet(a, b)), "the first line returns")
	await until(func(): return a.online.asked())
	check(a.online.asked(), "and still waits for the answer")
	a.online_changed()
	check(a.hud._panels.result.primary.disabled and a.mode == "online", "one player waits")
	b._on_menu("play")
	check(await until(func(): return a.s.winner == D.LIVE and b.s.winner == D.LIVE and quiet(a, b)), "the rematch begins")
	# Cut a line in the middle.
	for k in 6:
		await until(func(): return quiet(a, b) and (a.can_act() or b.can_act()))
		move(a if a.can_act() else b)
	await until(func(): return quiet(a, b))
	cut(b)
	check(not b.can_act(), "no moves without a line")
	check(await until(func(): return a.hud._notice.visible), "the other player is told")
	check(await until(func(): return b.online.line.is_live() and quiet(a, b) and (a.can_act() or b.can_act())), "the line comes back")
	await duel(a, b)

	# Leave in the middle of a third duel.
	a._on_menu("play")
	b._on_menu("play")
	check(await until(func(): return a.s.winner == D.LIVE and b.s.winner == D.LIVE and quiet(a, b)), "a third duel begins")
	a._on_menu("new")
	check(a.hud.top_panel() == "confirm", "leaving asks first")
	a._on_menu("restart_yes")
	check(await until(func(): return b.hud.top_panel() == "result"), "the one who stays is told")
	check(a.mode == "title" and a.online.state == "off", "the one who left is at the title")
	b._on_menu("title")
	await process_frame
	check(server.tables.is_empty(), "the table is cleared")
	check(b.hud.rival_name == "Ann", "names last until the next duel")
	await b.new_duel(3)
	check(b.mode == "duel" and b.hud.rival_name == "Brannock" and b.can_act(), "a solo duel still works afterwards")

	# The same network, without a server.
	if Wire.own_address() != "":
		a.settings.server = ""
		b.settings.server = ""
		# The guest's table runs first in each frame, as good as on another computer.
		for how in ["leave", "quit"]:
			if how == "quit":
				b._on_menu("title")
				a._on_menu("title")
				await process_frame
			b._on_menu("online_open", "near")
			if not await until(func(): return b.online.state == "waiting", 5.0):
				print("Skipped the same-network table: ", b.hud._panels.online._note.text)
				break
			check(b.online.line.code.length() == Wire.NEAR_CODE_SIZE, "a longer code for the same network")
			a._on_menu("online_join", b.online.line.code)
			check(await until(func(): return a.mode == "online" and b.mode == "online" and quiet(a, b)), "a duel on the same network")
			if how == "leave":
				b.online.leave()
			else:
				b.online._host.stop()
			check(await until(func(): return a.online.gone and a.hud.top_panel() == "result", 4.0), "the guest learns at once: " + how)
			check(a.detail == "The light is yours.", "and wins the table: " + a.detail)
	a.queue_free()
	b.queue_free()
	server.queue_free()
	await process_frame
	await process_frame
	print("%d checks, %d failures" % [checks, failures])
	quit(int(failures > 0))
