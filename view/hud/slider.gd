extends Control
## A brass slide with a round knob. The whole strip is the hit area.
const Look = preload("res://view/look.gd")
const Plaque = preload("res://view/hud/plaque.gd")

signal moved(value: float)

var value := 0.5
var _bed := Plaque.new("chip")
var _fill := Plaque.new("navy_on_paper")
var _knob := Plaque.new("gilt")
var _held := false


func _init(wide: float) -> void:
	size = Vector2(wide, 44)
	mouse_filter = Control.MOUSE_FILTER_STOP
	for n in [_bed, _fill, _knob]:
		add_child(n)
		n.put("scoop", 0.0)
	_bed.position = Vector2(0, 17)
	_bed.size = Vector2(wide, 10)
	_bed.put("radius", 5.0)
	_fill.position = Vector2(0, 17)
	_fill.put("radius", 5.0)
	_fill.put("shadow", 0.0)
	_knob.size = Vector2(28, 28)
	_knob.put("radius", 14.0)
	_knob.put("edge", 2.0)
	set_value(value)


func set_value(v: float) -> void:
	value = clampf(v, 0.0, 1.0)
	var x := 14.0 + value * (size.x - 28.0)
	_knob.position = Vector2(roundf(x - 14.0), 8)
	_fill.size = Vector2(maxf(10.0, x), 10)


## One stop up or down, for the keyboard.
func nudge(by: int) -> void:
	var to := clampf(snappedf(value + by * 0.05, 0.05), 0.0, 1.0)
	if not is_equal_approx(to, value):
		set_value(to)
		moved.emit(to)


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_held = e.pressed
		_knob.put("lift", 0.4 if _held else 0.0)
	if (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT) or (e is InputEventMouseMotion and _held):
		# Twenty stops: fine enough to hear, coarse enough to land on silence.
		var to := snappedf(clampf((e.position.x - 14.0) / (size.x - 28.0), 0.0, 1.0), 0.05)
		if not is_equal_approx(to, value):
			set_value(to)
			moved.emit(to)
		accept_event()
