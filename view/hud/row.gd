extends Control
## One line of icons and text, measured and drawn as a unit so it can never spill unseen.
## Items: {"icon", "px", "color"} {"text", "font", "px", "color"} {"gap"}; "dy" nudges, "strike" crosses out.
const Look = preload("res://view/look.gd")
const Sheet = preload("res://view/hud/icon_sheet.gd")

var items: Array = []
## 0 left, 0.5 centre, 1 right.
var align := 0.5
var width := 0.0
## Cap heights as a share of font size, for optical centring.
const CAP_TEXT := 0.70
const CAP_DISPLAY := 0.63


func _init(p_align := 0.5) -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	align = p_align
	resized.connect(queue_redraw)
	add_to_group("hud_rows")


func set_items(list: Array) -> float:
	if list == items:
		return width
	items = list
	width = measure(list)
	queue_redraw()
	return width


static func measure(list: Array) -> float:
	var w := 0.0
	for it in list:
		w += _span(it)
	return w


static func _span(it: Dictionary) -> float:
	if it.has("gap"):
		return it.gap
	if it.has("icon"):
		return it.px
	return it.font.get_string_size(it.text, HORIZONTAL_ALIGNMENT_LEFT, -1, it.px).x


func plain() -> String:
	var parts: Array[String] = []
	for it in items:
		if it.has("text"):
			parts.append(it.text)
	return " ".join(parts)


func _draw() -> void:
	var start := roundf((size.x - width) * align)
	var mid := size.y * 0.5
	# All icons first, then all words: neighbours that share a texture share a draw call.
	var x := start
	var sharp := maxf(get_viewport().get_oversampling(), 0.25)
	for it in items:
		var span := _span(it)
		if it.has("icon"):
			Sheet.stamp(self, it.icon, Vector2(x + span * 0.5, mid + it.get("dy", 0.0)), it.px, sharp, it.color)
		x += span
	x = start
	for it in items:
		var span := _span(it)
		var dy: float = it.get("dy", 0.0)
		if it.has("text"):
			var cap := CAP_DISPLAY if it.get("display", false) else CAP_TEXT
			var base := Vector2(x, roundf(mid + it.px * cap * 0.5 + dy))
			if it.has("outline"):
				draw_string_outline(it.font, base, it.text, HORIZONTAL_ALIGNMENT_LEFT, -1, it.px, it.outline, it.get("outline_color", Look.NIGHT))
			draw_string(it.font, base, it.text, HORIZONTAL_ALIGNMENT_LEFT, -1, it.px, it.color)
		x += span


# --- item builders ----------------------------------------------------------

static func pic(id: String, px: float, color: Color, dy := 0.0) -> Dictionary:
	return {"icon": id, "px": px, "color": color, "dy": dy}


static func num(text: String, px: int, color: Color, weight := 700) -> Dictionary:
	return {"text": text, "font": Look.text(weight), "px": px, "color": color}


static func title(text: String, px: int, color: Color, spacing := 0) -> Dictionary:
	return {"text": text, "font": Look.display(700, spacing), "px": px, "color": color, "display": true}


static func gap(n: float) -> Dictionary:
	return {"gap": n}
