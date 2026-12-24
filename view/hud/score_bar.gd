extends Control
## The race to eight: a row of lanterns per side that fills toward the target in the middle.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const D = preload("res://game/duel.gd")
const Plaque = preload("res://view/hud/plaque.gd")
const Row = preload("res://view/hud/row.gd")
const SIZE := Vector2(620, 58)
const PIP := 22.0
const STEP := 21.0

var totals := [0, 0]
var numbers := []
var names := []
var pips := [[], []]
var still := false
var _who := "Rival"


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = SIZE
	pivot_offset = SIZE * 0.5
	var plate := Plaque.new("deep")
	add_child(plate)
	plate.size = SIZE
	plate.put("radius", 12.0)
	plate.put("inset", 3.0)
	for p in 2:
		var name_row := _row(Rect2(18 if p == 0 else SIZE.x - 78, 0, 60, SIZE.y), 0.0 if p == 0 else 1.0)
		name_row.set_items([Row.title(["You", "Rival"][p], 24, Kit.team(p))])
		names.append(name_row)
		numbers.append(_row(Rect2(74 if p == 0 else SIZE.x - 114, 0, 40, SIZE.y), 0.5))
		for k in D.GOAL:
			var pip := TextureRect.new()
			pip.mouse_filter = Control.MOUSE_FILTER_IGNORE
			pip.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			pip.texture = Kit.icon("light", PIP)
			add_child(pip)
			pip.size = Vector2(PIP, PIP)
			pip.pivot_offset = pip.size * 0.5
			var x := 116.0 + k * STEP
			pip.position = Vector2(x if p == 0 else SIZE.x - x - PIP, (SIZE.y - PIP) * 0.5 - 1.0)
			pips[p].append(pip)
	var goal := Plaque.new("enamel")
	add_child(goal)
	goal.size = Vector2(44, 44)
	goal.position = (SIZE - goal.size) * 0.5
	goal.put("scoop", 0.0)
	goal.put("radius", 22.0)
	goal.put("edge", 2.0)
	var eight := _row(Rect2(goal.position, goal.size), 0.5)
	eight.set_items([Row.num(str(D.GOAL), 24, Look.GILT, 800)])
	for p in 2:
		_paint(p, 0)



func _row(r: Rect2, align: float) -> Row:
	var n := Row.new(align)
	add_child(n)
	n.position = r.position
	n.size = r.size
	return n


func _paint(p: int, total: int) -> void:
	totals[p] = total
	numbers[p].set_items([Row.num(str(total), 28, Look.IVORY, 750)])
	for k in D.GOAL:
		pips[p][k].modulate = Kit.team(p) if k < total else Color(Look.BRASS, 0.34)


## A friend's name in the rival's place, smaller or cut short until it fits.
func call_rival(who: String) -> void:
	if who == _who:
		return
	_who = who
	var px := 24
	var text := who
	while Row.measure([Row.title(text, px, Look.IVORY)]) > 62.0 and text.length() > 2:
		if px > 17:
			px -= 1
		else:
			text = text.trim_suffix("…").left(-1).strip_edges() + "…"
	names[1].set_items([Row.title(text, px, Kit.team(1))])


func refresh(s: Dictionary) -> void:
	for p in 2:
		if totals[p] != s.light[p]:
			_paint(p, s.light[p])


## Where the next mote of light should land, in screen space.
func point(p: int) -> Vector2:
	var pip: Control = pips[p][mini(totals[p], D.GOAL - 1)]
	return get_global_transform() * (pip.position + pip.size * 0.5)


func tick(p: int, total: int) -> void:
	var before: int = totals[p]
	_paint(p, total)
	if still or not is_inside_tree():
		return
	for k in range(before, mini(total, D.GOAL)):
		var pip: Control = pips[p][k]
		var t := Kit.tween(pip).set_parallel()
		pip.scale = Vector2(1.9, 1.9)
		pip.modulate = Color(1.6, 1.5, 1.2)
		t.tween_property(pip, "scale", Vector2.ONE, 0.42).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		t.tween_property(pip, "modulate", Kit.team(p), 0.5)
