extends Node
## Turns rule events into a performance. It keeps `shown`, the state as the
## player currently sees it, and moves it forward at the moment each consequence
## becomes visible. It cannot influence the outcome: after every batch `shown`
## is replaced by the real state and the scene is synced to it.
const D = preload("res://game/duel.gd")
const Cards = preload("res://game/cards.gd")
const Look = preload("res://view/look.gd")
const Banter = preload("res://view/banter.gd")
const PAN := [-0.55, 0.0, 0.55]
## Seconds between the rival's remarks, so he stays welcome.
const PAUSE := 7.0

signal changed

var world
var hud
var sound
var shown: Dictionary = {}
## Skips all staging. Used by tests and by "skip" in replays.
var instant := false
var still := false
## True while a batch of events is being performed.
var running := false
var _queue: Array = []
var _final: Dictionary = {}
var _aborted := false
## The printed card currently lying on the table, waiting to become something.
var _card: MeshInstance3D
## Species already introduced in this duel. Each gets one close look.
var _met := {}
var _banter := Banter.new()
var _quiet := 0.0
## Practice keeps the rival's mouth shut: the lesson is talking.
var mute := false


func reset(state: Dictionary, animate := false) -> void:
	shown = state.duplicate(true)
	_met = {}
	_quiet = 0.0
	for p in 2:
		for i in 3:
			if not shown.units[p][i].is_empty():
				_met[shown.units[p][i].id] = true
	world.cards.clear()
	_card = null
	world.sync(shown, animate)
	world.keeper.set_cards(shown.hands[1].size())
	changed.emit()


func _process(delta: float) -> void:
	_quiet = maxf(0.0, _quiet - delta)


## Drops everything still queued. `running` turns false once the current beat ends.
func abort() -> void:
	_aborted = true
	_queue.clear()


func present(events: Array, final: Dictionary) -> void:
	running = true
	_aborted = false
	_queue = events.duplicate()
	_final = final
	if not instant:
		while not _queue.is_empty() and not instant:
			var e: Dictionary = _queue.pop_front()
			var handler := "_on_" + str(e.kind)
			if has_method(handler):
				await call(handler, e)
		if world.rig.away() and (final.winner == D.LIVE or _aborted):
			await _come_back()
	_queue = []
	running = false
	if _aborted:
		return
	shown = final.duplicate(true)
	world.sync(shown, not instant)
	world.keeper.set_cards(shown.hands[1].size())
	changed.emit()


## Ends a close-up. The interface returns as the table view does, and only then is
## the player asked for anything.
func _come_back() -> void:
	world.rig.home()
	world.rig.leave(0.5)
	# Labels hang on the islands, so they wait until the islands are nearly in place.
	await wait(0.3)
	hud.cinema(false)
	while world.rig.away() and not instant:
		await get_tree().process_frame
	if instant:
		world.rig.snap()


## Drops to creature height for one important moment. False when close-ups are off.
func _close_up(at: Vector3, side: int, time := 0.5, close := 1.0) -> bool:
	if not world.rig.can_shoot() or instant:
		return false
	hud.cinema(true)
	world.rig.visit(at, side, time, close)
	return true


## The rival reacts with his body, and sometimes with a line.
func rival(clip: String, topic := "", chance := 1.0) -> void:
	if instant:
		return
	if clip != "":
		world.keeper.react(clip)
	if topic == "" or mute or _quiet > 0.0 or randf() > chance:
		return
	_quiet = PAUSE + hud.say(_banter.pick(topic))


func wait(seconds: float) -> void:
	if instant or seconds <= 0.0:
		return
	await get_tree().create_timer(seconds * (0.7 if still else 1.0), false).timeout


## Takes the run of events of one kind from the front of the queue.
func _take(kind: String) -> Array:
	var out := []
	while not _queue.is_empty() and _queue[0].kind == kind:
		out.append(_queue.pop_front())
	return out


func _publish() -> void:
	world.refresh_mood(shown)
	changed.emit()


# --- playing a card --------------------------------------------------------

func _on_play(e: Dictionary) -> void:
	var i: int = e.island
	var target: Vector3 = world.pad_point(e.side, i)
	var sky := false
	if e.card in ["rain", "heat"]:
		target = world.island_point(i, 0.12)
	elif e.card == "bolt":
		# A wish is thrown upward. It burns above the creature it is aimed at.
		target = world.pad_point(1 - e.side, i, 3.1) + Vector3(-1.1, 0, -0.6)
		sky = true
	elif e.card == "spire":
		target = world.spire_point(e.side, i)
	world.hush(i, 0.7)
	world.keeper.look_toward(target)
	if e.card == "shape":
		if e.side == 1:
			rival("smug", "shape", 0.4)
			await wait(0.35)
		return
	var held: Array
	if e.side == 0:
		var from: Vector2 = hud.lift_card(e.slot, e.card, 0.14)
		shown.hands[0].pop_at(e.slot)
		shown.energy[0] -= Cards.LIST[e.card].cost
		changed.emit()
		await wait(0.14)
		held = world.cards.throw(e.card, from, target, sky)
	else:
		await wait(world.keeper.place())
		sound.play("card_drop")
		held = world.cards.reveal(e.card, world.keeper.tip(), target, sky)
		shown.hands[1].pop_at(e.slot)
		shown.energy[1] -= Cards.LIST[e.card].cost
		world.keeper.set_cards(shown.hands[1].size())
		changed.emit()
	_card = held[0]
	# The sound has its own run-up and lands 0.215 seconds in.
	await wait(held[1] - 0.215)
	sound.play("card_play", 1.0, PAN[i])
	await wait(0.215)
	if sky:
		world.fx.burst("glint", target)
		return
	world.knock(i, 0.9)
	world.fx.burst("dust", target + Vector3.UP * 0.06, Color(1, 1, 1, 0.45))
	world.islands[i].ripple(target - world.islands[i].position, 0.7)


func _on_summon(e: Dictionary) -> void:
	var i: int = e.island
	var at: Vector3 = world.pad_point(e.side, i)
	# The first of each species is met face to face.
	var close := false
	if not _met.has(e.id):
		_met[e.id] = true
		close = _close_up(at, e.side)
		if close:
			await wait(0.38)
	if e.side == 1:
		rival("smug", "summon", 0.45)
	world.cards.consume(_card, 0.62, 0.10)
	world.fx.summon(at, e.side, shown.wet[i])
	var c = world.place_crew(e.side, i, e.id)
	var time: float = c.summon()
	shown.units[e.side][i] = D.crew(e.id)
	sound.play("summon", 1.0, PAN[i])
	_publish()
	await wait(0.45)
	world.islands[i].ripple(Look.PAD[e.side], 0.8)
	sound.play("call_" + e.id, 1.0, PAN[i])
	await wait(maxf(time - 0.45, 0.0) + (0.75 if close else 0.12))
	if close:
		await _come_back()
	world.hush(-1)


func _on_site(e: Dictionary) -> void:
	var i: int = e.island
	world.cards.consume(_card, 0.5, 0.06)
	world.place_spire(e.side, i, true)
	world.knock(i, 0.5)
	if e.side == 1:
		rival("smug", "spire", 0.4)
	sound.play("spire", 1.0, PAN[i])
	world.islands[i].ripple(Look.SPIRE[e.side], 0.6)
	await wait(0.45)
	shown.sites[e.side][i] = true
	var stats := _take("stat")
	if not stats.is_empty():
		world.spires[e.side][i].pulse()
		world.fx.pulse(world.spire_point(e.side, i, 1.1), world.pad_point(e.side, i, 0.7), e.side == 0)
		await wait(0.24)
	_publish()
	_deltas(stats)
	await wait(0.5)
	world.hush(-1)


## The key moment of the game. Source first, then the land, then the ripple. The whole
## room gives up its light, and the changed island keeps the only bright spot.
func _on_weather(e: Dictionary) -> void:
	var i: int = e.island
	var from := Vector3.ZERO
	var before: Array = D.forecast(shown)
	if e.cause == "shape":
		from = Look.PAD[e.side]
	else:
		world.cards.consume(_card, 0.45, 0.12)
		world.lighting.surge("storm" if e.wet else "sun", world.island_point(i), 1.15)
		world.room.surge("storm" if e.wet else "sun", 1.6)
		if e.wet:
			world.lighting.lightning(0.8)
			world.fx.rain(world.island_point(i))
		else:
			world.fx.sun(world.island_point(i))
		if e.side == 1:
			rival("", "rain" if e.wet else "heat", 0.3)
		await wait(0.25)
	sound.play("flood" if e.wet else "dry", 1.0, PAN[i])
	world.islands[i].set_wet(e.wet, from, true)
	await wait(0.42)
	var stats := _take("stat")
	var origin: Vector3 = world.island_point(i, 0.25) + from * Vector3(1, 0, 1)
	var tint := Color("6fefff") if e.wet else Color("ffb75e")
	var arrive := 0.0
	var far := false
	for x in stats:
		var to: Vector3 = world.pad_point(x.side, x.island, 0.7)
		if x.island != i:
			far = true
			arrive = maxf(arrive, world.fx.pulse(origin, to, e.wet))
		else:
			world.fx.ring(world.pad_point(x.side, x.island, 0.06), tint, 1.2, 0.5)
	if far:
		sound.play("pulse_%d" % i, 1.0, PAN[i])
	await wait(maxf(arrive, 0.18))
	shown.wet[i] = e.wet
	_publish()
	for x in stats:
		world.islands[x.island].ripple(Look.PAD[x.side], 0.7)
		if x.island != i:
			world.knock(x.island, 0.35)
			world.fx.ring(world.pad_point(x.side, x.island, 0.08), tint, 1.1, 0.45)
	_deltas(stats)
	_judge(e.side, before)
	await wait(0.72 if not stats.is_empty() else 0.3)
	world.hush(-1)


## The rival understands a reversal at the same moment the player does.
func _judge(side: int, before: Array) -> void:
	var now: Array = D.forecast(shown)
	var swing := 0
	for k in 3:
		if before[k] != now[k]:
			swing += int(now[k] == 0) + int(before[k] == 1) - int(now[k] == 1) - int(before[k] == 0)
	if side == 0 and swing > 0:
		rival("shock", "turned", 0.75)
	elif side == 1 and swing < 0:
		rival("laugh", "turns", 0.75)
	elif side == 0 and swing < 0:
		rival("smug")


## Signed changes and matching body language, all at once.
func _deltas(stats: Array) -> void:
	var up := false
	var down := false
	for x in stats:
		var d: int = x.strike[1] - x.strike[0]
		var g: int = x.armor[1] - x.armor[0]
		var c = world.crews[x.side][x.island]
		if d != 0:
			hud.pop(x.side, x.island, "%+d strike" % d, "up" if d > 0 else "down")
		if g != 0:
			hud.pop(x.side, x.island, "%+d guard" % g, "guard" if g > 0 else "down")
		if c != null:
			c.react(d > 0 or g > 0)
		up = up or d > 0 or g > 0
		down = down or d < 0 or g < 0
	if up:
		sound.play("stat_up")
	if down:
		sound.play("stat_down")


func _on_stat(e: Dictionary) -> void:
	# A strike change with no weather or site before it, for example after Crosswind.
	_queue.push_front(e)
	var stats := _take("stat")
	_publish()
	_deltas(stats)
	await wait(0.55)


func _on_shape(e: Dictionary) -> void:
	var i: int = e.island
	var c = world.crews[e.side][i]
	shown.units[e.side][i].shaped = true
	if c != null:
		c.set_spent(true, true)
	sound.play("shape", 1.0, PAN[i])
	await wait(0.42)
	world.fx.breath(world.pad_point(e.side, i), Cards.LIST[e.id].wet)
	hud.pop(e.side, i, "Resting", "down")


func _on_damage(e: Dictionary) -> void:
	var i: int = e.island
	world.cards.consume(_card, 0.26, 0.05)
	world.lighting.surge("star", world.island_point(i), 0.45, 0.16, 0.7)
	world.room.surge("star", 1.2)
	await wait(0.16)
	sound.play("bolt_fall", 1.0, PAN[i])
	await wait(world.fx.star(world.pad_point(e.side, i)))
	world.knock(i, 1.6)
	if e.side == 1:
		rival("shock")
	world.fx.star_hit(world.pad_point(e.side, i))
	sound.play("bolt_hit", 1.0, PAN[i])
	world.rig.shake(0.35)
	var c = world.crews[e.side][i]
	if c != null:
		c.hurt(c.home + Vector3(-1, 0, -1), e.amount, false)
	shown.units[e.side][i].hp = e.hp
	hud.pop(e.side, i, "-%d health" % e.amount, "damage")
	changed.emit()
	await wait(0.5)
	world.hush(-1)


func _on_heal(e: Dictionary) -> void:
	var i: int = e.island
	world.cards.consume(_card, 0.5, 0.05)
	world.fx.wrap(world.pad_point(e.side, i))
	if e.side == 1:
		rival("nod", "mend", 0.4)
	sound.play("heal", 1.0, PAN[i])
	await wait(0.4)
	shown.units[e.side][i].hp = e.hp
	hud.pop(e.side, i, "+%d health" % e.amount, "heal")
	var c = world.crews[e.side][i]
	if c != null:
		c.react(true)
	changed.emit()
	await wait(0.5)
	world.hush(-1)


func _on_move(e: Dictionary) -> void:
	var a: Vector3 = world.pad_point(e.side, e.from)
	var b: Vector3 = world.pad_point(e.side, e.to)
	world.cards.consume(_card, 0.34, 0.02)
	sound.play("wind", 1.0, PAN[e.from])
	if e.side == 1:
		rival("smug", "swap", 0.4)
	world.fx.gust(a, b)
	if e.other != "":
		world.fx.gust(b, a)
	await wait(0.12)
	world.swap_crews(e.side, e.from, e.to, 0.62)
	await wait(0.64)
	var held: Dictionary = shown.units[e.side][e.from]
	shown.units[e.side][e.from] = shown.units[e.side][e.to]
	shown.units[e.side][e.to] = held
	for i in [e.from, e.to]:
		if not shown.units[e.side][i].is_empty():
			world.islands[i].ripple(Look.PAD[e.side], 0.8)
	sound.play("summon", 0.9, PAN[e.to])
	_publish()
	await wait(0.2)
	world.hush(-1)


func _on_commit(e: Dictionary) -> void:
	sound.play("commit", 1.0 if e.side == 0 else 0.84)


# --- clash -----------------------------------------------------------------

func _on_clash(_e: Dictionary) -> void:
	shown.side = 2
	changed.emit()
	world.keeper.think(false)
	world.lighting.surge("clash", world.island_point(1), -1.0, 0.4)
	await wait(0.3)


func _on_exchange(e: Dictionary) -> void:
	var i: int = e.island
	var pair := [world.crews[0][i], world.crews[1][i]]
	var fatal: bool = not _queue.is_empty() and _queue[0].kind == "knockout"
	world.hush(i, 1.0)
	world.keeper.look_toward(world.island_point(i))
	world.lighting.surge("clash", world.island_point(i), -1.0, 0.25)
	# A clash that ends a creature is seen from its own height.
	if fatal and world.rig.can_shoot():
		hud.cinema(true)
		world.rig.duel(world.island_point(i))
		await wait(0.5)
	else:
		if world.rig.away():
			await _come_back()
		world.rig.focus(world.island_point(i))
		await wait(0.34)
	var hits: Array = e.strike
	var both: bool = hits[0] > 0 and hits[1] > 0
	if hits[0] == 0 and hits[1] == 0:
		for p in 2:
			hud.pop(p, i, "No strike", "guard")
		await wait(0.6)
		return
	var gap: float = Look.PAD[0].distance_to(Look.PAD[1])
	for p in 2:
		if hits[p] > 0 and pair[p] != null:
			pair[p].attack(Look.PAD[1 - p], gap * 0.5 - 0.52 if both else gap - 1.0)
	sound.play("lunge", 1.0, PAN[i])
	await wait(0.30)
	# Contact. Both results land on the same frame.
	var world_mid: Vector3 = world.pad_point(0, i, 0.55).lerp(world.pad_point(1, i, 0.55), 0.5)
	var total: int = e.damage[0] + e.damage[1]
	for p in 2:
		var q := 1 - p
		if hits[q] <= 0:
			continue
		var here: Vector3 = world_mid if both else world.pad_point(p, i, 0.55)
		var toward: Vector3 = (world.pad_point(q, i) - world.pad_point(p, i)).normalized()
		world.fx.strike(e.ids[q], here + toward * 0.6 - Vector3.UP * 0.55, here - toward * 0.1 - Vector3.UP * 0.55)
		if e.blocked[p] > 0:
			world.fx.guard(world.pad_point(p, i) if not both else here - toward * 0.5 - Vector3.UP * 0.55, toward)
			hud.pop(p, i, "%d blocked" % e.blocked[p], "guard")
			sound.play("guard", 1.0, PAN[i])
		if pair[p] != null:
			if e.damage[p] > 0:
				pair[p].hurt(Look.PAD[q], e.damage[p], hits[p] > 0)
				hud.pop(p, i, "-%d health" % e.damage[p], "damage")
			elif hits[p] <= 0:
				pair[p].perform("guard", 0.04)
			pair[p].hold(0.13 if fatal else 0.075)
		if not shown.units[p][i].is_empty():
			shown.units[p][i].hp = e.hp[p]
	world.fx.impact(world_mid if both else world.pad_point(0 if hits[1] > 0 else 1, i, 0.55), total * 0.5)
	world.islands[i].ripple(Vector3.ZERO, minf(1.0, 0.4 + total * 0.12))
	world.knock(i, 0.8 + total * 0.22)
	world.rig.shake(clampf(0.22 + total * 0.07, 0.25, 0.7))
	sound.play("impact_heavy" if total >= 6 else "impact", 1.0, PAN[i])
	changed.emit()
	await wait(0.46)
	if _queue.is_empty() or _queue[0].kind != "knockout":
		await wait(0.42)


func _on_knockout(e: Dictionary) -> void:
	_queue.push_front(e)
	var fallen := _take("knockout")
	if fallen.size() == 2:
		rival("grumble")
	elif fallen[0].side == 1:
		rival("shock", "lost", 0.7)
	else:
		rival("laugh", "broke", 0.6)
	for x in fallen:
		var c = world.drop_crew(x.side, x.island)
		if c != null:
			c.shatter()
			world.fx.breakup(world.pad_point(x.side, x.island), c.GLAZE[x.id])
		shown.units[x.side][x.island] = {}
		hud.pop(x.side, x.island, "Broken", "ko")
		sound.play("ko", 1.0, PAN[x.island])
	_publish()
	await wait(0.9 if world.rig.away() else 0.62)
	world.hush(-1)


func _on_score(e: Dictionary) -> void:
	world.lighting.settle()
	world.keeper.look_home()
	if world.rig.away():
		await _come_back()
	world.rig.home()
	world.hush(-1)
	_queue.push_front(e)
	var scores := _take("score")
	await wait(0.22)
	var longest := 0.0
	for x in scores:
		if x.side < 0:
			continue
		var c = world.crews[x.side][x.island]
		if c != null and not c.spent:
			c.perform("win")
		var goal: Vector3 = world.from_screen(hud.score_point(x.side))
		var time: float = world.fx.motes(world.pad_point(x.side, x.island), goal, x.value, Look.TEAM[x.side])
		longest = maxf(longest, time)
		sound.play("mote_%d" % x.value, 1.0 if x.side == 0 else 0.84, PAN[x.island])
		await wait(0.14)
	await wait(longest)
	for x in scores:
		if x.side >= 0:
			shown.light[x.side] += x.value
	for p in 2:
		hud.tick_score(p, shown.light[p])
	changed.emit()
	var gain := [0, 0]
	for x in scores:
		if x.side >= 0:
			gain[x.side] += x.value
	if _final.winner == D.LIVE:
		var lead: int = shown.light[1] - shown.light[0]
		if gain[1] > gain[0]:
			rival("nod", "ahead" if lead >= 3 else "scored", 0.5)
		elif gain[0] > gain[1]:
			rival("grumble", "behind" if lead <= -3 else "outscored", 0.5)
	await wait(0.65)


## The last word belongs to the two people at the table.
func _on_end(_e: Dictionary) -> void:
	var w: int = _final.winner
	shown.winner = w
	shown.side = 3
	changed.emit()
	world.lighting.settle(0.4)
	if world.rig.can_shoot():
		hud.cinema(true)
		# The loser sinks behind the table edge, so the camera follows him down.
		world.rig.face_rival(1.1, 25.0, 0.7 if w == 0 else 0.0)
		await wait(0.75)
	if w < 2:
		world.keeper.mood_hold("defeat" if w == 0 else "cheer")
		world.room.surge("win" if w == 0 else "lose", 3.2)
	else:
		world.keeper.react("nod")
	_quiet = 0.0
	rival("", ["lose", "win", "draw"][w])
	await wait(2.3)


# --- between rounds --------------------------------------------------------

func _on_round(e: Dictionary) -> void:
	if world.rig.away():
		await _come_back()
	shown.round = e.round
	shown.side = e.leader
	shown.energy = [D.ENERGY, D.ENERGY]
	sound.play("round")
	hud.banner("Round %d" % e.round,
			"You play first, the rival answers" if e.leader == 0 else "%s plays first, you answer" % hud.rival_name,
			"you" if e.leader == 0 else "rival")
	changed.emit()
	await wait(0.35)


func _on_beacon(e: Dictionary) -> void:
	world.light_beacon(e.to, true)
	sound.play("beacon", 1.0, PAN[e.to])
	await wait(0.6)


func _on_rest(e: Dictionary) -> void:
	shown.units[e.side][e.island].shaped = false
	var c = world.crews[e.side][e.island]
	if c != null:
		c.set_spent(false, true)


func _on_draw(e: Dictionary) -> void:
	shown.hands[e.side] = _final.hands[e.side].duplicate()
	shown.decks[e.side] = _final.decks[e.side].duplicate()
	if e.side == 0:
		sound.play("deal")
		changed.emit()
		hud.deal(e.count)
		await wait(0.3)
