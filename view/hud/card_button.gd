extends Button
## One place in the hand. The button keeps still while its face lifts and tilts,
## so the pointer never falls off a moving edge.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const Face = preload("res://view/hud/card_face.gd")
const HEADROOM := 12.0

signal drag_began

var face := Face.new()
var tilt := 0.0
var ready_to_play := true
var chosen := false
var hot := false
var still := false
var _grab := Vector2.INF


func _init() -> void:
	focus_mode = Control.FOCUS_NONE
	flat = true
	for key in ["normal", "hover", "pressed", "disabled", "focus", "hover_pressed"]:
		add_theme_stylebox_override(key, StyleBoxEmpty.new())
	size = Face.SIZE + Vector2(0, HEADROOM)
	add_child(face)
	face.position = _rest()
	mouse_entered.connect(func(): hot = true; pose())
	mouse_exited.connect(func(): hot = false; pose())
	visibility_changed.connect(func(): if not is_visible_in_tree(): hot = false)


func _rest() -> Vector2:
	return Vector2(0, HEADROOM)


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_grab = e.position if e.pressed else Vector2.INF
	elif e is InputEventMouseMotion and _grab != Vector2.INF and not disabled:
		if e.position.distance_to(_grab) > 18.0:
			_grab = Vector2.INF
			drag_began.emit()


## Settles the face into the look that matches its state.
func pose(seconds := 0.14) -> void:
	var live := hot and not disabled
	var up := 12.0 if chosen else (9.0 if live else 0.0)
	z_index = 2 if chosen else (1 if live else 0)
	var spin := 0.0 if chosen or live else tilt
	var shade := Color.WHITE if ready_to_play or chosen else Color(0.60, 0.64, 0.76)
	var glow := 0.95 if chosen else (0.38 if live and ready_to_play else 0.0)
	if still or not is_inside_tree():
		face.position = _rest() + Vector2(0, -up)
		face.rotation = spin
		face.scale = Vector2.ONE
		face.modulate = shade
		face.paper.put("glow", glow)
		face.paper.put("rise", 1.0 if up > 0.0 else 0.0)
		return
	var t := Kit.tween(self, "pose").set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_property(face, "position", _rest() + Vector2(0, -up), seconds)
	t.tween_property(face, "rotation", spin, seconds)
	t.tween_property(face, "scale", Vector2.ONE, seconds)
	t.tween_property(face, "modulate", shade, seconds)
	t.tween_method(func(v): face.paper.put("glow", v), face.paper.get_put("glow"), glow, seconds)
	t.tween_method(func(v): face.paper.put("rise", v), face.paper.get_put("rise"), 1.0 if up > 0.0 else 0.0, seconds)
