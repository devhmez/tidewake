extends Node
## Seats the player at an online table. The rules live with the referee; this node
## feeds the referee's events to the same stage a solo duel uses, one batch at a time.
const D = preload("res://game/duel.gd")
const Wire = preload("res://net/wire.gd")
const Client = preload("res://net/client.gd")
const Server = preload("res://net/server.gd")
const Banter = preload("res://view/banter.gd")
## A build may carry the address of its server in this file. It is not part of the source.
const HOME := "res://net/home.txt"

## A duel as one player sees it. It has a state to draw and nothing to decide.
class Guest:
	extends RefCounted
	var state: Dictionary
	var actions: Array = []

	func _init(view: Dictionary) -> void:
		state = view


var table
var line := Client.new()
var friend := "Friend"
## off, dialing, waiting, seated
var state := "off"
## The friend asked for another duel, or got up.
var wants_more := false
var gone := false
var _host
var _inbox: Array = []
var _working := false
var _n := 0
var _asked := false
var _opened := false
var _away_until := 0.0
var _away_shown := -1


func _ready() -> void:
	add_child(line)
	line.heard.connect(_hear)
	line.line.connect(_on_line)


static func home() -> String:
	return FileAccess.get_file_as_string(HOME).strip_edges() if FileAccess.file_exists(HOME) else ""


func server() -> String:
	return table.settings.server if table.settings.server != "" else home()


func seated() -> bool:
	return state == "seated"


func can_send() -> bool:
	return seated() and line.is_live() and not gone


# --- sitting down -----------------------------------------------------------

func panel(note := "") -> void:
	var s: String = {"dialing": "dialing", "waiting": "waiting"}.get(state, "choose")
	table.hud.open("online", {"state": s, "note": note, "code": line.code, "name": table.settings.name, "server": server()})


func open_table(near: bool) -> void:
	leave()
	state = "dialing"
	_opened = true
	var me := Wire.clean_name(table.settings.name)
	if not near:
		line.open(server(), me, table.settings.pack)
		panel()
		return
	var ip := Wire.own_address()
	if ip == "":
		state = "off"
		panel("This computer is not on a network right now.")
		return
	_host = Server.new()
	_host.quiet = true
	_host.only_code = Wire.near_code(ip)
	add_child(_host)
	if _host.start(Wire.PORT) != OK:
		leave()
		panel("Another table is already open on this computer.")
		return
	line.open("127.0.0.1:%d" % Wire.PORT, me, table.settings.pack)
	panel()


func join(code: String) -> void:
	leave()
	code = Wire.clean_code(code)
	var at := server() if code.length() == Wire.CODE_SIZE else Wire.near_address(code)
	if at == "":
		panel("Six-letter codes need a server address." if code.length() == Wire.CODE_SIZE else "That code is not complete.")
		return
	state = "dialing"
	_opened = false
	line.join(at, code, Wire.clean_name(table.settings.name), table.settings.pack)
	panel()


## Gets up. The friend is told, and a table hosted here closes with it.
func leave() -> void:
	line.close()
	if _host:
		_host.queue_free()
		_host = null
	_inbox.clear()
	state = "off"
	gone = false
	wants_more = false
	_asked = false
	_calm()


# --- playing -----------------------------------------------------------------

func act(slot: int, island: int) -> void:
	line.send({"t": "act", "n": _n, "slot": slot, "island": island})


func commit() -> void:
	line.send({"t": "act", "n": _n, "commit": true})


func emote(id: String) -> void:
	if can_send():
		line.send({"t": "emote", "id": id})


func again() -> void:
	if can_send() and not _asked:
		_asked = true
		line.send({"t": "again"})


func asked() -> bool:
	return _asked


func _hear(m: Dictionary) -> void:
	match m.t:
		"seat":
			# Whoever joined by code is dealt in at once and has nothing to wait for.
			if state == "dialing" and _opened:
				state = "waiting"
				panel()
		"error":
			if not seated():
				var why := str(m.get("why", ""))
				leave()
				panel(why)
		"deal":
			# A fresh table makes everything still queued pointless.
			_inbox = [m]
			_calm()
			if not m.get("here", true):
				_worry(float(m.get("seconds", Wire.GRACE)))
		"move", "over", "no", "left":
			_inbox.append(m)
		"again":
			wants_more = true
			table.online_changed()
		"emote":
			if m.get("id") in Wire.EMOTES and seated() and not table.stage.instant:
				table.stage.rival(m.id)
				table.hud.say(Banter.EMOTES[m.id])
				table.sound.play("ui_open")
		"away":
			_worry(float(m.get("seconds", 0)))
		"back":
			_calm()


func _on_line(now: String, why: String) -> void:
	match now:
		"lost":
			table.hud.notice("Connection lost. Trying again...")
			table.online_changed()
		"open":
			_calm()
		"closed":
			if why == "":
				return
			if seated():
				_inbox.append({"t": "cut", "why": why})
			elif state != "off":
				leave()
				panel(why)


func _worry(seconds: float) -> void:
	_away_until = Time.get_ticks_msec() / 1000.0 + seconds
	_away_shown = -1


func _calm() -> void:
	_away_until = 0.0
	if table and table.hud:
		table.hud.notice("")


func _process(_delta: float) -> void:
	if _away_until > 0.0:
		var left := maxi(0, ceili(_away_until - Time.get_ticks_msec() / 1000.0))
		if left != _away_shown:
			_away_shown = left
			table.hud.notice("%s lost the connection. Holding the table for %d:%02d" % [friend, left / 60, left % 60])
	if not _working and not _inbox.is_empty():
		_work()


## Performs what the referee said, in order, then hands the table to whoever is next.
func _work() -> void:
	_working = true
	while not _inbox.is_empty():
		var m: Dictionary = _inbox.pop_front()
		match m.t:
			"deal":
				friend = Wire.clean_name(m.friend)
				_n = m.n
				state = "seated"
				_asked = m.get("asked", false)
				wants_more = m.get("wants", false)
				gone = false
				if m.has("record"):
					table.keep_record(m.record)
				await table.online_deal(Guest.new(m.view), m.packs, m.resumed)
			"move":
				_n = m.n
				await table.online_move(m.events, m.view)
			"over":
				table.keep_record(m.record)
			"no":
				table.online_refused(str(m.get("why", "")))
			"left", "cut":
				gone = true
				line.close()
				_calm()
				table.online_left(m.get("live", m.t == "cut"), str(m.get("why", "")))
	_working = false
	if seated() and not gone:
		table.online_ready()
