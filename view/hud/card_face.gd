extends Control
## The printed face of one card. Purely visual, so the same face serves the hand,
## a thrown card and the rival's reveal.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const Plaque = preload("res://view/hud/plaque.gd")
const Row = preload("res://view/hud/row.gd")
const ENGRAVE = preload("res://shaders/ui_engrave.gdshader")
const MOUNT = preload("res://shaders/ui_art.gdshader")

const SIZE := Vector2(236, 268)
const ART := Rect2(12, 60, 212, 108)
const KEY := Rect2(198, 17, 22, 22)

var id := ""
var paper := Plaque.new("paper")
var art := TextureRect.new()
var stand_in := ColorRect.new()
var emblem := TextureRect.new()
var cost := Row.new()
var title := Row.new(0.0)
var kind := Row.new(0.0)
var key := Row.new()
var stats := Row.new(0.0)
var suits := Row.new(1.0)
var text: Label


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = SIZE
	pivot_offset = SIZE * 0.5
	add_child(paper)
	paper.size = SIZE
	paper.put("boss", Vector3(34, 34, 20))

	art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	art.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	emblem.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	for pair in [[art, MOUNT], [stand_in, ENGRAVE]]:
		pair[0].material = ShaderMaterial.new()
		pair[0].material.shader = pair[1]
		pair[0].material.set_shader_parameter("size", ART.size)
	for n: Control in [stand_in, art, emblem]:
		n.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_at(n, ART)
	emblem.size = Vector2(66, 66)
	emblem.position = ART.position + (ART.size - emblem.size) * 0.5
	emblem.modulate = Look.GILT

	# Lines that share a type size sit next to each other, so they share a draw call.
	_at(cost, Rect2(14, 14, 40, 40))
	_at(title, Rect2(62, 14, 134, 26))
	_at(kind, Rect2(62, 39, 134, 18))
	_at(key, KEY)
	_at(stats, Rect2(18, 171, 120, 26))
	_at(suits, Rect2(137, 171, 81, 26))
	text = Kit.label(self, Rect2(18, 200, 202, 56), "", Look.text(500), 15, Look.INK, HORIZONTAL_ALIGNMENT_LEFT, true)


func _at(n: Control, r: Rect2) -> void:
	add_child(n)
	n.position = r.position
	n.size = r.size


## `slot` below zero hides the number key.
func show_card(card: String, slot := -1) -> void:
	key.set_items([Row.num(str(slot + 1), 14, Look.INK, 600)] if slot >= 0 else [])
	paper.put("tab", Vector4(KEY.position.x, KEY.position.y, KEY.size.x, KEY.size.y) if slot >= 0 else Vector4.ZERO)
	if card == id:
		return
	id = card
	var d := Kit.face(id)
	var px := 25
	while Row.measure([Row.title(d.name, px, Look.INK)]) > title.size.x and px > 19:
		px -= 1
	title.set_items([Row.title(d.name, px, Look.INK)])
	cost.set_items([Row.num(str(d.cost), 21, Look.GILT, 750)])
	paper.put("seed", float(id.hash() % 97))

	var tint: Color = Look.BRASS.darkened(0.25)
	var tag := []
	if d.has("wet"):
		tint = Kit.WET_INK if d.wet else Kit.DRY_INK
		tag = [Row.pic(Kit.weather_icon(d.wet), 17, tint), Row.gap(5), Row.num("Wet" if d.wet else "Dry", 15, tint, 700)]
	var line := [Row.num(Kit.KIND.get(d.kind, "Action"), 14, Kit.SOFT_INK, 600)]
	if d.kind != "crew" and not tag.is_empty():
		line += [Row.gap(8), tag[0]]
	kind.set_items(line)
	var crew: bool = d.kind == "crew"
	if crew:
		stats.set_items([
			Row.pic("strike", 21, Look.INK), Row.gap(5), Row.num(str(d.atk), 20, Look.INK, 750), Row.gap(16),
			Row.pic("health", 20, Color("8e2f2a")), Row.gap(5), Row.num(str(d.hp), 20, Look.INK, 750)])
		suits.set_items(tag)
	else:
		stats.set_items([])
		suits.set_items([])
	text.text = d.text
	text.position.y = 200.0 if crew else 173.0
	text.size = Vector2(202, 50.0 if crew else 84.0)
	Kit.fit(text, Look.text(500), 15, 14, Look.INK)

	var path := "res://assets/cards/%s.png" % id
	var painted := ResourceLoader.exists(path)
	art.visible = painted
	stand_in.visible = not painted
	emblem.visible = not painted
	if painted:
		art.texture = load(path)
	else:
		var mat: ShaderMaterial = stand_in.material
		if d.has("wet"):
			mat.set_shader_parameter("sky", Color("14304f") if d.wet else Color("4b2a24"))
			mat.set_shader_parameter("low", Color("14708a") if d.wet else Color("b9702f"))
		else:
			mat.set_shader_parameter("sky", Color("1c2449"))
			mat.set_shader_parameter("low", Color("4a4a86") if d.kind != "site" else Color("7a5a33"))
		emblem.texture = Kit.icon(id if Kit.has_icon(id) else "shape", 66)
