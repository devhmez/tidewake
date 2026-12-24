extends RefCounted
## Owns every rule of the duel. No timers, nodes, input or visual state.
##
## Every mutator takes an optional `out` array. When given, it receives a list
## of read-only event dictionaries that describe exactly what changed, in order.
## Presentation consumes those events; it never decides an outcome itself.
const Cards = preload("res://game/cards.gd")

const RULES_VERSION = 2
const GOAL = 8
const LAST_ROUND = 10
const ENERGY = 3
const LIMIT = 4
const DRAW = 2
const LIVE = -1
## Slot value that means "Shape this island" instead of a hand card.
const SHAPE = -1


static func crew(id: String) -> Dictionary:
	return {"id": id, "hp": Cards.LIST[id].hp, "shaped": false}


## `packs` picks a starting pack per seat. The default is the taught opening.
static func start(seed_value: int, packs: Array = ["keeper", "keeper"]) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var s := {
		"round": 1, "side": 0, "commits": 0, "wet": [false, false, true], "light": [0, 0],
		"energy": [ENERGY, ENERGY], "winner": LIVE, "units": [[{}, {}, {}], [{}, {}, {}]],
		"sites": [[false, false, false], [false, false, false]], "decks": [[], []],
		"hands": [[], []],
	}
	for p in 2:
		var pack: Dictionary = Cards.PACKS[packs[p]]
		s.units[p][0] = crew(pack.crew[p])
		s.hands[p] = pack.hand[p].duplicate()
		# The library is the pack minus its fixed opening hand.
		var deck: Array = s.decks[p]
		for id in Cards.LIST:
			for copy in pack.count.get(id, 2):
				deck.append(id)
		for id in s.hands[p]:
			deck.erase(id)
		for i in range(deck.size() - 1, 0, -1):
			var j := rng.randi_range(0, i)
			var temp = deck[j]
			deck[j] = deck[i]
			deck[i] = temp
	return s


static func beacon(s: Dictionary) -> int:
	return s.round % 3


static func reward(s: Dictionary, i: int) -> int:
	return 2 if i == s.round % 3 else 1


static func power(s: Dictionary, p: int, i: int) -> int:
	var u: Dictionary = s.units[p][i]
	if u.is_empty():
		return 0
	var d: Dictionary = Cards.LIST[u.id]
	var v: int = d.atk + int(s.sites[p][i])
	if u.id in ["ray", "ram"]:
		v += s.wet.count(d.wet)
	if u.id in ["fox", "owl"] and s.wet[i] == d.wet:
		v += 2
	return v


## Shape is applied last, so a spent crew strikes for zero whatever its bonuses.
static func strike(s: Dictionary, p: int, i: int) -> int:
	var u: Dictionary = s.units[p][i]
	return 0 if u.is_empty() or u.shaped else power(s, p, i)


static func armor(s: Dictionary, p: int, i: int) -> int:
	var u: Dictionary = s.units[p][i]
	return int(not u.is_empty() and u.id in ["turtle", "beetle"] and s.wet[i] == Cards.LIST[u.id].wet)


## Plain-language reason an action is refused, or "" when it is legal.
static func refusal(s: Dictionary, p: int, slot: int, i: int) -> String:
	if s.winner != LIVE:
		return "The duel is over."
	if p not in [0, 1] or p != s.side:
		return "It is not your turn."
	if i < 0 or i >= 3:
		return "Choose one of the three islands."
	var own: Dictionary = s.units[p][i]
	if slot == SHAPE:
		if own.is_empty():
			return "Shape needs a crew here."
		if own.shaped:
			return "This crew has already shaped the weather."
		if Cards.LIST[own.id].wet == s.wet[i]:
			return "This island already suits your crew."
		return ""
	if slot < 0 or slot >= s.hands[p].size():
		return "There is no card in that slot."
	var id: String = s.hands[p][slot]
	var d: Dictionary = Cards.LIST[id]
	if d.cost > s.energy[p]:
		return "%s costs %d. You have %d energy." % [d.name, d.cost, s.energy[p]]
	match d.kind:
		"crew":
			return "" if own.is_empty() else "You already have a crew here."
		"site":
			return "" if not s.sites[p][i] else "Your spire already stands here."
		"weather":
			return "" if s.wet[i] != d.wet else "This island is already %s." % ("wet" if d.wet else "dry")
	match id:
		"bolt":
			return "" if not s.units[1 - p][i].is_empty() else "There is no rival crew here."
		"mend":
			if own.is_empty():
				return "You have no crew here."
			return "" if own.hp < Cards.LIST[own.id].hp else "This crew is unhurt."
		"swap":
			return "" if not own.is_empty() else "You have no crew here to move."
	return "That card cannot be played."


static func legal(s: Dictionary, p: int, slot: int, i: int) -> bool:
	return refusal(s, p, slot, i) == ""


static func hurt(s: Dictionary, p: int, i: int, n: int) -> void:
	var u: Dictionary = s.units[p][i]
	if u.is_empty():
		return
	u.hp -= n
	if u.hp <= 0:
		s.units[p][i] = {}


## Validates, then charges and mutates once. Nothing changes on refusal.
static func play(s: Dictionary, p: int, slot: int, i: int, out = null) -> bool:
	if not legal(s, p, slot, i):
		return false
	var before = null if out == null else _stats(s)
	var own: Dictionary = s.units[p][i]
	if slot == SHAPE:
		own.shaped = true
		s.wet[i] = Cards.LIST[own.id].wet
		_emit(out, {"kind": "play", "side": p, "card": "shape", "slot": slot, "island": i})
		_emit(out, {"kind": "shape", "side": p, "island": i, "id": own.id})
		_emit(out, {"kind": "weather", "side": p, "island": i, "wet": s.wet[i], "cause": "shape"})
		_emit_stats(out, before, s, i)
		return true
	var id: String = s.hands[p].pop_at(slot)
	var d: Dictionary = Cards.LIST[id]
	s.energy[p] -= d.cost
	_emit(out, {"kind": "play", "side": p, "card": id, "slot": slot, "island": i})
	match d.kind:
		"crew":
			s.units[p][i] = crew(id)
			_emit(out, {"kind": "summon", "side": p, "island": i, "id": id})
		"site":
			s.sites[p][i] = true
			_emit(out, {"kind": "site", "side": p, "island": i})
		"weather":
			s.wet[i] = d.wet
			_emit(out, {"kind": "weather", "side": p, "island": i, "wet": d.wet, "cause": id})
		"spell":
			match id:
				"bolt":
					var q := 1 - p
					var foe: String = s.units[q][i].id
					hurt(s, q, i, 2)
					var fallen: bool = s.units[q][i].is_empty()
					_emit(out, {"kind": "damage", "side": q, "island": i, "id": foe, "amount": 2,
						"blocked": 0, "hp": 0 if fallen else s.units[q][i].hp, "cause": "bolt"})
					if fallen:
						_emit(out, {"kind": "knockout", "side": q, "island": i, "id": foe, "cause": "bolt"})
				"mend":
					var was: int = own.hp
					own.hp = mini(own.hp + 3, Cards.LIST[own.id].hp)
					_emit(out, {"kind": "heal", "side": p, "island": i, "id": own.id,
						"amount": own.hp - was, "hp": own.hp})
				"swap":
					var j := (i + 1) % 3
					s.units[p][i] = s.units[p][j]
					s.units[p][j] = own
					# Changes are told per creature, so each one's numbers travel with it.
					if before != null:
						var held = before[p * 3 + i]
						before[p * 3 + i] = before[p * 3 + j]
						before[p * 3 + j] = held
					_emit(out, {"kind": "move", "side": p, "from": i, "to": j,
						"id": own.id, "other": s.units[p][i].get("id", "")})
	_emit_stats(out, before, s, i)
	return true


## Where the crew on island `j` stands after this action. Only Crosswind moves anyone.
static func lands_on(s: Dictionary, p: int, slot: int, i: int, j: int) -> int:
	if slot < 0 or i < 0 or s.hands[p][slot] != "swap":
		return j
	var next := (i + 1) % 3
	return next if j == i else (i if j == next else j)


static func commit(s: Dictionary, p: int, out = null) -> bool:
	if s.winner != LIVE or p != s.side or p not in [0, 1]:
		return false
	s.commits += 1
	s.side = 1 - p if s.commits == 1 else 2
	_emit(out, {"kind": "commit", "side": p})
	return true


## Both strikes use a snapshot. No side dodges damage by knocking out the other first.
static func clash(s: Dictionary, out = null) -> Array:
	if s.side != 2 or s.winner != LIVE:
		return []
	_emit(out, {"kind": "clash", "round": s.round})
	var report := []
	for i in 3:
		var damage := [0, 0]
		var ids := [s.units[0][i].get("id", ""), s.units[1][i].get("id", "")]
		var contested: bool = ids[0] != "" and ids[1] != ""
		var hits := [strike(s, 0, i), strike(s, 1, i)]
		var guards := [armor(s, 0, i), armor(s, 1, i)]
		if contested:
			for p in 2:
				damage[p] = maxi(0, hits[1 - p] - guards[p])
		for p in 2:
			hurt(s, p, i, damage[p])
		if contested:
			_emit(out, {"kind": "exchange", "island": i, "ids": ids, "strike": hits, "damage": damage.duplicate(),
				"blocked": [mini(guards[0], hits[1]), mini(guards[1], hits[0])],
				"hp": [s.units[0][i].get("hp", 0), s.units[1][i].get("hp", 0)]})
			for p in 2:
				if s.units[p][i].is_empty():
					_emit(out, {"kind": "knockout", "side": p, "island": i, "id": ids[p], "cause": "clash"})
		var owner := -1
		for p in 2:
			if not s.units[p][i].is_empty() and s.units[1 - p][i].is_empty():
				owner = p
				s.light[p] += reward(s, i)
		report.append({"owner": owner, "value": reward(s, i), "damage": damage})
	for i in 3:
		_emit(out, {"kind": "score", "island": i, "side": report[i].owner,
			"value": report[i].value if report[i].owner >= 0 else 0,
			"contested": not s.units[0][i].is_empty() and not s.units[1][i].is_empty()})
	s.side = 3
	if s.light.max() >= GOAL or s.round >= LAST_ROUND:
		s.winner = DRAW if s.light[0] == s.light[1] else int(s.light[1] > s.light[0])
		_emit(out, {"kind": "end", "winner": s.winner, "light": s.light.duplicate()})
	return report


static func next_round(s: Dictionary, out = null) -> bool:
	if s.side != 3 or s.winner != LIVE:
		return false
	var from := beacon(s)
	s.round += 1
	s.side = (s.round - 1) % 2
	s.commits = 0
	_emit(out, {"kind": "round", "round": s.round, "leader": s.side})
	_emit(out, {"kind": "beacon", "from": from, "to": beacon(s)})
	for p in 2:
		s.energy[p] = ENERGY
		for i in 3:
			var u: Dictionary = s.units[p][i]
			if not u.is_empty():
				if u.shaped:
					_emit(out, {"kind": "rest", "side": p, "island": i, "id": u.id})
				u.shaped = false
		var drawn := 0
		while s.hands[p].size() < LIMIT and not s.decks[p].is_empty():
			s.hands[p].append(s.decks[p].pop_back())
			drawn += 1
		# Only the count is public. The presenter must never learn a hidden card here.
		if drawn > 0:
			_emit(out, {"kind": "draw", "side": p, "count": drawn})
	return true


## Who would take each island if both sides committed right now: 0, 1 or -1.
static func forecast(s: Dictionary) -> Array:
	var owners := []
	for i in 3:
		var alive := [false, false]
		var contested: bool = not s.units[0][i].is_empty() and not s.units[1][i].is_empty()
		for p in 2:
			if not s.units[p][i].is_empty():
				var hit: int = maxi(0, strike(s, 1 - p, i) - armor(s, p, i)) if contested else 0
				alive[p] = s.units[p][i].hp > hit
		owners.append(-1 if alive[0] == alive[1] else (0 if alive[0] else 1))
	return owners


## A one-step greedy opponent. It sees public pieces and its own hand only.
static func evaluate(s: Dictionary, p: int) -> float:
	var t := s.duplicate(true)
	t.side = 2
	clash(t)
	if t.winner == p:
		return 10000.0
	if t.winner == 1 - p:
		return -10000.0
	if t.winner == DRAW:
		return 0.0
	var v: float = (t.light[p] - t.light[1 - p]) * 5.0
	for i in 3:
		for q in 2:
			var signum := 1.0 if q == p else -1.0
			var u: Dictionary = t.units[q][i]
			if not u.is_empty():
				v += signum * (1.2 + u.hp * 0.45 + power(t, q, i) * 0.3)
			if t.sites[q][i]:
				v += signum * 0.6
	return v


static func choose(s: Dictionary, p: int) -> Array:
	var best := evaluate(s, p) + 0.001
	var choice := []
	for slot in range(-1, s.hands[p].size()):
		for i in 3:
			if not legal(s, p, slot, i):
				continue
			var t := s.duplicate(true)
			play(t, p, slot, i)
			var value := evaluate(t, p)
			if value > best:
				best = value
				choice = [slot, i]
	return choice


# --- event helpers ---------------------------------------------------------

static func _emit(out, event: Dictionary) -> void:
	if out == null:
		return
	event.make_read_only()
	out.append(event)


static func _stats(s: Dictionary) -> Array:
	var list := []
	for p in 2:
		for i in 3:
			list.append([s.units[p][i].get("id", ""), strike(s, p, i), armor(s, p, i)])
	return list


## One event per crew whose strike or guard changed because of the last action.
## `source` is the island that caused it, so a remote change can be traced.
static func _emit_stats(out, before, s: Dictionary, source: int) -> void:
	if out == null:
		return
	var after := _stats(s)
	for p in 2:
		for i in 3:
			var a: Array = before[p * 3 + i]
			var b: Array = after[p * 3 + i]
			if b[0] == "" or a[0] != b[0]:
				continue
			if a[1] != b[1] or a[2] != b[2]:
				_emit(out, {"kind": "stat", "side": p, "island": i, "id": b[0], "source": source,
					"strike": [a[1], b[1]], "armor": [a[2], b[2]]})
