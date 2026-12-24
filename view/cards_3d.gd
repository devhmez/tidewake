extends Node3D
## Real cards. A played card leaves the hand, lands on the island it was aimed at,
## and burns away into the thing it became. Faces are printed once from the same
## Control the hand uses, so both always match.
const Look = preload("res://view/look.gd")
const Cards = preload("res://game/cards.gd")
const Face = preload("res://view/hud/card_face.gd")
const Kit = preload("res://view/hud/kit.gd")
const SHADER = preload("res://shaders/table_card.gdshader")
## Card height on the table, in board units.
const HIGH := 1.42
const FLIGHT := 0.34

var camera: Camera3D
var still := false
var _mats := {}
var _prints := {}
var _mesh := QuadMesh.new()


func _ready() -> void:
	_mesh.size = Vector2(HIGH * Face.SIZE.x / Face.SIZE.y, HIGH)


## Prints every face ahead of time, one viewport each, drawn a single time.
func prepare() -> void:
	if DisplayServer.get_name() == "headless":
		return
	for id in Cards.LIST:
		_print(id)


func _print(id: String) -> Texture2D:
	if _prints.has(id):
		return _prints[id].get_texture()
	var vp := SubViewport.new()
	vp.disable_3d = true
	vp.transparent_bg = true
	vp.size = Vector2i(Face.SIZE * 2.0)
	vp.size_2d_override = Vector2i(Face.SIZE)
	vp.size_2d_override_stretch = true
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	add_child(vp)
	var f := Face.new()
	vp.add_child(f)
	f.show_card(id)
	_prints[id] = vp
	return vp.get_texture()


func _material(id: String, side: int) -> ShaderMaterial:
	var key := "%s%d" % [id, side]
	if not _mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = SHADER
		if DisplayServer.get_name() != "headless":
			m.set_shader_parameter("face", _print(id))
		m.set_shader_parameter("seat", Look.TEAM[side])
		_mats[key] = m
	return _mats[key]


func _make(id: String, side: int) -> MeshInstance3D:
	var c := MeshInstance3D.new()
	c.mesh = _mesh
	c.material_override = _material(id, side)
	c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	c.set_instance_shader_parameter("burn", 0.0)
	c.set_instance_shader_parameter("heat", 0.0)
	c.set_instance_shader_parameter("fade", 1.0)
	add_child(c)
	return c


static func _put(value: float, c: MeshInstance3D, param: String) -> void:
	c.set_instance_shader_parameter(param, value)


## Lying face up, its print turned toward the player, with a hand-placed tilt.
func _flat(at: Vector3, twist: float) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, twist) * Basis(Vector3.RIGHT, -PI * 0.5), at + Vector3.UP * 0.05)


## Facing the camera at a screen point, at the size of a card in the hand.
func _held(at: Vector2, size := 1.0, depth := 30.0) -> Transform3D:
	var high := 2.0 * depth * tan(deg_to_rad(camera.fov * 0.5)) * Face.SIZE.y / camera.get_viewport().get_visible_rect().size.x
	return Transform3D(camera.global_basis.scaled(Vector3.ONE * high / HIGH * size), camera.project_position(at, depth))


static func _blend(a: Transform3D, b: Transform3D, k: float, lift: float) -> Transform3D:
	var basis_a := a.basis.orthonormalized().get_rotation_quaternion()
	var basis_b := b.basis.orthonormalized().get_rotation_quaternion()
	var size := lerpf(a.basis.get_scale().x, b.basis.get_scale().x, k)
	return Transform3D(Basis(basis_a.slerp(basis_b, k)).scaled(Vector3.ONE * size),
			a.origin.lerp(b.origin, k) + Vector3.UP * sin(k * PI) * lift)


## Your card: from where the hand let go of it to the island. `sky` cards never land,
## they burn high over the target. Returns the card and the seconds until contact.
func throw(id: String, from: Vector2, at: Vector3, sky := false) -> Array:
	var c := _make(id, 0)
	var goal := _goal(at, sky)
	if still:
		c.transform = goal
		return [c, _fade_in(c)]
	var start := _held(from)
	c.global_transform = start
	c.create_tween().tween_method(func(k: float): c.global_transform = _blend(start, goal, k, 0.7), 0.0, 1.0, FLIGHT) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	return [c, FLIGHT]


## The rival's card: dealt from the far side face down, turned over and held up long
## enough to read, then played. Returns the card and the seconds until contact.
func reveal(id: String, from: Vector3, at: Vector3, sky := false) -> Array:
	var c := _make(id, 1)
	var goal := _goal(at, sky)
	if still:
		c.transform = goal
		return [c, _fade_in(c) + 0.7]
	var aim := camera.unproject_position(at) - Kit.margin
	var show := _held(Vector2(clampf(aim.x + (330.0 if aim.x < 760.0 else -330.0), 190.0, 1250.0), 330.0) + Kit.margin, 1.02, 27.0)
	var start := Transform3D(Basis(Vector3.UP, 0.3) * Basis(Vector3.RIGHT, PI * 0.5), from)
	c.global_transform = start
	var t := c.create_tween()
	t.tween_method(func(k: float): c.global_transform = _blend(start, show, k, 1.6), 0.0, 1.0, 0.42).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	# A held card is never perfectly still.
	t.tween_method(func(k: float): c.global_transform = show.translated(camera.global_basis.y * sin(k * PI) * 0.10), 0.0, 1.0, 0.86)
	t.tween_method(func(k: float): c.global_transform = _blend(show, goal, k, 0.8), 0.0, 1.0, 0.30).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	return [c, 1.58]


func _goal(at: Vector3, sky: bool) -> Transform3D:
	if sky:
		return Transform3D(camera.global_basis.scaled(Vector3.ONE * 0.9), at)
	return _flat(at, (hash(at) % 100) * 0.003 - 0.15)


func _fade_in(c: MeshInstance3D) -> float:
	_put(0.0, c, "fade")
	c.create_tween().tween_method(_put.bind(c, "fade"), 0.0, 1.0, 0.18)
	return 0.26


## Light climbs through the print, then the paper burns off from the edges.
func consume(c: MeshInstance3D, time := 0.55, delay := 0.0) -> void:
	if not is_instance_valid(c):
		return
	var t := c.create_tween()
	if still:
		t.tween_interval(delay)
		t.tween_method(_put.bind(c, "fade"), 1.0, 0.0, 0.22)
	else:
		t.tween_method(_put.bind(c, "heat"), 0.0, 1.0, maxf(delay, 0.08))
		t.tween_method(_put.bind(c, "burn"), 0.001, 1.0, time)
	t.tween_callback(c.queue_free)


## Drops anything still in flight, for a rematch in the middle of a throw.
func clear() -> void:
	for c in get_children():
		if c is MeshInstance3D:
			c.queue_free()
