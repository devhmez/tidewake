extends Node3D
## The table camera. The resting view never changes angle and only leans in by six
## percent. Three kinds of moment leave it, always as one continuous move from the
## same side of the table, so left and right never swap: the title, a creature seen
## at its own height, and the rival across the table. Input waits until it is home.
const Look = preload("res://view/look.gd")
const LEAN := 0.06
## The rival's face, for the shot across the table.
const RIVAL := Vector3(0, 4.3, -13.0)

var cam := Camera3D.new()
var still := false
## Off keeps every shot inside the six percent lean.
var shots := true
## Soft background behind close shots. Costs a little, so low quality turns it off.
var soft := true

var _zoom := 1.0
var _zoom_to := 1.0
var _pan := Vector3.ZERO
var _pan_to := Vector3.ZERO
var _rate := 5.0
var _trauma := 0.0
var _title := 0.0
var _time := 0.0
var _move: Tween
var _shot := {}
var _shot_from := {}
var _shot_mix := 1.0
var _near := 0.0
var _cut: Tween
var _fov := rad_to_deg(2.0 * atan(Look.CAM_WIDTH * 0.5 / Look.CAM_DISTANCE))
var _noise := FastNoiseLite.new()
var _lens := CameraAttributesPractical.new()


func _ready() -> void:
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.near = 1.0
	cam.far = 140.0
	add_child(cam)
	cam.current = true
	_noise.frequency = 1.0
	_lens.dof_blur_far_transition = 9.0
	_lens.dof_blur_amount = 0.055
	_place()


# --- resting view ----------------------------------------------------------

## Leans toward a table point. `amount` 1 is the full 6 percent.
func focus(at: Vector3, amount := 1.0) -> void:
	if still:
		return
	_zoom_to = 1.0 - LEAN * clampf(amount, 0.0, 1.0)
	# Enough pan to keep the focus where it was on screen, plus a slight lead-in.
	_pan_to = Vector3(at.x, 0, at.z * 0.5) * LEAN * 1.7 * amount
	_rate = 6.0


func home(rate := 4.5) -> void:
	_zoom_to = 1.0
	_pan_to = Vector3.ZERO
	_rate = rate


func is_home() -> bool:
	return absf(_zoom - 1.0) < 0.004 and _pan.length() < 0.03 and _title < 0.002 and _near < 0.002


func shake(strength: float) -> void:
	if not still:
		_trauma = minf(1.0, _trauma + strength)


# --- shots -----------------------------------------------------------------

func can_shoot() -> bool:
	return shots and not still


## Drops to creature height on an island. `side` is the seat being featured; the
## camera leans to the side that shows its face with the board behind it.
func visit(at: Vector3, side: int, time := 0.5, close := 1.0) -> float:
	# Seen from the front of the creature, turned enough to keep the rival behind it.
	var yaw := (17.0 if side == 0 else -12.0) + at.x * 2.4
	return _go({"target": at + Vector3(0.0, 1.05, -0.5), "pitch": 9.0 if side == 0 else 13.0, "yaw": yaw,
			"dist": 7.4 / close, "fov": 40.0}, time)


## Both sides of a clash, side by side: the player's creature left, the rival's right.
func duel(at: Vector3, time := 0.42) -> float:
	return _go({"target": at + Vector3(0.0, 0.85, 0.0), "pitch": 15.0, "yaw": 40.0 + at.x * 1.2,
			"dist": 8.6, "fov": 40.0}, time)


## Looks up from the board at the rival.
func face_rival(time := 0.8, dist := 25.0, low := 0.0) -> float:
	return _go({"target": RIVAL - Vector3(0, low, 0), "pitch": 4.0, "yaw": 0.0, "dist": dist, "fov": 34.0}, time)


func _go(pose: Dictionary, time: float) -> float:
	if not can_shoot():
		return 0.0
	if _cut:
		_cut.kill()
	# From one shot straight to another, glide between them instead of going home.
	_shot_from = _now() if _near > 0.02 else pose
	_shot = pose
	_shot_mix = 0.0 if _near > 0.02 else 1.0
	_cut = create_tween().set_parallel()
	_cut.tween_property(self, "_near", 1.0, time)
	_cut.tween_property(self, "_shot_mix", 1.0, time)
	return time


func _now() -> Dictionary:
	return _mix(_shot_from, _shot, _ease(_shot_mix)) if not _shot.is_empty() else {}


## Back to the table. Returns the seconds it takes, zero when already there.
func leave(time := 0.55) -> float:
	if _near <= 0.0:
		return 0.0
	if _cut:
		_cut.kill()
	_cut = create_tween()
	_cut.tween_property(self, "_near", 0.0, time)
	return time


func away() -> bool:
	return _near > 0.002


func title(on: bool, time := 0.0) -> float:
	if _move:
		_move.kill()
	if still or time <= 0.0:
		_title = 1.0 if on else 0.0
		_place()
		return 0.0
	_move = create_tween()
	_move.tween_property(self, "_title", 1.0 if on else 0.0, time)
	return time


## Jumps straight to the resting game view.
func snap() -> void:
	for t in [_move, _cut]:
		if t:
			t.kill()
	_title = 0.0
	_near = 0.0
	_zoom = 1.0
	_zoom_to = 1.0
	_pan = Vector3.ZERO
	_pan_to = Vector3.ZERO
	_trauma = 0.0
	_place()


func _process(delta: float) -> void:
	_time += delta
	var k := 1.0 - exp(-_rate * delta)
	_zoom = lerpf(_zoom, _zoom_to, k)
	_pan = _pan.lerp(_pan_to, k)
	_trauma = maxf(0.0, _trauma - delta * 2.4)
	_place()


## Eased twice, so a swoop starts and lands softly.
static func _ease(t: float) -> float:
	var x := smoothstep(0.0, 1.0, t)
	return lerpf(x, smoothstep(0.0, 1.0, x), 0.5)


static func _mix(a: Dictionary, b: Dictionary, t: float) -> Dictionary:
	if t <= 0.0:
		return a
	if t >= 1.0:
		return b
	var out := {}
	for k in a:
		out[k] = lerp(a[k], b[k], t)
	# Distance in even ratios, so the approach does not rush at the end.
	out.dist = exp(lerpf(log(a.dist), log(b.dist), t))
	return out


func _place() -> void:
	var drift := 0.0 if still else 1.0
	var pose := {"target": _pan, "pitch": Look.CAM_PITCH, "yaw": 0.0, "dist": Look.CAM_DISTANCE, "fov": _fov * _zoom,
			"shift": Look.CAM_SHIFT * _zoom}
	if _title > 0.0:
		pose = _mix(pose, {"target": Vector3(-5.0, 1.55, -2.4), "pitch": 13.5 + sin(_time * 0.13) * 0.8 * drift,
				"yaw": 12.0 + sin(_time * 0.09) * 4.5 * drift, "dist": 34.0, "fov": 37.0, "shift": 0.0}, _ease(_title))
	if _near > 0.0:
		var close := _now().duplicate()
		close.shift = 0.0
		close.yaw += sin(_time * 0.7) * 0.8
		pose = _mix(pose, close, _ease(_near))
	# Angles are set for a page 1440 wide. A wider window sees more table, not a bigger one.
	var wide := cam.get_viewport().get_visible_rect().size.x / 1440.0 if cam.is_inside_tree() else 1.0
	cam.fov = rad_to_deg(2.0 * atan(tan(deg_to_rad(pose.fov * 0.5)) * maxf(wide, 1.0)))
	var b := Basis(Vector3.UP, deg_to_rad(pose.yaw)) * Basis(Vector3.RIGHT, -deg_to_rad(pose.pitch))
	var pos: Vector3 = pose.target + b.z * pose.dist + b.y * pose.shift
	if _trauma > 0.0:
		var s: float = _trauma * _trauma * 0.11 * clampf(pose.dist / 20.0, 0.4, 1.0)
		pos += b.x * _noise.get_noise_2d(_time * 34.0, 0) * s + b.y * _noise.get_noise_2d(0, _time * 34.0) * s
	cam.transform = Transform3D(b, pos)
	var blur := soft and maxf(_near, _title) > 0.3
	if blur != (cam.attributes != null):
		cam.attributes = _lens if blur else null
	if blur:
		_lens.dof_blur_far_enabled = true
		_lens.dof_blur_far_distance = pose.dist * 1.35 + 1.5
