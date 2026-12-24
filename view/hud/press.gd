extends Button
## A real button in the instrument style: engraved plate, one row of icon and text.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const Plaque = preload("res://view/hud/plaque.gd")
const Row = preload("res://view/hud/row.gd")

## Text shown by the HUD's own tooltip.
var hint := ""
var plate: Plaque
var row: Row
var skin := ""
var _hot := false


func _init(p_skin := "enamel") -> void:
	focus_mode = Control.FOCUS_NONE
	flat = true
	for key in ["normal", "hover", "pressed", "disabled", "focus", "hover_pressed"]:
		add_theme_stylebox_override(key, StyleBoxEmpty.new())
	plate = Plaque.new(p_skin)
	skin = p_skin
	add_child(plate)
	row = Row.new()
	add_child(row)
	mouse_entered.connect(_warm.bind(true))
	mouse_exited.connect(_warm.bind(false))
	button_down.connect(func(): row.position.y = 1.0; plate.put("lift", 0.0))
	button_up.connect(func(): row.position.y = 0.0; _warm(_hot))
	visibility_changed.connect(func(): if not is_visible_in_tree(): _warm(false))


## Size changes made outside the tree raise no signal, so entering counts as one too.
func _notification(what: int) -> void:
	if (what == NOTIFICATION_RESIZED or what == NOTIFICATION_ENTER_TREE) and plate:
		_fit()


func _fit() -> void:
	plate.size = size
	row.size = size


func _warm(on: bool) -> void:
	_hot = on
	var to := 0.55 if on and not disabled else 0.0
	if is_inside_tree():
		Kit.tween(self, "warm").tween_method(func(v): plate.put("lift", v), plate.get_put("lift"), to, 0.12)
	else:
		plate.put("lift", to)


func wear(p_skin: String) -> void:
	if skin != p_skin:
		skin = p_skin
		plate.wear(p_skin)


## Caption in one call: optional icon, then text.
func say(text: String, icon_id := "", px := 17, color := Look.IVORY, icon_px := 20.0) -> void:
	var list := []
	if icon_id != "":
		list.append(Row.pic(icon_id, icon_px, color))
		if text != "":
			list.append(Row.gap(9))
	if text != "":
		list.append(Row.num(text, px, color, 650))
	row.set_items(list)


static func make(parent: Node, r: Rect2, skin_name: String, action: Callable) -> Button:
	var b = load("res://view/hud/press.gd").new(skin_name)
	parent.add_child(b)
	b.position = r.position
	b.size = r.size
	if action.is_valid():
		b.pressed.connect(action)
	return b
