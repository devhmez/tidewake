extends Control
## Left of the hand: whose turn it is, what just happened, and one line of detail.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const D = preload("res://game/duel.gd")
const Plaque = preload("res://view/hud/plaque.gd")
const Row = preload("res://view/hud/row.gd")
const SIZE := Vector2(212, 262)
## Long details push the top edge up this far before anything is cut.
const TALLEST := 306.0
const EDGE := 17.0
## Screen height of the lower edge, level with the cards.
const BOTTOM := 884.0

var plate := Plaque.new("deep")
var turn := Row.new(0.0)
var rule := ColorRect.new()
var note: Label
var detail: Label


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = SIZE
	add_child(plate)
	plate.size = SIZE
	plate.put("radius", 13.0)
	plate.put("inset", 3.4)
	add_child(turn)
	turn.position = Vector2(EDGE + 2, 14)
	turn.size = Vector2(SIZE.x - EDGE * 2, 36)
	add_child(rule)
	rule.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rule.color = Color(Look.BRASS, 0.55)
	rule.position = Vector2(EDGE + 1, 54)
	rule.size = Vector2(SIZE.x - EDGE * 2 - 2, 1)
	note = Kit.label(self, Rect2(EDGE + 1, 64, SIZE.x - EDGE * 2, 104), "", Look.text(600), 16, Look.IVORY, HORIZONTAL_ALIGNMENT_LEFT, true)
	detail = Kit.label(self, Rect2(EDGE + 1, 174, SIZE.x - EDGE * 2, 74), "", Look.text(500), 14, Look.MUTED, HORIZONTAL_ALIGNMENT_LEFT, true)
	for n in [note, detail]:
		n.text_overrun_behavior = TextServer.OVERRUN_TRIM_WORD_ELLIPSIS


func refresh(phase: String, winner: int, message: String, more: String, mode := "", friend := "") -> void:
	var words := "Your turn"
	var tone := Look.MINT
	var mark := "flag"
	match phase:
		"rival":
			words = "Rival's turn" if friend == "" else "%s's turn" % friend
			tone = Look.CORAL
		"clash":
			words = "Clash"
			tone = Look.GILT
			mark = "strike"
		"over":
			words = ["Level lights", "You win", "Rival wins" if friend == "" else "%s wins" % friend][winner + 1 if winner in [0, 1] else 0]
			tone = Kit.team(winner) if winner in [0, 1] else Look.GILT
			mark = "beacon"
	if mode == "replay":
		mark = "replay"
	turn.set_items([Row.pic(mark, 20, tone), Row.gap(9), Row.title(words, 27, Look.IVORY)])
	if turn.width > turn.size.x:
		turn.set_items([Row.pic(mark, 18, tone), Row.gap(7), Row.title(words, int(25.0 * turn.size.x / turn.width), Look.IVORY)])
	# The heading already says whose turn it is; no need to say it twice.
	# A heading left over from another phase is stale, and so is the line that came with it.
	var headings := ["your turn", "rival's turn", "clash"]
	if friend != "":
		headings.append("%s's turn" % friend.to_lower())
	if message.to_lower() in headings:
		if message.to_lower() != words.to_lower():
			more = ""
		message = ""
	note.text = message
	more = more.strip_edges()
	var wide := SIZE.x - EDGE * 2
	var y := 64.0
	if note.text != "":
		note.size = Vector2(wide, 90)
		Kit.fit(note, Look.text(600), 16, 14, Look.IVORY)
		note.size.y = minf(90.0, ceilf(Kit.tall(Look.text(600), note.text, wide, note.label_settings.font_size)) + 1.0)
		y += note.size.y + 9.0
	var tint := Look.MUTED if note.text != "" else Look.PARCH
	detail.label_settings = Kit.style(Look.text(500), 14, tint)
	detail.position.y = y
	detail.text = more
	var need := ceilf(Kit.tall(Look.text(500), more, wide, 14)) + 1.0
	var high := clampf(y + need + 15.0, SIZE.y, TALLEST)
	detail.size = Vector2(wide, high - 15.0 - y)
	size.y = high
	plate.size.y = high
	position.y = BOTTOM - high
