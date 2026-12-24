extends Node3D
## One creature on the table. Owns its model, clips and material reactions.
## It never reads or decides rules; the stage tells it what to perform.
const Look = preload("res://view/look.gd")
const SHADER = preload("res://shaders/crew.gdshader")
const SIZE := 1.14
## Contact frame of every attack clip, in seconds.
const CONTACT := 0.30
const GLOW := {
	"ray": Color("7ff0ff"), "ram": Color("ff7a2e"), "turtle": Color("7dffd0"),
	"fox": Color("ffc25a"), "owl": Color("cdbcff"), "beetle": Color("ff6a3c"),
}
## Representative glaze colour, used for shards.
const GLAZE := {
	"ray": Color("4fb4ec"), "ram": Color("d9925a"), "turtle": Color("4fae8d"),
	"fox": Color("f0954a"), "owl": Color("b3a6ee"), "beetle": Color("cf4d3a"),
}
static var _mats := {}

var id := ""
var side := 0
var home := Vector3.ZERO
var body: MeshInstance3D
var anim: AnimationPlayer
var spent := false
var still := false
var calm := 0.0
var gone := false
var _values := {}
var _tweens := {}
var _fidget := 0.0
var _rng := RandomNumberGenerator.new()


func setup(p_id: String, p_side: int, p_home: Vector3) -> void:
	id = p_id
	side = p_side
	home = p_home
	position = home
	_rng.seed = hash([id, side, home])
	var model: Node3D = load("res://assets/models/%s.glb" % id).instantiate()
	model.scale = Vector3.ONE * SIZE
	add_child(model)
	body = model.find_children("*", "MeshInstance3D", true, false)[0]
	anim = model.find_children("*", "AnimationPlayer", true, false)[0]
	anim.playback_default_blend_time = 0.16
	for clip in ["idle", "rest"]:
		anim.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	body.material_override = _material(id, side, body.get_aabb().size.y)
	# Skinned bounds are taken at rest; leave room for lunges and shards.
	body.extra_cull_margin = 2.0
	rotation.y = deg_to_rad(Look.FACING[side])
	anim.play("idle")
	anim.seek(_rng.randf() * anim.current_animation_length, true)
	anim.speed_scale = _rng.randf_range(0.93, 1.07)
	_fidget = _rng.randf_range(4.0, 11.0)


static func _material(crew: String, seat: int, tall: float) -> ShaderMaterial:
	var key := "%s%d" % [crew, seat]
	if not _mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = SHADER
		m.set_shader_parameter("albedo_tex", load("res://assets/models/%s_albedo.png" % crew))
		m.set_shader_parameter("mask_tex", load("res://assets/models/%s_mask.png" % crew))
		m.set_shader_parameter("glow_color", GLOW[crew])
		m.set_shader_parameter("seat_color", Look.TEAM[seat])
		m.set_shader_parameter("tall", tall)
		_mats[key] = m
	return _mats[key]


func _process(delta: float) -> void:
	if still or spent or gone or calm > 0.5:
		return
	_fidget -= delta
	if _fidget <= 0.0:
		_fidget = _rng.randf_range(8.0, 17.0)
		if anim.current_animation == "idle":
			perform("look")


## Animates one per-instance shader value.
func fx(param: String, value: float, time := 0.0) -> void:
	if _tweens.has(param) and _tweens[param] != null:
		_tweens[param].kill()
	if time <= 0.0:
		_put(value, param)
		return
	_tweens[param] = create_tween()
	_tweens[param].tween_method(_put.bind(param), _values.get(param, 0.0), value, time)


func _put(value: float, param: String) -> void:
	_values[param] = value
	body.set_instance_shader_parameter(param, value)


## Plays a one-shot clip, then returns to whichever loop suits the creature.
func perform(clip: String, blend := 0.1) -> void:
	if gone:
		return
	anim.clear_queue()
	if still:
		_loop()
		return
	anim.stop(true)
	anim.play(clip, blend)
	anim.queue("rest" if spent else "idle")


func _loop() -> void:
	var clip := "rest" if spent else "idle"
	if anim.current_animation != clip:
		anim.play(clip, 0.25)


func set_still(on: bool) -> void:
	still = on
	anim.speed_scale = 0.35 if on else 1.0
	if on:
		_loop()


## `on` marks a crew that gave up its strike this round.
func set_spent(on: bool, animate := true) -> void:
	if spent == on:
		return
	spent = on
	fx("spent", 1.0 if on else 0.0, 0.5 if animate else 0.0)
	if not animate or still:
		_loop()
	elif on:
		perform("shape")
	else:
		anim.clear_queue()
		anim.play("idle", 0.45)


## 0..3, how strongly the current weather feeds this creature.
func set_glow(level: float, animate := true) -> void:
	if absf(_values.get("glow_level", -1.0) - level) > 0.01:
		fx("glow_level", level, 0.45 if animate else 0.0)


func set_sheen(wet: bool, animate := true) -> void:
	fx("wet_sheen", 0.55 if wet else 0.0, 0.8 if animate else 0.0)


func react(gain: bool) -> void:
	if spent:
		return
	perform("rise" if gain else "wilt")
	if gain and not still:
		fx("glow_boost", 1.0, 0.18)
		get_tree().create_timer(0.35).timeout.connect(func(): if not gone: fx("glow_boost", 0.0, 0.5))


## Seconds for a creature to be drawn and glazed.
const DRAW := 0.78


## Rises out of the card: first a drawing in light, then glaze from the feet up.
func summon() -> float:
	if still:
		fx("drawn", 0.45)
		fx("drawn", 1.0, 0.25)
		return 0.25
	anim.play("idle", 0.0)
	anim.seek(0.0, true)
	fx("drawn", 0.02)
	fx("drawn", 1.0, DRAW)
	# It comes alive as the glaze reaches the head.
	get_tree().create_timer(DRAW * 0.72).timeout.connect(func(): if not gone: perform("summon", 0.12))
	return DRAW


## Closes in on `target` (parent space), landing the blow at CONTACT seconds.
func attack(target: Vector3, reach: float) -> void:
	if still:
		return
	perform("attack", 0.05)
	var dir := (target - home).normalized()
	var yaw := rotation.y
	var aim := yaw + wrapf(atan2(dir.x, dir.z) - yaw, -PI, PI) * 0.8
	var tw := create_tween()
	tw.tween_property(self, "position", home - dir * 0.16, 0.12).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(self, "rotation:y", aim, 0.12)
	tw.tween_property(self, "position", home + dir * reach, CONTACT - 0.12).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	tw.tween_interval(0.07)
	tw.tween_property(self, "position", home, 0.26).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.parallel().tween_property(self, "rotation:y", yaw, 0.26)


## Recoil. A creature already returning from its own attack only flashes and flinches.
func hurt(from: Vector3, amount: int, lunging: bool) -> void:
	fx("flash", 0.35 if still else 0.9)
	fx("flash", 0.0, 0.28)
	if still:
		return
	if not lunging:
		perform("hit", 0.03)
		var away := (home - from).normalized() * minf(0.12 + amount * 0.05, 0.32)
		var tw := create_tween()
		tw.tween_property(self, "position", home + away, 0.07).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw.tween_property(self, "position", home, 0.3).set_trans(Tween.TRANS_SINE)
	else:
		get_tree().create_timer(0.08).timeout.connect(perform.bind("hit", 0.08))


## Freezes the pose for a few frames so contact has weight.
func hold(seconds: float) -> void:
	if still or gone:
		return
	var speed := anim.speed_scale
	anim.speed_scale = 0.02
	get_tree().create_timer(seconds).timeout.connect(func(): if not gone: anim.speed_scale = maxf(speed, 0.5))


## Crosswind carries the crew to another island. `to` is in the new parent's space.
func travel(to: Vector3, time: float) -> void:
	home = to
	if still:
		position = to
		return
	perform("rise", 0.08)
	var from := position
	var tw := create_tween()
	tw.tween_method(func(t: float):
		position = from.lerp(to, t) + Vector3.UP * sin(t * PI) * 1.5
		, 0.0, 1.0, time).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.parallel().tween_property(self, "rotation:y", rotation.y + TAU, time).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_callback(func(): rotation.y = deg_to_rad(Look.FACING[side]))


## Breaks into glazed fragments and removes itself.
func shatter() -> void:
	if gone:
		return
	anim.clear_queue()
	gone = true
	var tw := create_tween()
	if still:
		tw.tween_property(self, "scale", Vector3.ONE * 0.01, 0.2)
	else:
		anim.play("ko", 0.04)
		fx("flash", 0.8)
		fx("flash", 0.0, 0.3)
		tw.tween_interval(0.14)
		tw.tween_method(_put.bind("shatter"), 0.001, 1.0, 0.8)
	tw.tween_callback(queue_free)
