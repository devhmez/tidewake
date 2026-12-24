extends RefCounted
## One table between two people. Holds the only real copy of the duel, applies the
## same rules as a solo game, and tells each player only what they may know.
## It knows nothing about sockets: every call returns [[player, message], ...] to deliver.
const D = preload("res://game/duel.gd")
const Cards = preload("res://game/cards.gd")
const Match = preload("res://game/match.gd")
const Wire = preload("res://net/wire.gd")
const Seat = preload("res://net/seat.gd")

const GRACE := Wire.GRACE
## A table where nothing happens for this long is cleared away.
const STALE := 1800.0
const EMOTE_GAP := 1.5

var code := ""
var phase := "waiting" # waiting, playing, over, closed
var duel
## Player 0 opened the table. Who sits in the first seat swaps with every rematch.
var players: Array[Dictionary] = []
var flip := 0
## Counts what has been sent about this duel, so a late click cannot hit a changed board.
var count := 0
var touched := 0.0


func _init(p_code := "") -> void:
	code = p_code


static func _token() -> String:
	return Crypto.new().generate_random_bytes(16).hex_encode()


func seat_of(player: int) -> int:
	return player ^ flip


func sit(p_name: Variant, pack: Variant, now: float) -> Array:
	if phase != "waiting" or players.size() >= 2:
		return []
	touched = now
	var me := players.size()
	players.append({"token": _token(), "name": Wire.clean_name(p_name), "here": true, "gone": 0.0,
		"pack": pack if pack is String and Cards.PACKS.has(pack) else "keeper", "again": false, "spoke": -10.0})
	var out := [[me, {"t": "seat", "code": code, "token": players[me].token}]]
	if players.size() == 2:
		out += _deal(now)
	return out


func _deal(now: float) -> Array:
	phase = "playing"
	count = 0
	for p in players:
		p.again = false
	var packs := ["", ""]
	for k in 2:
		packs[seat_of(k)] = players[k].pack
	duel = Match.new(Crypto.new().generate_random_bytes(8).decode_s64(0) & 0x7fffffffffffffff, packs)
	return [[0, _table(0, now)], [1, _table(1, now)]]


## Everything a player needs to draw the table from nothing.
func _table(player: int, now: float, resumed := false) -> Dictionary:
	var other: Dictionary = players[1 - player]
	var m := {"t": "deal", "n": count, "view": Seat.state(duel.state, seat_of(player)), "friend": other.name,
		"packs": [players[player].pack, other.pack], "resumed": resumed, "here": other.here}
	if not other.here:
		m.seconds = maxi(0, ceili(GRACE - (now - other.gone)))
	if phase == "over":
		m.record = _record(player)
		m.asked = players[player].again
		m.wants = other.again
	return m


## The seed and both decks are only revealed once nothing is left to hide.
func _record(player: int) -> Dictionary:
	var r: Dictionary = duel.record()
	r.seat = seat_of(player)
	r.friend = players[1 - player].name
	return r


func _tell(events: Array) -> Array:
	count += 1
	var out := []
	for k in 2:
		out.append([k, {"t": "move", "n": count, "events": Seat.events(events, seat_of(k)),
			"view": Seat.state(duel.state, seat_of(k))}])
	return out


func _refuse(player: int, why: String) -> Array:
	return [[player, {"t": "no", "n": count, "why": why}]]


## A player's intent. Everything in `m` is untrusted.
func act(player: int, m: Dictionary, now: float) -> Array:
	if phase != "playing":
		return _refuse(player, "There is no duel on this table.")
	touched = now
	if not m.get("n") is int or m.n != count:
		return _refuse(player, "The table has moved on.")
	var seat := seat_of(player)
	var out := []
	if m.get("commit", false) is bool and m.get("commit", false):
		var done: Array = duel.commit(seat)
		if done.is_empty():
			return _refuse(player, "It is not your turn.")
		out += _tell(done)
	else:
		if not m.get("slot") is int or not m.get("island") is int:
			return _refuse(player, "That move makes no sense.")
		var why: String = D.refusal(duel.state, seat, m.slot, m.island)
		if why != "":
			return _refuse(player, why)
		out += _tell(duel.act(seat, m.slot, m.island))
	if duel.state.side == 2:
		out += _tell(duel.clash())
		if duel.state.winner == D.LIVE:
			out += _tell(duel.next_round())
		else:
			phase = "over"
			for k in 2:
				out.append([k, {"t": "over", "record": _record(k)}])
	return out


func emote(player: int, id: Variant, now: float) -> Array:
	if players.size() < 2 or not id is String or not id in Wire.EMOTES or now - players[player].spoke < EMOTE_GAP:
		return []
	players[player].spoke = now
	touched = now
	return [[1 - player, {"t": "emote", "id": id}]]


func again(player: int, now: float) -> Array:
	if phase != "over":
		return []
	touched = now
	players[player].again = true
	if players[1 - player].again:
		flip = 1 - flip
		return _deal(now)
	return [[1 - player, {"t": "again"}]]


# --- coming and going --------------------------------------------------------

func drop(player: int, now: float) -> Array:
	if phase == "closed" or not players[player].here:
		return []
	players[player].here = false
	players[player].gone = now
	return [[1 - player, {"t": "away", "seconds": int(GRACE)}]] if players.size() == 2 else []


## Player index for a token, or -1.
func holder(token: Variant) -> int:
	if token is String and token.length() == 32:
		for k in players.size():
			if players[k].token == token:
				return k
	return -1


func resume(player: int, now: float) -> Array:
	touched = now
	players[player].here = true
	if phase == "waiting":
		return [[player, {"t": "seat", "code": code, "token": players[player].token}]]
	return [[player, _table(player, now, true)], [1 - player, {"t": "back"}]]


func leave(player: int) -> Array:
	if phase == "closed":
		return []
	var live := phase == "playing"
	phase = "closed"
	return [[1 - player, {"t": "left", "live": live}]] if players.size() == 2 else []


func tick(now: float) -> Array:
	if phase == "closed":
		return []
	for k in players.size():
		if not players[k].here and now - players[k].gone > GRACE:
			return leave(k)
	if now - touched > STALE:
		phase = "closed"
		var out := []
		for k in players.size():
			out.append([k, {"t": "error", "final": true, "why": "The table was cleared after half an hour without a move."}])
		return out
	return []
