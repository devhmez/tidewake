extends Node3D
## Every transient effect on the table. Emitters are pooled and ribbons free
## themselves, so nothing accumulates across rematches. Purely decorative: the
## stage decides when an effect plays, the rules decide what happened.
const Look = preload("res://view/look.gd")
const RIBBON = preload("res://shaders/ribbon.gdshader")
const RING = preload("res://shaders/ring.gdshader")
const SHAFT = preload("res://shaders/shaft.gdshader")
const CLOUD = preload("res://shaders/cloud.gdshader")
const COPIES := 3

## Reduced motion: no travelling particles, flashes or large scaling.
var still := false
## Fewer particles for slower machines.
var low := false:
	set(v):
		low = v
		for kind in _pool:
			for e in _pool[kind]:
				e.amount_ratio = 0.45 if low else 1.0

var _view_dir := Vector3(0, sin(deg_to_rad(Look.CAM_PITCH)), cos(deg_to_rad(Look.CAM_PITCH)))
var _mats := {}
var _pool := {}
var _next := {}
var _dot: Texture2D
var _cloud: Node3D
var _cloud_parts: Array[MeshInstance3D] = []
var _ring_mesh := PlaneMesh.new()


func _ready() -> void:
	_ring_mesh.size = Vector2(2, 2)
	var g := Gradient.new()
	g.set_color(0, Color.WHITE)
	g.set_color(1, Color(1, 1, 1, 0))
	g.add_point(0.35, Color(1, 1, 1, 0.75))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(0.5, 0.0)
	t.width = 64
	t.height = 64
	_dot = t
	# kind: count, life, speed min/max, spread, gravity, size, start colour, end colour, additive, damping
	_emitter("splash", 34, 0.75, 1.6, 3.4, 50, -7.0, 0.13, Color("e8ffff"), Color("4fd3de00"), false, 0.2)
	_emitter("dust", 22, 0.95, 0.5, 1.5, 85, 0.25, 0.52, Color("f3d29ab0"), Color("c98f4a00"), false, 1.8)
	_emitter("spark", 28, 0.42, 3.0, 6.0, 180, -5.0, 0.10, Color("fff2c4"), Color("ff7a2e00"), true, 3.0)
	_emitter("ember", 24, 1.2, 0.4, 1.3, 40, 0.9, 0.10, Color("ffc46b"), Color("ff4a1c00"), true, 0.4)
	_emitter("mist", 14, 1.1, 0.5, 1.2, 75, 0.15, 0.75, Color("dcd6ff70"), Color("b9c8ff00"), false, 1.4)
	_emitter("glint", 22, 1.0, 0.5, 1.5, 60, 0.7, 0.11, Color("fff4d0"), Color("ffcf6a00"), true, 0.9)
	_emitter("kelp", 22, 1.1, 0.4, 1.1, 60, 0.8, 0.12, Color("c8ffd9"), Color("3ec98a00"), true, 0.8)
	_shards()
	_build_cloud()
	# Compile every pipeline during loading instead of on first use.
	for kind in _pool:
		_pool[kind][0].position = Vector3(0, -40, 0)
		_pool[kind][0].restart()


func _mat(shader: Shader) -> ShaderMaterial:
	if not _mats.has(shader):
		var m := ShaderMaterial.new()
		m.shader = shader
		_mats[shader] = m
	return _mats[shader]


func _emitter(kind: String, count: int, life: float, v0: float, v1: float, spread: float, gravity: float,
		size: float, from: Color, to: Color, add: bool, damp: float) -> void:
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius = 0.16
	pm.direction = Vector3.UP
	pm.spread = spread
	pm.initial_velocity_min = v0
	pm.initial_velocity_max = v1
	pm.gravity = Vector3(0, gravity, 0)
	pm.damping_min = damp
	pm.damping_max = damp * 1.4
	pm.scale_min = 0.45
	pm.scale_max = 1.25
	var ramp := Gradient.new()
	ramp.set_color(0, from)
	ramp.set_color(1, to)
	ramp.add_point(0.55, from.lerp(to, 0.35))
	var ramp_tex := GradientTexture1D.new()
	ramp_tex.gradient = ramp
	pm.color_ramp = ramp_tex
	var curve := Curve.new()
	curve.add_point(Vector2(0, 0.5))
	curve.add_point(Vector2(0.25, 1.0))
	curve.add_point(Vector2(1, 1.25 if damp > 1.0 and not add else 0.2))
	var curve_tex := CurveTexture.new()
	curve_tex.curve = curve
	pm.scale_curve = curve_tex
	var quad := QuadMesh.new()
	quad.size = Vector2(size, size)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if add else BaseMaterial3D.BLEND_MODE_MIX
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = _dot
	m.disable_receive_shadows = true
	if add:
		m.albedo_color = Color(1.7, 1.7, 1.7)
	quad.material = m
	_register(kind, count, life, pm, quad)


## Glazed fragments left behind by a broken miniature.
func _shards() -> void:
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius = 0.35
	pm.direction = Vector3.UP
	pm.spread = 80
	pm.initial_velocity_min = 1.2
	pm.initial_velocity_max = 3.2
	pm.gravity = Vector3(0, -8, 0)
	pm.angular_velocity_min = -500
	pm.angular_velocity_max = 500
	pm.angle_max = 360
	pm.scale_min = 0.5
	pm.scale_max = 1.3
	pm.particle_flag_rotate_y = true
	var chip := PrismMesh.new()
	chip.size = Vector3(0.10, 0.09, 0.025)
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.roughness = 0.3
	chip.material = m
	_register("shard", 20, 0.8, pm, chip)


func _register(kind: String, count: int, life: float, pm: ParticleProcessMaterial, draw: Mesh) -> void:
	_pool[kind] = []
	_next[kind] = 0
	for k in COPIES:
		var e := GPUParticles3D.new()
		e.amount = count
		e.lifetime = life
		e.one_shot = true
		e.explosiveness = 0.92
		e.emitting = false
		# Each copy owns its material so a tint never leaks between copies.
		e.process_material = pm.duplicate()
		e.draw_pass_1 = draw
		e.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		e.visibility_aabb = AABB(Vector3(-4, -3, -4), Vector3(8, 8, 8))
		add_child(e)
		_pool[kind].append(e)


## Fire one pooled emitter at a table-space point.
func burst(kind: String, at: Vector3, tint := Color.WHITE, direction := Vector3.UP) -> void:
	if still:
		return
	var e: GPUParticles3D = _pool[kind][_next[kind]]
	_next[kind] = (_next[kind] + 1) % COPIES
	e.position = at
	var pm: ParticleProcessMaterial = e.process_material
	pm.color = tint
	pm.direction = direction
	e.restart()


# --- ribbons ---------------------------------------------------------------

## Builds a strip facing the camera along `points`, `width` at its middle.
func _strip(points: PackedVector3Array, width: float, taper := true) -> ArrayMesh:
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var n := points.size()
	for k in n:
		var a := points[maxi(k - 1, 0)]
		var b := points[mini(k + 1, n - 1)]
		var side := (b - a).cross(_view_dir).normalized()
		var t := float(k) / (n - 1)
		var w := width * (sin(PI * clampf(t * 0.9 + 0.08, 0, 1)) if taper else 1.0)
		v.append(points[k] + side * w)
		v.append(points[k] - side * w)
		uv.append(Vector2(t, 0))
		uv.append(Vector2(t, 1))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_TEX_UV] = uv
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLE_STRIP, arrays)
	return mesh


## Sends light along a curve. Returns the seconds until the head arrives.
func ribbon(points: PackedVector3Array, tint: Color, width: float, time: float, tail := 0.45, grain := 0.0,
		delay := 0.0, taper := true) -> float:
	if still:
		return 0.0
	var m := MeshInstance3D.new()
	m.mesh = _strip(points, width, taper)
	m.material_override = _mat(RIBBON)
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)
	m.set_instance_shader_parameter("tint", tint)
	m.set_instance_shader_parameter("tail", tail)
	m.set_instance_shader_parameter("grain", grain)
	m.set_instance_shader_parameter("head", 0.0)
	var tw := m.create_tween()
	if delay > 0:
		tw.tween_interval(delay)
	tw.tween_method(func(x): m.set_instance_shader_parameter("head", x), 0.0, 1.0, time) \
			.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_method(func(x): m.set_instance_shader_parameter("head", x), 1.0, 1.0 + tail, time * tail)
	tw.tween_callback(m.queue_free)
	return delay + time


static func arc(a: Vector3, b: Vector3, lift: float, bow := Vector3.ZERO, n := 28) -> PackedVector3Array:
	var pts := PackedVector3Array()
	for k in n + 1:
		var t := float(k) / n
		pts.append(a.lerp(b, t) + (Vector3.UP * lift + bow) * (4.0 * t * (1.0 - t)))
	return pts


## The weather pulse: a braided pair of trails from the changed island to a crew.
func pulse(from: Vector3, to: Vector3, wet: bool) -> float:
	var tint := Color("5ff0ff") if wet else Color("ffb347")
	var span := from.distance_to(to)
	var time := clampf(0.26 + span * 0.035, 0.3, 0.55)
	ribbon(arc(from, to, 0.55 + span * 0.07), tint, 0.20, time, 0.5, 0.0)
	ribbon(arc(from, to, 0.40 + span * 0.05, Vector3(0, 0, 0.35)), tint, 0.12, time * 1.05, 0.4, 1.0)
	return ribbon(arc(from, to, 0.70 + span * 0.08, Vector3(0, 0, -0.3)), tint, 0.09, time * 1.1, 0.4, 1.0) * 0.9


func ring(at: Vector3, tint: Color, radius: float, time := 0.5) -> void:
	if still:
		return
	var m := MeshInstance3D.new()
	m.mesh = _ring_mesh
	m.material_override = _mat(RING)
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)
	m.position = at
	m.scale = Vector3(radius, 1, radius)
	m.set_instance_shader_parameter("tint", tint)
	var tw := m.create_tween()
	tw.tween_method(func(x): m.set_instance_shader_parameter("grow", x), 0.0, 1.0, time) \
			.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_callback(m.queue_free)


func shaft(at: Vector3, tint: Color, radius: float, height: float, attack: float, hold: float, release: float) -> void:
	if still:
		return
	var c := CylinderMesh.new()
	c.top_radius = radius * 0.8
	c.bottom_radius = radius
	c.height = height
	c.cap_top = false
	c.cap_bottom = false
	c.radial_segments = 32
	c.rings = 1
	var m := MeshInstance3D.new()
	m.mesh = c
	m.material_override = _mat(SHAFT)
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)
	m.position = at + Vector3.UP * height * 0.5
	m.set_instance_shader_parameter("tint", tint)
	var tw := m.create_tween()
	var fade := func(x): m.set_instance_shader_parameter("fade", x)
	tw.tween_method(fade, 0.0, 1.0, attack)
	tw.tween_interval(hold)
	tw.tween_method(fade, 1.0, 0.0, release)
	tw.tween_callback(m.queue_free)


# --- cards -----------------------------------------------------------------

func _build_cloud() -> void:
	_cloud = Node3D.new()
	add_child(_cloud)
	var ball := SphereMesh.new()
	ball.radial_segments = 20
	ball.rings = 12
	for spec in [[0, 0, 0, 0.62], [-0.62, -0.06, 0.05, 0.46], [0.60, -0.04, 0.0, 0.50], [-0.26, 0.26, -0.05, 0.44],
			[0.30, 0.27, 0.02, 0.40], [1.02, -0.14, 0.04, 0.29], [-1.02, -0.15, 0.0, 0.27], [0.06, -0.05, 0.42, 0.42]]:
		var m := MeshInstance3D.new()
		m.mesh = ball
		m.position = Vector3(spec[0], spec[1], spec[2])
		m.scale = Vector3.ONE * spec[3] * 2.0 * Vector3(1, 0.78, 0.9)
		m.material_override = _mat(CLOUD)
		# The spotlight on the island must not bleach the storm above it.
		m.layers = 4
		_cloud.add_child(m)
		_cloud_parts.append(m)
	_cloud.hide()


## Cloudburst: a cloud gathers over the island and pours. The source is on screen
## within a quarter second, before any water moves.
func rain(at: Vector3) -> void:
	if still:
		return
	_cloud.show()
	_cloud.position = at + Vector3(0, 2.5, -0.35)
	_cloud.scale = Vector3.ONE * 0.6
	var tw := _cloud.create_tween().set_parallel()
	tw.tween_property(_cloud, "scale", Vector3.ONE * 1.12, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_method(_cloud_fade, 0.0, 1.0, 0.22)
	tw.tween_method(_cloud_fade, 1.0, 0.0, 0.45).set_delay(1.0)
	tw.tween_property(_cloud, "scale", Vector3.ONE * 0.9, 0.45).set_delay(1.0)
	tw.chain().tween_callback(_cloud.hide)
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var drops := 14 if low else 26
	for k in drops:
		var x := rng.randf_range(-1.35, 1.35)
		var z := rng.randf_range(-1.0, 1.0)
		var top := at + Vector3(x, 2.25, z - 0.2)
		ribbon(PackedVector3Array([top, top.lerp(at + Vector3(x - 0.1, 0.05, z), 0.5), at + Vector3(x - 0.1, 0.05, z)]),
				Color("a9efffcc"), 0.028, 0.16, 0.55, 0.0, 0.16 + rng.randf() * 0.72, false)
	for k in 3:
		get_tree().create_timer(0.3 + k * 0.2).timeout.connect(
				burst.bind("splash", at + Vector3([-0.8, 0.7, 0.0][k], 0.05, [0.5, -0.4, 1.0][k]), Color(1, 1, 1, 0.8)))


func _cloud_fade(x: float) -> void:
	for m in _cloud_parts:
		m.set_instance_shader_parameter("fade", x)
		m.set_instance_shader_parameter("charge", x)


## Sunbreak: a shaft of sun and a ring of heat.
func sun(at: Vector3) -> void:
	shaft(at, Color("ffd98a66"), 1.9, 5.0, 0.22, 0.55, 0.5)
	shaft(at, Color("fff0c855"), 0.9, 5.4, 0.16, 0.45, 0.4)
	burst("ember", at + Vector3(0, 0.2, 0), Color.WHITE)
	if not still:
		get_tree().create_timer(0.26).timeout.connect(ring.bind(at + Vector3.UP * 0.1, Color("ffc164"), 2.5, 0.6))


## Shape: the creature exhales its own weather.
func breath(at: Vector3, wet: bool) -> void:
	ring(at + Vector3.UP * 0.08, Color("6fefff") if wet else Color("ffb75e"), 1.9, 0.55)
	burst("mist" if wet else "dust", at + Vector3.UP * 0.4)
	burst("splash" if wet else "ember", at + Vector3.UP * 0.3)


func summon(at: Vector3, side: int, wet: bool) -> void:
	shaft(at, Color(Look.TEAM[side], 0.42), 0.72, 3.4, 0.12, 0.10, 0.38)
	ring(at + Vector3.UP * 0.05, Look.TEAM[side], 1.15, 0.5)
	burst("splash" if wet else "dust", at + Vector3.UP * 0.08)
	burst("glint", at + Vector3.UP * 0.4)


## Starfall. Returns the seconds until impact.
func star(at: Vector3) -> float:
	var hit := at + Vector3.UP * 0.55
	var from := at + Vector3(-3.4, 6.2, -2.4)
	ribbon(arc(from, hit, 0.2), Color("fff1c2"), 0.24, 0.34, 0.75, 0.0)
	return ribbon(arc(from + Vector3(0.2, 0.2, 0), hit, 0.4), Color("ffbf5e"), 0.13, 0.34, 0.6, 1.0)


func star_hit(at: Vector3) -> void:
	burst("spark", at + Vector3.UP * 0.55)
	burst("glint", at + Vector3.UP * 0.55)
	ring(at + Vector3.UP * 0.08, Color("ffdc8f"), 1.5, 0.45)


## Kelp Wrap: two ribbons wind up around the crew.
func wrap(at: Vector3) -> void:
	for strand in 2:
		var pts := PackedVector3Array()
		for k in 41:
			var t := k / 40.0
			var a := t * TAU * 2.1 + strand * PI
			pts.append(at + Vector3(cos(a) * lerpf(0.95, 0.45, t), 0.05 + t * 1.45, sin(a) * lerpf(0.95, 0.45, t)))
		ribbon(pts, Color("66f2a6"), 0.12, 0.62, 0.6, 0.0, strand * 0.06, false)
	burst("kelp", at + Vector3.UP * 0.5)


## Crosswind between two crew slots.
func gust(a: Vector3, b: Vector3) -> void:
	for k in 5:
		var lane := (k - 2) * 0.26
		ribbon(arc(a + Vector3(0, 0.3 + k * 0.12, lane), b + Vector3(0, 0.3 + k * 0.12, lane), 0.6 + k * 0.13),
				Color("d8f6ff88"), 0.07, 0.5, 0.35, 0.0, k * 0.045)


# --- clash -----------------------------------------------------------------

## A signature slash for each species, drawn across the point of contact.
func strike(id: String, from: Vector3, to: Vector3) -> void:
	var dir := (to - from).normalized()
	var side := dir.cross(Vector3.UP).normalized()
	var mid := to + Vector3.UP * 0.6
	match id:
		"ray":
			ribbon(arc(mid - side * 0.95 + Vector3.UP * 0.5, mid + side * 0.95 - Vector3.UP * 0.1, 0.1, dir * 0.55),
					Color("6fe9ff"), 0.24, 0.13, 0.9)
			burst("splash", mid, Color.WHITE, dir)
		"ram":
			ribbon(arc(from + Vector3.UP * 0.55, mid, 0.05), Color("ff8a3a"), 0.34, 0.12, 0.9)
			burst("ember", mid, Color.WHITE, dir)
		"turtle":
			var pts := PackedVector3Array()
			for k in 25:
				var a := k / 24.0 * TAU * 0.9
				pts.append(mid - dir * 0.25 + (side * cos(a) + dir * sin(a)) * 0.75)
			ribbon(pts, Color("7dffc9"), 0.15, 0.2, 0.8, 0.0, 0.0, false)
			burst("splash", mid, Color.WHITE, dir)
		"fox":
			for k in 3:
				var o := side * (k - 1) * 0.24
				ribbon(arc(mid + o + Vector3.UP * 0.55, mid + o - Vector3.UP * 0.4 + dir * 0.15, 0.0, dir * 0.2),
						Color("ffd07a"), 0.09, 0.11, 0.9, 0.0, k * 0.02)
			burst("dust", mid, Color(1, 1, 1, 0.8), dir)
		"owl":
			for k in 2:
				var s := side * (1 if k == 0 else -1)
				ribbon(arc(mid + s * 0.9 - dir * 0.3, mid - s * 0.15 + dir * 0.1, 0.15, dir * 0.35), Color("cfc2ff"), 0.22, 0.14, 0.9)
			burst("mist", mid, Color.WHITE, dir)
		"beetle":
			ribbon(arc(mid - Vector3.UP * 0.55 - dir * 0.1, mid + Vector3.UP * 0.85 - dir * 0.2, 0.0, dir * 0.6),
					Color("ff9a52"), 0.26, 0.13, 0.9)
			burst("ember", mid, Color.WHITE, dir)


func impact(at: Vector3, weight: float) -> void:
	burst("spark", at, Color.WHITE)
	ring(at - Vector3.UP * 0.45, Color("fff0cf"), 0.9 + weight * 0.22, 0.4)


func guard(at: Vector3, facing: Vector3) -> void:
	if still:
		return
	var side := facing.cross(Vector3.UP).normalized()
	for k in 2:
		var pts := PackedVector3Array()
		for j in 25:
			var a := lerpf(-1.15, 1.15, j / 24.0)
			pts.append(at + facing * cos(a) * (0.72 + k * 0.1) + side * sin(a) * (0.85 + k * 0.08) + Vector3.UP * (0.3 + k * 0.4))
		ribbon(pts, Color("9fe6ff"), 0.13, 0.2, 1.0, 0.0, k * 0.03, false)
	burst("glint", at + facing * 0.7 + Vector3.UP * 0.6)


func breakup(at: Vector3, tint: Color) -> void:
	burst("shard", at + Vector3.UP * 0.5, tint)
	burst("dust", at + Vector3.UP * 0.2, Color(1, 1, 1, 0.6))


## Light leaving an island for the score. Returns seconds until the last arrival.
func motes(from: Vector3, to: Vector3, count: int, tint: Color) -> float:
	var last := 0.0
	for k in count:
		var start := from + Vector3(0.35 * (k * 2 - (count - 1)), 0.5, 0)
		var pts := arc(start, to, 0.0, Vector3(0.9 * (1 if k % 2 == 0 else -1), 0, 0))
		ribbon(pts, tint, 0.17, 0.62, 0.4, 0.0, k * 0.16)
		last = ribbon(pts, Color("fff6dc"), 0.09, 0.62, 0.2, 0.0, k * 0.16)
		burst("glint", start)
	return last


## Live transient nodes, for leak checks.
func live_count() -> int:
	var fixed := 1 + _pool.size() * COPIES
	return get_child_count() - fixed
