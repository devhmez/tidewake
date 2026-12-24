extends Control
## Everything that appears over the board and leaves again: signed deltas and round banners.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const Plaque = preload("res://view/hud/plaque.gd")
const Row = preload("res://view/hud/row.gd")
## tone: icon, colour
const TONES := {
	"up": ["up", Kit.GAIN], "down": ["down", Kit.LOSS], "damage": ["health", Kit.LOSS],
	"heal": ["health", Kit.GAIN], "guard": ["guard", Kit.STEEL], "ko": ["ko", Kit.LOSS],
}
const LIFE := 1.35

var still := false
var _recent := {}
var _banner: Control


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Kit.SCREEN


## Deltas on the same crew stack (1 upward, -1 downward) instead of landing on each other.
func pop(key: String, at: Vector2, text: String, tone: String, stack := 1.0) -> void:
	var look: Array = TONES.get(tone, TONES.up) if text != "Resting" else ["rest", Kit.STEEL]
	var now := Time.get_ticks_msec()
	var last: Array = _recent.get(key, [0, 0])
	var level: int = last[1] + 1 if now - last[0] < 900 else 0
	_recent[key] = [now, level]
	var tag := Kit.holder(self, Rect2())
	var row := Row.new()
	row.set_items([Row.pic(look[0], 19, look[1]), Row.gap(7), Row.num(text, 19, Look.IVORY, 750)])
	tag.size = Vector2(row.width + 26.0, 34)
	var plate := Plaque.new("deep")
	tag.add_child(plate)
	plate.size = tag.size
	plate.put("scoop", 0.0)
	plate.put("radius", 17.0)
	plate.put("edge", 1.6)
	plate.put("edge_color", look[1])
	tag.add_child(row)
	row.size = tag.size
	tag.pivot_offset = tag.size * 0.5
	# The older one is drifting upward, so what lands above it needs more room.
	var rest := at - tag.size * 0.5 - Vector2(0, level * (50.0 if stack > 0.0 else 38.0) * stack)
	rest.x = clampf(rest.x, 6.0, Kit.SCREEN.x - tag.size.x - 6.0)
	tag.position = rest
	tag.modulate.a = 0.0
	var t := tag.create_tween()
	t.tween_property(tag, "modulate:a", 1.0, 0.10)
	if not still:
		tag.position.y += 20.0
		tag.scale = Vector2(0.7, 0.7)
		t.parallel().tween_property(tag, "position:y", rest.y, 0.24).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		t.parallel().tween_property(tag, "scale", Vector2.ONE, 0.24).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		t.tween_property(tag, "position:y", rest.y - 16.0, LIFE - 0.5)
	else:
		t.tween_interval(LIFE - 0.35)
	t.tween_property(tag, "modulate:a", 0.0, 0.26)
	if not still:
		t.parallel().tween_property(tag, "position:y", rest.y - 26.0, 0.26)
	t.tween_callback(tag.queue_free)


## A ribbon across the board. It never takes input and clears itself.
func banner(title: String, subtitle: String, tone: String) -> void:
	if is_instance_valid(_banner):
		_banner.queue_free()
	var tint: Color = {"you": Look.MINT, "rival": Look.CORAL, "up": Look.MINT, "down": Look.CORAL}.get(tone, Look.GILT)
	var b := Kit.holder(self, Rect2(0, 296, Kit.SCREEN.x, 112))
	_banner = b
	b.pivot_offset = b.size * 0.5
	var fade := Gradient.new()
	fade.offsets = PackedFloat32Array([0.0, 0.26, 0.74, 1.0])
	var solid := Color(0.03, 0.06, 0.13, 0.90)
	fade.colors = PackedColorArray([Color(solid, 0), solid, solid, Color(solid, 0)])
	_strip(b, fade, Rect2(0, 0, b.size.x, b.size.y))
	var line := Gradient.new()
	line.offsets = PackedFloat32Array([0.14, 0.5, 0.86])
	line.colors = PackedColorArray([Color(tint, 0), tint, Color(tint, 0)])
	_strip(b, line, Rect2(0, 0, b.size.x, 1.5))
	_strip(b, line, Rect2(0, b.size.y - 1.5, b.size.x, 1.5))
	var main := Row.new()
	b.add_child(main)
	main.position = Vector2(0, 14 if subtitle != "" else 28)
	main.size = Vector2(b.size.x, 54)
	main.set_items([Row.title(title, 50, Look.IVORY)])
	if subtitle != "":
		var sub := Row.new()
		b.add_child(sub)
		sub.position = Vector2(0, 72)
		sub.size = Vector2(b.size.x, 24)
		sub.set_items([Row.num(subtitle, 17, tint, 600)])
	b.modulate.a = 0.0
	var t := b.create_tween()
	t.tween_property(b, "modulate:a", 1.0, 0.16)
	if not still:
		main.position.x = -36.0
		t.parallel().tween_property(main, "position:x", 0.0, 0.34).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_interval(1.05)
	t.tween_property(b, "modulate:a", 0.0, 0.28)
	t.tween_callback(b.queue_free)


func _strip(parent: Control, g: Gradient, r: Rect2) -> void:
	var tex := GradientTexture1D.new()
	tex.gradient = g
	tex.width = 256
	var n := TextureRect.new()
	n.mouse_filter = Control.MOUSE_FILTER_IGNORE
	n.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	n.texture = tex
	parent.add_child(n)
	n.position = r.position
	n.size = r.size
