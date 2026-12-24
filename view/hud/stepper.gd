extends Control
## Steps through any number of named choices, one at a time.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const Plaque = preload("res://view/hud/plaque.gd")
const Press = preload("res://view/hud/press.gd")
const Row = preload("res://view/hud/row.gd")

signal picked(value)

var choices: Array = []
var at := 0
var _name := Row.new()
var _back: Button
var _next: Button


func _init(wide: float) -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(wide, 46)
	var bed := Plaque.new("socket")
	add_child(bed)
	bed.size = size
	bed.put("scoop", 0.0)
	bed.put("radius", 10.0)
	_back = Press.make(self, Rect2(3, 3, 40, 40), "enamel", _step.bind(-1))
	_next = Press.make(self, Rect2(wide - 43, 3, 40, 40), "enamel", _step.bind(1))
	for b in [_back, _next]:
		b.plate.put("scoop", 0.0)
		b.plate.put("radius", 8.0)
	add_child(_name)
	_name.position = Vector2(46, 0)
	_name.size = Vector2(wide - 92, 46)


## `list` holds [value, name] pairs.
func offer(list: Array, value) -> void:
	choices = list
	at = 0
	for k in list.size():
		if list[k][0] == value:
			at = k
	_show()


func _step(by: int) -> void:
	at = posmod(at + by, choices.size())
	_show()
	picked.emit(choices[at][0])


func _show() -> void:
	if choices.is_empty():
		return
	_name.set_items([Row.title(choices[at][1], 23, Look.IVORY)])
	var many := choices.size() > 1
	for b in [_back, _next]:
		b.disabled = not many
		b.visible = many
	_back.say("", "left", 16, Look.GILT, 18)
	_next.say("", "right", 16, Look.GILT, 18)
