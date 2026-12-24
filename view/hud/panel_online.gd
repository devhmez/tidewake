extends "res://view/hud/sheet.gd"
## Playing a friend: open a table and read out its code, or sit down with a code.
const Field = preload("res://view/hud/field.gd")
const Wire = preload("res://net/wire.gd")

var own_name: LineEdit
var code: LineEdit
var server: LineEdit
var far: Button
var near: Button
var sit: Button
var copy: Button
var _choose: Control
var _wait: Control
var _letters: Row
var _how: Label
var _note: Label
var _server_note: Label
var _shown := ""


func _init() -> void:
	super()
	make_page(Vector2(820, 486), "Play a friend")
	_choose = Kit.holder(page, Rect2(0, 0, 820, 440))
	_wait = Kit.holder(page, Rect2(0, 0, 820, 440))
	_note = Kit.label(page, Rect2(46, 432, 728, 40), "", Look.text(600), 16, Color("8a2f16"), HORIZONTAL_ALIGNMENT_CENTER, true)

	_head(_choose, Rect2(46, 96, 340, 30), "friend", "Your name")
	own_name = Field.make(_choose, Rect2(46, 130, 340, 46), "Friend", Wire.NAME_SIZE)
	own_name.text_changed.connect(func(t): act.emit("online_name", t))

	_head(_choose, Rect2(46, 200, 340, 30), "beacon", "Open a table")
	far = Press.make(_choose, Rect2(46, 236, 340, 56), "navy_on_paper", act.emit.bind("online_open", "far"))
	far.say("Online", "friend", 19, Look.GILT, 22)
	near = Press.make(_choose, Rect2(46, 302, 340, 50), "parch", act.emit.bind("online_open", "near"))
	near.say("On the same Wi-Fi", "wifi", 17, Look.INK, 20)
	_words(_choose, Rect2(48, 362, 338, 66), "You get a short code to read out. Your friend types it and the duel begins.")

	var rule := ColorRect.new()
	_choose.add_child(rule)
	rule.color = Color("9a7237", 0.5)
	rule.position = Vector2(410, 104)
	rule.size = Vector2(1, 310)
	rule.mouse_filter = Control.MOUSE_FILTER_IGNORE

	_head(_choose, Rect2(434, 96, 340, 30), "deck", "Join with a code")
	code = Field.make(_choose, Rect2(434, 130, 340, 64), "CODE", 12, 34)
	code.alignment = HORIZONTAL_ALIGNMENT_CENTER
	code.text_changed.connect(_typed)
	code.text_submitted.connect(func(_t): _join())
	sit = Press.make(_choose, Rect2(434, 206, 340, 56), "navy_on_paper", _join)
	sit.say("Sit down", "right", 19, Look.GILT, 20)

	_head(_choose, Rect2(434, 288, 340, 30), "settings", "Server")
	server = Field.make(_choose, Rect2(434, 322, 340, 42), "address of an online server", 120, 15)
	server.text_changed.connect(func(t): act.emit("online_server", t); _fit_server())
	_server_note = _words(_choose, Rect2(436, 372, 338, 60), "")

	_letters = put_row(Rect2(0, 150, 820, 110), 0.5, _wait)
	_how = _words(_wait, Rect2(110, 276, 600, 56), "")
	_how.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	copy = Press.make(_wait, Rect2(204, 352, 200, 54), "navy_on_paper", _copy)
	var away := Press.make(_wait, Rect2(420, 352, 196, 54), "parch", act.emit.bind("online_cancel", null))
	away.say("Cancel", "", 17, Look.INK)


func _head(parent: Node, r: Rect2, icon_id: String, text: String) -> void:
	put_row(r, 0.0, parent).set_items([Row.pic(icon_id, 18, Color("8a5a1c")), Row.gap(9), Row.title(text, 24, Look.INK)])


func _words(parent: Node, r: Rect2, text: String) -> Label:
	return Kit.label(parent, r, text, Look.text(500), 15, Kit.SOFT_INK, HORIZONTAL_ALIGNMENT_LEFT, true)


func _typed(t: String) -> void:
	var clean := Wire.clean_code(t).left(Wire.NEAR_CODE_SIZE)
	if clean != t:
		code.text = clean
		code.caret_column = clean.length()
	_ready_to_sit()


func _ready_to_sit() -> void:
	sit.disabled = not code.text.length() in [Wire.CODE_SIZE, Wire.NEAR_CODE_SIZE]
	sit.modulate.a = 0.5 if sit.disabled else 1.0


func _join() -> void:
	if not sit.disabled:
		act.emit("online_join", code.text)


func _copy() -> void:
	DisplayServer.clipboard_set(_shown)
	copy.say("Copied", "check", 17, Look.GILT, 18)


func _fit_server() -> void:
	var some := server.text.strip_edges() != ""
	far.disabled = not some
	far.modulate.a = 1.0 if some else 0.5
	_server_note.text = "Six-letter codes meet here." if some \
			else "None set yet. Seven-letter codes from the same Wi-Fi need no server."


## data: name, server, and state "choose", "dialing" or "waiting" with a code and a note.
func fill(data: Dictionary, _v: Dictionary) -> void:
	var state: String = data.get("state", "choose")
	_choose.visible = state == "choose"
	_wait.visible = state != "choose"
	_note.text = data.get("note", "")
	if not own_name.has_focus():
		own_name.text = data.get("name", "")
	if not server.has_focus():
		server.text = data.get("server", "")
	if state == "choose":
		primary = sit
		_ready_to_sit()
		_fit_server()
		return
	primary = null
	_shown = data.get("code", "")
	copy.visible = state == "waiting"
	copy.say("Copy code", "deck", 17, Look.GILT, 18)
	if state == "dialing":
		_letters.set_items([Row.title("Finding the table...", 44, Look.INK)])
		_how.text = ""
		return
	var tiles := []
	for k in _shown.length():
		if k > 0:
			tiles.append(Row.gap(16))
		tiles.append(Row.num(_shown[k], 84, Look.INK, 800))
	_letters.set_items(tiles)
	_how.text = "Read this out to your friend. %s The duel starts when they sit down." % (
			"They need to be on the same Wi-Fi." if _shown.length() == Wire.NEAR_CODE_SIZE else "")
