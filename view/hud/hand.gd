extends Control
## The player's hand: up to four cards in a shallow fan.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const D = preload("res://game/duel.gd")
const CardButton = preload("res://view/hud/card_button.gd")
const Face = preload("res://view/hud/card_face.gd")

const PITCH := 240.0
const TOP := 621.0
## Where new cards come from: the deck beside the commit button.
const DECK := Vector2(1300, 700)

var cards: Array = []
var air: Control
var still := false
## Set while a dragged card is being dropped, so it flies from the pointer.
var launch_from := Vector2.INF
## Slot whose card is under the pointer right now, or -1.
var held := -1
var _ids: Array = []


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Kit.SCREEN
	for j in 4:
		var c := CardButton.new()
		add_child(c)
		cards.append(c)
		c.visible = false


func _spot(j: int, count: int) -> Vector2:
	var o := j - (count - 1) * 0.5
	return Vector2(720.0 + o * PITCH - Face.SIZE.x * 0.5, TOP + o * o * 1.5 - CardButton.HEADROOM)


func set_still(on: bool) -> void:
	still = on
	for c in cards:
		c.still = on


func refresh(s: Dictionary, selected: int, busy: bool) -> void:
	var ids: Array = s.hands[0]
	var moved := ids != _ids
	var from := []
	if moved:
		from = _origins(ids)
	for j in 4:
		var c = cards[j]
		c.visible = j < ids.size()
		if not c.visible:
			continue
		var any := false
		for i in 3:
			any = any or D.legal(s, 0, j, i)
		c.face.show_card(ids[j], j)
		c.face.visible = j != held
		c.disabled = busy
		# While the rival plans the hand stays readable, so think ahead with it.
		c.ready_to_play = any if s.side == 0 and s.winner == D.LIVE else s.winner == D.LIVE
		c.chosen = j == selected
		c.tilt = deg_to_rad((j - (ids.size() - 1) * 0.5) * 0.9)
		c.position = _spot(j, ids.size())
		if moved and not still and is_inside_tree() and from[j] != Vector2.INF:
			c.face.position += from[j] - c.position
		c.pose(0.26 if moved else 0.14)
	_ids = ids.duplicate()


## Old screen place of every card that is still held, so the hand closes up smoothly.
func _origins(ids: Array) -> Array:
	var list := []
	var k := 0
	for j in ids.size():
		while k < _ids.size() and _ids[k] != ids[j]:
			k += 1
		list.append(_spot(k, _ids.size()) if k < _ids.size() else Vector2.INF)
		k += 1
	return list


## Fresh cards slide in from the deck, one after another.
func deal(count: int) -> void:
	var n := _ids.size()
	for q in mini(count, n):
		var c = cards[n - mini(count, n) + q]
		var rest: Vector2 = Vector2(0, CardButton.HEADROOM)
		Kit.tween(c, "pose").kill()
		var shade: Color = Color.WHITE if c.ready_to_play else Color(0.60, 0.64, 0.76)
		c.face.modulate = Color(shade, 0.0)
		var t := Kit.tween(c, "pose")
		t.tween_interval(q * 0.09)
		if still:
			t.tween_property(c.face, "modulate", shade, 0.15)
			continue
		c.face.position = DECK - c.position - Face.SIZE * 0.5
		c.face.scale = Vector2(0.32, 0.32)
		c.face.rotation = 0.5
		t.tween_property(c.face, "modulate", shade, 0.10)
		t.parallel().tween_property(c.face, "position", rest, 0.36).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		t.parallel().tween_property(c.face, "scale", Vector2.ONE, 0.36).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		t.parallel().tween_property(c.face, "rotation", c.tilt, 0.36).set_ease(Tween.EASE_OUT)


## Lifts the played card clear of the hand. The real card on the table takes over
## from exactly this place and size, so it reads as one object. Returns that place.
func lift_card(slot: int, id: String, time: float) -> Vector2:
	var start := launch_from
	var up := launch_from
	if launch_from == Vector2.INF:
		start = Vector2(720, 740)
		if slot >= 0 and slot < 4 and cards[slot].visible:
			start = cards[slot].get_global_transform() * (cards[slot].face.position + Face.SIZE * 0.5)
		up = Vector2(lerpf(start.x, 720.0, 0.12), 470.0)
	if still:
		return up
	var f := Face.new()
	air.add_child(f)
	f.show_card(id)
	f.position = start - Face.SIZE * 0.5
	f.paper.put("rise", 1.0)
	var t := f.create_tween()
	t.tween_property(f, "position", up - Face.SIZE * 0.5, time).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_callback(f.queue_free)
	return up
