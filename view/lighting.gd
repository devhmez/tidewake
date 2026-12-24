extends Node3D
## Night at the chart table: one warm lamp key with shadows, a cool moon rim and a
## low navy fill. A strong card takes over the light of the whole room for a moment,
## while a spotlight keeps the island it changed bright and readable.
const Look = preload("res://view/look.gd")
const KEY := Color("ffd2a0")
const FILL := Color("8ea6de")
const RIM := Color("7fb0ff")
## kind: key colour, key energy, fill colour, fill energy, rim energy, spot colour, spot energy
const SURGES := {
	"storm": [Color("8fb4ff"), 0.45, Color("3f62b8"), 0.30, 0.9, Color("a8ecff"), 9.0],
	"sun": [Color("ff9a3c"), 1.15, Color("c4562e"), 0.30, 0.35, Color("ffd486"), 13.0],
	"star": [Color("a9a2ff"), 0.30, Color("2c2f6e"), 0.26, 0.5, Color("fff0c4"), 11.0],
	"clash": [Color("ffc490"), 1.35, Color("5f74b8"), 0.27, 1.5, Color("fff0d8"), 3.0],
	"win": [Color("ffe2a8"), 2.7, Color("d2b07a"), 0.42, 1.4, Color("fff2cf"), 6.0],
	"lose": [Color("7f8fd0"), 0.55, Color("33457f"), 0.24, 0.8, Color("ff9d80"), 5.0],
}

var env := Environment.new()
var key := DirectionalLight3D.new()
var rim := DirectionalLight3D.new()
var spot := SpotLight3D.new()
var still := false
## 0 every island dry, 1 every island wet. Tints the fill by a few percent only:
## the islands themselves must stay the place where wet and dry are read.
var damp := 0.33
var _kind := "storm"
var _k := 0.0
var _bolt := 0.0
var _tween: Tween
var _damp_tween: Tween


func _ready() -> void:
	env.background_mode = Environment.BG_COLOR
	env.background_color = Look.NIGHT
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.22
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.18
	env.adjustment_contrast = 1.10
	env.glow_enabled = true
	env.glow_intensity = 0.55
	env.glow_bloom = 0.03
	env.glow_hdr_threshold = 1.15
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	env.set_glow_level(1, 0.6)
	env.set_glow_level(3, 1.0)
	env.set_glow_level(5, 0.7)
	env.ssao_enabled = true
	env.ssao_radius = 0.55
	env.ssao_intensity = 2.0
	env.ssao_power = 1.6
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	add_child(key)
	key.rotation_degrees = Vector3(-46, -62, 0)
	key.light_angular_distance = 0.7
	key.shadow_enabled = true
	key.shadow_blur = 1.5
	key.shadow_normal_bias = 1.0
	key.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	key.directional_shadow_max_distance = 60.0

	add_child(rim)
	rim.rotation_degrees = Vector3(-30, 142, 0)
	rim.light_specular = 0.6

	add_child(spot)
	spot.rotation_degrees = Vector3(-90, 0, 0)
	spot.spot_range = 13.0
	spot.spot_angle = 22.0
	spot.spot_angle_attenuation = 0.7
	spot.spot_attenuation = 0.6
	spot.light_specular = 0.3
	spot.light_cull_mask = 0xFFFFF & ~4
	spot.visible = false
	_apply()


func _apply() -> void:
	var to: Array = SURGES[_kind]
	key.light_color = KEY.lerp(to[0], _k)
	key.light_energy = lerpf(2.25, to[1], _k)
	env.ambient_light_color = FILL.lerp(Color("7fb0d8"), damp * 0.35).lerp(to[2], _k)
	env.ambient_light_energy = lerpf(0.36, to[3], _k)
	rim.light_color = RIM.lerp(Color.WHITE, _bolt)
	rim.light_energy = lerpf(1.05, to[4], _k) + _bolt * 5.0
	spot.light_color = to[5]
	spot.light_energy = to[6] * _k
	spot.visible = _k > 0.01


func _set_k(x: float) -> void:
	_k = x
	_apply()


func _set_bolt(x: float) -> void:
	_bolt = x
	_apply()


## The room gives way to one moment. `at` is the island that stays lit.
func surge(kind: String, at: Vector3, hold := 0.7, attack := 0.22, release := 0.8) -> void:
	_kind = kind
	spot.position = at + Vector3(0, 9.5, 0.4)
	if _tween:
		_tween.kill()
	_tween = create_tween()
	var deep := 0.45 if still else 1.0
	_tween.tween_method(_set_k, _k, deep, attack * (2.0 if still else 1.0))
	if hold >= 0.0:
		_tween.tween_interval(hold)
		_tween.tween_method(_set_k, deep, 0.0, release)


## Ends a surge that was held open with a negative hold.
func settle(release := 0.8) -> void:
	if _tween:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_method(_set_k, _k, 0.0, release)


## One stroke of sheet lightning. Never in reduced motion.
func lightning(strength := 1.0) -> void:
	if still:
		return
	var t := create_tween()
	t.tween_method(_set_bolt, 0.0, strength, 0.03)
	t.tween_method(_set_bolt, strength, 0.15, 0.09)
	t.tween_method(_set_bolt, 0.15, strength * 0.6, 0.03)
	t.tween_method(_set_bolt, strength * 0.6, 0.0, 0.30)


func set_damp(share: float, animate := true) -> void:
	if _damp_tween:
		_damp_tween.kill()
	if not animate:
		damp = share
		_apply()
		return
	_damp_tween = create_tween()
	_damp_tween.tween_method(func(x): damp = x; _apply(), damp, share, 1.6)


## High keeps contact shading, glow and soft shadows. Low is for weaker machines.
func set_quality(high: bool) -> void:
	env.ssao_enabled = high
	env.glow_enabled = high
	key.light_angular_distance = 0.7 if high else 0.0
