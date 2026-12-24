extends "res://view/hud/sheet.gd"
## The duel so far, grouped by round. Entries read "R3|You|Cloudburst on Crown|Crown floods; ...".
const BOX := Vector2(780, 700)
const SIDES := {"you": ["flag", Color("0b6a5c")], "rival": ["flag", Color("a63d22")], "clash": ["strike", Color("7a5220")]}

var scroll := ScrollContainer.new()
var list := VBoxContainer.new()


func _init() -> void:
	super()
	make_page(BOX, "Duel log")
	page.add_child(scroll)
	scroll.position = Vector2(44, 86)
	scroll.size = Vector2(BOX.x - 72, BOX.y - 122)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 5)
	scroll.add_child(list)
	var top := ColorRect.new()
	page.add_child(top)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.color = Color("9a7237", 0.55)
	top.position = Vector2(44, 84)
	top.size = Vector2(BOX.x - 88, 1)
	var bar := scroll.get_v_scroll_bar()
	bar.custom_minimum_size.x = 14
	bar.add_theme_stylebox_override("scroll", _bar(Color(Look.INK, 0.10)))
	for key in ["grabber", "grabber_highlight", "grabber_pressed"]:
		bar.add_theme_stylebox_override(key, _bar(Color("9a7237") if key == "grabber" else Color("7a5220")))


func turn(by: int) -> void:
	scroll.scroll_vertical += by


func _bar(c: Color) -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = c
	b.set_corner_radius_all(4)
	b.content_margin_left = 4
	b.content_margin_right = 4
	b.expand_margin_left = -3
	b.expand_margin_right = -3
	return b


func fill(data: Dictionary, v: Dictionary) -> void:
	for c in list.get_children():
		list.remove_child(c)
		c.queue_free()
	var entries: Array = data.get("log", v.get("log", []))
	if entries.is_empty():
		_text("Your moves and every clash will be written here.", 17, 500, Kit.SOFT_INK, 0)
	var last := ""
	for line in entries:
		var parts := split(str(line))
		if parts.round != last:
			last = parts.round
			_heading("Round %s" % last if last != "" else "Before the duel")
		_entry(parts)
	_to_end.call_deferred()


## Tolerant on purpose: any missing piece simply stays empty.
static func split(line: String) -> Dictionary:
	var out := {"round": "", "who": "", "text": "", "more": ""}
	var bits: Array = []
	for b in line.split("|" if "|" in line else "/", false):
		if b.strip_edges() != "":
			bits.append(b.strip_edges())
	if not bits.is_empty() and bits[0].length() <= 3 and bits[0].begins_with("R") and bits[0].substr(1).is_valid_int():
		out.round = bits.pop_front().substr(1)
	if not bits.is_empty() and SIDES.has(bits[0].to_lower()):
		out.who = bits.pop_front().to_lower()
	if not bits.is_empty():
		out.text = bits.pop_front()
	out.more = "   ".join(bits)
	return out


func _heading(text: String) -> void:
	var h := Control.new()
	h.custom_minimum_size = Vector2(0, 44)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	list.add_child(h)
	put_row(Rect2(0, 8, 300, 32), 0.0, h).set_items([Row.title(text, 26, Look.INK)])
	var rule := ColorRect.new()
	rule.color = Color("9a7237", 0.55)
	rule.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_child(rule)
	rule.position = Vector2(118, 26)
	rule.size = Vector2(BOX.x - 72 - 118 - 22, 1)


func _entry(e: Dictionary) -> void:
	var look: Array = SIDES.get(e.who, ["to", Kit.SOFT_INK])
	var wide := BOX.x - 72 - 22 - 118.0
	var font := Look.text(600)
	var line := Control.new()
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	put_row(Rect2(2, 0, 110, 26), 0.0, line).set_items([Row.pic(look[0], 16, look[1]), Row.gap(8),
		Row.num(e.who.capitalize(), 15, look[1], 700)])
	var y := 2.0
	for part in [[e.text, font, 16, Look.INK], [e.more, Look.text(500), 15, Kit.SOFT_INK]]:
		if part[0] == "":
			continue
		var high := Kit.tall(part[1], part[0], wide, part[2]) + 2.0
		Kit.label(line, Rect2(118, y, wide, high), part[0], part[1], part[2], part[3], HORIZONTAL_ALIGNMENT_LEFT, true)
		y += high
	line.custom_minimum_size = Vector2(0, maxf(28.0, y + 4.0))
	list.add_child(line)


func _text(text: String, px: int, weight: int, color: Color, _pad: int) -> void:
	var n := Kit.label(list, Rect2(0, 0, 600, 30), text, Look.text(weight), px, color)
	n.custom_minimum_size = Vector2(0, 40)


func _to_end() -> void:
	if not is_inside_tree():
		return
	await get_tree().process_frame
	scroll.scroll_vertical = 1 << 20
