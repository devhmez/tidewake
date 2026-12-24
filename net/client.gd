extends Node
## One player's line to the server. Reports what it hears, and quietly dials again
## when the line drops in the middle of a duel.
const Wire = preload("res://net/wire.gd")

signal heard(message: Dictionary)
## "dialing", "open", "lost" (trying again) or "closed" with a reason to show.
signal line(state: String, why: String)

const DIAL_LIMIT := 8.0
## Shorter than the referee's patience, so the last try can still succeed.
const RETRY_LIMIT := 110.0

var code := ""
var token := ""
var _url := ""
var _hello := {}
var _ws: WebSocketPeer
var _state := "closed"
var _since := 0.0
var _lost_at := 0.0
var _wait := 0.0
var _tries := 0


func is_live() -> bool:
	return _state == "open"


func open(address: String, p_name: String, pack: String) -> void:
	_start(address, {"t": "open", "name": p_name, "pack": pack})


func join(address: String, p_code: String, p_name: String, pack: String) -> void:
	_start(address, {"t": "join", "code": p_code, "name": p_name, "pack": pack})


func send(m: Dictionary) -> void:
	if _state == "open":
		_ws.send_text(Wire.pack(m))


## Leaves for good. The other player is told at once.
func close() -> void:
	if _ws:
		_ws.close(Wire.BYE, "bye")
		# One poll pushes the goodbye out before the peer is let go.
		_ws.poll()
	_ws = null
	_state = "closed"
	code = ""
	token = ""


func _start(address: String, hello: Dictionary) -> void:
	close()
	_url = Wire.url(address)
	_hello = hello
	_tries = 0
	_dial()


func _dial() -> void:
	_ws = WebSocketPeer.new()
	_ws.inbound_buffer_size = 262144
	_ws.heartbeat_interval = 10.0
	_since = _now()
	if _url == "" or _ws.connect_to_url(_url) != OK:
		_ws = null
		_fail("That address does not look right.")
		return
	_shift("dialing" if token == "" else "lost")


func _exit_tree() -> void:
	close()


static func _now() -> float:
	return Time.get_ticks_msec() / 1000.0


func _shift(state: String, why := "") -> void:
	if _state != state or why != "":
		_state = state
		line.emit(state, why)


func _fail(why: String) -> void:
	_ws = null
	token = ""
	_shift("closed", why)


func _process(_delta: float) -> void:
	var now := _now()
	if _ws == null:
		if _state == "lost" and now >= _wait:
			_dial()
		return
	_ws.poll()
	match _ws.get_ready_state():
		WebSocketPeer.STATE_CONNECTING:
			if now - _since > DIAL_LIMIT:
				_gone(now)
		WebSocketPeer.STATE_OPEN:
			if _state != "open":
				var hello := _hello if token == "" else {"t": "resume", "code": code, "token": token}
				hello = hello.duplicate()
				hello.v = Wire.PROTOCOL
				hello.rules = Wire.digest()
				_shift("open")
				send(hello)
			while _ws != null and _ws.get_available_packet_count() > 0:
				_take(Wire.unpack(_ws.get_packet().get_string_from_utf8()))
		WebSocketPeer.STATE_CLOSED:
			if token != "" and _ws.get_close_code() == Wire.STOPPED:
				# The friend hosted this table and closed it. Their goodbye may be lost with it.
				_take({"t": "left", "live": true})
			else:
				_gone(now)


func _take(m: Dictionary) -> void:
	if not m.get("t") is String:
		return
	_tries = 0
	match m.t:
		"seat":
			code = str(m.get("code", ""))
			token = str(m.get("token", ""))
		"error":
			if m.get("final", false):
				_fail(str(m.get("why", "")))
				return
		"left":
			# Nothing more will come, and the server no longer has a seat for this line.
			close()
	heard.emit(m)


func _gone(now: float) -> void:
	_ws = null
	if token == "":
		_fail("Nobody answered there." if _state == "dialing" else "The connection closed.")
		return
	if _tries == 0:
		_lost_at = now
	if now - _lost_at > RETRY_LIMIT:
		_fail("The connection did not come back.")
		return
	_tries += 1
	_wait = now + minf(0.4 * pow(1.7, _tries), 6.0)
	_shift("lost")
