extends Node3D
## The 3D table: camera, light, set dressing, three islands and everything that
## stands on them. It can be synced to any state at once; the stage animates.
const D = preload("res://game/duel.gd")
const Cards = preload("res://game/cards.gd")
const Look = preload("res://view/look.gd")
const Crew = preload("res://view/crew.gd")
const Island = preload("res://view/island.gd")
const TableSet = preload("res://view/table_set.gd")
const Beacon = preload("res://view/beacon.gd")
const Spire = preload("res://view/spire.gd")
const Keeper = preload("res://view/keeper.gd")
const Room = preload("res://view/room.gd")

var lighting = preload("res://view/lighting.gd").new()
var rig = preload("res://view/camera_rig.gd").new()
var fx = preload("res://view/fx.gd").new()
var cards = preload("res://view/cards_3d.gd").new()
var table_set = TableSet.new()
var keeper = Keeper.new()
var room = Room.new()
var camera: Camera3D
var islands := []
var beacons := []
var crews := [[null, null, null], [null, null, null]]
var spires := [[null, null, null], [null, null, null]]
var still := false
var _lit := -1
var _time := 0.0
## Downward knock on each island when something lands on it, and its speed.
var _dip := [0.0, 0.0, 0.0]
var _dip_speed := [0.0, 0.0, 0.0]


func _ready() -> void:
	add_child(lighting)
	add_child(rig)
	camera = rig.cam
	add_child(table_set)
	add_child(room)
	room.setup()
	add_child(keeper)
	keeper.setup()
	for i in 3:
		var isle = Island.new()
		add_child(isle)
		isle.position.x = Look.ISLAND_X[i]
		isle.setup(i)
		islands.append(isle)
		var b = Beacon.new()
		isle.add_child(b)
		b.position = Look.BEACON
		b.sink(false)
		beacons.append(b)
	add_child(fx)
	cards.camera = camera
	add_child(cards)
	cards.prepare()


func _process(delta: float) -> void:
	if still:
		return
	_time += delta
	# The islands breathe on the air by two hundredths of a unit, each on its own
	# beat, and give under anything that lands on them.
	var step := minf(delta, 0.033)
	for i in 3:
		_dip_speed[i] += (-_dip[i] * 190.0 - _dip_speed[i] * 13.0) * step
		_dip[i] += _dip_speed[i] * step
		islands[i].position.y = sin(_time * (0.62 + i * 0.07) + i * 2.1) * 0.022 + _dip[i]


## Something of this weight just landed on an island.
func knock(i: int, weight: float) -> void:
	if not still:
		_dip_speed[i] -= weight


func set_still(on: bool) -> void:
	still = on
	rig.still = on
	fx.still = on
	cards.still = on
	lighting.still = on
	table_set.set_still(on)
	keeper.set_still(on)
	room.set_still(on)
	for i in 3:
		islands[i].set_still(on)
		islands[i].position.y = 0.0
		_dip[i] = 0.0
		_dip_speed[i] = 0.0
		beacons[i].set_still(on)
		for p in 2:
			if crews[p][i] != null:
				crews[p][i].set_still(on)
			if spires[p][i] != null:
				spires[p][i].set_still(on)


func set_low(on: bool) -> void:
	lighting.set_quality(not on)
	fx.low = on
	rig.soft = not on
	table_set.set_low(on)
	keeper.set_low(on)
	room.set_low(on)
	for i in 3:
		islands[i].set_low(on)


## Quiets ambient motion around the focus. -1 lets everything move again.
func hush(focus: int, amount := 0.8) -> void:
	table_set.set_calm(amount if focus >= 0 else 0.0)
	for i in 3:
		var c := amount if i == focus else 0.0
		islands[i].set_calm(c)
		for p in 2:
			if crews[p][i] != null:
				crews[p][i].calm = c


# --- geometry helpers ------------------------------------------------------

func island_point(i: int, height := 0.0) -> Vector3:
	return Vector3(Look.ISLAND_X[i], height, 0)


func pad_point(side: int, i: int, height := 0.0) -> Vector3:
	return islands[i].position + Look.PAD[side] + Vector3.UP * height


func spire_point(side: int, i: int, height := 0.0) -> Vector3:
	return islands[i].position + Look.SPIRE[side] + Vector3.UP * height


## Where a full-board 2D point lies above the table, for motes flying to the score.
func from_screen(at: Vector2, depth := 26.0) -> Vector3:
	return camera.project_position(at, depth)


func on_screen(at: Vector3) -> Vector2:
	return camera.unproject_position(at)


## The island point under the pointer, for touching the board itself.
func touch_point(i: int, at: Vector2) -> Vector3:
	var from := camera.project_ray_origin(at)
	var dir := camera.project_ray_normal(at)
	var hit = Plane(Vector3.UP, 0.1).intersects_ray(from, dir)
	if hit == null:
		return Vector3.INF
	var local: Vector3 = hit - islands[i].position
	return local if Vector2(local.x / 2.1, local.z / 2.8).length() < 1.0 else Vector3.INF


## The creature standing nearest a touched point, or null. Tall bodies lean over
## their pads on screen, so the point is compared a little above the ground too.
func crew_near(i: int, local: Vector3):
	var best = null
	var near := 1.15
	for p in 2:
		var c = crews[p][i]
		if c == null:
			continue
		var d := minf(local.distance_to(Look.PAD[p]), local.distance_to(Look.PAD[p] + Vector3(0, 0, -0.7)))
		if d < near:
			near = d
			best = c
	return best


# --- pieces ----------------------------------------------------------------

func place_crew(side: int, i: int, id: String):
	var c = Crew.new()
	islands[i].add_child(c)
	c.setup(id, side, Look.PAD[side])
	if still:
		c.set_still(true)
	crews[side][i] = c
	return c


func drop_crew(side: int, i: int):
	var c = crews[side][i]
	crews[side][i] = null
	return c


func place_spire(side: int, i: int, animate: bool):
	var t = Spire.new()
	islands[i].add_child(t)
	t.position = Look.SPIRE[side]
	t.setup(side)
	t.set_still(still)
	t.place(animate and not still)
	spires[side][i] = t
	return t


## Crosswind: exchange two crew slots, carrying health and the spent mark along.
func swap_crews(side: int, a: int, b: int, time: float) -> void:
	var pair := [crews[side][a], crews[side][b]]
	for k in 2:
		var c = pair[k]
		if c == null:
			continue
		var to: Node3D = islands[b if k == 0 else a]
		c.reparent(to)
		c.travel(Look.PAD[side], time)
	crews[side][a] = pair[1]
	crews[side][b] = pair[0]


func light_beacon(i: int, animate: bool) -> void:
	if i == _lit:
		return
	if _lit >= 0:
		beacons[_lit].sink(animate and not still)
	_lit = i
	beacons[i].rise(animate and not still)


## How strongly the board currently feeds one creature, 0..3 glow tiers.
static func glow_of(s: Dictionary, p: int, i: int) -> float:
	var u: Dictionary = s.units[p][i]
	if u.is_empty():
		return 0.0
	var d: Dictionary = Cards.LIST[u.id]
	if u.id in ["ray", "ram"]:
		return s.wet.count(d.wet)
	return 3.0 if s.wet[i] == d.wet else 0.0


## Sole occupant of an island, or -1.
static func holder_of(s: Dictionary, i: int) -> int:
	var here := [not s.units[0][i].is_empty(), not s.units[1][i].is_empty()]
	return -1 if here[0] == here[1] else (0 if here[0] else 1)


func refresh_mood(s: Dictionary, animate := true) -> void:
	var share: float = s.wet.count(true) / 3.0
	lighting.set_damp(share, animate)
	room.set_weather(share, animate)
	for i in 3:
		islands[i].set_holder(holder_of(s, i), animate)
		for p in 2:
			if crews[p][i] != null:
				crews[p][i].set_glow(glow_of(s, p, i), animate)
				crews[p][i].set_sheen(s.wet[i], animate)


## Puts the scene in exactly the given state. Safe to call at any time.
func sync(s: Dictionary, animate := false) -> void:
	light_beacon(D.beacon(s), animate)
	for i in 3:
		islands[i].set_wet(s.wet[i], Vector3.ZERO, animate)
		for p in 2:
			var u: Dictionary = s.units[p][i]
			var c = crews[p][i]
			if c != null and (u.is_empty() or c.id != u.id):
				drop_crew(p, i).queue_free()
				c = null
			if not u.is_empty():
				if c == null:
					c = place_crew(p, i, u.id)
				c.set_spent(u.shaped, animate)
			if s.sites[p][i] and spires[p][i] == null:
				place_spire(p, i, animate)
			elif not s.sites[p][i] and spires[p][i] != null:
				spires[p][i].queue_free()
				spires[p][i] = null
	refresh_mood(s, animate)
