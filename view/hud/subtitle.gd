extends Control
## What the rival says, as one line between the board and the hand. It never covers
## a name, a number or a button, and it never takes input.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const Plaque = preload("res://view/hud/plaque.gd")
const Row = preload("res://view/hud/row.gd")
const Y := 573.0
## In a close-up the line sits in the lower dark band.
const LOW := 855.0

var still := false
var _rest := Y
var _plate := Plaque.new("quiet")
var _row := Row.new()


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_plate)
	add_child(_row)
	_plate.put("scoop", 0.0)
	_plate.put("radius", 16.0)
	modulate.a = 0.0
	visible = false


## Returns the seconds the line stays up.
func say(who: String, text: String) -> float:
	_row.set_items([Row.title(who, 20, Look.CORAL), Row.gap(12), Row.num(text, 17, Look.IVORY, 550)])
	size = Vector2(_row.width + 40.0, 33)
	_plate.size = size
	_row.size = size
	position = Vector2(roundf((Kit.SCREEN.x - size.x) * 0.5), _rest)
	visible = true
	var hold := 1.5 + text.length() * 0.035
	var t := Kit.tween(self)
	t.tween_property(self, "modulate:a", 1.0, 0.14)
	if not still:
		_row.position.y = 8.0
		t.parallel().tween_property(_row, "position:y", 0.0, 0.2).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_interval(hold)
	t.tween_property(self, "modulate:a", 0.0, 0.3)
	t.tween_callback(hide)
	return hold


## Stays until hushed, at a height of its own.
func pin(text: String, y: float) -> void:
	_row.set_items([Row.pic("none", 18, Look.GILT), Row.gap(10), Row.num(text, 16, Look.IVORY, 600)])
	size = Vector2(_row.width + 40.0, 36)
	_plate.wear("deep")
	_plate.size = size
	_row.size = size
	position = Vector2(roundf((Kit.SCREEN.x - size.x) * 0.5), y)
	visible = true
	Kit.tween(self).tween_property(self, "modulate:a", 1.0, 0.14)


func sit(low: bool) -> void:
	_rest = LOW if low else Y
	Kit.tween(self, "seat").tween_property(self, "position:y", _rest, 0.25).set_trans(Tween.TRANS_SINE)


func hush() -> void:
	if visible:
		var t := Kit.tween(self)
		t.tween_property(self, "modulate:a", 0.0, 0.12)
		t.tween_callback(hide)
