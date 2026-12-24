extends RefCounted
## One shared texture for every small icon, filled on demand like a font's glyph cache.
## Each icon is rasterised at its true pixel size, so it stays sharp at any window scale,
## and a whole line of icons costs one draw call instead of one each.
const EDGE := 512
const GAP := 2

static var _image: Image
static var _texture: ImageTexture
static var _slots := {}
static var _pen := Vector2i(GAP, GAP)
static var _shelf := 0
static var _stale := false
static var _sources := {}


## Draws `id` centred on `at`, `px` logical units wide. `scale` is device pixels per unit.
static func stamp(on: CanvasItem, id: String, at: Vector2, px: float, scale: float, color: Color) -> void:
	var n := maxi(1, roundi(px * scale))
	var slot := _slot(id, n)
	var wide := Vector2.ONE * (n / scale)
	# Snap to whole device pixels: a half-pixel offset would blur a 16 px icon.
	var corner := ((at - wide * 0.5) * scale).round() / scale
	on.draw_texture_rect_region(_texture, Rect2(corner, wide), Rect2(slot), color)


static func _slot(id: String, n: int) -> Rect2i:
	var key := "%s@%d" % [id, n]
	if _slots.has(key):
		return _slots[key]
	if _image == null:
		_image = Image.create(EDGE, EDGE, false, Image.FORMAT_RGBA8)
		_texture = ImageTexture.create_from_image(_image)
	if _pen.x + n + GAP > EDGE:
		_pen = Vector2i(GAP, _pen.y + _shelf + GAP)
		_shelf = 0
	if _pen.y + n + GAP > EDGE:
		# Many window sizes in one sitting: start over, and let every row ask again.
		_image.fill(Color(0, 0, 0, 0))
		_slots.clear()
		_pen = Vector2i(GAP, GAP)
		_shelf = 0
		(Engine.get_main_loop() as SceneTree).call_group_flags(SceneTree.GROUP_CALL_DEFERRED, "hud_rows", "queue_redraw")
	var art := Image.new()
	if not _sources.has(id):
		_sources[id] = load("res://assets/ui/%s.svg" % id).get_source()
	art.load_svg_from_string(_sources[id], n / 64.0)
	art.convert(Image.FORMAT_RGBA8)
	var slot := Rect2i(_pen, art.get_size())
	_image.blit_rect(art, Rect2i(Vector2i.ZERO, art.get_size()), _pen)
	_slots[key] = slot
	_pen.x += n + GAP
	_shelf = maxi(_shelf, n)
	if not _stale:
		_stale = true
		_upload.call_deferred()
	return slot


static func _upload() -> void:
	_stale = false
	_texture.update(_image)
