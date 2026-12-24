extends "res://view/hud/sheet.gd"
## The whole game on one open spread: how a night is won, and what a turn is.
const LEFT := [
	["light", "First to eight light", "Or hold the most light when round 10 ends."],
	["flag", "Hold an island alone", "After each clash an island pays the side whose crew is the only one left."],
	["beacon", "The lighthouse pays two", "Every other island pays one. It moves one island right each round."],
	["strike", "Crews clash together", "On a shared island both strikes land at once. Wounds stay until healed."],
	["guard", "Guard softens a clash", "It takes 1 off each blow. Starfall ignores it."],
]
const RIGHT := [
	["energy", "Three energy a round", "Unspent energy is lost. Your hand refills to four."],
	["weather", "Weather reaches everywhere", "Flood or dry one island and crews far away change strength. Point at an island to see the new numbers first."],
	["shape", "Shape is free", "A crew can turn its own island to suit itself. It rests, and strikes for 0 this round."],
	["check", "Commit ends your turn", "The sides take turns going first."],
]
const KEYS := [["1 2 3 4", "Pick a card"], ["Q W E", "Aim at an island"], ["A S D", "Shape an island"],
	["Enter", "Commit"], ["H  L", "Rules, duel log"], ["Esc", "Cancel or close"]]


func _init() -> void:
	super()
	make_page(Vector2(1120, 684), "")
	paper.put("fold", 1.0)
	_side(48.0, "How a night is won", LEFT, 112.0)
	_side(596.0, "On your turn", RIGHT, 96.0)
	var rule := ColorRect.new()
	page.add_child(rule)
	rule.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rule.color = Color("9a7237", 0.5)
	rule.position = Vector2(596, 502)
	rule.size = Vector2(462, 1)
	var y := 524.0
	for k in KEYS.size():
		var x := 596.0 + (k % 2) * 238.0
		var at := y + int(k / 2) * 40.0
		var cap := Row.new()
		cap.set_items([Row.num(KEYS[k][0], 14, Look.INK, 700)])
		var chip := Plaque.new("chip")
		page.add_child(chip)
		chip.put("scoop", 0.0)
		chip.put("radius", 6.0)
		chip.position = Vector2(x, at)
		chip.size = Vector2(cap.width + 20.0, 28)
		page.add_child(cap)
		cap.position = chip.position
		cap.size = chip.size
		put_row(Rect2(x + chip.size.x + 10.0, at, 226.0 - chip.size.x - 10.0, 28)).set_items([Row.num(KEYS[k][1], 14, Kit.SOFT_INK, 550)])


func _side(x: float, title: String, rows: Array, pitch: float) -> void:
	put_row(Rect2(x, 34, 430, 46)).set_items([Row.title(title, 35, Look.INK)])
	for k in rows.size():
		var y := 98.0 + k * pitch
		if rows == RIGHT and k > 1:
			y += 14.0
		if rows == RIGHT and k > 2:
			y -= 6.0
		var disc := Plaque.new("navy_on_paper")
		page.add_child(disc)
		disc.put("scoop", 0.0)
		disc.put("radius", 25.0)
		disc.put("edge", 1.8)
		disc.position = Vector2(x, y + 4)
		disc.size = Vector2(50, 50)
		put_row(Rect2(disc.position, disc.size), 0.5).set_items([Row.pic(rows[k][0], 27, Look.GILT)])
		put_row(Rect2(x + 66, y, 400, 28)).set_items([Row.num(rows[k][1], 17, Look.INK, 700)])
		Kit.label(page, Rect2(x + 66, y + 28, 396, 62), rows[k][2], Look.text(500), 15, Kit.SOFT_INK, HORIZONTAL_ALIGNMENT_LEFT, true)
