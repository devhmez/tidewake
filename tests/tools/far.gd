extends "res://tests/online.gd"
## Two complete tables against each other through a server that is really running somewhere:
##   Godot --headless --path . --fixed-fps 60 --script tests/tools/far.gd -- play.example.com
var _waits: Array[float] = []


func duel(a, b) -> void:
	var cuts := 0
	for step in 400:
		check(await until(func(): return quiet(a, b)), "both tables settle")
		check(public(a.stage.shown) == flipped(b.stage.shown), "the two tables mirror each other")
		if a.s.winner != D.LIVE:
			break
		if step in [6, 13]:
			var gone = a if cuts == 0 else b
			var other = b if cuts == 0 else a
			cuts += 1
			cut(gone)
			check(await until(func(): return other.hud._notice.visible), "the other side is told about the dropped line")
			check(await until(func(): return gone.online.can_send() and other.online.can_send() and quiet(a, b)), "the dropped line comes back")
			check(public(a.stage.shown) == flipped(b.stage.shown), "to the same table")
		var t = a if a.can_act() else b
		var n: int = t.online._n
		var asked := Time.get_ticks_usec()
		move(t)
		check(await until(func(): return t.online._n > n), "the server answers")
		_waits.append((Time.get_ticks_usec() - asked) / 1000.0)
	check(cuts == 2, "both lines were cut once")
	check(a.s.winner != D.LIVE and a.s.winner == Seat.who(b.s.winner, 1), "one duel, one winner")
	check(await until(func(): return a.hud.top_panel() == "result" and b.hud.top_panel() == "result"), "both see the result")


func _run() -> void:
	Engine.max_fps = 0
	var at: String = OS.get_cmdline_user_args()[0]
	var a = make("Ann", at)
	var b = make("Bo", at)
	await process_frame
	a._on_menu("friend")
	a._on_menu("online_open", "far")
	check(await until(func(): return a.online.state == "waiting"), "a code appears: " + a.hud._panels.online._note.text)
	if a.online.state != "waiting":
		_end()
		return
	b._on_menu("friend")
	b._on_menu("online_join", "ZZZZZZ")
	check(await until(func(): return b.online.state == "off"), "a wrong code comes back")
	b._on_menu("online_join", a.online.line.code)
	check(await until(func(): return a.mode == "online" and b.mode == "online" and quiet(a, b) and (a.can_act() or b.can_act())), "the duel begins")
	check(a.hud.rival_name == "Bo" and b.hud.rival_name == "Ann", "names are exchanged")
	await duel(a, b)
	print("%d to %d after %d rounds" % [a.s.light[0], a.s.light[1], a.s.round])
	a._on_menu("play")
	b._on_menu("play")
	check(await until(func(): return a.s.winner == D.LIVE and b.s.winner == D.LIVE and quiet(a, b)), "both vote, and a second duel begins")
	b._on_menu("new")
	b._on_menu("restart_yes")
	check(await until(func(): return a.hud.top_panel() == "result" and a.online.gone), "leaving is noticed")
	_waits.sort()
	print("Answers from the server: half within %d ms, slowest %d ms, %d moves" % [_waits[_waits.size() / 2], _waits[-1], _waits.size()])
	_end()


func _end() -> void:
	print("Far tables: %d checks, %d failures" % [checks, failures])
	quit(int(failures > 0))
