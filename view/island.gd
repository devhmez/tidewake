extends Node3D
## One living island. It shows weather and ownership and reacts to touches; it
## never reads or decides rules. Weather is a front that every material follows,
## so a change can be interrupted or reversed at any moment.
const Look = preload("res://view/look.gd")
const NAMES := ["shoal", "crown", "haven"]
const RX := 2.25
const RZ := 2.95
const SURFACE := 0.06
const DRAINED := -0.26
## Sweep plus local time plus plant delay is the 0.6 s the presenter waits for.
## Fronts are kept a little longer so the waterfalls can run out.
const SWEEP := 0.35
const LOCAL := 0.18
const KEEP := 1.1
const LAMPS := [Color("ffc066"), Look.MINT, Look.CORAL]
const LAMP_IDLE := 0.16
## Top of the big chimney on Haven.
const CHIMNEY := Vector3(1.895, 0.95, -0.252)
## A roll of dry grass crosses the gap between the plateaus along this line.
const TUMBLE := [Vector2(-1.18, 0.42), Vector2(-0.62, 0.05), Vector2(0.10, -0.06), Vector2(0.82, 0.30), Vector2(1.02, 1.02), Vector2(0.92, 1.95)]

var index := 0
var is_wet := false
var body: MeshInstance3D
var water: MeshInstance3D
var falls: MeshInstance3D
var trim: MeshInstance3D
var plants: Array[MeshInstance3D] = []      # wet, dry

var _mats: Array[ShaderMaterial] = []
var _base := 0.0
var _fronts: Array[Dictionary] = []
var _rings: Array[Vector4] = [Vector4(0, 0, -1, 0), Vector4(0, 0, -1, 0), Vector4(0, 0, -1, 0), Vector4(0, 0, -1, 0)]
var _ring_from: Array[float] = [0.0, 0.0, 0.0, 0.0]
var _burst := Vector4(0, 0, -1, 0)
var _burst_from := 0.0
var _clock := 0.0
var _calm := 0.0
var _calm_goal := 0.0
var _lamp_color: Color = LAMPS[0]
var _lamp_target: Color = LAMPS[0]
var _lamp_level := LAMP_IDLE
var _lamp_goal := LAMP_IDLE
var _low := false
var _still := false

var _rng := RandomNumberGenerator.new()
var _heights: Image
var _puffs: MeshInstance3D
var _boat: MeshInstance3D
var _boat_spot := Vector2.ZERO
var _walkers: Array[Dictionary] = []        # crabs and the lizard
var _fish: MeshInstance3D
var _fish_job := {"wait": 4.0, "t": -1.0}
var _tumble: MeshInstance3D
var _tumble_job := {"wait": 5.0, "t": -1.0}


func setup(p_index: int) -> void:
	index = p_index
	_rng.seed = 900 + index * 77
	_clock = index * 13.7
	var path := "res://assets/models/island_%s" % NAMES[index]
	var model: Node3D = load(path + ".glb").instantiate()
	add_child(model)
	var waves: Texture2D = load("res://assets/models/island_waves.png")
	var top: Texture2D = load(path + "_top.png")
	body = _part(model, "body", "ground", {
		"albedo_tex": load(path + "_albedo.jpg"), "normal_tex": load(path + "_normal.png"),
		"mask_tex": load(path + "_mask.png"), "top_tex": top, "waves_tex": waves,
		"seat_near": Look.TEAM[0], "seat_far": Look.TEAM[1]})
	water = _part(model, "water", "water", {"top_tex": top, "waves_tex": waves})
	falls = _part(model, "falls", "fall", {"waves_tex": waves})
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	falls.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	falls.sorting_offset = 0.5
	plants = [_part(model, "wet", "flora", {"grows_wet": 1.0}), _part(model, "dry", "flora", {"grows_wet": 0.0})]
	trim = _part(model, "trim", "island_trim", {})
	_boat = model.find_child("boat", true, false) as MeshInstance3D
	if _boat:
		_boat.material_override = trim.material_override
		_boat_spot = Vector2(_boat.position.x, _boat.position.z)
		_boat.set_instance_shader_parameter("place", _boat_spot)
	_heights = top.get_image()
	if _heights and _heights.is_compressed():
		_heights.decompress()
	_add_life()
	_add_puffs()
	_push()


func _part(model: Node3D, part: String, shader: String, params: Dictionary) -> MeshInstance3D:
	var n := model.find_child(part, true, false) as MeshInstance3D
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % shader)
	for k in params:
		m.set_shader_parameter(k, params[k])
	n.material_override = m
	n.extra_cull_margin = 0.5
	_mats.append(m)
	return n


# --- weather -----------------------------------------------------------------

## Change the weather. `from` is the island-local point the change spreads from.
func set_wet(wet: bool, from: Vector3, animate: bool) -> void:
	var goal := 1.0 if wet else 0.0
	if not animate:
		is_wet = wet
		_fronts.clear()
		_base = goal
		_push()
		return
	if wet == is_wet:
		return
	is_wet = wet
	# Three fronts can overlap. A fourth folds the oldest, nearly finished one away.
	if _fronts.size() == 3:
		_base = _fronts.pop_front().goal
	var at := Vector2(from.x, from.z)
	var reach := 0.0
	for i in 16:
		reach = maxf(reach, at.distance_to(Vector2(RX * cos(i * TAU / 16), RZ * sin(i * TAU / 16))))
	if _still:
		_fronts.append({"at": at, "t": 0.0, "goal": goal, "run": Vector4(reach, 0.0, 0.2, 0.0), "life": 0.2})
	else:
		_fronts.append({"at": at, "t": 0.0, "goal": goal, "run": Vector4(reach, SWEEP, LOCAL, 1.0), "life": KEEP})
	_push()


## The same front the shaders follow, for things that live on the island.
func wet_at(at: Vector3, delay := 0.0) -> float:
	var w := _base
	for f in _fronts:
		var r: Vector4 = f.run
		var d := clampf(Vector2(at.x, at.z).distance_to(f.at) / r.x, 0.0, 1.0)
		w = lerpf(w, f.goal, clampf((f.t - r.y * pow(d, 1.12) - delay * r.w) / r.z, 0.0, 1.0))
	return w


## Water height at a point, matching the water shader without its small waves.
func water_level(at: Vector3) -> float:
	return lerpf(DRAINED, SURFACE, smoothstep(0.0, 1.0, wet_at(at)))


## Ground height at an island-local point.
func ground_at(x: float, z: float) -> float:
	if _heights == null:
		return 0.0
	var s := _heights.get_size()
	return (_heights.get_pixel(
		clampi(int((x / 4.8 + 0.5) * s.x), 0, s.x - 1),
		clampi(int((z / 6.2 + 0.5) * s.y), 0, s.y - 1)).b - 0.5) * 0.6


# --- ownership and touch -------------------------------------------------------

## Light the lanterns: -1 nobody, 0 the player, 1 the rival.
func set_holder(owner_side: int, animate: bool) -> void:
	_lamp_target = LAMPS[owner_side + 1]
	_lamp_goal = LAMP_IDLE if owner_side < 0 else 1.0
	if not animate:
		_lamp_color = _lamp_target
		_lamp_level = _lamp_goal
		_push()


## Reaction at a point: rings on water, a puff on sand. On a crew plateau it
## starts from the lip, where it can be seen.
func ripple(at: Vector3, strength: float) -> void:
	if _still:
		return
	var from := 0.0
	for p in Look.PAD:
		if Vector2(at.x - p.x, at.z - p.z).length() < 0.9:
			at = p
			from = 0.96
	var beside := at + Vector3(from, 0, 0)
	if wet_at(beside) > 0.5:
		_rings.pop_back()
		_rings.push_front(Vector4(at.x, at.z, 0.0, strength))
		_ring_from.pop_back()
		_ring_from.push_front(from)
	else:
		_burst = Vector4(at.x, at.z, 0.0, strength)
		_burst_from = from


# --- options -------------------------------------------------------------------

func set_calm(amount: float) -> void:
	_calm_goal = clampf(amount, 0.0, 1.0)


func set_low(low: bool) -> void:
	_low = low
	for m in _mats:
		m.set_shader_parameter("detail", not low)
	for n in plants + [trim]:
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if low else GeometryInstance3D.SHADOW_CASTING_SETTING_ON


func set_still(still: bool) -> void:
	_still = still
	for m in _mats:
		m.set_shader_parameter("fade_only", 1.0 if still else 0.0)


# --- every frame ---------------------------------------------------------------

func _process(delta: float) -> void:
	_calm = move_toward(_calm, _calm_goal, delta * 3.0)
	var pace := lerpf(1.0, 0.4, _calm) * (0.3 if _still else 1.0)
	_clock += delta * pace
	for i in range(_fronts.size()):
		_fronts[i].t += delta
	for i in range(_fronts.size() - 1, -1, -1):
		if _fronts[i].t >= _fronts[i].life:
			_base = _fronts[i].goal
			_fronts = _fronts.slice(i + 1)
			break
	for i in 4:
		if _rings[i].z >= 0.0:
			_rings[i].z += delta
			if _rings[i].z > 1.8:
				_rings[i].z = -1.0
	if _burst.z >= 0.0:
		_burst.z += delta
		if _burst.z > 1.2:
			_burst.z = -1.0
	var k := 1.0 - exp(-delta * 7.0)
	_lamp_color = _lamp_color.lerp(_lamp_target, k)
	_lamp_level = lerpf(_lamp_level, _lamp_goal, k)
	_float_boat()
	var lively := not _low and not _still
	for w in _walkers:
		_walk(w, delta * pace, lively)
	_swim(delta, lively)
	_roll(delta, lively)
	_push()


func _push() -> void:
	var at := PackedVector4Array()
	var run := PackedVector4Array()
	for i in 3:
		if i < _fronts.size():
			var f := _fronts[i]
			at.append(Vector4(f.at.x, f.at.y, f.t, f.goal))
			run.append(f.run)
		else:
			at.append(Vector4(0, 0, -1, 0))
			run.append(Vector4.ONE)
	var motion := lerpf(1.0, 0.25, _calm) * (0.15 if _still else 1.0)
	for m in _mats:
		m.set_shader_parameter("base_wet", _base)
		m.set_shader_parameter("front_at", at)
		m.set_shader_parameter("front_run", run)
		m.set_shader_parameter("clock", _clock)
		m.set_shader_parameter("motion", motion)
		m.set_shader_parameter("lamp_color", _lamp_color)
		m.set_shader_parameter("lamp_level", _lamp_level)
	water.material_override.set_shader_parameter("rings", PackedVector4Array(_rings))
	water.material_override.set_shader_parameter("ring_from", PackedFloat32Array(_ring_from))
	var any_wet := _base > 0.0 or _fronts.any(func(f): return f.goal > 0.0)
	var any_dry := _base < 1.0 or _fronts.any(func(f): return f.goal < 1.0)
	water.visible = any_wet
	falls.visible = any_wet
	plants[0].visible = any_wet
	plants[1].visible = any_dry
	var drift := 0.0 if _low or _still else 1.0 - wet_at(Vector3.ZERO)
	var p: ShaderMaterial = _puffs.material_override
	p.set_shader_parameter("clock", _clock)
	p.set_shader_parameter("motion", motion)
	p.set_shader_parameter("burst", _burst)
	p.set_shader_parameter("burst_from", _burst_from)
	p.set_shader_parameter("drift_level", drift)
	p.set_shader_parameter("lamp_color", _lamp_color)
	p.set_shader_parameter("lamp_level", _lamp_level)


# --- life ----------------------------------------------------------------------

func _add_life() -> void:
	var zoo: Node3D = load("res://assets/models/island_life.glb").instantiate()
	for kind in ["crab", "crab", "lizard", "fish", "tumble"]:
		var n := MeshInstance3D.new()
		n.mesh = (zoo.find_child(kind, true, false) as MeshInstance3D).mesh
		n.material_override = trim.material_override
		add_child(n)
		n.visible = false
		match kind:
			"fish":
				_fish = n
			"tumble":
				_tumble = n
			_:
				var spot := _free_spot(Vector2.ZERO, 9.0)
				_walkers.append({"node": n, "crab": kind == "crab", "at": spot, "to": spot, "wait": _rng.randf_range(0.5, 4.0), "face": _rng.randf() * TAU, "y": ground_at(spot.x, spot.y)})
	zoo.free()
	_fish_job.wait = _rng.randf_range(3.0, 9.0)
	_tumble_job.wait = _rng.randf_range(4.0, 11.0)


## True when small feet can stand here: off the plateaus and the game's own spots.
func _standable(p: Vector2) -> bool:
	if Vector2(p.x / RX, p.y / RZ).length() > 0.84:
		return false
	for i in 2:
		if p.distance_to(Vector2(Look.PAD[i].x, Look.PAD[i].z)) < 1.10 or p.distance_to(Vector2(Look.SPIRE[i].x, Look.SPIRE[i].z)) < 0.42:
			return false
	if p.distance_to(Vector2(Look.BEACON.x, Look.BEACON.z)) < 0.54:
		return false
	return ground_at(p.x, p.y) < 0.075


func _free_spot(near: Vector2, reach: float) -> Vector2:
	for i in 40:
		var p := near + Vector2(_rng.randf_range(-1, 1), _rng.randf_range(-1, 1)) * reach
		if not _standable(p):
			continue
		# The way there has to be gentle too.
		var ok := true
		if reach < 5.0:
			var y := ground_at(near.x, near.y)
			for s in range(1, 9):
				var q := near.lerp(p, s / 8.0)
				var h := ground_at(q.x, q.y)
				ok = ok and _standable(q) and absf(h - y) < 0.04
				y = h
		if ok:
			return p
	return near if near != Vector2.ZERO else Vector2(-0.6, 0.0)


func _walk(w: Dictionary, delta: float, lively: bool) -> void:
	var n: MeshInstance3D = w.node
	var here := Vector3(w.at.x, 0, w.at.y)
	# The lizard keeps out of the wet.
	var size := 1.0 if w.crab else 1.0 - wet_at(here)
	n.visible = lively and size > 0.05
	if not n.visible:
		return
	var moving := false
	w.wait -= delta
	if w.wait <= 0.0:
		var d: Vector2 = w.to - w.at
		if d.length() < 0.01:
			w.wait = _rng.randf_range(1.2, 5.5)
			w.to = _free_spot(w.at, 0.5 if w.crab else 0.75)
			if w.to != w.at:
				var a := (w.to - w.at as Vector2).angle()
				# Crabs run sideways.
				w.face = -a + (PI * 0.5 if w.crab else 0.0)
		else:
			moving = true
			w.at += d.normalized() * minf(d.length(), delta * (0.34 if w.crab else 0.85))
	w.y = lerpf(w.y, ground_at(w.at.x, w.at.y), 1.0 - exp(-delta * 14.0))
	n.position = Vector3(w.at.x, w.y, w.at.y)
	n.rotation.y = lerp_angle(n.rotation.y, w.face, 1.0 - exp(-delta * 9.0))
	n.scale = Vector3.ONE * size * (1.05 if w.crab else 1.15)
	n.set_instance_shader_parameter("place", w.at)
	n.set_instance_shader_parameter("stride", 1.0 if moving else 0.0)


## A little fish leaps now and then where the pool is deep.
func _swim(delta: float, lively: bool) -> void:
	var j := _fish_job
	if j.t < 0.0:
		_fish.visible = false
		if not lively or not is_wet or _base < 1.0 or _calm > 0.3:
			return
		j.wait -= delta
		if j.wait > 0.0:
			return
		j.wait = _rng.randf_range(7.0, 16.0)
		for i in 30:
			var p := Vector2(_rng.randf_range(-1.7, 1.7), _rng.randf_range(-2.3, 2.3))
			var q := p + Vector2.from_angle(_rng.randf() * TAU) * 0.42
			if _standable(p) and _standable(q) and ground_at(p.x, p.y) < -0.05 and ground_at(q.x, q.y) < -0.05 and ground_at((p.x + q.x) / 2, (p.y + q.y) / 2) < 0.0:
				j.a = p
				j.b = q
				j.t = 0.0
				ripple(Vector3(p.x, 0, p.y), 0.35)
				break
		return
	j.t += delta / 0.72
	if j.t >= 1.0 or not lively:
		if lively and is_wet:
			ripple(Vector3(j.b.x, 0, j.b.y), 0.45)
		j.t = -1.0
		return
	var at: Vector2 = j.a.lerp(j.b, j.t)
	_fish.visible = true
	_fish.position = Vector3(at.x, SURFACE - 0.05 + 1.30 * j.t * (1.0 - j.t), at.y)
	var dir: Vector2 = j.b - j.a
	_fish.rotation = Vector3(0, -dir.angle(), atan2(1.30 * (1.0 - 2.0 * j.t), dir.length()))
	_fish.set_instance_shader_parameter("place", at)
	_fish.set_instance_shader_parameter("stride", 0.6)


## A ball of dry grass blows through the gap between the plateaus.
func _roll(delta: float, lively: bool) -> void:
	var j := _tumble_job
	if j.t < 0.0:
		_tumble.visible = false
		if not lively or is_wet or _base > 0.0 or _calm > 0.3:
			return
		j.wait -= delta
		if j.wait <= 0.0:
			j.wait = _rng.randf_range(11.0, 22.0)
			j.t = 0.0
		return
	j.t += delta / 4.2
	if j.t >= 1.0 or not lively:
		j.t = -1.0
		return
	var f: float = j.t * (TUMBLE.size() - 1)
	var i := mini(int(f), TUMBLE.size() - 2)
	var p := Vector2(TUMBLE[i]).cubic_interpolate(TUMBLE[i + 1], TUMBLE[maxi(i - 1, 0)], TUMBLE[mini(i + 2, TUMBLE.size() - 1)], f - i)
	var h := ground_at(p.x, p.y)
	j.y = lerpf(j.get("y", h), h, 1.0 - exp(-delta * 10.0))
	var size := smoothstep(0.0, 0.10, j.t) * smoothstep(1.0, 0.90, j.t) * (1.0 - wet_at(Vector3(p.x, 0, p.y)))
	_tumble.visible = size > 0.02
	_tumble.scale = Vector3.ONE * maxf(size, 0.02)
	_tumble.position = Vector3(p.x, maxf(j.y, h) + 0.075 + 0.075 * absf(sin(j.t * 26.0)), p.y)
	_tumble.rotation = Vector3(j.t * 5.0, 0.4, -j.t * 34.0)


## The rowing boat rides the water up and settles on its side when it drains.
func _float_boat() -> void:
	if _boat == null:
		return
	var at := Vector3(_boat_spot.x, 0, _boat_spot.y)
	var ground := ground_at(at.x, at.z)
	var level := water_level(at)
	var afloat := smoothstep(ground + 0.005, ground + 0.055, level)
	var sway := (1.0 - _calm * 0.7) * (0.0 if _still else 1.0)
	var bob := sin(_clock * 1.3) * 0.006 * sway
	_boat.position = Vector3(at.x, maxf(ground + 0.040, level + 0.012 + bob), at.z)
	_boat.rotation = Vector3(
		lerpf(0.40, sin(_clock * 1.05) * 0.055 * sway, afloat),
		0.42 + lerpf(0.10, sin(_clock * 0.31) * 0.10 * sway, afloat),
		lerpf(0.05, sin(_clock * 0.83 + 1.0) * 0.040 * sway, afloat))


## Centres of the lanterns, read back from the glass in the fittings mesh.
func _lamp_spots() -> PackedVector3Array:
	var a := trim.mesh.surface_get_arrays(0)
	var points: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var paint: PackedColorArray = a[Mesh.ARRAY_COLOR]
	var sum: Array[Vector4] = []
	for i in points.size():
		if paint[i].a < 0.9:
			continue
		var p := points[i]
		var found := false
		for k in sum.size():
			if p.distance_to(Vector3(sum[k].x, sum[k].y, sum[k].z) / sum[k].w) < 0.09:
				sum[k] += Vector4(p.x, p.y, p.z, 1.0)
				found = true
				break
		if not found:
			sum.append(Vector4(p.x, p.y, p.z, 1.0))
	var out := PackedVector3Array()
	for s in sum:
		if s.w > 24.0:          # a window is 16 corners and needs no halo
			out.append(Vector3(s.x, s.y, s.z) / s.w)
	return out


func _add_puffs() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var jobs := [[20, 0.0], [7, 0.5]]
	if index == 2:
		jobs.append([9, 1.0])
	var v := 0
	for job in jobs:
		for i in job[0]:
			for c in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
				st.set_uv(c)
				st.set_uv2(Vector2((i + 0.37 * fmod(i * 0.618, 1.0)) / job[0], job[1]))
				st.add_vertex(Vector3(c.x - 0.5, 0, c.y - 0.5))
			for k in [0, 1, 2, 0, 2, 3]:
				st.add_index(v + k)
			v += 4
	var lamps := _lamp_spots()
	for i in lamps.size():
		for c in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
			st.set_uv(c)
			st.set_uv2(Vector2(float(i) / lamps.size(), 2.0))
			st.add_vertex(lamps[i])
		for k in [0, 1, 2, 0, 2, 3]:
			st.add_index(v + k)
		v += 4
	_puffs = MeshInstance3D.new()
	_puffs.mesh = st.commit()
	_puffs.custom_aabb = AABB(Vector3(-2.6, -0.2, -3.2), Vector3(5.2, 2.2, 6.4))
	_puffs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_puffs.sorting_offset = 1.0
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/island_puff.gdshader")
	m.set_shader_parameter("chimney", CHIMNEY if index == 2 else Vector3.ZERO)
	_puffs.material_override = m
	add_child(_puffs)
