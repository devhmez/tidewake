extends "res://view/hud/sheet.gd"
## Two short pages in one script: the restart question and the end of a duel.
const Cards = preload("res://game/cards.gd")
const D = preload("res://game/duel.gd")

var kind := ""
var _head: Row
var _line: Row
var _score: Array = []
var _lamps: Array = [[], []]
var _choices: Array = []
var _names: Array = []
var _ask: Array = []


func _init(p_kind: String) -> void:
	super()
	kind = p_kind
	if kind == "confirm":
		_confirm()
	else:
		_result()


func _confirm() -> void:
	make_page(Vector2(520, 236), "", false)
	_ask = [put_row(Rect2(0, 34, 520, 46), 0.5), put_row(Rect2(0, 88, 520, 28), 0.5)]
	var stay := Press.make(page, Rect2(40, 148, 212, 54), "parch", act.emit.bind("close", null))
	stay.say("Keep playing", "", 17, Look.INK)
	primary = Press.make(page, Rect2(268, 148, 212, 54), "navy_on_paper", act.emit.bind("restart_yes", null))


func _result() -> void:
	shade.color.a = 0.42
	make_page(Vector2(680, 432), "", false)
	_head = put_row(Rect2(0, 36, 680, 70), 0.5)
	_line = put_row(Rect2(0, 108, 680, 28), 0.5)
	for p in 2:
		var x := 60.0 if p == 0 else 370.0
		_names.append(put_row(Rect2(x, 156, 250, 30), 0.5))
		var n := put_row(Rect2(x, 188, 250, 66), 0.5)
		_score.append(n)
		_lamps[p] = put_row(Rect2(x, 262, 250, 26), 0.5)
	var bar := ColorRect.new()
	page.add_child(bar)
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bar.color = Color("9a7237", 0.6)
	bar.position = Vector2(339, 164)
	bar.size = Vector2(1, 120)
	primary = Press.make(page, Rect2(40, 334, 220, 60), "navy_on_paper", act.emit.bind("play", null))
	var again := Press.make(page, Rect2(276, 334, 212, 60), "parch", act.emit.bind("replay", null))
	again.say("Watch replay", "replay", 17, Look.INK, 20)
	var leave := Press.make(page, Rect2(504, 334, 136, 60), "parch", act.emit.bind("title", null))
	leave.say("Title", "beacon", 17, Look.INK, 20)
	_choices = [primary, again, leave]


func fill(data: Dictionary, v: Dictionary) -> void:
	var friend: String = data.get("friend", "")
	if kind == "confirm":
		_ask[0].set_items([Row.title("Leave the table?" if friend != "" else "Start a new duel?", 36, Look.INK)])
		_ask[1].set_items([Row.num("%s wins this duel if you go." % friend if friend != "" else "The duel on the table will be lost.",
				17, Kit.SOFT_INK, 500)])
		primary.say("Leave" if friend != "" else "New duel", "" if friend != "" else "new", 17, Look.GILT, 19)
		return
	for p in 2:
		_names[p].set_items([Row.pic("flag", 16, [Color("0b6a5c"), Color("a63d22")][p]), Row.gap(8),
			Row.title(["You", friend if friend != "" else data.get("rival", "Rival")][p], 26, Look.INK)])
	# Against a friend it takes two to start again.
	var ask: String = data.get("ask", "Rematch")
	primary.disabled = data.get("asked", false)
	primary.modulate.a = 0.6 if primary.disabled else 1.0
	primary.say(ask, "" if ask.length() > 14 else "new", 16 if ask.length() > 14 else 19, Look.GILT, 20)
	var s: Dictionary = v.get("s", {})
	var winner: int = data.get("winner", s.get("winner", D.DRAW))
	var light: Array = data.get("light", s.get("light", [0, 0]))
	var rounds: int = data.get("round", data.get("rounds", s.get("round", 1)))
	var words: String = data.get("title", ["Your light carries the night", "The rival's light wins", "The lights are level"][clampi(winner, 0, 2)])
	var px := 46
	while px > 28 and Row.measure([Row.title(words, px, Look.INK)]) > 600.0:
		px -= 1
	_head.set_items([Row.title(words, px, Look.INK)])
	_line.set_items([Row.num(data.get("line", "After %d round%s" % [rounds, "" if rounds == 1 else "s"]), 17, Kit.SOFT_INK, 550)])
	# A replay cannot be replayed from its own ending, so the row closes up.
	var shown := _choices.filter(func(c): return (c != _choices[1] or data.get("replay", true)) and (c != primary or ask != ""))
	for c in _choices:
		c.visible = c in shown
	var x := (680.0 - 16.0 * (shown.size() - 1))
	for c in shown:
		x -= c.size.x
	x *= 0.5
	for c in shown:
		c.position.x = roundf(x)
		x += c.size.x + 16.0
	for p in 2:
		_score[p].set_items([Row.num(str(light[p]), 60, Look.INK if winner in [p, 2] else Color(Look.INK, 0.62), 750)])
		var lamps := []
		for k in D.GOAL:
			if k > 0:
				lamps.append(Row.gap(4))
			lamps.append(Row.pic("light", 22, [Color("0b6a5c"), Color("a63d22")][p] if k < light[p] else Color(Look.INK, 0.18)))
		_lamps[p].set_items(lamps)
