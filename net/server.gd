extends Node
## Accepts tables over WebSocket. Runs headless on a machine of its own, or inside
## the game when a player hosts for a friend on the same network.
const Wire = preload("res://net/wire.gd")
const Referee = preload("res://net/referee.gd")

const MAX_PEERS := 400
const MAX_TABLES := 200
## Seconds a new connection has to say something sensible.
const PATIENCE := 8.0
const RATE := 12.0
const BURST := 30.0

## When set, this server has a single table with this code.
var only_code := ""
var quiet := false
var tables := {}
var _tcp := TCPServer.new()
var _peers := {}
var _next := 1
var _digest := Wire.digest()
var _sweep := 0.0
## Refused connections still waiting to be hung up: [socket, since].
var _closing: Array = []


func start(port := Wire.PORT, address := "*") -> Error:
	var e := _tcp.listen(port, address)
	_say("listening on %s:%d" % [address, port] if e == OK else "cannot listen on port %d (%s)" % [port, error_string(e)])
	return e


func port() -> int:
	return _tcp.get_local_port()


func stop() -> void:
	for id in _peers:
		_peers[id].ws.close(Wire.STOPPED, "table gone")
	_peers.clear()
	tables.clear()
	_tcp.stop()


func _exit_tree() -> void:
	stop()


func _say(text: String) -> void:
	if not quiet:
		print("%s  %s" % [Time.get_datetime_string_from_system(true), text])


static func _now() -> float:
	return Time.get_ticks_msec() / 1000.0


func _process(_delta: float) -> void:
	if not _tcp.is_listening():
		return
	var now := _now()
	while _tcp.is_connection_available():
		var stream := _tcp.take_connection()
		if _peers.size() >= MAX_PEERS:
			stream.disconnect_from_host()
			continue
		stream.set_no_delay(true)
		var ws := WebSocketPeer.new()
		ws.inbound_buffer_size = Wire.MAX_FRAME * 8
		ws.max_queued_packets = 64
		ws.heartbeat_interval = 10.0
		if ws.accept_stream(stream) == OK:
			_peers[_next] = {"ws": ws, "born": now, "table": null, "player": -1, "budget": BURST, "seen": now, "misses": 0}
			_next += 1
	for id in _peers.keys():
		if _peers.has(id):
			_serve(id, now)
	_hang_up(now)
	if now - _sweep > 1.0:
		_sweep = now
		for code in tables.keys():
			_deliver(tables[code], tables[code].tick(now))
			_retire(code)


func _serve(id: int, now: float) -> void:
	var p: Dictionary = _peers[id]
	p.ws.poll()
	match p.ws.get_ready_state():
		WebSocketPeer.STATE_CONNECTING:
			if now - p.born > PATIENCE:
				_forget(id, now)
		WebSocketPeer.STATE_OPEN:
			p.budget = minf(BURST, p.budget + (now - p.seen) * RATE)
			p.seen = now
			while _peers.has(id) and p.ws.get_available_packet_count() > 0:
				var raw: PackedByteArray = p.ws.get_packet()
				p.budget -= 1.0
				if p.budget < 0.0 or raw.size() > Wire.MAX_FRAME or not p.ws.was_string_packet():
					_kick(id, "Too much noise on the line.", now)
					return
				_hear(id, Wire.unpack(raw.get_string_from_utf8()), now)
			if _peers.has(id) and p.table == null and now - p.born > PATIENCE:
				_kick(id, "Nobody sat down.", now)
		WebSocketPeer.STATE_CLOSED:
			if p.table != null and p.ws.get_close_code() == Wire.BYE:
				_rise(id)
			_forget(id, now)


## The player got up from the table on purpose.
func _rise(id: int) -> void:
	var p: Dictionary = _peers[id]
	_deliver(p.table, p.table.leave(p.player))
	_retire(p.table.code)


func _hear(id: int, m: Dictionary, now: float) -> void:
	var p: Dictionary = _peers[id]
	var kind = m.get("t")
	if p.table == null:
		if not m.get("v") is int or m.v != Wire.PROTOCOL or not m.get("rules") is String or m.rules != _digest:
			_kick(id, "Your two games are different versions. Update both and try again.", now, "version")
			return
		match kind:
			"open":
				_open(id, m, now)
			"join":
				_join(id, m, now)
			"resume":
				_resume(id, m, now)
			_:
				_kick(id, "That is not how a duel starts.", now)
		return
	var table = p.table
	match kind:
		"act":
			_deliver(table, table.act(p.player, m, now))
		"emote":
			_deliver(table, table.emote(p.player, m.get("id"), now))
		"again":
			_deliver(table, table.again(p.player, now))
		_:
			_kick(id, "Too much noise on the line.", now)


func _open(id: int, m: Dictionary, now: float) -> void:
	var code := only_code
	if code != "" and tables.has(code):
		_kick(id, "This table is taken.", now)
		return
	if tables.size() >= MAX_TABLES:
		_make_room()
	if tables.size() >= MAX_TABLES:
		_kick(id, "Every table is taken right now. Try again in a few minutes.", now)
		return
	while code == "" or (only_code == "" and tables.has(code)):
		code = Wire.random_code()
	tables[code] = Referee.new(code)
	_seat(id, tables[code], 0)
	_say("table opened, %d in use" % tables.size())
	_deliver(tables[code], tables[code].sit(m.get("name"), m.get("pack"), now))


## A table nobody has joined and whose opener is away is the first to go.
func _make_room() -> void:
	for old in tables.keys():
		if tables[old].phase == "waiting" and not tables[old].players[0].here:
			tables[old].leave(0)
			_retire(old)
			return


func _join(id: int, m: Dictionary, now: float) -> void:
	var code := Wire.clean_code(str(m.get("code", "")).left(16))
	var table = tables.get(code)
	if table == null or table.phase != "waiting" or table.players.size() != 1:
		# A wrong letter deserves another try. A machine guessing codes does not.
		_peers[id].misses += 1
		if _peers[id].misses >= 5:
			_kick(id, "Too many wrong codes.", now)
		else:
			_send(id, {"t": "error", "code": "code", "why": "No open table has that code."})
			_peers[id].born = now
		return
	_seat(id, table, 1)
	_deliver(table, table.sit(m.get("name"), m.get("pack"), now))


func _resume(id: int, m: Dictionary, now: float) -> void:
	var table = tables.get(Wire.clean_code(str(m.get("code", "")).left(16)))
	var player: int = -1 if table == null or table.phase == "closed" else table.holder(m.get("token"))
	if player < 0:
		_kick(id, "That duel is over.", now, "gone")
		return
	# The old line may not have noticed yet that it is dead.
	for other in _peers.keys():
		if _peers[other].table == table and _peers[other].player == player:
			_peers[other].table = null
			_peers[other].ws.close(4000, "resumed elsewhere")
			_peers.erase(other)
	_seat(id, table, player)
	_deliver(table, table.resume(player, now))


func _seat(id: int, table, player: int) -> void:
	_peers[id].table = table
	_peers[id].player = player


func _deliver(table, letters: Array) -> void:
	for letter in letters:
		for id in _peers.keys():
			if _peers[id].table == table and _peers[id].player == letter[0]:
				_send(id, letter[1])


func _send(id: int, m: Dictionary) -> void:
	if _peers[id].ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
		_peers[id].ws.send_text(Wire.pack(m))


func _kick(id: int, why: String, now: float, code := "") -> void:
	_send(id, {"t": "error", "code": code, "why": why, "final": true})
	_closing.append([_peers[id].ws, now])
	if _peers[id].table != null:
		_rise(id)
	_forget(id, now)


## Hangs up a moment after the last words, because a closed socket forgets what it heard.
func _hang_up(now: float) -> void:
	for pair in _closing.duplicate():
		pair[0].poll()
		var state: int = pair[0].get_ready_state()
		if state == WebSocketPeer.STATE_OPEN and now - pair[1] > 0.4:
			pair[0].close(Wire.REFUSED, "refused")
		elif state == WebSocketPeer.STATE_CLOSED or now - pair[1] > 3.0:
			_closing.erase(pair)


func _forget(id: int, now: float) -> void:
	var p: Dictionary = _peers[id]
	_peers.erase(id)
	if p.table != null and p.table.phase != "closed":
		_deliver(p.table, p.table.drop(p.player, now))


func _retire(code: String) -> void:
	if tables.has(code) and tables[code].phase == "closed":
		for id in _peers:
			if _peers[id].table == tables[code]:
				_peers[id].table = null
				_peers[id].born = _now()
		tables.erase(code)
		_say("table closed, %d in use" % tables.size())
