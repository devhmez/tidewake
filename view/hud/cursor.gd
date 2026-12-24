extends Control
## Tab, the arrows, Enter and Space for everything that is otherwise clicked. The ring
## appears only once a key asks for it and leaves when the mouse takes over.
## Cards and islands have their own keys, so they are left out.
const Look = preload("res://view/look.gd")
const Press = preload("res://view/hud/press.gd")
const Slide = preload("res://view/hud/slider.gd")

## Returns the controls to search: the open panel, or the dashboard.
var scope := Callable()
## Returns the control to begin with, or null for the first one.
var first := Callable()
var at: Control
var _edge := StyleBoxFlat.new()
var _style := StyleBoxFlat.new()


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	z_index = 45
	visible = false
	# Two rings, light inside dark, so one of them stands out on parchment and on navy.
	for ring in [[_edge, Look.NIGHT, 7, 15], [_style, Look.GILT, 3, 13]]:
		ring[0].draw_center = false
		ring[0].border_color = ring[1]
		ring[0].set_border_width_all(ring[2])
		ring[0].set_corner_radius_all(ring[3])


func _draw() -> void:
	draw_style_box(_edge, Rect2(Vector2.ZERO, size).grow(2.0))
	draw_style_box(_style, Rect2(Vector2.ZERO, size))


func clear() -> void:
	if at is LineEdit and is_instance_valid(at):
		at.release_focus()
	at = null
	visible = false


func _usable(n: Control) -> bool:
	if not n.is_visible_in_tree() or n.mouse_filter == Control.MOUSE_FILTER_IGNORE:
		return false
	return (n is Press and not n.disabled) or n is Slide or (n is LineEdit and n.editable)


func _gather(n: Node, out: Array) -> void:
	for c in n.get_children():
		if c is Control and _usable(c):
			out.append(c)
		else:
			_gather(c, out)


## In reading order: rows from the top, left to right.
func reach() -> Array:
	var out := []
	for root in scope.call():
		_gather(root, out)
	out.sort_custom(func(a, b):
		var p: Vector2 = a.get_global_rect().get_center()
		var q: Vector2 = b.get_global_rect().get_center()
		return p.x < q.x if absf(p.y - q.y) < 16.0 else p.y < q.y)
	return out


func step(by: int) -> void:
	var all := reach()
	if all.is_empty():
		clear()
		return
	var k := all.find(at)
	var next: Control = first.call() if k < 0 and by > 0 else null
	if next == null or not next in all:
		next = all[posmod((k if k >= 0 else (-1 if by > 0 else 0)) + by, all.size())]
	clear()
	at = next
	if at is LineEdit:
		at.grab_focus()
		at.caret_column = at.text.length()
	visible = true
	_follow()


func _follow() -> void:
	var r := at.get_global_rect().grow(6.0)
	if r.position != position or r.size != size:
		position = r.position
		size = r.size
		queue_redraw()


func _process(_delta: float) -> void:
	if visible:
		if is_instance_valid(at) and _usable(at):
			_follow()
		else:
			at = null
			visible = false


func _input(e: InputEvent) -> void:
	if (e is InputEventMouseMotion and e.relative.length() > 2.0) or (e is InputEventMouseButton and e.pressed):
		if at != null and not at is LineEdit:
			clear()
		visible = false
		return
	if not e is InputEventKey or not e.pressed:
		return
	var used := true
	match e.keycode:
		KEY_TAB:
			# Clicking into a field starts from there.
			var held := get_viewport().gui_get_focus_owner()
			if held is LineEdit:
				at = held
			step(-1 if e.shift_pressed else 1)
		KEY_RIGHT, KEY_LEFT, KEY_DOWN, KEY_UP when visible and not at is LineEdit:
			var by := 1 if e.keycode in [KEY_RIGHT, KEY_DOWN] else -1
			if at is Slide and e.keycode in [KEY_LEFT, KEY_RIGHT]:
				at.nudge(by)
			elif reach().size() > 1:
				step(by)
			else:
				# Nowhere to go, so the page may scroll instead.
				used = false
		KEY_ENTER, KEY_KP_ENTER, KEY_SPACE when visible and at is Press and not e.echo:
			at.pressed.emit()
		KEY_ESCAPE when visible and not at is LineEdit:
			# The first press only puts the ring away, unless a panel is there to close.
			used = scope.call().size() > 1
			clear()
		_:
			used = false
	if used:
		get_viewport().set_input_as_handled()
