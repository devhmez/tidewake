extends SceneTree
## Rules, records and rival checks without a scene. Exits nonzero on any failure.
##   Godot --headless --path . --quit-after 100 --script tests/rules.gd
## Slow comparisons of strength and packs live in tests/balance.gd.
const D = preload("res://game/duel.gd")
const C = preload("res://game/cards.gd")
const Match = preload("res://game/match.gd")
const Rival = preload("res://game/rival.gd")

const LEVELS = ["apprentice", "keeper", "storm"]
## Exactly the public fields each event may carry (docs/CONTRACT.md). Anything else is a leak.
const EVENT_KEYS = {
	"play": ["side", "card", "slot", "island"], "summon": ["side", "island", "id"], "site": ["side", "island"],
	"weather": ["side", "island", "wet", "cause"], "shape": ["side", "island", "id"],
	"damage": ["side", "island", "id", "amount", "blocked", "hp", "cause"],
	"heal": ["side", "island", "id", "amount", "hp"], "move": ["side", "from", "to", "id", "other"],
	"stat": ["side", "island", "id", "source", "strike", "armor"], "knockout": ["side", "island", "id", "cause"],
	"commit": ["side"], "clash": ["round"], "exchange": ["island", "ids", "strike", "damage", "blocked", "hp"],
	"score": ["island", "side", "value", "contested"], "round": ["round", "leader"], "beacon": ["from", "to"],
	"rest": ["side", "island", "id"], "draw": ["side", "count"], "end": ["winner", "light"],
}
var failures := 0
var checks := 0
var section := ""
var rng := RandomNumberGenerator.new()


func check(ok: bool, reason: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		if failures < 25:
			printerr("Failed [%s] %s" % [section, reason])


func _initialize() -> void:
	var from := Time.get_ticks_msec()
	for part in [_prototype, _section_five, _refusals, _spires, _crosswind_paths, _spent_strike, _weather_drift,
			_guard, _healing, _knockouts, _scoring, _long_games, _packs, _events, _hidden_from_events,
			_records, _tampering, _rematch, _projection, _rival_play, _rival_fairness, _rival_habits]:
		section = part.get_method().trim_prefix("_").replace("_", " ")
		rng.seed = hash(section)
		var before := checks
		var bad := failures
		var start := Time.get_ticks_msec()
		part.call()
		print("%-18s %6d checks  %5d ms%s" % [section, checks - before, Time.get_ticks_msec() - start,
			"" if failures == bad else "  FAILED %d" % (failures - bad)])
	print("%d checks, %d failures, %.1f s" % [checks, failures, (Time.get_ticks_msec() - from) / 1000.0])
	quit(int(failures > 0))


# --- helpers ---------------------------------------------------------------

## A bare table: round 1, side 0 to move, empty hands and decks, opening weather.
func table(hand_0 := [], hand_1 := []) -> Dictionary:
	var s := D.start(1)
	s.units = [[{}, {}, {}], [{}, {}, {}]]
	s.hands = [hand_0.duplicate(), hand_1.duplicate()]
	s.decks = [[], []]
	return s


func hurt_crew(id: String, hp: int) -> Dictionary:
	var u := D.crew(id)
	u.hp = hp
	return u


func stats(s: Dictionary) -> Array:
	var list := []
	for p in 2:
		for i in 3:
			list.append([D.strike(s, p, i), D.armor(s, p, i), D.power(s, p, i)])
	return list


func moves(s: Dictionary, p: int) -> Array:
	var list := []
	for slot in range(D.SHAPE, s.hands[p].size()):
		for i in 3:
			if D.legal(s, p, slot, i):
				list.append([slot, i])
	return list


func pick(list: Array):
	return list[rng.randi_range(0, list.size() - 1)]


## Two packs chosen by the test's own stream, so every pack appears on both seats.
func some_packs() -> Array:
	return [pick(C.PACKS.keys()), pick(C.PACKS.keys())]


## Plays loosely random turns and calls `seen` with every state before a decision.
func wander(seed_value: int, packs: Array, seen: Callable) -> Dictionary:
	var s := D.start(seed_value, packs)
	while s.winner == D.LIVE:
		for turn in 2:
			var p: int = s.side
			while true:
				seen.call(s, p)
				var list := moves(s, p)
				if list.is_empty() or rng.randf() < 0.2:
					break
				var m: Array = pick(list)
				D.play(s, p, m[0], m[1])
			D.commit(s, p)
		D.clash(s)
		D.next_round(s)
	return s


## What the whole table can see. Hidden cards appear only as counts.
func public(s: Dictionary) -> Dictionary:
	return {"units": s.units.duplicate(true), "sites": s.sites.duplicate(true), "wet": s.wet.duplicate(),
		"light": s.light.duplicate(), "energy": s.energy.duplicate(), "round": s.round, "winner": s.winner,
		"cards": [s.hands[0].size(), s.hands[1].size()], "library": [s.decks[0].size(), s.decks[1].size()]}


## Applies one event to a public picture, using nothing but the event.
func follow(v: Dictionary, e: Dictionary) -> void:
	match e.kind:
		"play":
			if e.slot >= 0:
				v.energy[e.side] -= C.LIST[e.card].cost
				v.cards[e.side] -= 1
		"summon":
			v.units[e.side][e.island] = {"id": e.id, "hp": C.LIST[e.id].hp, "shaped": false}
		"site":
			v.sites[e.side][e.island] = true
		"weather":
			v.wet[e.island] = e.wet
		"shape":
			v.units[e.side][e.island].shaped = true
		"damage":
			v.units[e.side][e.island].hp = e.hp
		"heal":
			check(v.units[e.side][e.island].hp + e.amount == e.hp, "heal amount matches its result")
			v.units[e.side][e.island].hp = e.hp
		"move":
			var u: Dictionary = v.units[e.side][e.from]
			check(u.id == e.id and v.units[e.side][e.to].get("id", "") == e.other, "move names both crews")
			v.units[e.side][e.from] = v.units[e.side][e.to]
			v.units[e.side][e.to] = u
		"exchange":
			for p in 2:
				check(v.units[p][e.island].id == e.ids[p], "exchange names the crews that fought")
				check(v.units[p][e.island].hp - e.damage[p] == e.hp[p] or e.hp[p] == 0, "exchange damage adds up")
				v.units[p][e.island].hp = e.hp[p]
		"knockout":
			check(v.units[e.side][e.island].hp <= 0 and v.units[e.side][e.island].id == e.id, "only the fallen are removed")
			v.units[e.side][e.island] = {}
		"score":
			if e.side >= 0:
				v.light[e.side] += e.value
			else:
				check(e.value == 0, "nobody means no light")
		"round":
			v.round = e.round
			v.energy = [D.ENERGY, D.ENERGY]
		"rest":
			v.units[e.side][e.island].shaped = false
		"draw":
			v.cards[e.side] += e.count
			v.library[e.side] -= e.count
		"end":
			check(v.light == e.light, "final light agrees with the scores")
			v.winner = e.winner


# --- the supplied prototype's own checks, unchanged ------------------------

func _prototype() -> void:
	var s := D.start(31)
	check(s == D.start(31), "seeded start")
	check(D.strike(s, 0, 0) == 2 and D.strike(s, 1, 0) == 3, "two global affinities")
	var snapshot := s.duplicate(true)
	check(not D.play(s, 0, 0, 2) and not D.play(s, 1, 0, 1) and not D.play(s, 0, 10, 5) and s == snapshot, "atomic rejection")
	check(D.play(s, 0, 0, 1) and D.strike(s, 0, 0) == 3 and D.strike(s, 1, 0) == 2, "remote effect")
	check(D.play(s, 0, 0, 0) and D.strike(s, 0, 0) == 4 and s.energy[0] == 0, "site bonus")
	D.commit(s, 0)
	while true:
		var move := D.choose(s, 1)
		if move.is_empty():
			break
		print("Opening reply ", s.hands[1][move[0]] if move[0] >= 0 else "shape", " at ", move[1])
		D.play(s, 1, move[0], move[1])
	D.commit(s, 1)
	var event := D.clash(s)
	print("Opening result ", event, " Light ", s.light)
	check(event[0].owner == -1 and s.units[0][0].hp == 1 and s.units[1][0].hp == 1 and s.light == [0, 3], "sample confrontation")
	check(D.clash(s).is_empty() and D.next_round(s) and not D.next_round(s), "phase guards")
	check(s.hands[0].size() == 4 and s.energy[0] == 3 and s.sites[0][0], "refill and sites")
	s = D.start(2)
	s.units[0][0].hp = 3
	s.units[1][0].hp = 2
	s.side = 2
	D.clash(s)
	check(s.light == [0, 0] and s.units[0][0].is_empty() and s.units[1][0].is_empty(), "double KO")
	s = D.start(3)
	s.units[0][1] = D.crew("turtle")
	s.energy[0] = 0
	check(D.play(s, 0, -1, 1) and s.wet[1] and D.strike(s, 0, 1) == 0 and not D.play(s, 0, -1, 1), "free shape")
	check(D.armor(s, 0, 1) == 1 and D.armor(s, 0, 2) == 0, "shell")
	s.energy[0] = 3
	s.hands[0] = ["swap", "mend", "bolt"]
	s.units[0][2] = D.crew("fox")
	check(D.play(s, 0, 0, 2) and s.units[0][0].id == "fox" and s.units[0][2].id == "ray", "swap wrap")
	s.units[0][2].hp = 2
	check(D.play(s, 0, 0, 2) and s.units[0][2].hp == 4, "healing capped")
	s.energy[0] = 2
	s.units[1][0].hp = 2
	check(D.play(s, 0, 0, 0) and s.units[1][0].is_empty(), "instant lethal")
	s = D.start(44)
	s.light = [7, 7]
	s.units = [[D.crew("ram"), {}, {}], [{}, {}, D.crew("fox")]]
	s.side = 2
	D.clash(s)
	check(s.winner == 2 and s.light == [8, 8] and not D.next_round(s), "simultaneous target")
	s = D.start(44)
	s.side = 2
	s.round = 10
	s.light = [1, 0]
	D.clash(s)
	check(s.winner == 0, "round cap")
	s = D.start(78)
	s.side = 1
	var move_a := D.choose(s, 1)
	s.hands[0] = []
	s.decks = [[], []]
	check(move_a == D.choose(s, 1), "bot independent of hidden cards")
	s.side = 3
	D.next_round(s)
	check(s.hands[0].is_empty(), "empty draw pile")
	var results := [0, 0, 0]
	var used := {}
	var total := 0
	for seed_value in 80:
		s = D.start(seed_value)
		for r in 10:
			for turn in 2:
				var p: int = s.side
				for attempt in 9:
					var cmd := D.choose(s, p)
					if cmd.is_empty():
						break
					if cmd[0] >= 0:
						used[s.hands[p][cmd[0]]] = true
					check(D.play(s, p, cmd[0], cmd[1]), "bad bot action")
					check(s.energy[p] >= 0 and attempt < 8, "energy or loop")
				check(D.commit(s, p), "phase advance")
			check(D.clash(s).size() == 3, "resolve")
			if s.winner != -1:
				break
			check(D.next_round(s), "new round")
		check(s.winner != -1, "match failed to finish")
		results[s.winner] += 1
		total += s.round
	print("80 mirrored-policy matches. Outcomes ", results, " avg rounds ", total / 80.0, " IDs played ", used.keys())
	# The brief records this exact run. Any drift means the rules or the taught pack changed.
	check(results == [43, 31, 6] and total == 548 and used.size() == 12, "the recorded 80 matches still come out the same")


# --- brief, section 5 ------------------------------------------------------

func _section_five() -> void:
	var s := D.start(9)
	var board := func(wet: int, ray: int, ram: int, when: String) -> void:
		check(s.wet.count(true) == wet and D.strike(s, 0, 0) == ray and D.strike(s, 1, 0) == ram, when)
	board.call(1, 2, 3, "opening")
	check(D.play(s, 0, s.hands[0].find("rain"), 1), "Cloudburst on Crown")
	board.call(2, 3, 2, "a remote island reverses the matchup")
	check(D.play(s, 0, s.hands[0].find("spire"), 0), "Signal Spire on Shoal")
	board.call(2, 4, 2, "spire on Shoal")
	check(s.energy[0] == 0 and D.commit(s, 0), "three energy spent")
	# If the rival passes instead.
	var quiet := s.duplicate(true)
	D.commit(quiet, 1)
	D.clash(quiet)
	check(quiet.units[0][0].hp == 2 and quiet.units[1][0].is_empty() and quiet.light == [1, 0], "a passing rival loses the ram")
	check(D.play(s, 1, s.hands[1].find("owl"), 1), "Mist Owl on Crown")
	check(D.play(s, 1, s.hands[1].find("fox"), 2), "Dune Fox on Haven")
	board.call(2, 4, 2, "summoning does not change the pair on Shoal")
	check(D.strike(s, 1, 2) == 1, "a fox on wet ground is weak")
	check(D.play(s, 1, D.SHAPE, 2), "Shape Haven")
	board.call(1, 3, 3, "the fox gives up its strike to save the ram")
	check(D.strike(s, 1, 2) == 0 and D.power(s, 1, 2) == 3 and s.units[1][2].shaped, "spent, though its power is real")
	check(D.forecast(s) == [-1, 1, 1], "forecast before the clash")
	D.commit(s, 1)
	D.clash(s)
	check(s.units[0][0].hp == 1 and s.units[1][0].hp == 1, "both on Shoal survive at 1")
	check(s.light == [0, 3], "two on Crown and one on Haven")
	# Alternating initiative and the beacon's walk over a whole match.
	s = D.start(9)
	for r in range(1, D.LAST_ROUND + 1):
		check(s.round == r and s.side == (r - 1) % 2, "you lead odd rounds, the rival even ones")
		check(D.beacon(s) == [0, 1, 2][r % 3], "beacon on Crown in rounds 1, 4, 7, 10")
		s.units = [[{}, {}, {}], [{}, {}, {}]]
		D.commit(s, s.side)
		D.commit(s, s.side)
		D.clash(s)
		D.next_round(s)
	check(s.winner == D.DRAW, "ten empty rounds are a draw")


# --- refusals --------------------------------------------------------------

func _refusals() -> void:
	var s := table(["ray", "spire", "rain", "heat"], ["bolt"])
	s.units[0][0] = D.crew("owl")
	s.units[0][2] = D.crew("owl")
	s.sites[0][1] = true
	var why := func(slot: int, i: int, text: String) -> void:
		check(D.refusal(s, 0, slot, i) == text, "%s (got: %s)" % [text, D.refusal(s, 0, slot, i)])
	why.call(0, 0, "You already have a crew here.")
	why.call(0, 1, "")
	why.call(1, 1, "Your spire already stands here.")
	why.call(2, 2, "This island is already wet.")
	why.call(3, 0, "This island is already dry.")
	why.call(D.SHAPE, 1, "Shape needs a crew here.")
	why.call(D.SHAPE, 2, "This island already suits your crew.")
	why.call(0, 3, "Choose one of the three islands.")
	why.call(4, 0, "There is no card in that slot.")
	why.call(-2, 0, "There is no card in that slot.")
	s.energy[0] = 1
	why.call(0, 1, "Stormray costs 2. You have 1 energy.")
	s.energy[0] = 3
	check(D.play(s, 0, D.SHAPE, 0), "shape works once")
	s.wet[0] = false
	why.call(D.SHAPE, 0, "This crew has already shaped the weather.")
	s.hands[0] = ["bolt", "mend", "swap"]
	why.call(0, 1, "There is no rival crew here.")
	why.call(1, 1, "You have no crew here.")
	why.call(1, 2, "This crew is unhurt.")
	why.call(2, 1, "You have no crew here to move.")
	check(D.refusal(s, 1, 0, 0) == "It is not your turn.", "out of turn")
	check(D.refusal(s, 7, 0, 0) == "It is not your turn.", "no such player")
	s.winner = 0
	why.call(0, 0, "The duel is over.")
	check(not D.commit(s, 0) and D.clash(s).is_empty() and not D.next_round(s), "a finished duel is closed")

	# Whatever is refused leaves no mark, whatever is accepted agrees with legal().
	for k in 25:
		wander(k, some_packs(), func(at: Dictionary, p: int) -> void:
			var slot := rng.randi_range(-2, 5)
			var i := rng.randi_range(-1, 3)
			var side := p if rng.randf() < 0.8 else 1 - p
			var t := at.duplicate(true)
			var out := []
			var reason := D.refusal(at, side, slot, i)
			check(at == t, "asking changes nothing")
			var ok := D.play(t, side, slot, i, out)
			check(ok == (reason == ""), "refusal and play agree")
			check(ok or (t == at and out.is_empty()), "a refusal is atomic and silent")
			check(not ok or (t != at and not out.is_empty()), "an accepted action shows")
			check(not D.commit(t, 1 - p) and D.clash(t).is_empty() and not D.next_round(t), "no skipping phases"))
	# A double click commits once.
	s = D.start(4)
	check(D.commit(s, 0) and not D.commit(s, 0) and s.commits == 1 and s.side == 1, "one commit per side")
	check(not D.play(s, 0, 0, 1), "a committed player cannot respond")


# --- spires, Shape, weather ------------------------------------------------

func _spires() -> void:
	var s := table(["spire", "fox", "swap"], ["bolt"])
	s.units[0][0] = D.crew("owl")
	check(D.play(s, 0, 0, 0) and D.strike(s, 0, 0) == 2, "a spire adds one")
	D.commit(s, 0)
	check(D.play(s, 1, 0, 0) and s.units[0][0].is_empty() and s.sites[0][0], "a spire outlives a crew lost to Starfall")
	check(D.strike(s, 0, 0) == 0, "an empty spire does not strike")
	D.commit(s, 1)
	D.clash(s)
	check(s.light == [0, 0], "a spire alone claims no light")
	D.next_round(s)
	D.commit(s, 1)
	check(D.play(s, 0, 0, 0) and D.strike(s, 0, 0) == 4, "the next crew there gets it at once")
	s.energy[0] = 3
	check(D.play(s, 0, 0, 0), "Crosswind")
	check(s.sites[0] == [true, false, false] and s.units[0][1].id == "fox" and D.strike(s, 0, 1) == 3, "Crosswind moves the crew, not the spire")
	# Lost in the clash itself.
	s = table()
	s.units = [[hurt_crew("ray", 1), {}, {}], [D.crew("ram"), {}, {}]]
	s.sites[0][0] = true
	s.side = 2
	D.clash(s)
	check(s.units[0][0].is_empty() and s.sites[0][0], "a spire outlives a crew lost in a clash")
	# Never stacks, and each side has its own.
	s = table(["spire", "spire"], ["spire"])
	s.energy[0] = 9
	check(D.play(s, 0, 0, 1) and not D.play(s, 0, 0, 1) and s.energy[0] == 7, "one spire a side, and a refusal is free")
	D.commit(s, 0)
	check(D.play(s, 1, 0, 1) and s.sites == [[false, true, false], [false, true, false]], "both sides may build on one island")


func _crosswind_paths() -> void:
	# lands_on() is asked before an action. It must name the place the crew really ends up.
	for k in 20:
		wander(1200 + k, some_packs(), func(at: Dictionary, p: int) -> void:
			for m in moves(at, p):
				var t := at.duplicate(true)
				D.play(t, p, m[0], m[1])
				for j in 3:
					var u: Dictionary = at.units[p][j]
					if not u.is_empty():
						check(t.units[p][D.lands_on(at, p, m[0], m[1], j)].get("id", "") == u.id, "a crew is where it was said to land"))


func _spent_strike() -> void:
	var s := table(["swap", "rain"], [])
	s.units[0][0] = D.crew("turtle")
	s.sites[0][1] = true
	check(D.play(s, 0, D.SHAPE, 0) and s.wet[0], "Shape floods Shoal")
	check(D.play(s, 0, 0, 0) and s.units[0][1].id == "turtle" and s.units[0][1].shaped, "the spent mark travels with the crew")
	check(D.power(s, 0, 1) == 3 and D.strike(s, 0, 1) == 0, "into a friendly spire and it still strikes for zero")
	check(D.refusal(s, 0, D.SHAPE, 1) == "This crew has already shaped the weather.", "and it cannot shape again")
	check(D.play(s, 0, 0, 1) and D.strike(s, 0, 1) == 0 and D.armor(s, 0, 1) == 1, "later rain restores the shell, not the strike")
	s.units[1][1] = D.crew("fox")
	D.commit(s, 0)
	D.commit(s, 1)
	D.clash(s)
	check(s.units[0][1].hp == 6 and s.units[1][1].hp == 2, "it still defends and deals nothing")
	D.next_round(s)
	check(not s.units[0][1].shaped and D.strike(s, 0, 1) == 3, "rested next round")


func _weather_drift() -> void:
	# Flood and dry the same island over and over: nothing accumulates.
	var s := D.start(12)
	s.units[0][1] = D.crew("owl")
	s.units[1][1] = D.crew("beetle")
	s.units[0][2] = D.crew("turtle")
	s.units[1][2] = D.crew("fox")
	s.sites[0][0] = true
	var first := stats(s)
	for k in 30:
		s.hands[0] = ["rain", "heat"]
		s.energy[0] = 3
		check(D.play(s, 0, 0, 1) and stats(s) != first, "rain changes the board")
		check(D.play(s, 0, 0, 1) and stats(s) == first, "reversing the weather leaves nothing behind")
	# Every number is a function of the board, so any road to the same board agrees.
	for k in 20:
		wander(300 + k, some_packs(), func(at: Dictionary, p: int) -> void:
			var i := rng.randi_range(0, 2)
			var t := at.duplicate(true)
			t.energy[p] = 3
			t.hands[p] = ["heat", "rain"] if t.wet[i] else ["rain", "heat"]
			var was := stats(t)
			check(D.play(t, p, 0, i) and D.play(t, p, 0, i) and stats(t) == was, "there and back"))


# --- damage ----------------------------------------------------------------

func _guard() -> void:
	for pair in [["turtle", "owl", true], ["beetle", "fox", false]]:
		var s := table([], ["bolt"])
		s.wet = [pair[2], pair[2], not pair[2]]
		s.units = [[D.crew(pair[0]), {}, {}], [D.crew(pair[1]), {}, {}]]
		check(D.armor(s, 0, 0) == 1 and D.strike(s, 1, 0) == 3, "guard on its own ground")
		D.commit(s, 0)
		var out := []
		check(D.play(s, 1, 0, 0, out) and s.units[0][0].hp == 4, "Starfall ignores guard")
		var hit: Dictionary = out.filter(func(e): return e.kind == "damage")[0]
		check(hit.amount == 2 and hit.blocked == 0 and hit.cause == "bolt", "and says so")
		D.commit(s, 1)
		out = []
		D.clash(s, out)
		check(s.units[0][0].hp == 2, "guard blocks exactly one in a clash")
		var swing: Dictionary = out.filter(func(e): return e.kind == "exchange")[0]
		check(swing.strike == [2, 3] and swing.damage == [2, 2] and swing.blocked == [1, 0], "the exchange reports the block")
		s.wet[0] = not s.wet[0]
		check(D.armor(s, 0, 0) == 0, "no guard on the wrong ground")
	# Guard never turns a zero strike into healing.
	var s := table()
	s.wet = [true, true, true]
	s.units = [[D.crew("turtle"), {}, {}], [D.crew("ram"), {}, {}]]
	s.units[1][0].shaped = true
	s.side = 2
	D.clash(s)
	check(s.units[0][0].hp == 6, "a zero strike stays zero")
	# No overflow: a crew behind an empty lane is untouched.
	check(s.units[1][0].hp == 2, "only the crew opposite is hit")


func _healing() -> void:
	for id in ["ray", "ram", "turtle", "fox", "owl", "beetle"]:
		var top: int = C.LIST[id].hp
		for hp in range(1, top + 1):
			var s := table(["mend"])
			s.units[0][1] = hurt_crew(id, hp)
			var out := []
			var ok := D.play(s, 0, 0, 1, out)
			check(ok == (hp < top), "only the wounded can be healed")
			check(s.units[0][1].hp == mini(top, hp + 3), "three back, never past the printed health")
			if ok:
				check(out[1].amount == mini(3, top - hp) and out[1].hp == s.units[0][1].hp, "the event tells the real amount")
			else:
				check(s.hands[0] == ["mend"] and s.energy[0] == 3, "and nothing is spent")


func _knockouts() -> void:
	var s := table()
	s.units = [[{}, hurt_crew("fox", 1), {}], [{}, hurt_crew("ram", 3), {}]]
	s.side = 2
	var out := []
	var report := D.clash(s, out)
	check(s.units[0][1].is_empty() and s.units[1][1].is_empty(), "both lethal strikes land")
	check(report[1].owner == -1 and s.light == [0, 0], "nobody is left to take the island")
	check(out.filter(func(e): return e.kind == "knockout").size() == 2, "two knockouts are told")
	check(out.filter(func(e): return e.kind == "score" and e.island == 1)[0].contested == false, "an emptied island is not contested")
	# Wounds stay, survivors contest, and Starfall removes its target before the next action.
	s = table(["bolt", "fox"], [])
	s.units = [[{}, D.crew("ram"), {}], [D.crew("owl"), D.crew("beetle"), {}]]
	check(D.play(s, 0, 0, 0) and s.units[1][0].is_empty(), "Starfall removes at once")
	check(D.play(s, 0, 0, 0) and s.units[0][0].id == "fox", "and the lane can be used")
	D.commit(s, 0)
	D.commit(s, 1)
	D.clash(s)
	check(s.units[0][1].hp == 2 and s.units[1][1].hp == 4 and s.light == [1, 0], "a shared island pays nobody")
	D.next_round(s)
	check(s.units[0][1].hp == 2 and s.units[1][1].hp == 4, "wounds persist")


# --- scoring and the end ---------------------------------------------------

func _scoring() -> void:
	var finish := func(round_now: int, light: Array, a: Array, b: Array) -> Dictionary:
		var s := table()
		s.round = round_now
		s.light = light
		s.units = [a, b]
		s.side = 2
		D.clash(s)
		return s
	var none := [{}, {}, {}]
	var s: Dictionary = finish.call(1, [0, 0], none.duplicate(), none.duplicate())
	check(s.light == [0, 0] and s.winner == D.LIVE, "empty islands award nothing")
	s = finish.call(1, [0, 0], [D.crew("owl"), D.crew("owl"), D.crew("owl")], none.duplicate())
	check(s.light == [4, 0], "the beacon island pays two")
	# Round 3: beacon on Shoal.
	s = finish.call(3, [6, 7], [D.crew("ram"), {}, {}], [{}, D.crew("ram"), {}])
	check(s.light == [8, 8] and s.winner == D.DRAW and not D.next_round(s), "both reach 8 together")
	s = finish.call(3, [7, 7], [D.crew("ram"), {}, {}], [{}, D.crew("ram"), {}])
	check(s.light == [9, 8] and s.winner == 0, "above the goal the higher total wins")
	s = finish.call(3, [7, 7], [{}, D.crew("ram"), {}], [D.crew("ram"), {}, {}])
	check(s.light == [8, 9] and s.winner == 1, "from either chair")
	s = finish.call(3, [7, 7], [{}, D.crew("ram"), {}], none.duplicate())
	check(s.winner == 0, "the match is judged once, after all three islands")
	s = finish.call(10, [3, 3], none.duplicate(), none.duplicate())
	check(s.winner == D.DRAW and s.light == [3, 3], "level lights after round 10 are a draw")
	s = finish.call(10, [3, 2], none.duplicate(), [{}, D.crew("fox"), {}])
	check(s.winner == 1 and s.light == [3, 4], "round 10 still pays before it is judged")
	s = finish.call(9, [7, 6], none.duplicate(), none.duplicate())
	check(s.winner == D.LIVE and D.next_round(s) and s.round == 10, "round 9 is not the end")


func _long_games() -> void:
	# An empty deck stops the drawing, nothing else.
	var s := D.start(5)
	s.decks = [["ray"], []]
	s.hands = [["mend", "mend"], ["mend"]]
	D.commit(s, 0)
	D.commit(s, 1)
	var out := []
	D.clash(s)
	check(D.next_round(s, out) and s.winner == D.LIVE, "an empty deck is not a defeat")
	check(s.hands == [["mend", "mend", "ray"], ["mend"]], "draw what is there, keep the rest")
	check(out.filter(func(e): return e.kind == "draw").size() == 1, "no draw is announced for an empty deck")
	# A full hand that cannot be played.
	s = table(["mend", "mend", "swap", "swap"], ["bolt", "bolt", "mend", "swap"])
	for p in 2:
		check(moves(s, p).is_empty(), "nothing is playable")
		for level in LEVELS:
			check(Rival.next(s, p, level) == [], "%s simply commits" % level)
		check(D.commit(s, p), "a stuck side can still commit")
	check(D.clash(s).size() == 3 and D.next_round(s) and s.hands[0].size() == 4, "and the match goes on")
	# Nobody ever plays: ten rounds, then a verdict.
	s = D.start(6)
	while s.winner == D.LIVE:
		for k in 2:
			D.commit(s, s.side)
		D.clash(s)
		D.next_round(s)
	check(s.round <= 10, "every match ends")
	# Random play always ends as well, inside its limits.
	for k in 40:
		s = wander(900 + k, some_packs(), func(at: Dictionary, p: int) -> void:
			check(at.energy[p] >= 0 and at.energy[p] <= 3 and at.hands[p].size() <= D.LIMIT, "energy and hand limits")
			for q in 2:
				for u in at.units[q]:
					check(u.is_empty() or (u.hp > 0 and u.hp <= C.LIST[u.id].hp), "health stays within the card"))
		check(s.round <= D.LAST_ROUND and s.winner in [0, 1, 2], "finished")


func _packs() -> void:
	check(C.PACKS.size() >= 3 and C.PACKS.keys()[0] == "keeper", "three packs, the taught one first")
	for id in C.PACKS:
		var pack: Dictionary = C.PACKS[id]
		check(pack.name != "" and pack.text != "" and pack.text.length() <= 80 and not "\n" in pack.text, "%s has a name and one line" % id)
		var size := 0
		for card in C.LIST:
			var n: int = pack.count.get(card, 2)
			check(n >= 0 and n <= 3, "%s holds at most three %s" % [id, card])
			size += n
		check(size == 24, "%s holds 24 cards" % id)
		for card in pack.count:
			check(C.LIST.has(card) and pack.count[card] != 2, "%s lists only real differences" % id)
		for p in 2:
			check(C.LIST[pack.crew[p]].kind == "crew" and pack.hand[p].size() == D.LIMIT, "%s opening for seat %d" % [id, p])
			for card in pack.hand[p]:
				check(pack.hand[p].count(card) <= pack.count.get(card, 2), "%s opening hand comes from the pack" % id)
			for seed_value in 4:
				var packs := ["keeper", "keeper"]
				packs[p] = id
				var s := D.start(seed_value, packs)
				check(s.decks[p].size() == 20 and s.hands[p] == pack.hand[p] and s.units[p][0].id == pack.crew[p], "%s deals" % id)
				var all: Array = s.decks[p] + s.hands[p]
				for card in C.LIST:
					check(all.count(card) == pack.count.get(card, 2), "%s deals its own list" % id)
	check(C.PACKS.keeper.count == {} and C.PACKS.keeper.crew == ["ray", "ram"] and C.PACKS.keeper.hand
		== [["rain", "spire", "owl", "fox"], ["fox", "owl", "spire", "mend"]], "the taught pack is untouched")
	check(D.start(3).decks[0] != D.start(4).decks[0], "seeds shuffle")


# --- events ----------------------------------------------------------------

func _events() -> void:
	for k in 60:
		var s := D.start(k, some_packs())
		var view := public(s)
		var level: String = ["keeper", "apprentice", "random", "random"][k % 4]
		var tell := func(out: Array, note: String) -> void:
			for e in out:
				check(e.is_read_only(), "events are read only")
				var keys: Array = e.keys()
				keys.erase("kind")
				check(EVENT_KEYS.has(e.kind) and keys == EVENT_KEYS[e.kind], "%s carries only its public fields" % e.kind)
				follow(view, e)
			check(view == public(s), "events alone rebuild the table after %s" % note)
		while s.winner == D.LIVE:
			for turn in 2:
				var p: int = s.side
				while true:
					var list := moves(s, p)
					var m: Array = []
					if level != "random":
						m = Rival.next(s, p, level)
					elif not list.is_empty() and rng.randf() > 0.15:
						m = pick(list)
					if m.is_empty():
						break
					var out := []
					var was := stats(s)
					var ids := [s.units[0].map(func(u): return u.get("id", "")), s.units[1].map(func(u): return u.get("id", ""))]
					D.play(s, p, m[0], m[1], out)
					check(out[0].kind == "play" and out[0].side == p, "an action opens with its play")
					tell.call(out, "a play")
					# A creature that moved is compared with itself, not with whoever stood there.
					for e in out:
						if e.kind == "move":
							var here: int = e.side * 3 + e.from
							var there: int = e.side * 3 + e.to
							var held = was[here]
							was[here] = was[there]
							was[there] = held
							held = ids[e.side][e.from]
							ids[e.side][e.from] = ids[e.side][e.to]
							ids[e.side][e.to] = held
					# Every changed number is told, with the right before and after, and no others.
					var now := stats(s)
					var told := {}
					for e in out:
						if e.kind == "stat":
							var at: int = e.side * 3 + e.island
							told[at] = true
							check(e.source == m[1], "a stat change names its source")
							check(e.strike == [was[at][0], now[at][0]] and e.armor == [was[at][1], now[at][1]], "stat deltas are true")
					for at in 6:
						var same: bool = ids[at / 3][at % 3] == s.units[at / 3][at % 3].get("id", "") and s.units[at / 3][at % 3].size() > 0
						var differs: bool = was[at][0] != now[at][0] or was[at][1] != now[at][1]
						check(not same or told.has(at) == differs, "no silent stat change")
				var out := []
				D.commit(s, p, out)
				check(out == [{"kind": "commit", "side": p}], "commit is told once")
			var out := []
			D.clash(s, out)
			tell.call(out, "a clash")
			check(out.filter(func(e): return e.kind == "score").size() == 3, "three verdicts")
			check((out[-1].kind == "end") == (s.winner != D.LIVE), "the end is told exactly once, last")
			out = []
			D.next_round(s, out)
			tell.call(out, "a new round")


## Shuffles everything the table cannot see. Returns the same position to any observer
## sitting at `p`: their own hand stays, the rest is dealt again.
func reshuffled(s: Dictionary, p: int) -> Dictionary:
	var t := s.duplicate(true)
	var q := 1 - p
	var unseen: Array = t.hands[q] + t.decks[q]
	var size: int = t.hands[q].size()
	for pile in [unseen, t.decks[p]]:
		for i in range(pile.size() - 1, 0, -1):
			var j := rng.randi_range(0, i)
			var keep = pile[j]
			pile[j] = pile[i]
			pile[i] = keep
	t.hands[q] = unseen.slice(0, size)
	t.decks[q] = unseen.slice(size)
	return t


func _hidden_from_events() -> void:
	# If the events of an action never change when the hidden cards do, they cannot leak them.
	var moved := [0]
	for k in 25:
		wander(2000 + k, some_packs(), func(at: Dictionary, p: int) -> void:
			var a := at.duplicate(true)
			var b := reshuffled(at, p)
			moved[0] += int(a.hands[1 - p] != b.hands[1 - p])
			var out_a := []
			var out_b := []
			var list := moves(at, p)
			if not list.is_empty():
				var m: Array = pick(list)
				D.play(a, p, m[0], m[1], out_a)
				D.play(b, p, m[0], m[1], out_b)
			for t in [[a, out_a], [b, out_b]]:
				D.commit(t[0], p, t[1])
				if t[0].side != 2:
					D.commit(t[0], 1 - p, t[1])
				D.clash(t[0], t[1])
				D.next_round(t[0], t[1])
			check(out_a == out_b, "the same story whatever is hidden"))
	check(moved[0] > 500, "the shuffle really changed hands (%d)" % moved[0])


# --- records ---------------------------------------------------------------

func recorded(seed_value: int, packs: Array, level: String):
	var m = Match.new(seed_value, packs)
	while m.state.winner == D.LIVE:
		for turn in 2:
			var p: int = m.state.side
			while true:
				var move: Array = []
				var list := moves(m.state, p)
				if level != "random":
					move = Rival.next(m.state, p, level)
				elif not list.is_empty() and rng.randf() > 0.2:
					move = pick(list)
				if move.is_empty():
					break
				m.act(p, move[0], move[1])
				# Refused input must not reach the record.
				check(m.act(1 - p, 0, 0).is_empty() and m.act(p, 9, 0).is_empty(), "refused")
			m.commit(p)
		m.clash()
		m.next_round()
	return m


func _records() -> void:
	var ids: Array = C.PACKS.keys()
	var seed_value := 0
	for a in ids:
		for b in ids:
			for level in ["keeper", "random", "random", "apprentice"]:
				seed_value += 1
				# Large seeds too: JSON numbers would lose them, which is why the record keeps text.
				var big := seed_value if level != "random" else 9007199254740993 + seed_value
				var m = recorded(big, [a, b], level)
				var text := JSON.stringify(m.record())
				var back = Match.replay(JSON.parse_string(text))
				check(back != null and back.state == m.state, "%s on %s, %s: replay ends in the same state" % [a, b, level])
				check(back != null and JSON.stringify(back.record()) == text, "and writes the same record")
				for k in m.actions.size():
					check(m.actions[k].n == k and m.actions[k].is_read_only(), "records are numbered and immutable")


func _tampering() -> void:
	var m = recorded(7, ["keeper", "tide"], "keeper")
	var text := JSON.stringify(m.record())
	var forged := func(change: Callable):
		var rec: Dictionary = JSON.parse_string(text)
		change.call(rec)
		return Match.replay(rec)
	check(forged.call(func(_r): pass) != null, "the honest record is accepted")
	check(forged.call(func(r): r.rules = D.RULES_VERSION - 1) == null, "older rules")
	check(forged.call(func(r): r.rules = D.RULES_VERSION + 1) == null, "newer rules")
	check(forged.call(func(r): r.erase("rules")) == null, "no rules version")
	check(forged.call(func(r): r.packs[1] = "nowhere") == null, "unknown pack")
	check(forged.call(func(r): r.packs[1] = "keeper") == null, "another pack")
	check(forged.call(func(r): r.seed = "8") == null, "another seed")
	check(forged.call(func(r): r.actions.append(r.actions[-1])) == null, "an action after the end")
	check(forged.call(func(r): r.actions[0].side = 1.0) == null, "the wrong side acting")
	var plays: Array = range(m.actions.size()).filter(func(k): return m.actions[k].type == "play")
	for k in plays:
		var other: String = "bolt" if m.actions[k].card != "bolt" else "rain"
		check(forged.call(func(r): r.actions[k].card = other) == null, "a card that was not in the slot")
		check(forged.call(func(r): r.actions[k].slot = 7.0) == null, "a slot that does not exist")
		check(forged.call(func(r): r.actions[k].island = 3.0) == null, "an island that does not exist")
	check(forged.call(func(r): r.winner = 1 - int(r.winner)) == null, "a forged winner")
	check(forged.call(func(r): r.light = [0.0, 8.0]) == null, "a forged score")
	check(forged.call(func(r): r.actions.pop_back()) == null, "a shortened record")
	# Damage of any kind is refused quietly. A script error here would end the test run.
	for key in m.record():
		check(forged.call(func(r): r.erase(key)) == null, "no " + key)
		for junk in [null, true, "x", -1.0, 0.5, INF, [], [null, null], ["keeper"], [1.0, 2.0, 3.0], {}, {"side": 5.0}]:
			check(forged.call(func(r): r[key] = junk) == null, "%s is %s" % [key, junk])
	for key in ["side", "type", "card", "slot", "island"]:
		check(forged.call(func(r): r.actions[1].erase(key)) == null, "an action without " + key)
		for junk in [null, "x", 0.5, INF, 5.0, -7.0, [], {}]:
			check(forged.call(func(r): r.actions[1][key] = junk) == null, "an action whose %s is %s" % [key, junk])


func _rematch() -> void:
	var cards := C.LIST.duplicate(true)
	var packs := C.PACKS.duplicate(true)
	var fresh := D.start(21, ["tide", "drought"])
	var m = recorded(21, ["tide", "drought"], "keeper")
	check(m.state != fresh, "a match was played")
	check(D.start(21, ["tide", "drought"]) == fresh, "a rematch on the same seed starts clean")
	var again = Match.new(21, ["tide", "drought"])
	check(again.state == fresh and again.actions.is_empty(), "with an empty record")
	var other := D.start(22, ["tide", "drought"])
	check(other.hands == fresh.hands and other.units == fresh.units and other.decks != fresh.decks, "a new seed keeps the opening and changes the draws")
	check(C.LIST == cards and C.PACKS == packs, "card definitions never change")
	# Two duels share nothing.
	again.act(0, 0, 0)
	again.state.units[0][0].hp = 1
	check(D.start(21, ["tide", "drought"]) == fresh, "states are independent")


# --- the rival -------------------------------------------------------------

## rival.gd repeats the clash arithmetic once, for speed. It must never drift.
func _projection() -> void:
	var seen := [0]
	for k in 60:
		wander(5000 + k, some_packs(), func(at: Dictionary, _p: int) -> void:
			for extra in 3:
				var s := at.duplicate(true)
				if extra > 0:
					# Shake the board so rare pairings, wounds and late rounds come up too.
					s.round = rng.randi_range(1, 10)
					s.light = [rng.randi_range(0, 9), rng.randi_range(0, 9)]
					for i in 3:
						s.wet[i] = rng.randf() < 0.5
						for q in 2:
							s.sites[q][i] = rng.randf() < 0.4
							s.units[q][i] = {}
							if rng.randf() < 0.75:
								var id: String = pick(["ray", "ram", "turtle", "fox", "owl", "beetle"])
								s.units[q][i] = {"id": id, "hp": rng.randi_range(1, C.LIST[id].hp), "shaped": rng.randf() < 0.25}
				var out: PackedInt32Array = Rival.project(s)
				var same := true
				for q in 2:
					for i in 3:
						same = same and out[Rival.POWER + q * 3 + i] == D.power(s, q, i)
						same = same and out[Rival.GUARD + q * 3 + i] == D.armor(s, q, i)
				var before := s.duplicate(true)
				s.side = 2
				D.clash(s)
				for q in 2:
					same = same and out[Rival.LIGHT + q] == s.light[q]
					for i in 3:
						same = same and out[q * 3 + i] == s.units[q][i].get("hp", 0)
				check(same and out[Rival.WINNER] == s.winner, "projection equals D.clash for round %d, wet %s, %s, %s" % [
					before.round, before.wet, before.units, before.sites])
				seen[0] += 1)
	check(seen[0] > 3000, "enough positions (%d)" % seen[0])


func _rival_play() -> void:
	for level in LEVELS:
		for k in (12 if level != "storm" else 2):
			var s := D.start(40 + k, some_packs())
			while s.winner == D.LIVE:
				for turn in 2:
					var p: int = s.side
					var count := 0
					var whole := s.duplicate(true)
					for m in Rival.plan(s, p, level):
						D.play(whole, p, m[0], m[1])
					while true:
						var before := s.duplicate(true)
						var m := Rival.next(s, p, level)
						check(s == before, "thinking changes nothing")
						if level == "apprentice":
							check(m == D.choose(s, p), "apprentice is the supplied opponent")
						if m.is_empty():
							break
						count += 1
						check(D.play(s, p, m[0], m[1]) and count <= Rival.DEPTH, "%s plays legal, finite turns" % level)
						if count > Rival.DEPTH:
							break
					check(level != "keeper" or s == whole, "asking step by step carries out the plan")
					D.commit(s, p)
				D.clash(s)
				D.next_round(s)
			check(Rival.next(s, 0, level) == [] and Rival.next(s, 1, level) == [], "nothing to do after the end")
	var s := D.start(1)
	for level in LEVELS:
		check(Rival.next(s, 1, level) == [], "%s waits for its turn" % level)
	# The game thinks on worker threads. Several at once must agree with one at a time.
	var spots := []
	for k in 6:
		wander(70 + k, some_packs(), func(at: Dictionary, p: int) -> void:
			if rng.randf() < 0.12:
				spots.append([at.duplicate(true), p, pick(["keeper", "keeper", "storm"])]))
	spots = spots.slice(0, 24)
	var answers := []
	answers.resize(spots.size())
	var job := WorkerThreadPool.add_group_task(func(k: int) -> void:
		answers[k] = Rival.next(spots[k][0], spots[k][1], spots[k][2]), spots.size())
	WorkerThreadPool.wait_for_group_task_completion(job)
	for k in spots.size():
		check(answers[k] == Rival.next(spots[k][0], spots[k][1], spots[k][2]), "a worker thread gives the same move")


func _rival_fairness() -> void:
	# Deal the hidden cards again, keep everything visible: the decision must not move.
	var moved := [0, 0]
	for level in LEVELS:
		var budget := [400 if level != "storm" else 24]
		for k in 40:
			if budget[0] <= 0:
				break
			wander(3000 + k, some_packs(), func(at: Dictionary, p: int) -> void:
				if budget[0] <= 0 or (level == "storm" and rng.randf() > 0.15):
					return
				budget[0] -= 1
				var move := Rival.next(at, p, level)
				check(move == Rival.next(at.duplicate(true), p, level), "%s is deterministic" % level)
				var other := reshuffled(at, p)
				moved[0] += int(other.hands[1 - p] != at.hands[1 - p])
				moved[1] += int(other.decks[p] != at.decks[p])
				check(move == Rival.next(other, p, level), "%s cannot see hidden cards" % level))
	check(moved[0] > 600 and moved[1] > 600, "the shuffles were real (%s)" % str(moved))
	# Same cards, same stats: a level changes the thinking and nothing else.
	check(D.start(5) == D.start(5) and D.ENERGY == 3, "no level gets extra energy")


func _rival_habits() -> void:
	for level in ["keeper", "storm"]:
		# Nothing on the table and only weather in hand: keep the cards.
		var s := table([], ["rain", "heat", "rain", "heat"])
		s.side = 1
		s.commits = 1
		check(Rival.next(s, 1, level) == [], "%s does not burn weather on an empty table" % level)
		# Free light on the beacon with the last word.
		s = table([], ["fox"])
		s.side = 1
		s.commits = 1
		var m := Rival.next(s, 1, level)
		check(m == [0, 1], "%s takes the open beacon (%s)" % [level, m])
		# A sure win is taken, whatever else is on offer.
		s = table([], ["fox", "mend", "spire"])
		s.side = 1
		s.commits = 1
		s.light = [7, 6]
		s.units[0][0] = D.crew("ram")
		s.units[1][0] = hurt_crew("ram", 1)
		while true:
			m = Rival.next(s, 1, level)
			if m.is_empty():
				break
			D.play(s, 1, m[0], m[1])
		D.commit(s, 1)
		D.clash(s)
		check(s.winner == 1, "%s finishes the match when it can" % level)
		# Section 5: after Cloudburst and Spire, save the ram through the weather.
		s = D.start(9)
		D.play(s, 0, 0, 1)
		D.play(s, 0, 0, 0)
		D.commit(s, 0)
		while true:
			m = Rival.next(s, 1, level)
			if m.is_empty():
				break
			D.play(s, 1, m[0], m[1])
		D.commit(s, 1)
		D.clash(s)
		check(s.light[1] >= 3 and not s.units[1][0].is_empty(), "%s keeps the ram and the light in the taught position" % level)
