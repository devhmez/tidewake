extends Control
## A row of exclusive choices set into one plate.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const Plaque = preload("res://view/hud/plaque.gd")
const Press = preload("res://view/hud/press.gd")

signal picked(value)

var values: Array = []
var value
var keys: Array = []
var on_paper := false
## A tick beside the chosen word. Left out where the row is tight; the raised plate shows it too.
var ticks := true


func _init(choices: Array, wide: float, p_on_paper := false) -> void:
	on_paper = p_on_paper
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(wide, 46)
	var bed := Plaque.new("chip" if on_paper else "socket")
	add_child(bed)
	bed.size = size
	bed.put("scoop", 0.0)
	bed.put("radius", 10.0)
	var w := (wide - 6.0) / choices.size()
	for k in choices.size():
		var b := Press.make(self, Rect2(3 + w * k, 3, w, 40), "enamel", _pick.bind(choices[k][0]))
		b.plate.put("scoop", 0.0)
		b.plate.put("radius", 8.0)
		values.append(choices[k][0])
		b.set_meta("caption", choices[k][1])
		keys.append(b)


func _pick(v) -> void:
	set_value(v)
	picked.emit(v)


func set_value(v) -> void:
	value = v
	for k in keys.size():
		var on: bool = values[k] == v
		var b = keys[k]
		b.plate.modulate.a = 1.0 if on else 0.0
		b.plate.wear("navy_on_paper" if on_paper else "gilt")
		b.plate.put("scoop", 0.0)
		b.plate.put("radius", 8.0)
		var tint: Color
		if on_paper:
			tint = Look.GILT if on else Look.INK
		else:
			tint = Color("2a1c08") if on else Look.IVORY
		b.say(b.get_meta("caption"), "check" if on and ticks else "", 16, tint, 15)
