extends Control
## Base for every panel: a shade that takes all input beneath it, and a paper page.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const Plaque = preload("res://view/hud/plaque.gd")
const Row = preload("res://view/hud/row.gd")
const Press = preload("res://view/hud/press.gd")

signal act(action: String, value)

var shade := ColorRect.new()
var page: Control
var paper: Plaque
var still := false
## What Enter should press while this panel is open.
var primary: Button


func _init() -> void:
	size = Kit.SCREEN
	mouse_filter = Control.MOUSE_FILTER_STOP
	shade.color = Color(0.012, 0.025, 0.06, 0.66)
	shade.position = -Kit.BLEED
	shade.size = size + Kit.BLEED * 2.0
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)
	visible = false


func make_page(box: Vector2, title: String, closable := true) -> void:
	page = Kit.holder(self, Rect2(((Kit.SCREEN - box) * 0.5).round(), box))
	page.pivot_offset = box * 0.5
	paper = Plaque.new("paper")
	page.add_child(paper)
	paper.size = box
	paper.put("radius", 16.0)
	paper.put("shadow", 0.7)
	paper.put("rise", 1.0)
	if title != "":
		var head := put_row(Rect2(44, 26, box.x - 150, 48), 0.0)
		head.set_items([Row.title(title, 38, Look.INK)])
	if closable:
		var x := Press.make(page, Rect2(box.x - 66, 26, 44, 44), "chip", act.emit.bind("close", null))
		x.plate.put("scoop", 0.0)
		x.plate.put("radius", 22.0)
		x.say("", "close", 16, Look.INK, 16)
		x.hint = "Close"


func put_row(r: Rect2, align := 0.0, parent: Node = null) -> Row:
	var n := Row.new(align)
	(page if parent == null else parent).add_child(n)
	n.position = r.position
	n.size = r.size
	return n


## Panels read the live view when they open. Override in each panel.
func fill(_data: Dictionary, _v: Dictionary) -> void:
	pass


func appear() -> void:
	visible = true
	modulate.a = 0.0
	var t := Kit.tween(self).set_parallel()
	t.tween_property(self, "modulate:a", 1.0, 0.16)
	if page and not still:
		page.scale = Vector2(0.965, 0.965)
		t.tween_property(page, "scale", Vector2.ONE, 0.24).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func vanish() -> void:
	# Stop taking input at once; only the picture lingers.
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_block(self, true)
	var t := Kit.tween(self)
	t.tween_property(self, "modulate:a", 0.0, 0.12)
	t.tween_callback(func():
		visible = false
		restore())


func restore() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	_block(self, false)


## Greys out the input of every control inside without changing how it looks.
func _block(n: Node, off: bool) -> void:
	for c in n.get_children():
		if c is Control and c.mouse_filter != Control.MOUSE_FILTER_IGNORE and off:
			c.set_meta("filter", c.mouse_filter)
			c.mouse_filter = Control.MOUSE_FILTER_IGNORE
		elif c is Control and not off and c.has_meta("filter"):
			c.mouse_filter = c.get_meta("filter")
			c.remove_meta("filter")
		_block(c, off)
