extends Node3D
## The captain's table around the islands: chart, frame, still life, lamp and the
## small lives that keep it company. Purely scenery; nothing here can be clicked.
const Look = preload("res://view/look.gd")
const MODELS := "res://assets/models/"
## Game positions of the two flames and the compass, as placed by art/world/props.py.
const LAMP := Vector3(-8.95, 0.10, -4.75)
const CANDLE := Vector3(8.336, -0.705, -6.538)
const LENS := Vector2(8.36, 1.25)
const MOTHS := 4
const MOTES := 80

var lamp_light := OmniLight3D.new()
var needle: Node3D
var moths := MultiMeshInstance3D.new()
var motes := MultiMeshInstance3D.new()
var _chart: ShaderMaterial
var _lens: ShaderMaterial
var _prop: Array[ShaderMaterial] = []
var _flame: ShaderMaterial
var _glass: ShaderMaterial
var _mote: ShaderMaterial
var _moth: ShaderMaterial
var _air := 40.0       # drifting things: mist, cloud shadow, dust, moths
var _fire := 0.0       # flames and the light they throw
var _wing := 0.0       # moths and the compass needle
var _calm := 0.0
var _calm_goal := 0.0
var _still := false
var _low := false


func _ready() -> void:
	_build_chart()
	_build_props()
	_build_life()
	_apply_modes()
	_process(0.0)


## 0 is a lively room, 1 holds its breath. Eases over about half a second.
func set_calm(amount: float) -> void:
	_calm_goal = clampf(amount, 0.0, 1.0)


func set_low(low: bool) -> void:
	_low = low
	_apply_modes()


func set_still(still: bool) -> void:
	_still = still
	_apply_modes()


func _apply_modes() -> void:
	if _chart == null:
		return
	motes.visible = not _low and not _still
	moths.visible = not _still
	for m in [_chart, _lens]:
		m.set_shader_parameter("lite", _low)
	lamp_light.visible = not _low


func _process(delta: float) -> void:
	_calm = move_toward(_calm, _calm_goal, delta * 2.0)
	var ease_off := 1.0 - _calm * 0.65
	if not _still:
		_air += delta * ease_off
		_wing += delta * ease_off
	_fire += delta * (0.25 if _still else 1.0 - _calm * 0.4)
	# Two uneven beats and a rare dip, like a wick that needs trimming.
	var depth := (0.25 if _still else 1.0) * (1.0 - _calm * 0.5)
	var f := sin(_fire * 7.1) * 0.022 + sin(_fire * 12.7 + 1.3) * 0.018 + sin(_fire * 2.3 + sin(_fire * 0.61) * 2.0) * 0.045
	f -= 0.11 * pow(maxf(0.0, sin(_fire * 0.83) * sin(_fire * 1.37 + 0.6)), 6.0)
	var flicker := 1.0 + f * depth
	lamp_light.light_energy = 2.6 * flicker
	for m in [_chart, _lens, _mote]:
		m.set_shader_parameter("air", _air)
	_moth.set_shader_parameter("air", _wing)
	_moth.set_shader_parameter("calm", _calm)
	_flame.set_shader_parameter("fire", _fire)
	for m in _prop + [_chart, _flame, _mote, _moth]:
		m.set_shader_parameter("flicker", flicker)
	_glass.set_shader_parameter("power", flicker)
	if needle:
		# Never quite settles: a slow hunt with a shiver on top.
		var w := _wing
		needle.rotation.y = deg_to_rad(68.0 + 5.0 * sin(w * 0.71) * sin(w * 0.23 + 1.0) + 1.5 * sin(w * 9.0) * maxf(0.0, sin(w * 0.9)))


static func painted(shader: String, model: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % shader)
	m.set_shader_parameter("albedo_tex", load(MODELS + model + "_albedo.png"))
	m.set_shader_parameter("mask_tex", load(MODELS + model + "_mask.png"))
	return m


func _shader(name_: String, textures := {}) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % name_)
	for key in textures:
		m.set_shader_parameter(key, load(MODELS + textures[key] + ".png"))
	return m


func _build_chart() -> void:
	var tex := {"chart_tex": "table_chart", "lines_tex": "table_lines", "grain_tex": "table_grain", "drift_tex": "table_drift"}
	_chart = _shader("chart", tex)
	_lens = _shader("chart_lens", tex)
	_lens.set_shader_parameter("centre", LENS)
	var sheet := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(19.5, 18.0)
	sheet.mesh = plane
	sheet.material_override = _chart
	sheet.position = Vector3(0, Look.TABLE_Y, -0.6)
	sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(sheet)


func _build_props() -> void:
	var frame: Node3D = load(MODELS + "table_frame.glb").instantiate()
	add_child(frame)
	frame.position.y = Look.TABLE_Y
	var wood := painted("table_prop", "table_frame")
	wood.set_shader_parameter("stain", Color(0.62, 0.56, 0.56))
	_mesh(frame, "frame").material_override = wood

	var set_piece: Node3D = load(MODELS + "props.glb").instantiate()
	add_child(set_piece)
	set_piece.position.y = Look.TABLE_Y
	var paint := painted("table_prop", "props")
	_mesh(set_piece, "still").material_override = paint
	needle = _mesh(set_piece, "needle")
	var dart := painted("table_prop", "props_needle")
	(needle as MeshInstance3D).material_override = dart
	(needle as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_prop = [wood, paint, dart]
	_glass = _shader("glass")
	for part in [["chimney", _glass], ["lens", _lens]]:
		var g := _mesh(set_piece, part[0])
		g.material_override = part[1]
		g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	lamp_light.light_color = Color("ffab5e")
	lamp_light.omni_range = 6.5
	lamp_light.omni_attenuation = 1.25
	lamp_light.light_size = 0.0
	lamp_light.light_specular = 1.0
	lamp_light.shadow_enabled = false
	lamp_light.position = LAMP + Vector3(0, 0.35, 0)
	add_child(lamp_light)


func _mesh(root: Node, part: String) -> MeshInstance3D:
	return root.find_child(part, true, false) as MeshInstance3D


func _build_life() -> void:
	_flame = _shader("glass_flame", {"drift_tex": "table_drift"})
	var card := QuadMesh.new()
	card.size = Vector2(2, 2)
	var flames := MultiMeshInstance3D.new()
	flames.multimesh = _many(card, 2)
	for i in 2:
		var at: Vector3 = [LAMP, CANDLE][i]
		var s: float = [0.92, 0.52][i]
		flames.multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * s), at + Vector3(0, 0.22 * s, 0)))
		flames.multimesh.set_instance_custom_data(i, Color([0.13, 0.71][i], [1.0, 0.75][i], [0.35, 1.0][i], 0))
	_place(flames, _flame)

	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	_mote = _shader("mote")
	var speck := QuadMesh.new()
	speck.size = Vector2(1, 1)
	motes.multimesh = _many(speck, MOTES)
	for i in MOTES:
		var a := rng.randf() * TAU
		var r := 0.7 + 4.2 * pow(rng.randf(), 0.8)
		var at := LAMP + Vector3(cos(a) * r, rng.randf_range(-0.9, 1.1), sin(a) * r * 0.8)
		motes.multimesh.set_instance_transform(i, Transform3D(Basis(), at))
		motes.multimesh.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), rng.randf(), rng.randf()))
	_place(motes, _mote)

	_moth = _shader("mote_moth")
	moths.multimesh = _many(_moth_mesh(), MOTHS)
	for i in MOTHS:
		moths.multimesh.set_instance_transform(i, Transform3D())
		moths.multimesh.set_instance_custom_data(i, Color(0.17 + 0.29 * i, [0.62, 0.95, 1.35, 0.78][i], [0.35, 0.05, 0.55, 0.75][i], [1.7, -1.25, 0.85, -2.1][i]))
	_place(moths, _moth)
	for m in [_flame, _mote, _moth]:
		m.set_shader_parameter("lamp_at", lamp_light.position)
	for m in _prop:
		m.set_shader_parameter("lamp_at", lamp_light.position)


func _many(mesh: Mesh, count: int) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = count
	return mm


func _place(node: MultiMeshInstance3D, material: Material) -> void:
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# The shaders move instances, so give culling the whole corner.
	node.custom_aabb = AABB(Vector3(-13, -2, -12), Vector3(26, 6, 18))
	add_child(node)


## Two scalloped wings and a plump body, about 0.16 across. COLOR.r folds the wing.
func _moth_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var wing := [Vector2(0.0, 0.045), Vector2(0.07, 0.085), Vector2(0.125, 0.07), Vector2(0.115, 0.02), Vector2(0.085, -0.005), Vector2(0.09, -0.05), Vector2(0.05, -0.085), Vector2(0.0, -0.04)]
	for s in [-1.0, 1.0]:
		for i in range(1, wing.size() - 1):
			for k in [0, i, i + 1]:
				var p: Vector2 = wing[k]
				st.set_normal(Vector3.UP)
				st.set_color(Color(clampf(p.x * 12.0, 0.0, 1.0), 0.95 if k % 2 == 0 else 0.45, 0))
				st.add_vertex(Vector3(s * maxf(p.x, 0.001), 0.0, p.y) * 0.68)
	var ring := 5
	for i in ring:
		var a := TAU * i / ring
		var b := TAU * (i + 1) / ring
		for tip in [0.075, -0.075]:
			for v in [Vector3(cos(a) * 0.016, sin(a) * 0.016, 0), Vector3(cos(b) * 0.016, sin(b) * 0.016, 0), Vector3(0, 0, tip)]:
				st.set_normal(Vector3.UP)
				st.set_color(Color(0, 0.25, 0))
				st.add_vertex(v * 0.68)
	return st.commit()
