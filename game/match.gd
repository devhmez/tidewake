extends RefCounted
## One duel: the live state plus an immutable record of every accepted action.
## A record (seed, rules version, packs, actions) rebuilds the same duel exactly.
const D = preload("res://game/duel.gd")
const Cards = preload("res://game/cards.gd")

var state: Dictionary
var seed_value: int
var packs: Array
## Read-only records of accepted intents, in order.
var actions: Array[Dictionary] = []


func _init(p_seed: int = 0, p_packs: Array = ["keeper", "keeper"]) -> void:
	seed_value = p_seed
	packs = p_packs.duplicate()
	state = D.start(seed_value, packs)


## Each call returns the events it caused. An empty array means it was refused.
func act(side: int, slot: int, island: int) -> Array:
	var out := []
	var card: String = "shape"
	if slot >= 0 and side in [0, 1] and slot < state.hands[side].size():
		card = state.hands[side][slot]
	if D.play(state, side, slot, island, out):
		_record("shape" if slot == D.SHAPE else "play", side, card, slot, island)
	return out


func commit(side: int) -> Array:
	var out := []
	if D.commit(state, side, out):
		_record("commit", side, "", -1, -1)
	return out


func clash() -> Array:
	var out := []
	D.clash(state, out)
	return out


func next_round() -> Array:
	var out := []
	D.next_round(state, out)
	return out


func _record(type: String, side: int, card: String, slot: int, island: int) -> void:
	var a := {"n": actions.size(), "round": state.round, "side": side, "type": type,
		"card": card, "slot": slot, "island": island}
	a.make_read_only()
	actions.append(a)


func record() -> Dictionary:
	return {"rules": D.RULES_VERSION, "seed": str(seed_value), "packs": packs.duplicate(),
		"actions": actions.duplicate(), "light": state.light.duplicate(), "winner": state.winner}


static func _whole(x) -> bool:
	return x is int or (x is float and is_finite(x) and x == floorf(x))


## A record may come from a damaged file or from another computer, so nothing about its
## shape is taken on trust.
static func _well_formed(rec: Dictionary) -> bool:
	for k in ["rules", "winner"]:
		if not _whole(rec.get(k)):
			return false
	for k in ["packs", "light"]:
		if not rec.get(k) is Array or rec[k].size() != 2:
			return false
	if not rec.packs.all(func(id): return id is String and Cards.PACKS.has(id)) or not rec.light.all(_whole):
		return false
	if not rec.get("seed") is String or not rec.seed.is_valid_int() or not rec.get("actions") is Array:
		return false
	for a in rec.actions:
		if not a is Dictionary or not a.get("type") is String or not a.get("card") is String:
			return false
		if not [a.get("side"), a.get("slot"), a.get("island")].all(_whole):
			return false
		if not a.type in ["play", "shape", "commit"] or not int(a.side) in [0, 1]:
			return false
	return true


## Rebuilds a duel. Returns null when the record is damaged, from other rules, or ends
## anywhere but where its actions lead.
static func replay(rec: Dictionary):
	if not _well_formed(rec) or int(rec.rules) != D.RULES_VERSION:
		return null
	var m = load("res://game/match.gd").new(int(rec.seed), rec.packs)
	for a in rec.actions:
		if not m.apply(a):
			return null
	var told := [int(rec.winner), int(rec.light[0]), int(rec.light[1])]
	return m if told == [m.state.winner, m.state.light[0], m.state.light[1]] else null


## Applies one recorded action, running the automatic clash and round change around it.
func apply(a: Dictionary) -> bool:
	if state.side == 3:
		next_round()
	var ok: bool
	if a.type == "commit":
		ok = not commit(int(a.side)).is_empty()
	else:
		var slot := int(a.slot)
		if a.type == "play" and (slot < 0 or slot >= state.hands[int(a.side)].size()
				or state.hands[int(a.side)][slot] != a.card):
			return false
		ok = not act(int(a.side), slot, int(a.island)).is_empty()
	if ok and state.side == 2:
		clash()
	return ok
