extends Node3D
## Brannock Tull, keeper of the north light: the rival, a giant at the far side of
## the table. He acts; he never reads or decides rules.
##
## Clips are played by hand (manual advance) so the gentle head and eye tracking in
## `look_toward` can be laid over whatever he is doing.
signal slapped(at: Vector3)          ## the played card hits the table
signal settled(clip: String)         ## a one-shot has finished

const Look = preload("res://view/look.gd")
const MODEL := "res://assets/models/keeper"
const SHADER = preload("res://shaders/keeper.gdshader")
const CARD_SHADER = preload("res://shaders/keeper_card.gdshader")
## Model units to world, and where the soles of his unseen boots are.
const SIZE := 5.0
const STAND := Vector3(0.0, -2.4, -13.5)
const SLAP := 0.42
const LOOPS := ["idle", "think", "cheer", "defeat_rest"]
## The strongest moment of each clip: held in reduced motion, printed in portraits.
const PEAK := {"idle": 0.0, "think": 0.56, "place": 0.48, "smug": 0.66, "laugh": 0.34, "shock": 0.31, "grumble": 0.70, "nod": 0.60,
	"cheer": 0.4, "defeat": 1.62, "defeat_rest": 0.0}
const BLEND := {"idle": 0.30, "think": 0.38, "place": 0.07, "smug": 0.12, "laugh": 0.10, "shock": 0.04, "grumble": 0.14, "nod": 0.10,
	"cheer": 0.18, "defeat": 0.16, "defeat_rest": 0.05}
## How brightly the lamp on his hat burns with his mood.
const LAMP := {"smug": 1.7, "laugh": 1.4, "cheer": 2.2, "shock": 0.25, "grumble": 0.5, "defeat": 0.10, "defeat_rest": 0.10, "place": 1.3}
## Tracking share for each clip. He is too busy to look round while the hat is down.
const HEED := {"idle": 1.0, "think": 0.75, "smug": 0.5, "grumble": 0.35, "nod": 0.0, "place": 0.0, "shock": 0.4, "laugh": 0.2, "cheer": 0.15}
const TRACKED := ["neck", "head", "eye_l", "eye_r"]
const LAYERS := 3                    # layer 1 for the table, layer 2 for his portrait
const CARD := Vector2(0.40, 0.58)
const FACE_HOME := Vector3(0.0, 7.75, 2.63)       # face bone in the idle pose, local

var body: MeshInstance3D
var anim: AnimationPlayer
var rig: Skeleton3D
var cards: Array[MeshInstance3D] = []
var played: MeshInstance3D           # the card in his right wing
var held := 4
## The table lifts its own printed card from under his wing. Set this when nothing
## takes over: then his card stays where it was slapped and burns away by itself.
var keep_card := false
var clip := ""                       # what he is doing now
var _mat: ShaderMaterial
var _bone := {}
var _pose := {}                      # tracked bones as the clip left them
var _fan: BoneAttachment3D
var _pinch: BoneAttachment3D
var _grip := Transform3D()
var _thinking := false
var _hold := ""
var _still := false
var _low := false
var _left := 0.0                     # reduced motion: time left on a held pose
var _slap := -1.0
var _aim := Vector2.ZERO             # yaw, pitch in radians
var _aim_to := Vector2.ZERO
var _heed := 1.0
var _lamp := 0.9
var _time := 0.0
var _fan_tween: Tween
var _card_tween: Tween
var _frozen := false
var _sitter: Camera3D
var _drift := Vector3.ZERO


func setup() -> void:
	position = STAND
	var model: Node3D = load(MODEL + ".glb").instantiate()
	model.scale = Vector3.ONE * SIZE
	add_child(model)
	body = model.find_children("*", "MeshInstance3D", true, false)[0]
	rig = model.find_children("*", "Skeleton3D", true, false)[0]
	anim = model.find_children("*", "AnimationPlayer", true, false)[0]
	_mat = ShaderMaterial.new()
	_mat.shader = SHADER
	_mat.set_shader_parameter("albedo_tex", load(MODEL + "_albedo.png"))
	_mat.set_shader_parameter("mask_tex", load(MODEL + "_mask.png"))
	body.material_override = _mat
	body.layers = LAYERS
	body.extra_cull_margin = 6.0
	for i in rig.get_bone_count():
		_bone[String(rig.get_bone_name(i))] = i
	_complete_clips()
	anim.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	anim.animation_finished.connect(_finished)
	_build_cards()
	set_low(_low)
	_play("idle", 0.0)
	anim.advance(0.0)
	_remember()


## Every clip must drive every bone, or a pose from the last clip would linger on
## bones the next one leaves alone.
func _complete_clips() -> void:
	var root := anim.get_node(anim.root_node)
	var path := String(root.get_path_to(rig))
	for c in anim.get_animation_list():
		var a := anim.get_animation(c)
		a.loop_mode = Animation.LOOP_LINEAR if c in LOOPS else Animation.LOOP_NONE
		for i in rig.get_bone_count():
			var at := NodePath(path + ":" + rig.get_bone_name(i))
			var rest := rig.get_bone_rest(i)
			if a.find_track(at, Animation.TYPE_POSITION_3D) < 0:
				a.position_track_insert_key(_track(a, Animation.TYPE_POSITION_3D, at), 0.0, rest.origin)
			if a.find_track(at, Animation.TYPE_ROTATION_3D) < 0:
				a.rotation_track_insert_key(_track(a, Animation.TYPE_ROTATION_3D, at), 0.0, rest.basis.get_rotation_quaternion())
			if a.find_track(at, Animation.TYPE_SCALE_3D) < 0:
				a.scale_track_insert_key(_track(a, Animation.TYPE_SCALE_3D, at), 0.0, rest.basis.get_scale())


func _track(a: Animation, type: Animation.TrackType, at: NodePath) -> int:
	var t := a.add_track(type)
	a.track_set_path(t, at)
	return t


# ---------------------------------------------------------------- acting

## Plays one reaction, then goes back to waiting or thinking.
func react(what: String) -> void:
	if _hold != "" or not anim.has_animation(what) or what in LOOPS:
		return
	_play(what)


## Raises a card and slaps it down. Returns the seconds until it lands.
func place() -> float:
	if _hold != "":
		return 0.0
	_play("place")
	_slap = SLAP
	_show_played()
	return SLAP


func think(on: bool) -> void:
	_thinking = on
	if clip in ["idle", "think"]:
		_play(_waiting())


## `cheer` or `defeat` stay until another mood is asked for; "" lets him go.
func mood_hold(what: String) -> void:
	_hold = what if what in ["cheer", "defeat"] else ""
	_play(_hold if _hold != "" else _waiting())


## World position of his right wingtip.
func tip() -> Vector3:
	return _at("tip_r")


## World position between his eyes.
func face_point() -> Vector3:
	return _at("face")


## Turns head and eyes gently toward a world point, on top of the current clip.
func look_toward(point: Vector3) -> void:
	var from := to_global(Vector3(0, 1.45, 0.3) * SIZE)
	var d := global_basis.inverse() * (point - from)
	var yaw := atan2(d.x, maxf(d.z, 0.5))
	var pitch := atan2(-d.y, Vector2(d.x, d.z).length())
	# He already faces a little downhill, toward the middle of the board.
	_aim_to = Vector2(clampf(yaw, -0.62, 0.62), clampf(pitch - 0.30, -0.30, 0.34))


func look_home() -> void:
	_aim_to = Vector2.ZERO


## 0 to 4 cards left in his fan.
func set_cards(n: int, animate := true) -> void:
	held = clampi(n, 0, cards.size())
	if _fan_tween:
		_fan_tween.kill()
	if animate and not _still and is_inside_tree():
		_fan_tween = create_tween().set_parallel()
	for i in cards.size():
		var on := i < held
		var goal := _seat(i, maxi(held, 1))
		if _fan_tween and animate and not _still:
			cards[i].visible = true
			_fan_tween.tween_property(cards[i], "transform", goal if on else goal.scaled_local(Vector3.ONE * 0.01), 0.28).set_trans(Tween.TRANS_BACK if on else Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT if on else Tween.EASE_IN)
			if not on:
				_fan_tween.tween_callback(cards[i].hide).set_delay(0.28)
		else:
			cards[i].transform = goal
			cards[i].visible = on


## Reduced motion: strong poses held still, slow blends, nothing that shakes.
func set_still(on: bool) -> void:
	if _still == on:
		return
	_still = on
	_play(clip)


func set_low(on: bool) -> void:
	_low = on
	if _mat == null:
		return
	_mat.set_shader_parameter("lite", on)
	# The key light comes over the player's left shoulder, so his shadow falls away
	# from the board. It is kept for the shade of the brim and the bill on his own coat.
	var cast := GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if on else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	for m: MeshInstance3D in [body, played] + cards:
		m.cast_shadow = cast


## Gives him the camera of the round portrait, and keeps him framed while he acts.
## Three-quarter from his right, so the bill breaks the outline and every mood reads
## from the silhouette alone.
func frame_portrait(cam: Camera3D, zoom := 1.0) -> void:
	_sitter = cam
	cam.cull_mask = 2
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.fov = 21.5 / zoom
	cam.near = 1.0
	cam.far = 60.0
	_drift = _head_drift()
	_hold_portrait()


## How far his face has left its resting place. The frame follows part of the way.
func _head_drift() -> Vector3:
	var d := to_local(face_point()) - FACE_HOME
	return Vector3(d.x * 0.6, d.y * (0.75 if d.y < 0.0 else 0.35), d.z * 0.8)


func _hold_portrait() -> void:
	var turn := Basis(Vector3.UP, deg_to_rad(-34.0))
	_sitter.global_position = to_global((Vector3(0.02, 1.47, -0.08) + turn * Vector3(0.0, 0.10, 5.3)) * SIZE + _drift)
	_sitter.look_at(to_global(Vector3(0.02, 1.45, 0.12) * SIZE + _drift))


## The ground and light balance the portrait was tuned for. Give it to that camera.
static func portrait_environment() -> Environment:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Look.NAVY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("a9b8e0")
	env.ambient_light_energy = 0.75
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.75
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.15
	env.adjustment_contrast = 1.08
	return env


# ---------------------------------------------------------------- inside

func _waiting() -> String:
	return "think" if _thinking else "idle"


func _play(what: String, blend := -1.0) -> void:
	clip = what
	var b: float = BLEND.get(what, 0.15) if blend < 0.0 else blend
	if _still:
		var pose := "still_" + what
		if not anim.has_animation(pose):
			anim.get_animation_library("").add_animation(pose, _freeze(anim.get_animation(what), PEAK[what]))
		anim.play(pose, 0.0 if blend == 0.0 else maxf(b, 0.45))
		_left = 1.5
	else:
		anim.stop(true)
		anim.play(what, b)
	if what != "place":
		_slap = -1.0


func _freeze(a: Animation, t: float) -> Animation:
	var out := Animation.new()
	out.length = 1.0
	out.loop_mode = Animation.LOOP_LINEAR
	for i in a.get_track_count():
		var k := _track(out, a.track_get_type(i), a.track_get_path(i))
		match a.track_get_type(i):
			Animation.TYPE_POSITION_3D: out.position_track_insert_key(k, 0.0, a.position_track_interpolate(i, t))
			Animation.TYPE_ROTATION_3D: out.rotation_track_insert_key(k, 0.0, a.rotation_track_interpolate(i, t))
			Animation.TYPE_SCALE_3D: out.scale_track_insert_key(k, 0.0, a.scale_track_interpolate(i, t))
	return out


func _finished(what: StringName) -> void:
	_done(String(what))


func _done(what: String) -> void:
	settled.emit(what)
	if what == "defeat":
		_play("defeat_rest")
	else:
		_play(_hold if _hold != "" else _waiting())


func _process(delta: float) -> void:
	if anim == null or _frozen:
		return
	_time += delta
	for b in _pose:
		rig.set_bone_pose_rotation(_bone[b], _pose[b])
	anim.advance(delta)
	_remember()
	if _still and not (clip in LOOPS):
		_left -= delta
		if _left <= 0.0:
			_done(clip)
	if _slap >= 0.0:
		_slap -= delta
		if _slap < 0.0:
			_land()
	_track_gaze(delta)
	_burn(delta)
	if is_instance_valid(_sitter):
		_drift = _drift.lerp(_head_drift(), 1.0 - exp(-delta * (2.0 if _still else 7.0)))
		_hold_portrait()


func _remember() -> void:
	for b in TRACKED:
		_pose[b] = rig.get_bone_pose_rotation(_bone[b])


func _track_gaze(delta: float) -> void:
	_heed = lerpf(_heed, HEED.get(clip, 0.0), 1.0 - exp(-delta * 6.0))
	_aim = _aim.lerp(_aim_to, 1.0 - exp(-delta * (2.0 if _still else 4.5)))
	var a := _aim * _heed
	if a.length() < 0.002:
		return
	_lean("neck", a * 0.30)
	_lean("head", a * 0.34)
	for e in ["eye_l", "eye_r"]:
		_lean(e, a * 0.36)


## Turns a bone about the body's own axes, whatever its parents are doing.
func _lean(b: String, a: Vector2) -> void:
	var i: int = _bone[b]
	var up := rig.get_bone_global_pose(rig.get_bone_parent(i)).basis.get_rotation_quaternion()
	var turn := Quaternion(Vector3.UP, a.x) * Quaternion(Vector3.RIGHT, a.y)
	rig.set_bone_pose_rotation(i, up.inverse() * turn * up * rig.get_bone_pose_rotation(i))


func _burn(delta: float) -> void:
	_lamp = lerpf(_lamp, LAMP.get(clip, 0.9), 1.0 - exp(-delta * 5.0))
	var f := 1.0 if _still else 1.0 + sin(_time * 7.3) * 0.05 + sin(_time * 12.1 + 1.0) * 0.04
	_mat.set_shader_parameter("badge", _lamp * f)


func _at(b: String) -> Vector3:
	return rig.global_transform * rig.get_bone_global_pose(_bone[b]).origin


## Holds one exact frame. For previews and tests.
func pose(what: String, t: float) -> void:
	_frozen = true
	clip = what
	anim.play(what, 0.0)
	anim.seek(t, true)
	_mat.set_shader_parameter("badge", LAMP.get(what, 0.9))


func unpose() -> void:
	_frozen = false
	_play(_waiting(), 0.0)


# ---------------------------------------------------------------- cards

func _build_cards() -> void:
	var mesh := _card_mesh()
	var paint := ShaderMaterial.new()
	paint.shader = CARD_SHADER
	_fan = _attach("cards")
	_pinch = _attach("pinch")
	for i in 4:
		cards.append(_card(mesh, paint, _fan))
	played = _card(mesh, paint, _pinch)
	played.hide()
	_grip = Transform3D(Basis(), Vector3(0.0, 0.02, 0.006))
	set_cards(held, false)


func _attach(b: String) -> Node3D:
	var at := BoneAttachment3D.new()
	at.bone_name = b
	rig.add_child(at)
	# The bone's rest gives the hand: fingers along +Y of this seat, palm along +Z.
	var seat := Node3D.new()
	seat.name = "seat"
	at.add_child(seat)
	var fingers := (rig.get_bone_global_rest(_bone["tip_l" if b == "cards" else "tip_r"]).origin - rig.get_bone_global_rest(_bone["wing3_l" if b == "cards" else "wing3_r"]).origin).normalized()
	var palm := Vector3(0.10 if b == "cards" else -0.10, -1.0, 0.0)
	palm = (palm - fingers * palm.dot(fingers)).normalized()
	seat.transform = Transform3D(rig.get_bone_global_rest(_bone[b]).basis.inverse() * Basis(fingers.cross(palm), fingers, palm), Vector3.ZERO)
	return at


func _card(mesh: Mesh, paint: Material, at: Node3D) -> MeshInstance3D:
	var c := MeshInstance3D.new()
	c.mesh = mesh
	c.material_override = paint
	c.layers = LAYERS
	at.get_node("seat").add_child(c)
	return c


## Where card i of n sits in the fan: a turn about a point under his palm.
func _seat(i: int, n: int) -> Transform3D:
	var a := deg_to_rad((i - (n - 1) * 0.5) * -14.0)
	var pivot := Vector3(0.0, -0.22, 0.034 + i * 0.0065)
	return Transform3D(Basis(Vector3.BACK, a), pivot) * Transform3D(Basis(), Vector3(0, 0.60, 0))


func _show_played() -> void:
	if _card_tween:
		_card_tween.kill()
	played.reparent(_pinch.get_node("seat"), false)
	played.set_instance_shader_parameter("fade", 0.0)
	played.transform = _grip.scaled_local(Vector3.ONE * 0.05)
	played.show()
	_card_tween = create_tween()
	_card_tween.tween_property(played, "transform", _grip, 0.12).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)


## Leaves the card face down on the chart, exactly where he slapped it.
func _land() -> void:
	var at := tip()
	played.reparent(self, true)
	var b := played.global_basis
	var up := b.y - Vector3.UP * b.y.y
	up = up.normalized() if up.length() > 0.01 else Vector3.FORWARD
	# Face down on the chart: his palm side is underneath.
	played.global_transform = Transform3D(Basis(up.cross(Vector3.DOWN).normalized(), up, Vector3.DOWN).scaled(Vector3.ONE * SIZE), Vector3(played.global_position.x, Look.TABLE_Y + 0.035, played.global_position.z))
	slapped.emit(at)
	if _card_tween:
		_card_tween.kill()
	_card_tween = create_tween()
	if not keep_card:
		# A few frames of overlap hide the change of hands under his feathers.
		_card_tween.tween_interval(0.05)
		_card_tween.tween_callback(played.hide)
		return
	_card_tween.tween_interval(0.42)
	_card_tween.tween_method(func(v: float): played.set_instance_shader_parameter("fade", v), 0.0, 1.0, 0.45)
	_card_tween.tween_callback(played.hide)


## A thin rounded card, bowed a little as if held. Back faces -Z, face +Z.
func _card_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var half := CARD * 0.5
	var r := 0.035
	var ring: Array[Vector2] = []
	for q in 4:
		var c: Vector2 = Vector2(half.x - r, half.y - r) * [Vector2(1, 1), Vector2(-1, 1), Vector2(-1, -1), Vector2(1, -1)][q]
		for k in 5:
			ring.append(c + Vector2.from_angle((q + k / 4.0) * PI * 0.5) * r)
	var bow := func(p: Vector2, z: float) -> Vector3: return Vector3(p.x, p.y, z + p.x * p.x * 0.28)
	for side in [-1.0, 1.0]:
		var z: float = side * 0.0035
		for ringstep in 3:
			var a: float = [0.0, 0.45, 0.93][ringstep]
			var b: float = [0.45, 0.93, 1.0][ringstep]
			for i in ring.size():
				var p := ring[i]
				var q := ring[(i + 1) % ring.size()]
				var quad := [p * a, p * b, q * b, p * a, q * b, q * a]
				if side < 0.0:
					quad.reverse()
				for v: Vector2 in quad:
					var edge := 0.35 if v.length() > maxf(p.length(), q.length()) * 0.98 and ringstep == 2 else 0.0
					st.set_normal(Vector3(v.normalized().x * edge, v.normalized().y * edge, side).normalized())
					st.set_uv(Vector2(0.5 - side * v.x / CARD.x, 0.5 - v.y / CARD.y))
					st.set_color(Color(1.0 if side < 0.0 else 0.0, 0, 0))
					st.add_vertex(bow.call(v, z - side * (0.0035 if edge > 0.0 else 0.0)))
	return st.commit()
