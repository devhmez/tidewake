extends RefCounted
## What one player is allowed to know, from their own side of the table. The same
## duel looks like "me at the front" to both, and hidden cards are blanked here,
## before anything is sent.

static func who(side: int, seat: int) -> int:
	return 1 - side if seat == 1 and side in [0, 1] else side


static func pair(list: Array, seat: int) -> Array:
	return [list[seat], list[1 - seat]].duplicate(true)


static func _blank(list: Array) -> Array:
	var out := []
	out.resize(list.size())
	out.fill("")
	return out


## `open` keeps every card readable. Used for replays of finished duels only.
static func state(s: Dictionary, seat: int, open := false) -> Dictionary:
	var hands := pair(s.hands, seat)
	var decks := pair(s.decks, seat)
	if not open:
		hands[1] = _blank(hands[1])
		decks = [_blank(decks[0]), _blank(decks[1])]
	return {
		"round": s.round, "side": who(s.side, seat), "commits": s.commits, "wet": s.wet.duplicate(),
		"light": pair(s.light, seat), "energy": pair(s.energy, seat), "winner": who(s.winner, seat),
		"units": pair(s.units, seat), "sites": pair(s.sites, seat), "decks": decks, "hands": hands,
	}


static func events(list: Array, seat: int, open := false) -> Array:
	return list.map(func(e): return event(e, seat, open))


static func event(e: Dictionary, seat: int, open := false) -> Dictionary:
	var out := e.duplicate(true)
	if out.has("side"):
		out.side = who(out.side, seat)
	match out.kind:
		"play":
			# Which place in the hand it came from is nobody else's business.
			if out.side == 1 and not open:
				out.slot = 0
		"exchange":
			for k in ["ids", "strike", "damage", "blocked", "hp"]:
				out[k] = pair(e[k], seat)
		"round":
			out.leader = who(out.leader, seat)
		"end":
			out.winner = who(out.winner, seat)
			out.light = pair(e.light, seat)
	out.make_read_only()
	return out
