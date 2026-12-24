extends Node3D
## A Signal Spire. Seat 0 carries a lozenge in a round halo, seat 1 a tall shard
## between four tines, so the owner reads by shape as well as colour.
const Look = preload("res://view/look.gd")
const MODELS := "res://assets/models/"
static var _mats := {}

var side := 0
var body: MeshInstance3D
var crystal: MeshInstance3D
var _model: Node3D
var _ring := MeshInstance3D.new()
var _home := 0.0        # crystal rest height
var _clock := 0.0
var _hover := 1.0       # 0 while the crystal is still on its way
var _drop := 0.0
var _still := false
var _tween: Tween
var _flash: Tween


func setup(p_side: int) -> void:
	side = p_side
	if _model:
		_model.queue_free()
		_ring.queue_free()
		_ring = MeshInstance3D.new()
	_model = load(MODELS + "spire_%d.glb" % side).instantiate()
	add_child(_model)
	body = _model.find_child("body", true, false)
	crystal = _model.find_child("crystal", true, false)
	_home = crystal.position.y
	body.material_override = _material("table_tower")
	crystal.material_override = _material("glass_crystal")
	crystal.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var plane := PlaneMesh.new()
	plane.size = Vector2(1.9, 1.9)
	_ring.mesh = plane
	_ring.material_override = _material("beam_ring")
	_ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_ring.position.y = 0.09
	_ring.visible = false
	add_child(_ring)
	_clock = 1.7 * side + position.x
	_light(1.0)


## Stone set down on stone: a short drop, a dry stop, a ring of light, then the
## crystal finds its seat. About 0.75 s; the stop lands at 0.22 s.
func place(animate: bool) -> void:
	for t in [_tween, _flash]:
		if t:
			t.kill()
	visible = true
	_model.position = Vector3.ZERO
	_model.rotation = Vector3.ZERO
	_model.scale = Vector3.ONE
	_drop = 0.0
	_hover = 1.0
	_flare(0.0)
	if not animate:
		_light(1.0)
		return
	_tween = create_tween()
	if _still:
		_light(0.0)
		_tween.tween_method(_light, 0.0, 1.0, 0.2)
		return
	_light(0.0)
	_hover = 0.0
	_drop = 0.9
	_model.position.y = 1.25
	_model.rotation.z = deg_to_rad(5.0 if side == 0 else -5.0)
	_tween.tween_property(_model, "position:y", 0.0, 0.22).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	_tween.tween_callback(_ripple.bind(1.0, 0.55))
	# It rocks once on its foot and sits.
	_tween.tween_property(_model, "scale", Vector3(1.05, 0.92, 1.05), 0.05)
	_tween.parallel().tween_property(_model, "rotation:z", deg_to_rad(-1.6 if side == 0 else 1.6), 0.07)
	_tween.tween_property(_model, "scale", Vector3.ONE, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_tween.parallel().tween_property(_model, "rotation:z", 0.0, 0.13).set_trans(Tween.TRANS_SINE)
	_tween.parallel().tween_method(func(v: float): _drop = v, 0.9, 0.0, 0.30).set_trans(Tween.TRANS_QUART).set_ease(Tween.EASE_OUT)
	_tween.parallel().tween_method(_light, 0.0, 1.0, 0.26).set_delay(0.10)
	# The stage may already be lending power by now; let that flash stand.
	_tween.tween_callback(func():
		if _flash == null or not _flash.is_running():
			pulse(false))
	_tween.tween_property(self, "_hover", 1.0, 0.5)


## A bright moment while the spire lends its power, about 0.45 s.
func pulse(ring := true) -> void:
	if _flash:
		_flash.kill()
	_flash = create_tween()
	var top := 0.35 if _still else 1.0
	_flash.tween_method(_flare, 0.0, top, 0.07)
	_flash.tween_method(_flare, top, 0.0, 0.38).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	if ring and not _still:
		_ripple(0.55, 0.40)


func set_still(still: bool) -> void:
	_still = still


func _process(delta: float) -> void:
	if crystal == null:
		return
	if not _still:
		_clock += delta
	crystal.position.y = _home + _drop + sin(_clock * 1.55) * 0.018 * _hover
	crystal.rotation.y = _clock * (0.55 if side == 0 else -0.42)


func _ripple(power: float, seconds: float) -> void:
	_ring.visible = true
	_ring.set_instance_shader_parameter("power", power)
	var t := create_tween()
	t.tween_method(func(v: float): _ring.set_instance_shader_parameter("grow", v), 0.0, 1.0, seconds)
	t.tween_callback(func(): _ring.visible = false)


func _light(v: float) -> void:
	body.set_instance_shader_parameter("lit", v)
	crystal.set_instance_shader_parameter("lit", 0.25 + 0.75 * v)


func _flare(v: float) -> void:
	body.set_instance_shader_parameter("flare", v)
	crystal.set_instance_shader_parameter("flare", v)


## One set of materials per seat, shared by every spire on the table.
func _material(shader: String) -> ShaderMaterial:
	var key := "%s/%d" % [shader, side]
	if not _mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/%s.gdshader" % shader)
		if shader == "table_tower":
			m.set_shader_parameter("albedo_tex", load(MODELS + "spire_%d_albedo.png" % side))
			m.set_shader_parameter("mask_tex", load(MODELS + "spire_%d_mask.png" % side))
			m.set_shader_parameter("glow_color", Look.TEAM[side])
		else:
			m.set_shader_parameter("tint", Look.TEAM[side])
		_mats[key] = m
	return _mats[key]
