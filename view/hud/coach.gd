extends Control
## Tutorial note: a slip of paper with an arrow, and a soft spotlight that blocks nothing.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const Plaque = preload("res://view/hud/plaque.gd")
const Press = preload("res://view/hud/press.gd")
const Row = preload("res://view/hud/row.gd")
const Pointer = preload("res://view/hud/pointer.gd")
const SPOT = preload("res://shaders/ui_spot.gdshader")
const NARROW := 340.0
const BROAD := 450.0
const REACH := 46.0

signal chosen(action: String)

var still := false
var shade := ColorRect.new()
var note: Control
var arrow := Pointer.new()
var _dir := Vector2.UP
var _home := Vector2.ZERO


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Kit.SCREEN
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.position = -Kit.BLEED
	shade.size = size + Kit.BLEED * 2.0
	shade.material = ShaderMaterial.new()
	shade.material.shader = SPOT
	shade.material.set_shader_parameter("view", shade.size)
	add_child(shade)
	visible = false


## The arrow is only in the tree while it points at something, so nobody else frees it.
func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and is_instance_valid(arrow) and arrow.get_parent() == null:
		arrow.free()


func say(text: String, target: Rect2, button: String) -> void:
	if is_instance_valid(note):
		note.queue_free()
	if arrow.get_parent():
		remove_child(arrow)
	var aim := target.grow(8.0)
	var pointed := target.size.x > 1.0 and target.size.y > 1.0
	shade.visible = pointed
	shade.material.set_shader_parameter("window", Vector4(aim.position.x + Kit.BLEED.x, aim.position.y + Kit.BLEED.y, aim.size.x, aim.size.y))
	shade.material.set_shader_parameter("beat", 0.0 if still else 1.0)

	var font := Look.text(550)
	var wide := BROAD if text.length() > 110 else NARROW
	var words := Kit.tall(font, text, wide - 56.0, 17)
	var high := ceilf(words) + 24.0 + 62.0
	var box := Vector2(wide, high)
	var at := place(aim, box) if pointed else (size - box) * 0.5
	note = Kit.holder(self, Rect2(at, box))
	note.mouse_filter = Control.MOUSE_FILTER_STOP
	var paper := Plaque.new("paper")
	note.add_child(paper)
	paper.size = box
	paper.put("band", 3.0)
	paper.put("radius", 11.0)
	Kit.label(note, Rect2(28, 24, wide - 56.0, ceilf(words) + 4.0), text, font, 17, Look.INK, HORIZONTAL_ALIGNMENT_LEFT, true)
	var skip := Press.make(note, Rect2(28, high - 56, 84, 40), "quiet", chosen.emit.bind("skip"))
	skip.plate.visible = false
	skip.row.align = 0.0
	skip.say("Skip", "", 15, Kit.SOFT_INK)
	if button != "":
		var go := Press.make(note, Rect2(0, 0, 100, 40), "navy_on_paper", chosen.emit.bind("next"))
		go.say(button, "", 16, Look.GILT)
		go.size.x = maxf(96.0, go.row.width + 40.0)
		go.position = Vector2(wide - 24.0 - go.size.x, high - 56)
	if pointed:
		add_child(arrow)
		_home = _foot(aim, Rect2(at, box))
		arrow.aim(_home, _dir, REACH - 13.0)
		arrow.modulate.a = 0.0
		Kit.tween(arrow).tween_property(arrow, "modulate:a", 1.0, 0.18)
	visible = true
	note.modulate.a = 0.0
	Kit.tween(note).tween_property(note, "modulate:a", 1.0, 0.18)


## Picks the roomiest side of the target that the note fits, and never overlaps it.
func place(aim: Rect2, box: Vector2) -> Vector2:
	var c := aim.get_center()
	if aim.size.x > 1000.0 and aim.end.y < 300.0:
		# A target across the whole board is a question about the board: keep the islands clear.
		_dir = Vector2.UP
		return Vector2(c.x - box.x * 0.5, size.y - box.y - 60.0).round()
	var room := {
		Vector2.DOWN: aim.position.y - box.y - REACH,
		Vector2.UP: size.y - aim.end.y - box.y - REACH,
		Vector2.LEFT: size.x - aim.end.x - box.x - REACH,
		Vector2.RIGHT: aim.position.x - box.x - REACH,
	}
	var best := Vector2.DOWN
	for d in room:
		if room[d] > room[best]:
			best = d
	# Prefer above or below when both work: the eye drops straight onto the target.
	for d in [Vector2.DOWN, Vector2.UP]:
		if room[d] >= 12.0 and room[best] >= 12.0:
			best = d
			break
	_dir = best
	var at := Vector2.ZERO
	match best:
		Vector2.DOWN:
			at = Vector2(c.x - box.x * 0.5, aim.position.y - REACH - box.y)
		Vector2.UP:
			at = Vector2(c.x - box.x * 0.5, aim.end.y + REACH)
		Vector2.LEFT:
			at = Vector2(aim.end.x + REACH, c.y - box.y * 0.5)
		Vector2.RIGHT:
			at = Vector2(aim.position.x - REACH - box.x, c.y - box.y * 0.5)
	if best.y != 0.0:
		at.x = clampf(at.x, 14.0, size.x - box.x - 14.0)
	else:
		at.y = clampf(at.y, 14.0, size.y - box.y - 14.0)
	return at.round()


## Where the pointer leaves the note: on the facing edge, as level with the target as it can be.
func _foot(aim: Rect2, box: Rect2) -> Vector2:
	var c := aim.get_center()
	var p := box.get_center()
	if _dir.y != 0.0:
		p = Vector2(clampf(c.x, box.position.x + 34.0, box.end.x - 34.0), box.end.y if _dir == Vector2.DOWN else box.position.y)
	else:
		p = Vector2(box.end.x if _dir == Vector2.RIGHT else box.position.x, clampf(c.y, box.position.y + 34.0, box.end.y - 34.0))
	return p


func off() -> void:
	if not visible:
		return
	visible = false
	if is_instance_valid(note):
		note.queue_free()
