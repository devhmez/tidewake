extends SceneTree
## Online play without a window: what each player may know, what the referee accepts,
## and whole duels over real sockets on this machine, including dropped lines.
##   Godot --headless --path . --script tests/net.gd
const D = preload("res://game/duel.gd")
const Cards = preload("res://game/cards.gd")
const Match = preload("res://game/match.gd")
const Wire = preload("res://net/wire.gd")
const Seat = preload("res://net/seat.gd")
const Referee = preload("res://net/referee.gd")
const Server = preload("res://net/server.gd")
const Client = preload("res://net/client.gd")

var checks := 0
var failures := 0
var rng := RandomNumberGenerator.new()


func _initialize() -> void:
	rng.seed = 20
	_run.call_deferred()


func check(good: bool, note: String) -> void:
	checks += 1
	if not good:
		failures += 1
		if failures < 30:
			printerr("Failed: ", note)


func _run() -> void:
	Engine.max_fps = 0
	_words()
	_mirror()
	_referee()
	_cheats()
	await _sockets()
	print("%d checks, %d failures" % [checks, failures])
	quit(int(failures > 0))


# --- small pieces -------------------------------------------------------------

func _words() -> void:
	for ip in ["192.168.1.12", "10.0.0.1", "172.16.254.3", "255.255.255.255", "0.0.0.0", "100.101.2.3"]:
		var code := Wire.near_code(ip)
		check(code.length() == Wire.NEAR_CODE_SIZE and Wire.near_address(code) == ip, "address survives as a code: " + ip)
	for bad in ["", "1.2.3", "1.2.3.4.5", "a.b.c.d", "300.1.1.1", "-1.2.3.4"]:
		check(Wire.near_code(bad) == "", "no code for " + bad)
	check(Wire.near_address("2222222") == "", "a code past the last address is refused")
	check(Wire.near_address("ABC") == "", "a short code is not an address")
	check(Wire.clean_code(" ab-c d\n2!") == "ABCD2", "codes are cleaned")
	check(Wire.clean_name("  Sam\n\t ") == "Sam" and Wire.clean_name("") == "Friend", "names are cleaned")
	check(Wire.clean_name("x".repeat(99)).length() == Wire.NAME_SIZE, "names are short")
	check(Wire.clean_name("a\u202eb") == "ab", "names cannot reverse the line")
	check(Wire.url("192.168.1.5") == "ws://192.168.1.5:8787", "bare address")
	check(Wire.url("localhost:99") == "ws://localhost:99", "host and port")
	check(Wire.url("play.example.com") == "wss://play.example.com", "a public host is encrypted")
	check(Wire.url("https://play.example.com/") == "wss://play.example.com", "a pasted web address")
	for junk in ["", "[]", "12", "{", "null", "\"x\""]:
		check(Wire.unpack(junk) == {}, "junk is nothing: " + junk)
	var m: Dictionary = Wire.unpack("{\"a\":3,\"b\":[1,2.5],\"c\":{\"d\":-1}}")
	check(m.a is int and m.b[0] is int and m.b[1] is float and m.c.d is int, "whole numbers come back whole")
	var seen := {}
	for k in 400:
		seen[Wire.random_code()] = true
	check(seen.size() > 395, "codes do not repeat")


## Playing on the flipped table must equal flipping the played table, move by move.
func _mirror() -> void:
	for game in 60:
		var m = Match.new(rng.randi(), _packs())
		for step in 200:
			if m.state.winner != D.LIVE:
				break
			var other: Dictionary = Seat.state(m.state, 1, true)
			var a := []
			var b := []
			match m.state.side:
				2:
					D.clash(m.state, a)
					D.clash(other, b)
				3:
					# Who leads a round belongs to the seat, so only the referee can say it.
					D.next_round(m.state)
					other = Seat.state(m.state, 1, true)
				var side:
					var move := _any(m.state, side)
					if move.is_empty():
						D.commit(m.state, side, a)
						D.commit(other, 1 - side, b)
					else:
						D.play(m.state, side, move[0], move[1], a)
						D.play(other, 1 - side, move[0], move[1], b)
			check(Seat.state(m.state, 1, true) == other, "the flipped state agrees")
			check(_sorted(Seat.events(a, 1, true)) == _sorted(b), "the flipped events agree: %s / %s" % [Seat.events(a, 1, true), b])
			check(Seat.state(m.state, 0, true) == Seat.state(Seat.state(m.state, 1, true), 1, true), "flipping twice changes nothing")


## Both sides of one moment may be listed in either order.
func _sorted(list: Array) -> Array:
	var out := list.map(func(e): return JSON.stringify(e))
	out.sort()
	return out


func _packs() -> Array:
	var ids: Array = Cards.PACKS.keys()
	return [ids[rng.randi() % ids.size()], ids[rng.randi() % ids.size()]]


func _any(s: Dictionary, p: int) -> Array:
	var list := []
	for slot in range(-1, s.hands[p].size()):
		for i in 3:
			if D.legal(s, p, slot, i):
				list.append([slot, i])
	return [] if list.is_empty() or rng.randf() < 0.22 else list[rng.randi() % list.size()]


# --- the referee --------------------------------------------------------------

func _referee() -> void:
	for game in 40:
		var r := Referee.new("ABCDEF")
		r.sit("Ann", _packs()[0], 0.0)
		var letters: Array = r.sit("Bo", _packs()[1], 0.0)
		var view := [{}, {}]
		for round_two in 2:
			var guard := 0
			while true:
				guard += 1
				for l in letters:
					_no_leaks(r, l[0], l[1])
					if l[1].has("view"):
						view[l[0]] = l[1].view
				if r.phase != "playing" or guard > 400:
					break
				var p: int = 0 if view[0].side == 0 else 1
				check(view[p].side == 0 and view[1 - p].side == 1, "exactly one player is asked to move")
				var move := _any(view[p], 0)
				var m := {"t": "act", "n": r.count, "commit": true} if move.is_empty() \
						else {"t": "act", "n": r.count, "slot": move[0], "island": move[1]}
				letters = r.act(p, m, 0.0)
				check(letters.all(func(l): return l[1].t != "no"), "a legal move is accepted")
			check(r.phase == "over", "the duel ends")
			var rec: Dictionary = letters[-1][1].record
			var back = Match.replay(Wire.unpack(Wire.pack(rec)))
			check(back != null and back.state == r.duel.state, "the record rebuilds the duel after a trip through JSON")
			check(view[0].winner == Seat.who(view[1].winner, 1), "both agree who won")
			check(r.again(0, 0.0).size() == 1 and r.phase == "over", "one vote is not a rematch")
			letters = r.again(1, 0.0)
			check(r.phase == "playing" and r.flip == 1 - round_two, "the first seat swaps in a rematch")


func _no_leaks(r, player: int, m: Dictionary) -> void:
	var seat: int = r.seat_of(player)
	if m.has("view"):
		check(m.view.hands[1].all(func(c): return c == ""), "the other hand is unreadable")
	if m.has("view") and m.n == r.count:
		check(m.view.hands[0] == r.duel.state.hands[seat], "you see your own hand")
		check(m.view.hands[1].size() == r.duel.state.hands[1 - seat].size(),
				"the other hand is only a number")
		check(m.view.decks[0].all(func(c): return c == "") and m.view.decks[1].all(func(c): return c == ""), "no deck is readable")
	if r.phase == "playing":
		check(not m.has("record") and not JSON.stringify(m).contains(str(r.duel.seed_value)), "the seed stays secret")
	for e in m.get("events", []):
		check(e.kind != "play" or e.side == 0 or e.slot == 0, "the place in the other hand stays secret")
		check(e.kind != "draw" or not e.has("card"), "a draw is only a number")


func _cheats() -> void:
	var r := Referee.new("ABCDEF")
	check(r.act(0, {"n": 0, "commit": true}, 0.0)[0][1].t == "no", "nobody plays alone")
	r.sit("Ann", "keeper", 0.0)
	r.sit("Bo", "nonsense", 0.0)
	check(r.players[1].pack == "keeper", "an unknown pack falls back")
	check(r.sit("Cy", "keeper", 0.0).is_empty() and r.players.size() == 2, "no third chair")
	var before: Dictionary = r.duel.state.duplicate(true)
	for bad in [
		{}, {"n": 0}, {"n": 0, "slot": 0}, {"n": 0, "slot": "0", "island": 1}, {"n": 0, "slot": 0, "island": 9},
		{"n": 0, "slot": 99, "island": 0}, {"n": 0, "slot": -5, "island": 0}, {"n": 0, "slot": 0, "island": -1},
		{"n": 7, "slot": 0, "island": 1}, {"n": "0", "commit": true}, {"n": 0, "commit": "yes"}, {"n": 0, "commit": 1},
		{"n": 0, "slot": [], "island": {}}, {"n": null, "commit": true}, {"n": 0, "slot": 0.5, "island": 1},
	]:
		var answer: Array = r.act(0, bad, 0.0)
		check(answer.size() == 1 and answer[0][0] == 0 and answer[0][1].t == "no", "refused: " + str(bad))
	check(r.act(1, {"n": 0, "commit": true}, 0.0)[0][1].t == "no", "nobody commits for the other")
	check(r.act(1, {"n": 0, "slot": 0, "island": 1}, 0.0)[0][1].t == "no", "nobody plays out of turn")
	check(r.duel.state == before and r.count == 0, "refusals change nothing")
	check(r.emote(0, "dance", 5.0).is_empty() and r.emote(0, {}, 5.0).is_empty(), "only known gestures")
	check(r.emote(0, "laugh", 5.0) == [[1, {"t": "emote", "id": "laugh"}]] and r.emote(0, "laugh", 5.5).is_empty(), "gestures are rationed")
	check(r.holder(r.players[1].token) == 1 and r.holder("") == -1 and r.holder(null) == -1 and r.holder("x".repeat(32)) == -1, "tokens")
	check(r.drop(1, 10.0)[0][1].t == "away" and r.tick(100.0).is_empty(), "a dropped player gets time")
	check(r.resume(1, 110.0)[0][1].resumed and r.tick(400.0).is_empty(), "and may come back")
	r.drop(0, 420.0)
	r.drop(1, 430.0)
	check(r.resume(1, 530.0)[0][1].seconds == 10, "the time an absent friend has left is told truly")
	check(r.resume(0, 531.0)[0][1].here, "and both are back")
	r.drop(1, 500.0)
	check(r.tick(500.0 + Referee.GRACE + 1.0) == [[0, {"t": "left", "live": true}]] and r.phase == "closed", "but not forever")
	var idle := Referee.new("ABCDEF")
	idle.sit("Ann", "keeper", 0.0)
	idle.sit("Bo", "keeper", 0.0)
	check(idle.tick(Referee.STALE + 1.0)[1][1].get("final", false), "a table cleared for silence says so, and that is final")


# --- real sockets -------------------------------------------------------------

class Bot:
	extends RefCounted
	const Any = preload("res://game/duel.gd")
	var line = Client.new()
	var test
	var view := {}
	var n := 0
	var over := 0
	var log: Array = []
	var state := ""
	var why := ""
	var playing := true
	var asked := -1
	var winner := -1

	func _init(p_test) -> void:
		test = p_test
		test.root.add_child(line)
		line.heard.connect(_hear)
		line.line.connect(func(s, w): state = s; why = w)

	func _hear(m: Dictionary) -> void:
		log.append(m.t)
		if m.t == "no" or m.t == "error":
			why = m.why
		if m.has("view"):
			view = m.view
			n = m.n
			if m.t == "deal":
				asked = -1
		if m.t == "over":
			over += 1
			winner = view.winner

	func move() -> void:
		if not playing or view.is_empty() or view.side != 0 or view.winner != Any.LIVE or asked == n or not line.is_live():
			return
		asked = n
		var m: Array = test._any(view, 0)
		line.send({"t": "act", "n": n, "commit": true} if m.is_empty() else {"t": "act", "n": n, "slot": m[0], "island": m[1]})

	func done() -> void:
		line.close()
		line.queue_free()


func _until(good: Callable, bots := [], seconds := 12.0) -> bool:
	var end := Time.get_ticks_msec() + seconds * 1000.0
	while not good.call():
		if Time.get_ticks_msec() > end:
			return false
		for b in bots:
			b.move()
		await process_frame
	return true


func _sockets() -> void:
	var server = Server.new()
	server.quiet = true
	root.add_child(server)
	check(server.start(0, "127.0.0.1") == OK, "the server starts")
	var at := "127.0.0.1:%d" % server.port()

	var a := Bot.new(self)
	var b := Bot.new(self)
	a.line.open(at, "Ann", "keeper")
	check(await _until(func(): return a.line.code != ""), "a table opens")
	b.line.join(at, "QQQQQQ" if a.line.code != "QQQQQQ" else "PPPPPP", "Bo", "keeper")
	check(await _until(func(): return b.why != "") and b.state == "open", "a wrong code is explained")
	b.line.send({"t": "join", "v": Wire.PROTOCOL, "rules": Wire.digest(), "code": a.line.code.to_lower(), "name": "Bo", "pack": "keeper"})
	check(await _until(func(): return not a.view.is_empty() and not b.view.is_empty()), "both are dealt in")
	check(await _until(func(): return a.over == 1 and b.over == 1, [a, b]), "a whole duel is played")
	check(a.winner == Seat.who(b.winner, 1), "both screens name the same winner")
	check(not a.log.has("no") and not b.log.has("no"), "no honest move was refused")

	# Rematch, with one line cut three times on the way.
	a.line.send({"t": "again"})
	b.line.send({"t": "again"})
	check(await _until(func(): return a.view.winner == D.LIVE and b.view.winner == D.LIVE), "a rematch starts")
	for cut in 3:
		var had: int = b.n
		check(await _until(func(): return b.n > had + 2 or b.over == 2, [a, b]), "play goes on")
		b.log.clear()
		b.line._ws.close(-1)
		b.line._gone(Client._now())
		check(b.state == "lost", "the line is lost")
		check(await _until(func(): return b.log.has("deal")), "and found again")
		check(b.n == a.n or await _until(func(): return b.n == a.n), "at the same move")
	check(await _until(func(): return a.over == 2 and b.over == 2, [a, b]), "the cut duel still finishes")
	check(a.log.has("away") and a.log.has("back"), "the other player was told")
	check(a.winner == Seat.who(b.winner, 1), "and both agree on it")

	# Leaving, then strangers.
	b.line.close()
	check(await _until(func(): return a.log.has("left")), "leaving is announced")
	check(server.tables.is_empty(), "the table is cleared")
	var c := Bot.new(self)
	c.line.open(at, "Cy", "keeper")
	await _until(func(): return c.line.code != "")
	var d := Bot.new(self)
	d.line._start(at, {"t": "resume", "code": c.line.code, "token": "0".repeat(32)})
	check(await _until(func(): return d.state == "closed") and d.why == "That duel is over.", "a guessed token opens nothing")
	d.line._start(at, {"t": "join", "code": "AAAAAA"})
	for k in 6:
		await _until(func(): return d.state == "open")
		d.line.send({"t": "join", "v": Wire.PROTOCOL, "rules": Wire.digest(), "code": "AAAAAA"})
	check(await _until(func(): return d.state == "closed") and d.why == "Too many wrong codes.", "guessing codes is stopped")
	await _raw(at, [Wire.pack({"t": "open", "v": 0, "rules": "x"})], "different versions")
	await _raw(at, ["not json"], "different versions")
	await _raw(at, [Wire.pack({"t": "open", "v": "x", "rules": 5})], "different versions")
	await _raw(at, [Wire.pack({"t": "open", "v": Wire.PROTOCOL, "rules": Wire.digest()}), "{\"t\":\"junk\"}"], "Too much noise")
	await _raw(at, ["x".repeat(Wire.MAX_FRAME + 10)], "Too much noise")
	var flood := []
	flood.resize(80)
	flood.fill(Wire.pack({"t": "open", "v": Wire.PROTOCOL, "rules": Wire.digest()}))
	await _raw(at, flood, "Too much noise")
	check(server.tables.has(c.line.code), "none of that touched the other table")
	# Tables opened and abandoned never shut anyone out.
	for k in Server.MAX_TABLES + 3:
		var empty = Referee.new("X%05d" % k)
		empty.sit("Nobody", "keeper", 0.0)
		empty.drop(0, Client._now())
		if server.tables.size() < Server.MAX_TABLES:
			server.tables[empty.code] = empty
	var e := Bot.new(self)
	e.line.open(at, "Eve", "keeper")
	check(await _until(func(): return e.line.code != ""), "a full server makes room")
	check(server.tables.has(c.line.code) and server.tables.size() == Server.MAX_TABLES, "at the cost of an abandoned table")
	e.done()
	for code in server.tables.keys():
		if code.begins_with("X"):
			server.tables.erase(code)
	d.line.open("127.0.0.1:1", "Di", "keeper")
	check(await _until(func(): return d.state == "closed", [], 10.0) and d.why == "Nobody answered there.", "a dead address is explained")
	for x in [a, b, c, d]:
		x.done()
	await _until(func(): return server.tables.is_empty())
	check(server.tables.is_empty(), "no table is left behind")
	server.queue_free()
	await process_frame


func _raw(at: String, frames: Array, expect: String) -> void:
	var ws := WebSocketPeer.new()
	ws.connect_to_url("ws://" + at)
	var heard := [""]
	var sent := [false]
	var good := await _until(func():
		ws.poll()
		if ws.get_ready_state() == WebSocketPeer.STATE_OPEN and not sent[0]:
			sent[0] = true
			for f in frames:
				ws.send_text(f)
		while ws.get_available_packet_count() > 0:
			heard[0] += ws.get_packet().get_string_from_utf8()
		return sent[0] and ws.get_ready_state() == WebSocketPeer.STATE_CLOSED)
	check(good and heard[0].contains(expect), "a stranger is turned away: %s (%s)" % [expect, heard[0].left(160)])
