extends Node3D
## The keeper's lamp room around the far side of the table. It answers the board:
## weather outside the three windows, bottled weather on the shelves, and every lamp
## in the room follow `set_weather` and `surge`. Nothing here is lit by the scene and
## nothing here casts a shadow; all light is baked per lamp and mixed in the shaders.
const Look = preload("res://view/look.gd")
const MODELS := "res://assets/models/"
const TURN := 2.0                  # seconds for a change of weather
const HOOK := Vector3(-8.2, 17.0, -19.0)
const JAR_KINDS := {"storm": 0, "sunset": 1, "fog": 2, "aurora": 3, "snow": 4, "stars": 5}
const JAR_TINT := [Vector3(0.35, 0.50, 1.0), Vector3(1.0, 0.42, 0.16), Vector3(0.50, 0.62, 0.68), Vector3(0.18, 0.95, 0.62), Vector3(0.55, 0.72, 1.0), Vector3(1.0, 0.72, 0.32)]
const WINDOWS := [-0.5308, 0.0, 0.5308]
const DUST := 72
## Every lamp in a dry night and in a wet one. Linear light, already times strength.
const DRY := {
	"c_lamp": Vector3(0.345, 0.150, 0.055), "c_ember": Vector3(1.25, 0.34, 0.075), "c_storm": Vector3(1.00, 0.455, 0.145),
	"c_left": Vector3(0.115, 0.190, 0.60), "c_mid": Vector3(0.115, 0.190, 0.62), "c_right": Vector3(0.24, 0.38, 1.02),
	"c_lens": Vector3(0.50, 0.315, 0.130), "c_low": Vector3(0.12, 0.19, 0.42), "c_fill": Vector3(0.022, 0.021, 0.044),
	"haze": Vector3(0.0032, 0.0050, 0.0175),
}
const WET := {
	"c_lamp": Vector3(0.24, 0.118, 0.052), "c_ember": Vector3(1.30, 0.34, 0.075), "c_storm": Vector3(0.86, 0.41, 0.145),
	"c_left": Vector3(0.050, 0.310, 0.470), "c_mid": Vector3(0.055, 0.335, 0.500), "c_right": Vector3(0.060, 0.365, 0.540),
	"c_lens": Vector3(0.36, 0.27, 0.135), "c_low": Vector3(0.0, 0.0, 0.0), "c_fill": Vector3(0.006, 0.034, 0.052),
	"haze": Vector3(0.0016, 0.0125, 0.0200),
}

## Emitted when lightning strikes outside, 0 to 1, for whoever keeps the thunder.
signal flashed(strength: float)

var on_screen := true
var wetness := 0.0

var _body := Node3D.new()
var _watch := VisibleOnScreenNotifier3D.new()
var _mats: Array[ShaderMaterial] = []
var _window: ShaderMaterial
var _jar: ShaderMaterial
var _lens: ShaderMaterial
var _air: ShaderMaterial
var _glow: ShaderMaterial
var _air_sheet: MeshInstance3D
var _lantern: Node3D
var _needle: Node3D
var _needle_rest := Basis()
var _needle_at := 0.0
var _needle_speed := 0.0
var _from := 0.0
var _goal := 0.0
var _turn := 1.0
var _surges: Array[Dictionary] = []
var _calm := 0.0
var _calm_goal := 0.0
var _low := false
var _still := false
var _clock := 0.0
var _fire := 0.0
var _gale := 0.0
var _rain := 0.0
var _left_at := 0
var _light := DRY.duplicate()
var _hint := {}
var _rng := RandomNumberGenerator.new()
var _built := false


func setup() -> void:
	if _built:
		return
	_built = true
	_rng.seed = 41
	add_child(_body)
	var model: Node3D = load(MODELS + "room.glb").instantiate()
	_body.add_child(model)
	var noise: Texture2D = load(MODELS + "room_noise.png")
	var shell := _painted("room_shell", noise)
	var props := _painted("room_props", noise)
	_window = _shader("room_window", noise)
	_lens = _shader("room_lens", noise)
	_jar = _shader("room_jar", noise)
	_air = _shader("room_air", noise)
	_air.set_shader_parameter("gobo_tex", load(MODELS + "room_gobo.png"))
	_glow = _shader("room_glow", noise)
	_dress(model, "shell", shell)
	_dress(model, "still", props)
	_lantern = _dress(model, "lantern", props)
	_needle = _dress(model, "needle", props)
	_needle_rest = _needle.basis
	_dress(model, "panes", _window)
	_dress(model, "lens", _lens)
	_build_jars(model)
	_build_air()
	# Only the part above the table's horizon counts: the play camera never sees it.
	_watch.aabb = AABB(Vector3(-32, -6.4, -32), Vector3(64, 30, 11))
	add_child(_watch)
	_watch.screen_entered.connect(_seen.bind(true))
	_watch.screen_exited.connect(_seen.bind(false))
	step(0.0)
	_first_look.call_deferred()


## A room that starts out of frame never gets an exit signal.
func _first_look() -> void:
	for i in 3:
		await get_tree().process_frame
	if is_instance_valid(_watch) and not _watch.is_on_screen():
		_seen(false)


func _seen(yes: bool) -> void:
	if yes == on_screen:
		return
	on_screen = yes
	_body.visible = yes
	set_process(yes)
	if yes:
		_catch_up()
	else:
		_left_at = Time.get_ticks_msec()


## Lives through the time spent out of sight. Also called before anything new begins
## there, or a card played just before the camera turns would be over on arrival.
func _catch_up() -> void:
	var now := Time.get_ticks_msec()
	step((now - _left_at) / 1000.0)
	_left_at = now


## Call right before a hard cut to a camera that sees the room. The engine only notices
## one frame late, which would show an empty wall of dark. Swoops do not need it.
func wake() -> void:
	_seen(true)
	_first_look()


## 0 every island dry, 1 every island wet.
func set_weather(wet: float, animate := true) -> void:
	wet = clampf(wet, 0.0, 1.0)
	if _built and not on_screen:
		_catch_up()
	if not animate:
		wetness = wet
		_from = wet
		_goal = wet
		_turn = 1.0
		_needle_at = _needle_goal()
		_needle_speed = 0.0
		return
	if is_equal_approx(wet, _goal):
		return
	_from = wetness
	_goal = wet
	_turn = 0.0


## A card that changes the whole room for a moment: storm, sun, star, win or lose.
func surge(kind: String, seconds := 3.0) -> void:
	if _built and not on_screen:
		_catch_up()
	var s := {"kind": kind, "t": 0.0, "span": maxf(seconds, 0.6), "hits": [], "seed": _rng.randf() * 10.0}
	for old in _surges:
		if old.kind == kind:        # a second bolt restarts the storm instead of stacking it
			s.t = minf(old.t, 0.15 * s.span)
			_surges.erase(old)
			break
	if kind == "storm":
		var at := 0.06
		while at < s.span * 0.72:
			s.hits.append({"at": at, "power": _rng.randf_range(0.65, 1.0) if at > 0.1 else 1.0, "where": _rng.randf_range(-0.62, 0.30), "told": false})
			at += _rng.randf_range(0.45, 1.05)
	_surges.append(s)


func set_calm(amount: float) -> void:
	_calm_goal = clampf(amount, 0.0, 1.0)


func set_low(on: bool) -> void:
	_low = on
	if _built:
		_window.set_shader_parameter("lite", on)
		step(0.0)


func set_still(on: bool) -> void:
	_still = on
	if _built:
		step(0.0)


## How the scene's own lights could follow the room: multiply the key by `key`, tint the
## rim and ambient with the colours, and add `flash` to the rim for a moment.
func light_hint() -> Dictionary:
	return _hint


func _process(delta: float) -> void:
	step(delta)


## Moves the room on by `delta` seconds. Called every frame while it is in sight.
func step(delta: float) -> void:
	_calm = move_toward(_calm, _calm_goal, delta * 2.0)
	if _turn < 1.0:
		_turn = minf(1.0, _turn + delta / TURN)
		wetness = lerpf(_from, _goal, smoothstep(0.0, 1.0, _turn))
	var ease_off := 1.0 - _calm * 0.6
	var moving := 0.0 if _still else 1.0
	_clock += delta * ease_off * moving
	_gale += delta * ease_off * lerpf(1.0, 2.6, wetness) * moving
	_rain += delta * ease_off * moving
	_fire += delta * (1.0 - _calm * 0.4) * moving
	_mix(delta)
	_swing(delta)


func _mix(delta: float) -> void:
	var w := smoothstep(0.0, 1.0, wetness)
	for key in DRY:
		_light[key] = DRY[key].lerp(WET[key], w)
	# Each flame has its own trembling.
	var tremble := 0.0 if _still else 1.0 - _calm * 0.5
	var f := _fire
	_light.c_lamp *= 1.0 + tremble * (sin(f * 7.1) * 0.022 + sin(f * 12.7 + 1.3) * 0.018 + sin(f * 2.3 + sin(f * 0.61) * 2.0) * 0.040)
	_light.c_ember *= 1.0 + tremble * (sin(f * 1.7) * 0.10 + sin(f * 5.3 + sin(f * 0.9) * 2.0) * 0.07)
	_light.c_storm *= 1.0 + tremble * (sin(f * 9.3 + 2.0) * 0.030 + sin(f * 3.1 + sin(f * 0.47) * 3.0) * lerpf(0.045, 0.10, w))
	var out := {"flash": 0.0, "bolt": 0.0, "strike": Vector2(-0.3, 3.0), "gloom": 0.0, "sun": 0.0, "star": 0.0, "dusk": 1.0, "flare": 0.0, "jars": 1.0,
		"blaze": 0.0, "turn": _clock * 0.12, "sweep": Vector4.ZERO, "dust": 0.0, "shaft": Vector3(0.012, 0.022, 0.058) * (1.0 - w), "key": 1.0}
	var streaks: Array[Vector4] = [Vector4.ZERO, Vector4.ZERO, Vector4.ZERO, Vector4.ZERO, Vector4.ZERO]
	var kept: Array[Dictionary] = []
	for s in _surges:
		s.t += delta
		if s.t >= s.span:
			continue
		kept.append(s)
		match s.kind:
			"storm": _storm(s, out)
			"sun": _sun(s, out)
			"star": _star(s, out, streaks)
			"win": _win(s, out)
			"lose": _lose(s, out)
	_surges = kept
	for key in _light:
		for m in _mats:
			m.set_shader_parameter(key, _light[key])
	for m in _mats:
		m.set_shader_parameter("clock", _clock)
		m.set_shader_parameter("fire", _fire)
	_window.set_shader_parameter("wet", wetness)
	_window.set_shader_parameter("gale", _gale)
	_window.set_shader_parameter("rain", _rain)
	_window.set_shader_parameter("flash", out.flash)
	_window.set_shader_parameter("bolt", out.bolt)
	_window.set_shader_parameter("strike", out.strike)
	_window.set_shader_parameter("gloom", out.gloom)
	_window.set_shader_parameter("sun", out.sun)
	_window.set_shader_parameter("star", out.star)
	_window.set_shader_parameter("streaks", streaks)
	_window.set_shader_parameter("dusk", out.dusk)
	_jar.set_shader_parameter("flare", out.flare)
	_jar.set_shader_parameter("glow", out.jars)
	_lens.set_shader_parameter("blaze", out.blaze)
	_lens.set_shader_parameter("turn", out.turn)
	_glow.set_shader_parameter("jar_glow", (0.085 + 0.30 * out.flare) * out.jars)
	_glow.set_shader_parameter("dust", 0.0 if _low or _still else out.dust)
	_air_sheet.visible = not _low and (out.shaft.length() > 0.003 or out.sweep.z > 0.003)
	_air.set_shader_parameter("shaft", out.shaft)
	_air.set_shader_parameter("sweep", out.sweep)
	_hint = {"key": out.key, "flash": out.flash, "wet": wetness,
		"rim": Color("7fb0ff").lerp(Color("6fd2d0"), w).lerp(Color("ffb04a"), out.sun).lerp(Color("ffe0a0"), out.star * 0.7),
		"rim_power": 1.0 + out.flash * 2.0 + out.sun * 1.6 + out.star * 0.8 + out.blaze * 0.6,
		"ambient": Color("8ea6de").lerp(Color("7fb9c4"), w).lerp(Color("ffb07a"), out.sun * 0.6)}


## Rise and fall inside a surge, as fractions of its length.
static func _arc(t: float, rise: float, fall: float) -> float:
	return smoothstep(0.0, rise, t) * (1.0 - smoothstep(fall, 1.0, t))


func _dim(keep: float, but: Array = []) -> void:
	for key in _light:
		if not but.has(key):
			_light[key] *= keep


func _storm(s: Dictionary, out: Dictionary) -> void:
	var x: float = s.t / s.span
	var a := _arc(x, 0.25, 0.60) if _still else _arc(x, 0.06, 0.68)
	out.gloom = maxf(out.gloom, a)
	_light.c_lamp *= 1.0 - 0.90 * a
	_light.c_ember *= 1.0 - 0.62 * a
	_light.c_storm *= 1.0 - 0.74 * a
	_light.c_lens *= 1.0 - 0.85 * a
	var blue := Vector3(0.055, 0.125, 0.42)
	for key in ["c_left", "c_mid", "c_right"]:
		_light[key] = _light[key].lerp(blue, a)
	_light.c_low *= 1.0 - a
	_light.c_fill = _light.c_fill.lerp(Vector3(0.009, 0.020, 0.072), a)
	_light.haze = _light.haze.lerp(Vector3(0.0030, 0.0090, 0.0370), a)
	out.shaft *= 1.0 - a
	out.key = minf(out.key, 1.0 - 0.35 * a)
	out.flare = maxf(out.flare, 0.50 * a)
	if _still:
		_light.c_left += Vector3(0.10, 0.17, 0.32) * a
		_light.c_mid += Vector3(0.10, 0.17, 0.32) * a
		return
	for h in s.hits:
		var age: float = s.t - h.at
		if age < 0.0 or age > 1.1:
			continue
		if not h.told:
			h.told = true
			flashed.emit(h.power)
		# One stroke, a stutter, then the cloud keeps glowing for a while.
		var f: float = h.power * (exp(-age * 9.0) + 0.75 * exp(-absf(age - 0.13) * 26.0) + 0.45 * exp(-absf(age - 0.24) * 22.0) + 0.16 * exp(-age * 2.6))
		out.flash = maxf(out.flash, f)
		if h.power > 0.8:
			out.bolt = maxf(out.bolt, clampf(1.0 - age / 0.30, 0.0, 1.0))
		out.strike = Vector2(h.where, 3.0 + h.where * 17.0)
	if out.flash > 0.0:
		var cold: Vector3 = Vector3(0.42, 0.80, 1.95) * out.flash
		var keys := ["c_left", "c_mid", "c_right"]
		for i in 3:
			_light[keys[i]] += cold * (0.35 + 0.9 * exp(-pow((out.strike.x - WINDOWS[i]) / 0.42, 2.0)))
		_light.haze += Vector3(0.004, 0.010, 0.030) * out.flash
		out.shaft += Vector3(0.050, 0.100, 0.260) * out.flash
		out.flare = maxf(out.flare, 0.42 + 0.75 * out.flash)


func _sun(s: Dictionary, out: Dictionary) -> void:
	var x: float = s.t / s.span
	var a := _arc(x, 0.30, 0.55)
	out.sun = maxf(out.sun, a)
	_light.c_left = _light.c_left.lerp(Vector3(1.15, 0.38, 0.105), a)
	_light.c_mid = _light.c_mid.lerp(Vector3(1.55, 0.54, 0.145), a)
	_light.c_right = _light.c_right.lerp(Vector3(2.7, 1.05, 0.30), a)
	_light.c_low = _light.c_low.lerp(Vector3(6.2, 2.7, 0.80), a)
	_light.c_fill = _light.c_fill.lerp(Vector3(0.060, 0.024, 0.024), a)
	_light.c_lens += Vector3(1.15, 0.58, 0.19) * a
	_light.haze = _light.haze.lerp(Vector3(0.050, 0.017, 0.013), a)
	out.shaft = out.shaft.lerp(Vector3(0.66, 0.265, 0.070), a)
	out.dust = maxf(out.dust, a)
	out.jars *= 1.0 - 0.35 * a


func _star(s: Dictionary, out: Dictionary, streaks: Array[Vector4]) -> void:
	var x: float = s.t / s.span
	var a := _arc(x, 0.10, 0.70)
	out.star = maxf(out.star, a)
	_light.c_lamp *= 1.0 - 0.25 * a
	var gold := Vector3(2.3, 1.55, 0.72)
	var keys := ["c_left", "c_mid", "c_right"]
	if _still:
		# No travel: three stars hang in the sky and the room warms and cools once.
		a = _arc(x, 0.35, 0.60)
		for i in 3:
			streaks[i] = Vector4([-0.46, 0.10, 0.60][i], [0.24, 0.31, 0.27][i], 0.34, a * 0.8)
			_light[keys[i]] += gold * a * 0.42
		return
	var flight: float = maxf(0.55, s.span * 0.30)
	for i in 5:
		var start: float = (s.span - flight) * (float(i) / 5.0 + 0.03 * sin(s.seed + i * 2.0))
		var k: float = (s.t - start) / flight
		if k < 0.0 or k > 1.25:
			continue
		var th := lerpf(-1.0, 1.30, k)
		var h: float = [0.27, 0.062, 0.33, 0.056, 0.29][i]
		if i % 2 == 0:
			h -= (th + 0.2) * 0.20
		var power := smoothstep(0.0, 0.08, k) * (1.0 - smoothstep(1.05, 1.25, k))
		streaks[i] = Vector4(th, h, 0.70, power)
		for j in 3:
			_light[keys[j]] += gold * power * exp(-pow((th - 0.10 - WINDOWS[j]) / 0.24, 2.0)) * 0.95
		_light.c_low += gold * power * 0.35 * exp(-pow((th - 0.41) / 0.3, 2.0))
	out.shaft += Vector3(0.080, 0.052, 0.024) * a
	out.dust = maxf(out.dust, 0.35 * a)


func _win(s: Dictionary, out: Dictionary) -> void:
	var x: float = s.t / s.span
	var a := _arc(x, 0.40, 0.62) if _still else _arc(x, 0.16, 0.72)
	out.blaze = maxf(out.blaze, a)
	_light.c_lens += Vector3(2.3, 1.36, 0.50) * a
	_light.c_lamp *= 1.0 + 0.35 * a
	_light.c_storm *= 1.0 + 0.25 * a
	_light.haze += Vector3(0.012, 0.0070, 0.0028) * a
	out.dust = maxf(out.dust, 0.7 * a)
	out.jars *= 1.0 + 0.6 * a
	if _still:
		return
	# The beam comes round from behind the lens and crosses the room about once.
	var angle: float = -2.55 + 3.6 * smoothstep(0.0, 1.0, x) + 0.25 * x
	out.turn = angle
	out.sweep = Vector4(angle, 0.05 + 0.045 * sin(s.t * 1.1), a, 0.075)
	# Facing the table it fills the room; facing the wall it only rims it.
	_light.c_lens *= 1.0 + 0.55 * maxf(0.0, cos(angle * 2.0 + 0.9)) * a


func _lose(s: Dictionary, out: Dictionary) -> void:
	var x: float = s.t / s.span
	var a := _arc(x, 0.30, 0.74)
	# The lamps do not fade together: table first, then the lens, the stove last.
	var gone := func(from: float, to: float) -> float:
		return smoothstep(from, to, x) * (1.0 - smoothstep(0.74, 1.0, x))
	_light.c_lens *= 1.0 - 0.97 * gone.call(0.0, 0.18)
	_light.c_lamp *= 1.0 - 0.96 * gone.call(0.05, 0.26)
	_light.c_ember *= 1.0 - 0.985 * gone.call(0.12, 0.34)
	for key in ["c_left", "c_mid", "c_right", "c_low", "c_fill"]:
		_light[key] *= 1.0 - 0.84 * a
	_light.haze *= 1.0 - 0.70 * a
	var gutter := 1.0
	if not _still:
		gutter = 1.0 - 0.34 * a * maxf(0.0, sin(_fire * 5.1) * sin(_fire * 13.7 + 1.0)) - 0.10 * a * absf(sin(_fire * 21.0))
	_light.c_storm *= lerpf(1.0, 0.92, a) * gutter
	out.dusk = 1.0 - 0.74 * a
	out.jars *= 1.0 - 0.80 * a
	out.shaft *= 1.0 - a
	out.key = minf(out.key, 1.0 - 0.45 * a)


func _swing(delta: float) -> void:
	var w := wetness
	var lift := 0.0 if _still else 1.0 - _calm * 0.5
	var a := (sin(_clock * 0.72) * lerpf(0.004, 0.020, w) + sin(_clock * 1.13 + 1.0) * lerpf(0.001, 0.007, w)) * lift
	_lantern.rotation.z = a
	_lantern.rotation.y = sin(_clock * 0.31) * 0.10 * lift
	_glow.set_shader_parameter("swing", a)
	# The barometer hunts for its mark like a thing on a spring.
	var goal := _needle_goal()
	if _still or delta > 0.2:
		_needle_at = lerpf(_needle_at, goal, 1.0 - exp(-delta * 3.0))
		_needle_speed = 0.0
	else:
		_needle_speed += ((goal - _needle_at) * 22.0 - _needle_speed * 3.4) * delta
		_needle_at += _needle_speed * delta
	_needle.basis = _needle_rest * Basis(Vector3.BACK, -_needle_at)


func _needle_goal() -> float:
	var g := lerpf(1.05, -1.05, wetness)
	for s in _surges:
		var a := _arc(s.t / s.span, 0.12, 0.7)
		if s.kind == "storm":
			g = lerpf(g, -1.75, a)
		elif s.kind == "sun":
			g = lerpf(g, 1.80, a)
	if not _still:
		g += sin(_clock * 1.9) * 0.015 + sin(_clock * 13.0) * 0.010 * wetness
	return g


# ------------------------------------------------------------------ building
func _shader(name_: String, noise: Texture2D) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % name_)
	m.set_shader_parameter("noise_tex", noise)
	_mats.append(m)
	return m


func _painted(set_name: String, noise: Texture2D) -> ShaderMaterial:
	var m := _shader("room", noise)
	m.set_shader_parameter("albedo_tex", load(MODELS + set_name + "_albedo.png"))
	for i in 3:
		m.set_shader_parameter("light%d_tex" % i, load(MODELS + "%s_light%d.png" % [set_name, i]))
	return m


func _dress(model: Node3D, part: String, material: Material) -> MeshInstance3D:
	var m := model.find_child(part, true, false) as MeshInstance3D
	m.material_override = material
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	return m


func _many(mesh: Mesh, count: int, material: Material) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = count
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# The shaders move instances; give culling the far side of the room.
	node.custom_aabb = AABB(Vector3(-24, -6.4, -31), Vector3(48, 22, 13))
	_body.add_child(node)
	return mm


## The jars stand on marks placed by art/world/room.py, named jar_<n>_<kind>.
func _build_jars(model: Node3D) -> void:
	var glass := model.find_child("jar", true, false) as MeshInstance3D
	var marks: Array[Node3D] = []
	for n in model.find_children("jar_*", "Node3D", true, false):
		if n != glass:
			marks.append(n)
	var mm := _many(glass.mesh, marks.size(), _jar)
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	var halo := _many(quad, marks.size() + 4 + DUST, _glow)
	for i in marks.size():
		var kind: int = JAR_KINDS.get(marks[i].name.get_slice("_", 2), 2)
		var t := marks[i].transform
		mm.set_instance_transform(i, t)
		mm.set_instance_custom_data(i, Color(kind, fmod(i * 0.377 + 0.11, 1.0), t.basis.get_scale().y / t.basis.get_scale().x, 0))
		var tint: Vector3 = JAR_TINT[kind]
		var size: float = 1.5 + t.basis.get_scale().y * 0.55
		halo.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * size), t.origin + Vector3(0, t.basis.get_scale().y * 0.45, 0)))
		halo.set_instance_custom_data(i, Color(tint.x, tint.y, tint.z, 0.2))
	glass.visible = false
	# Lantern (a tight glow and a wide one), stove door, great lens.
	var lights := [[Vector3(-8.2, 4.35, -19.0), 2.2, Color(0.30, 0.30, 0.30, 1)], [Vector3(-8.2, 4.35, -19.0), 6.5, Color(0.085, 0.085, 0.085, 1)],
		[Vector3(-11.2, -2.3, -17.4), 3.4, Color(0.13, 0.13, 0.13, 2)], [Vector3(15.6, 3.0, -17.6), 8.0, Color(0.075, 0.075, 0.075, 3)]]
	for i in 4:
		halo.set_instance_transform(marks.size() + i, Transform3D(Basis.from_scale(Vector3.ONE * lights[i][1]), lights[i][0]))
		halo.set_instance_custom_data(marks.size() + i, lights[i][2])
	for i in DUST:
		var at := Vector3(_rng.randf_range(-11, 14), _rng.randf_range(-4, 11), _rng.randf_range(-27, -15))
		halo.set_instance_transform(marks.size() + 4 + i, Transform3D(Basis.from_scale(Vector3.ONE * _rng.randf_range(0.03, 0.085)), at))
		halo.set_instance_custom_data(marks.size() + 4 + i, Color(_rng.randf(), _rng.randf(), 0, -_rng.randf_range(0.01, 1.0)))


## A curved sheet between the opponent and the wall that carries the light beams.
func _build_air() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var cuts := 28
	for i in cuts + 1:
		var a := deg_to_rad(lerpf(-96.0, 96.0, float(i) / cuts))
		for y in [-9.0, 16.0]:
			st.set_normal(Vector3(-sin(a), 0, cos(a)))
			st.add_vertex(Vector3(sin(a) * 13.0, y, -4.0 - cos(a) * 13.0))
	for i in cuts:
		var k := i * 2
		for v in [k, k + 1, k + 2, k + 1, k + 3, k + 2]:
			st.add_index(v)
	_air_sheet = MeshInstance3D.new()
	_air_sheet.mesh = st.commit()
	_air_sheet.material_override = _air
	_air_sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_air_sheet.sorting_offset = -4.0
	_body.add_child(_air_sheet)
