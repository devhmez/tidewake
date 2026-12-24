extends LineEdit
## One line of writing on paper.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const Plaque = preload("res://view/hud/plaque.gd")


static func make(parent: Node, r: Rect2, hint: String, most: int, px := 19) -> LineEdit:
	var n = load("res://view/hud/field.gd").new()
	var bed := Plaque.new("chip")
	bed.put("scoop", 0.0)
	bed.put("radius", 9.0)
	parent.add_child(bed)
	bed.position = r.position
	bed.size = r.size
	parent.add_child(n)
	n.position = r.position
	n.size = r.size
	n.placeholder_text = hint
	n.max_length = most
	n.add_theme_font_override("font", Look.text(650))
	n.add_theme_font_size_override("font_size", px)
	return n


func _init() -> void:
	flat = true
	context_menu_enabled = false
	caret_blink = true
	var pad := StyleBoxEmpty.new()
	pad.content_margin_left = 14.0
	pad.content_margin_right = 14.0
	for key in ["normal", "focus", "read_only"]:
		add_theme_stylebox_override(key, pad)
	add_theme_color_override("font_color", Look.INK)
	add_theme_color_override("font_uneditable_color", Kit.SOFT_INK)
	add_theme_color_override("font_placeholder_color", Color(Look.INK, 0.42))
	add_theme_color_override("caret_color", Look.INK)
	add_theme_color_override("selection_color", Color("b98a4a", 0.45))
	# Clicking elsewhere, or Enter, gives the keyboard back to the panel.
	text_submitted.connect(func(_t): release_focus())
