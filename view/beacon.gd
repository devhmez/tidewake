extends Node3D
## The brass lighthouse that marks the island worth two light. It climbs out of
## the ground, lights its lens and turns a slow two-armed beam.
const Look = preload("res://view/look.gd")
const MODELS := "res://assets/models/"
const LANTERN := 1.105          # height of the lens
const DEPTH := 1.62             # how far it sinks to be fully hidden
const TURN := 0.62              # radians per second
const REACH := 2.5

var tower: MeshInstance3D
var light := OmniLight3D.new()
var _model: Node3D
var _arms := Node3D.new()
var _bulb: ShaderMaterial
var _beam: ShaderMaterial
var _halo: ShaderMaterial
var _panes: ShaderMaterial
var _lift := 0.0
var _lit := 0.0
var _still := false
var _tween: Tween


func _ready() -> void:
	_model = load(MODELS + "beacon.glb").instantiate()
	add_child(_model)
	tower = _part("tower")
	var paint := ShaderMaterial.new()
	paint.shader = preload("res://shaders/table_tower.gdshader")
	paint.set_shader_parameter("albedo_tex", load(MODELS + "beacon_albedo.png"))
	paint.set_shader_parameter("mask_tex", load(MODELS + "beacon_mask.png"))
	tower.material_override = paint
	_bulb = _shader("glass_crystal", Color("ffc873"))
	_panes = _shader("glass", Color("ffd9a0"))
	_part("bulb").material_override = _bulb
	_part("panes").material_override = _panes
	for p in ["bulb", "panes"]:
		_part(p).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	_beam = _shader("beam", Color("ffdf9e"))
	_beam.set_shader_parameter("drift_tex", load(MODELS + "table_drift.png"))
	var arms := MeshInstance3D.new()
	arms.mesh = _beam_mesh()
	arms.material_override = _beam
	arms.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_arms.add_child(arms)
	_model.add_child(_arms)
	_arms.position.y = LANTERN

	_halo = _shader("beam_halo", Color("ffce84"))
	var card := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(1.5, 1.5)
	card.mesh = quad
	card.material_override = _halo
	card.extra_cull_margin = 1.0
	card.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_model.add_child(card)
	card.position.y = LANTERN

	light.light_color = Color("ffc777")
	light.omni_range = 2.3
	light.omni_attenuation = 1.4
	light.light_specular = 0.6
	light.shadow_enabled = false
	light.position.y = LANTERN + 0.1
	_model.add_child(light)
	_show()


## Climb out of the ground (about 0.7 s) and light the lamp.
func rise(animate: bool) -> void:
	_stop()
	if not animate:
		_pose(1.0, 1.0)
		return
	if _still:
		_pose(1.0, 0.0)
		_tween = create_tween()
		_tween.tween_method(_set_lit, 0.0, 1.0, 0.2)
		return
	_tween = create_tween()
	_tween.tween_method(_set_lift, _lift, 1.0, 0.62).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	# The wick catches with a flash just before the tower settles.
	_tween.parallel().tween_method(_set_lit, _lit, 1.7, 0.16).set_delay(0.46)
	_tween.tween_method(_set_lit, 1.7, 1.0, 0.34).set_ease(Tween.EASE_OUT)


## Put the lamp out and go down (about 0.5 s).
func sink(animate: bool) -> void:
	_stop()
	if not animate:
		_pose(0.0, 0.0)
		return
	_tween = create_tween()
	if _still:
		_tween.tween_method(_set_lit, _lit, 0.0, 0.2)
		_tween.tween_callback(_set_lift.bind(0.0))
		return
	_tween.tween_method(_set_lit, _lit, 0.0, 0.14)
	_tween.parallel().tween_method(_set_lift, _lift, 0.0, 0.46).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN).set_delay(0.06)


## Reduced motion: the beam holds one pose across the island and nothing travels.
func set_still(still: bool) -> void:
	_still = still
	if still:
		_arms.rotation.y = deg_to_rad(28.0)


func _process(delta: float) -> void:
	if _lit <= 0.0:
		return
	if not _still:
		_arms.rotation.y = fmod(_arms.rotation.y + delta * TURN, TAU)
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	# Swell when an arm points at the viewer, as a real lighthouse does.
	var to := cam.global_position - global_position
	var facing := absf(_arms.global_basis.x.dot(Vector3(to.x, 0, to.z).normalized()))
	var sweep := 0.0 if _still else pow(facing, 10.0)
	_halo.set_shader_parameter("power", _lit * (1.0 + sweep * 0.8))
	light.light_energy = _lit * (0.85 + sweep * 0.35)


func _stop() -> void:
	if _tween:
		_tween.kill()
		_tween = null


func _pose(lift: float, lit: float) -> void:
	_lift = lift
	_lit = lit
	_show()


func _set_lift(v: float) -> void:
	_lift = v
	_show()


func _set_lit(v: float) -> void:
	_lit = v
	_show()


func _show() -> void:
	visible = _lift > 0.001
	_model.position.y = (_lift - 1.0) * DEPTH
	# A little stretch on the way up, a little squash as it lands.
	var s := 1.0 + clampf(_lift - 1.0, -0.1, 0.2) * 0.35
	_model.scale = Vector3(1.0 / sqrt(s), s, 1.0 / sqrt(s))
	if is_inside_tree():
		tower.set_instance_shader_parameter("cut_y", global_position.y - 0.20)
	tower.set_instance_shader_parameter("lit", _lit)
	_part("bulb").set_instance_shader_parameter("lit", 0.12 + _lit * 2.2)
	_beam.set_shader_parameter("power", _lit)
	_halo.set_shader_parameter("power", _lit)
	_panes.set_shader_parameter("power", 0.5 + _lit * 0.7)
	_arms.visible = _lit > 0.01
	light.visible = _lit > 0.01
	light.light_energy = _lit * 0.85


func _part(part: String) -> MeshInstance3D:
	return _model.find_child(part, true, false) as MeshInstance3D


func _shader(name_: String, tint: Color) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % name_)
	m.set_shader_parameter("tint", tint)
	return m


## Two opposite cones along X, tipped down a little, narrow at the lens.
func _beam_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var sides := 20
	var rows := 6
	for s in [1.0, -1.0]:
		var ring := func(j: int, k: int) -> Array:
			var t := float(j) / rows
			var a := TAU * k / sides
			var r := lerpf(0.045, 0.36, t)
			var x := 0.05 + REACH * t
			var n := Vector3(-0.12 * s, cos(a), sin(a)).normalized()
			return [Vector3(x * s, cos(a) * r - x * 0.16, sin(a) * r), n, t]
		for j in rows:
			for k in sides:
				var q := [ring.call(j, k), ring.call(j, k + 1), ring.call(j + 1, k + 1), ring.call(j + 1, k)]
				var order := [0, 1, 2, 0, 2, 3] if s > 0 else [0, 2, 1, 0, 3, 2]
				for i in order:
					st.set_normal(q[i][1])
					st.set_uv(Vector2(0, q[i][2]))
					st.add_vertex(q[i][0])
	return st.commit()
