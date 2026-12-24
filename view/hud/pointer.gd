extends Control
## The paper tongue that points from a tutorial note to its target.
const Look = preload("res://view/look.gd")
const HALF := 15.0

var dir := Vector2.UP
var reach := 30.0


## `foot` sits on the edge of the note; the tip lies `length` further along `way`.
func aim(foot: Vector2, way: Vector2, length: float) -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	position = foot
	dir = way
	reach = length
	queue_redraw()


func _draw() -> void:
	var side := dir.orthogonal() * HALF
	# Starts a little inside the note so it covers the printed border.
	var back := -dir * 6.5
	var tip := dir * reach
	var shadow := Vector2(0, 4)
	draw_colored_polygon(PackedVector2Array([back + side + shadow, tip + shadow, back - side + shadow]), Color(0.01, 0.02, 0.05, 0.5))
	draw_colored_polygon(PackedVector2Array([back + side, tip, back - side]), Color("efe0bd"))
	draw_polyline(PackedVector2Array([side, tip, -side]), Look.INK, 4.5, true)
	draw_polyline(PackedVector2Array([side, tip, -side]), Look.BRASS, 2.0, true)
