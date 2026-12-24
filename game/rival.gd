extends RefCounted
## The rival's planning, one function per question. Static and pure: it reads one state,
## touches no nodes, keeps nothing between calls, and may run on a worker thread.
##
## Fair play: every level sees only what the person across the table could see from that
## chair. Its own hand, the board, both scores, the size of the other hand, and which cards
## of the other pack have not been played yet. Never which of those are in hand, never a
## draw order, and never a changed number on a card.
##
##   apprentice  the one-step greedy opponent in duel.gd, unchanged. Predictable on purpose.
##   keeper      compares whole turns instead of single plays.
##   storm       also asks what the other side could plausibly answer, this round when it
##               leads and next round when it has the last word.
const D = preload("res://game/duel.gd")
const Cards = preload("res://game/cards.gd")

## A turn is at most three paid cards and three Shapes, so eight is a safety stop.
const DEPTH := 8
## Partial turns kept per step. Wider beams did not win more in testing.
const BEAM := 24
## Storm: turns it double-checks, hands it imagines for each, and effort per answer.
const PLANS := 10
const HANDS := 6
const ANSWER_BEAM := 3
## Storm with the last word looks at the round after: fewer turns, each with its own openings.
const AHEAD_PLANS := 5
const AHEAD_OPENINGS := 3
const AHEAD_HANDS := 3
const AHEAD_BEAM := 8

## What a position is worth, in units where the numbers only matter relative to each other.
## Each entry counts mine minus theirs after the coming clash, except `keep_*`.
##   light       each point of light            goal5..7  having reached 5, 6 or 7 light
##   crew, hp    each survivor, each health     power     each point of strike next round
##   tide        extra for ray and ram power, which answers weather on every island
##   guard       a shell standing on its own ground
##   spire       a full match of one spire, fading with the rounds that are left
##   next        light at the next clash if nobody acted, counting where the beacon moves
##   frail       a survivor on 2 health or less, inside Starfall range
##   spent       a crew that gave up its strike to Shape
##   win         the duel itself                keep_*    a card still in my hand
##
## Fitted by self-play, then rounded. Entries overlap, so read a table as a whole: `crew` is
## negative in LEAD only because `hp` and `power` already pay for every crew. All `keep_*`
## stay above zero, which is what stops a card being burned for nothing.
##
## Leading, the other side still answers, so light on the table is a promise and position
## is what lasts.
const LEAD := {"light": 0.4, "goal5": 1.2, "goal6": 0.7, "goal7": 0.5, "crew": -1.2, "hp": 3.0,
	"power": 2.2, "tide": 0.1, "guard": 3.6, "spire": 7.0, "next": -0.6, "frail": -2.3, "spent": -8.8, "win": 7.0,
	"keep_crew": 0.3, "keep_weather": 0.2, "keep_bolt": 0.3, "keep_mend": 0.2, "keep_spire": 0.3, "keep_swap": 0.1}
## With the last word the clash is certain. The same side opens the next round, so a
## wounded crew can still be saved first and frailty costs less.
const LAST := {"light": 5.0, "goal5": 4.6, "goal6": 7.4, "goal7": 12.2, "crew": 0.4, "hp": 1.4,
	"power": 0.2, "tide": 1.0, "guard": 0.6, "spire": 11.4, "next": 0.6, "frail": -1.5, "spent": -0.1, "win": 1000.0,
	"keep_crew": 1.0, "keep_weather": 0.1, "keep_bolt": 0.3, "keep_mend": 0.3, "keep_spire": 0.3, "keep_swap": 0.1}
## Storm's judgement of a round it opened, once the answer has been played.
const JUDGE := {"light": 5.0, "goal5": 8.5, "goal6": 10.5, "goal7": 17.0, "crew": 2.3, "hp": 3.9,
	"power": 1.4, "tide": 1.5, "guard": 2.3, "spire": 9.0, "next": 2.2, "frail": -5.6, "spent": 0.0, "win": 1000.0,
	"keep_crew": 4.2, "keep_weather": 0.1, "keep_bolt": 0.1, "keep_mend": 1.7, "keep_spire": 0.1, "keep_swap": 0.1}

const KEEP := {"ray": "keep_crew", "ram": "keep_crew", "turtle": "keep_crew", "fox": "keep_crew",
	"owl": "keep_crew", "beetle": "keep_crew", "rain": "keep_weather", "heat": "keep_weather",
	"bolt": "keep_bolt", "mend": "keep_mend", "spire": "keep_spire", "swap": "keep_swap"}


## The next action for side `p`: `[slot, island]`, or `[]` to commit.
static func next(s: Dictionary, p: int, level: String) -> Array:
	if level == "apprentice":
		return D.choose(s, p)
	var turn := plan(s, p, level)
	return [] if turn.is_empty() else turn[0]


## The whole turn that `next` is working through, for keeper and storm.
## Asking again after each action carries on with it: a finished position is scored by
## what it is, not by the road to it. Storm may still improve the end of a turn, because
## its search reaches further once part of the turn is on the table.
static func plan(s: Dictionary, p: int, level: String) -> Array:
	if s.winner != D.LIVE or p != s.side or p not in [0, 1]:
		return []
	var leading: bool = s.commits == 0
	var found := _search(_seen_from(s, p), p, LEAD if leading else LAST, BEAM)
	if level == "storm":
		return _tested(s, p, found) if leading else _ahead(s, p, found)
	return found[_best(found)][2]


## The position as this chair sees it. Hidden cards are dropped here, once, so nothing
## further down can use them by accident.
static func _seen_from(s: Dictionary, p: int) -> Dictionary:
	var hands := [[], []]
	hands[p] = s.hands[p].duplicate()
	return {"round": s.round, "side": s.side, "commits": s.commits, "wet": s.wet.duplicate(),
		"light": s.light.duplicate(), "energy": s.energy.duplicate(), "winner": s.winner,
		"units": s.units.duplicate(true), "sites": s.sites.duplicate(true),
		"decks": [[], []], "hands": hands}


## Every distinct position reachable this turn, up to the beam, as [state, value, actions].
## Entry 0 is committing now. Order is fixed, so equal scores always resolve the same way.
static func _search(root: Dictionary, p: int, w: Dictionary, beam: int) -> Array:
	var all := [[root, score(root, p, w), []]]
	var known := {root.hash(): [root]}
	var edge := all.duplicate()
	for depth in DEPTH:
		var grown := []
		for node in edge:
			var at: Dictionary = node[0]
			var hand: Array = at.hands[p]
			var energy: int = at.energy[p]
			for slot in range(D.SHAPE, hand.size()):
				if slot >= 0:
					# Skips three refusals at once. D.legal still has the last word below.
					if Cards.LIST[hand[slot]].cost > energy:
						continue
					# A second copy of a card opens nothing the first did not.
					if slot > 0 and hand.find(hand[slot]) < slot:
						continue
				for i in 3:
					if not D.legal(at, p, slot, i):
						continue
					var t := at.duplicate(true)
					D.play(t, p, slot, i)
					var h := t.hash()
					if known.has(h):
						if known[h].has(t):
							continue
						known[h].append(t)
					else:
						known[h] = [t]
					grown.append([t, score(t, p, w), node[2] + [[slot, i]]])
		if grown.is_empty():
			break
		all.append_array(grown)
		edge = _top(grown, beam)
	return all


## The best `n` by value, earlier first on a tie. sort_custom alone is not stable.
static func _top(nodes: Array, n: int) -> Array:
	var order := range(nodes.size())
	order.sort_custom(func(a: int, b: int) -> bool:
		var x: float = nodes[a][1]
		var y: float = nodes[b][1]
		return a < b if x == y else x > y)
	var list := []
	for k in mini(n, order.size()):
		list.append(nodes[order[k]])
	return list


## Shorter turns come first, so an extra card must earn its place.
static func _best(nodes: Array) -> int:
	var best := 0
	for k in range(1, nodes.size()):
		if nodes[k][1] > nodes[best][1] + 0.000001:
			best = k
	return best


## Leading: replays the best candidates against imagined answers and keeps the best average.
static func _tested(s: Dictionary, p: int, found: Array) -> Array:
	var hands := _imagined_hands(s, 1 - p, s.hands[1 - p].size(), HANDS)
	var best := []
	var best_value := -INF
	for node in _top(found, PLANS):
		var value := _answered(node[0], p, hands, ANSWER_BEAM)
		if value > best_value + 0.000001:
			best_value = value
			best = node[2]
	return best


## Last word: this clash is certain, so the doubt is about the opening it leaves behind.
## Nothing is drawn in this look ahead. My next cards are as unknown to me as theirs.
static func _ahead(s: Dictionary, p: int, found: Array) -> Array:
	var q := 1 - p
	var size: int = mini(D.LIMIT, s.hands[q].size() + s.decks[q].size())
	var hands := _imagined_hands(s, q, size, AHEAD_HANDS)
	var best := []
	var best_value := -INF
	for node in _top(found, AHEAD_PLANS):
		var t: Dictionary = node[0].duplicate(true)
		D.commit(t, p)
		D.clash(t)
		var value: float = node[1]
		if t.winner == D.LIVE:
			D.next_round(t)
			var opening := -INF
			for lead in _top(_search(t, p, LEAD, AHEAD_BEAM), AHEAD_OPENINGS):
				opening = maxf(opening, _answered(lead[0], p, hands, 2))
			value += opening
		elif t.winner != D.DRAW:
			value += JUDGE.win if t.winner == p else -JUDGE.win
		if value > best_value + 0.000001:
			best_value = value
			best = node[2]
	return best


## Average worth of a finished turn after the other side has answered it from each hand.
static func _answered(done: Dictionary, p: int, hands: Array, beam: int) -> float:
	var q := 1 - p
	var total := 0.0
	for guess in hands:
		var t := done.duplicate(true)
		D.commit(t, p)
		# The answer comes from a keeper who sees the board and those cards, not my hand.
		var mine: Array = t.hands[p]
		t.hands[p] = []
		t.hands[q] = guess.duplicate()
		var replies := _search(t, q, LAST, beam)
		var reply: Dictionary = replies[_best(replies)][0]
		reply.hands[p] = mine
		total += score(reply, p, JUDGE)
	return total / hands.size()


## Hands the other side could hold. Pack lists are public and so is every card already
## played, so what is left is public too. Which of it sits in the hand is not: hand and
## deck are pooled and sorted before drawing guesses from a fixed stream.
static func _imagined_hands(s: Dictionary, q: int, size: int, count: int) -> Array:
	var unseen: Array = s.hands[q] + s.decks[q]
	unseen.sort()
	var rng := RandomNumberGenerator.new()
	rng.seed = s.round * 7919 + 1 - q
	var list := []
	for k in count:
		var pool := unseen.duplicate()
		var guess := []
		for c in size:
			var j := rng.randi_range(c, pool.size() - 1)
			var id: String = pool[j]
			pool[j] = pool[c]
			pool[c] = id
			guess.append(id)
		guess.sort()
		list.append(guess)
	return list


## The value of committing here, for side `p`.
static func score(s: Dictionary, p: int, w: Dictionary) -> float:
	var q := 1 - p
	var out := project(s)
	var mine := out[LIGHT + p]
	var theirs := out[LIGHT + q]
	var v: float = w.light * (mine - theirs)
	if mine >= 5 or theirs >= 5:
		v += w.goal5 * (int(mine >= 5) - int(theirs >= 5))
		v += w.goal6 * (int(mine >= 6) - int(theirs >= 6))
		v += w.goal7 * (int(mine >= 7) - int(theirs >= 7))
	if out[WINNER] == p:
		v += w.win
	elif out[WINNER] == q:
		v -= w.win
	var left: int = D.LAST_ROUND - s.round
	if left > 0:
		var spire: float = w.spire * left * 0.1
		for a in 2:
			var worth := 0.0
			var units: Array = s.units[a]
			var sites: Array = s.sites[a]
			for i in 3:
				if sites[i]:
					worth += spire
				var k := a * 3 + i
				var hp := out[k]
				if hp > 0:
					var u: Dictionary = units[i]
					var strike := out[POWER + k]
					worth += w.crew + w.hp * hp + w.power * strike + w.guard * out[GUARD + k]
					if u.id == "ray" or u.id == "ram":
						worth += w.tide * strike
					if hp <= 2:
						worth += w.frail
					if u.shaped:
						worth += w.spent
			v += worth if a == p else -worth
		# Next round everybody has rested, so strikes come from power, not from today's Shape.
		var pay: int = (s.round + 1) % 3
		for i in 3:
			var me := p * 3 + i
			var they := q * 3 + i
			var stands := out[me] > 0
			var faces := out[they] > 0
			if stands and faces:
				stands = out[me] > out[POWER + they] - out[GUARD + me]
				faces = out[they] > out[POWER + me] - out[GUARD + they]
			if stands != faces:
				var light: float = w.next * (2 if i == pay else 1)
				v += light if stands else -light
	for id in s.hands[p]:
		v += w[KEEP[id]]
	return v


## Layout of `project`: health, then power, then guard, each by seat * 3 + island,
## then light per seat and the winner.
const POWER := 6
const GUARD := 12
const LIGHT := 18
const WINNER := 20


## What the clash would leave behind if both sides committed now. This is the one place
## outside duel.gd that repeats its arithmetic: copying a whole state per position made a
## turn three times slower. tests/rules.gd holds it equal to D.clash, D.power and D.armor
## over thousands of positions, and every action still goes through D.play.
static func project(s: Dictionary) -> PackedInt32Array:
	var out := PackedInt32Array()
	out.resize(21)
	var wet: Array = s.wet
	var floods := int(wet[0]) + int(wet[1]) + int(wet[2])
	for a in 2:
		var units: Array = s.units[a]
		var sites: Array = s.sites[a]
		for i in 3:
			var u: Dictionary = units[i]
			if u.is_empty():
				continue
			var id: String = u.id
			var d: Dictionary = Cards.LIST[id]
			var k := a * 3 + i
			var v: int = d.atk
			if sites[i]:
				v += 1
			if id == "ray":
				v += floods
			elif id == "ram":
				v += 3 - floods
			elif wet[i] == d.wet:
				if id == "owl" or id == "fox":
					v += 2
				else:
					out[GUARD + k] = 1
			out[k] = u.hp
			out[POWER + k] = v
	var pay: int = s.round % 3
	var light := [s.light[0], s.light[1]]
	for i in 3:
		var a := out[i]
		var b := out[i + 3]
		if a > 0 and b > 0:
			var hit := 0 if s.units[1][i].shaped else out[POWER + 3 + i] - out[GUARD + i]
			var back := 0 if s.units[0][i].shaped else out[POWER + i] - out[GUARD + 3 + i]
			a = maxi(0, a - maxi(0, hit))
			b = maxi(0, b - maxi(0, back))
			out[i] = a
			out[i + 3] = b
		if (a > 0) != (b > 0):
			light[0 if a > 0 else 1] += 2 if i == pay else 1
	out[LIGHT] = light[0]
	out[LIGHT + 1] = light[1]
	out[WINNER] = D.LIVE
	if light[0] >= D.GOAL or light[1] >= D.GOAL or s.round >= D.LAST_ROUND:
		out[WINNER] = D.DRAW if light[0] == light[1] else int(light[1] > light[0])
	return out
