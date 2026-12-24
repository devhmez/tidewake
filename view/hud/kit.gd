extends RefCounted
## Shared pieces for the interface: icons, colours, labels and small timing helpers.
const Look = preload("res://view/look.gd")
const Cards = preload("res://game/cards.gd")

const SCREEN := Vector2(1440, 900)
## How far backdrops reach past the 1440 by 900 page, for wider and taller windows.
const BLEED := Vector2(1200, 500)
## Where the page starts inside the window. The table shows through in the margins.
static var margin := Vector2.ZERO
## A gain and a loss. Always paired with an arrow and a sign.
const GAIN := Color("a5e58c")
const LOSS := Color("ff8469")
const STEEL := Color("b9cfe8")
## Ink-friendly versions of the weather colours for ivory paper.
const WET_INK := Color("0b5a70")
const DRY_INK := Color("8a4a12")
const SOFT_INK := Color("4c5064")
## What each kind of card is called on its face.
const KIND := {"crew": "Crew", "weather": "Weather", "spell": "Spell", "site": "Spire"}
## A face for the rival's Shape, which is an action and not a card in the pack.
const SHAPE_FACE := {"name": "Shape", "cost": 0, "kind": "action",
	"text": "Turns the island to suit this crew, which then rests and strikes for 0."}

## Extra space between wrapped lines.
const LEADING := 2.0

static var _icons := {}
static var _settings := {}


## Icons are drawn at exactly the size asked for, so they stay sharp at any window scale.
static func icon(id: String, px: float) -> Texture2D:
	var key := "%s@%.1f" % [id, px]
	if not _icons.has(key):
		var base = load("res://assets/ui/%s.svg" % id)
		_icons[key] = DPITexture.create_from_string(base.get_source(), px / 64.0) if base is DPITexture else base
	return _icons[key]


static func has_icon(id: String) -> bool:
	return ResourceLoader.exists("res://assets/ui/%s.svg" % id)


static func style(font: Font, size: int, color: Color, outline := 0, outline_color := Look.NIGHT) -> LabelSettings:
	var key := "%d/%d/%s/%d/%s" % [font.get_instance_id(), size, color.to_html(), outline, outline_color.to_html()]
	if not _settings.has(key):
		var s := LabelSettings.new()
		s.font = font
		s.font_size = size
		s.font_color = color
		s.outline_size = outline
		s.outline_color = outline_color
		s.line_spacing = LEADING
		_settings[key] = s
	return _settings[key]


static func label(parent: Node, r: Rect2, text: String, font: Font, size: int, color: Color,
		align := HORIZONTAL_ALIGNMENT_LEFT, wrap := false) -> Label:
	var n := Label.new()
	n.mouse_filter = Control.MOUSE_FILTER_IGNORE
	n.label_settings = style(font, size, color)
	n.horizontal_alignment = align
	n.vertical_alignment = VERTICAL_ALIGNMENT_TOP if wrap else VERTICAL_ALIGNMENT_CENTER
	parent.add_child(n)
	n.position = r.position
	n.size = r.size
	# Width first, words second: a wrapped label measured at zero width stays absurdly tall.
	if wrap:
		n.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	n.text = text
	n.size = r.size
	return n


## Height of wrapped text exactly as a label from this kit sets it.
static func tall(font: Font, text: String, wide: float, size: int) -> float:
	var high := font.get_multiline_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, wide, size,
		-1, TextServer.BREAK_MANDATORY | TextServer.BREAK_WORD_BOUND | TextServer.BREAK_ADAPTIVE).y
	return high + (roundf(high / font.get_height(size)) - 1.0) * LEADING


## Shrinks a wrapped label until its lines fit, never below `least`.
static func fit(n: Label, font: Font, most: int, least: int, color: Color) -> void:
	var size := most
	while size > least:
		if tall(font, n.text, n.size.x, size) <= n.size.y:
			break
		size -= 1
	n.label_settings = style(font, size, color)


## A vertical fade that settles interface onto the table without a hard bar. The solid
## end carries on past the page.
static func fade(parent: Node, y: float, high: float, top: bool, strength: Array) -> void:
	var ink := Color(0.02, 0.035, 0.08)
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.55, 1.0])
	g.colors = PackedColorArray([Color(ink, strength[0]), Color(ink, strength[1]), Color(ink, 0.0)])
	var tex := GradientTexture2D.new()
	tex.gradient = g
	tex.width = 4
	tex.height = 256
	tex.fill_from = Vector2(0, 0 if top else 1)
	tex.fill_to = Vector2(0, 1 if top else 0)
	var n := TextureRect.new()
	n.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	n.texture = tex
	var solid := ColorRect.new()
	solid.color = Color(ink, strength[0])
	for piece: Control in [n, solid]:
		piece.mouse_filter = Control.MOUSE_FILTER_IGNORE
		parent.add_child(piece)
	n.position = Vector2(-BLEED.x, y)
	n.size = Vector2(SCREEN.x + BLEED.x * 2.0, high)
	solid.position = Vector2(-BLEED.x, -BLEED.y if top else SCREEN.y)
	solid.size = Vector2(n.size.x, BLEED.y)


static func holder(parent: Node, r: Rect2) -> Control:
	var n := Control.new()
	n.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(n)
	n.position = r.position
	n.size = r.size
	return n


## Replaces whatever tween last ran under this name on the node.
static func tween(node: Node, slot := "tween") -> Tween:
	if node.has_meta(slot):
		var old = node.get_meta(slot)
		if old is Tween and old.is_valid():
			old.kill()
	var t := node.create_tween()
	node.set_meta(slot, t)
	return t


static func team(side: int) -> Color:
	return Look.TEAM[side] if side in [0, 1] else Look.MUTED


static func weather_icon(wet: bool) -> String:
	return "wet" if wet else "dry"


static func weather_tint(wet: bool) -> Color:
	return Color("7fe0e2") if wet else Look.SAND


static func face(id: String) -> Dictionary:
	return Cards.LIST.get(id, SHAPE_FACE)
