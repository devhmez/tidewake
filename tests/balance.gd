extends SceneTree
## Bot against bot: levels, packs, seats, match length, cards and initiative.
##   Godot --headless --path . --quit-after 100 --script tests/balance.gd
##   Godot --headless --path . --quit-after 100 --script tests/balance.gd -- --scale 10 --only packs
## `--scale` multiplies every sample (about a minute at 1), `--only` is levels, packs,
## speed or all, `--level` sets who plays the pack tables, `--threads` limits the workers and
## `--from` moves the seeds for an independent sample.
## Mirrored bots compare settings with each other. They do not measure difficulty for people.
const D = preload("res://game/duel.gd")
const C = preload("res://game/cards.gd")
const Rival = preload("res://game/rival.gd")

var options := {"scale": 1.0, "only": "all", "level": "keeper", "threads": 4, "from": 0}
var ids: Array = C.PACKS.keys()


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	for k in range(0, args.size(), 2):
		var name := args[k].trim_prefix("--")
		if not options.has(name) or k + 1 >= args.size():
			printerr("Unknown option or missing value: ", args[k])
			quit(2)
			return
		options[name] = type_convert(args[k + 1], typeof(options[name]))
	if options.level not in ["apprentice", "keeper", "storm"] or options.only not in ["all", "levels", "packs", "speed"]:
		printerr("--level is apprentice, keeper or storm. --only is all, levels, packs or speed.")
		quit(2)
		return
	print("Points count a draw as half. +- is one standard error. Seeds from %d." % options.from)
	var clock := Time.get_ticks_msec()
	if options.only in ["all", "levels"]:
		_levels()
	if options.only in ["all", "packs"]:
		_packs()
	if options.only in ["all", "speed"]:
		_speed()
	print("\nFinished in %.0f s" % ((Time.get_ticks_msec() - clock) / 1000.0))
	quit()


# --- one match -------------------------------------------------------------

## Pure, so matches can run on several workers. `next` and `plan` agree for keeper, and
## `plan` saves repeating storm's search after every card.
static func play(seed_value: int, levels: Array, packs: Array) -> Dictionary:
	var s := D.start(seed_value, packs)
	var note := {"played": [{}, {}], "held": [{}, {}], "unspent": [0, 0], "last_word": [0, 0, 0], "shapes": 0}
	while s.winner == D.LIVE:
		var leader: int = s.side
		for turn in 2:
			var p: int = s.side
			if levels[p] == "apprentice":
				while true:
					var m := D.choose(s, p)
					if m.is_empty():
						break
					_note(note, s, p, m)
					D.play(s, p, m[0], m[1])
			else:
				for m in Rival.plan(s, p, levels[p]):
					_note(note, s, p, m)
					D.play(s, p, m[0], m[1])
			note.unspent[p] += s.energy[p]
			D.commit(s, p)
		var before: Array = s.light.duplicate()
		D.clash(s)
		var gain: int = (s.light[1 - leader] - before[1 - leader]) - (s.light[leader] - before[leader])
		note.last_word[0 if gain > 0 else (1 if gain < 0 else 2)] += 1
		note.closer = 1 - leader
		D.next_round(s)
	for p in 2:
		for id in s.hands[p]:
			note.held[p][id] = note.held[p].get(id, 0) + 1
	note.merge({"winner": s.winner, "round": s.round, "light": s.light})
	return note


static func _note(note: Dictionary, s: Dictionary, p: int, m: Array) -> void:
	if m[0] == D.SHAPE:
		note.shapes += 1
	else:
		var id: String = s.hands[p][m[0]]
		note.played[p][id] = note.played[p].get(id, 0) + 1


func _run(count: int, levels: Array, packs: Array) -> Array:
	var notes := []
	notes.resize(count)
	var from: int = options.from
	var job := WorkerThreadPool.add_group_task(func(k: int) -> void:
		notes[k] = play(from + k, levels, packs), count, options.threads)
	WorkerThreadPool.wait_for_group_task_completion(job)
	return notes


func _count(base: int) -> int:
	return maxi(2, roundi(base * options.scale))


## [points for seat 0, share of draws, average rounds]
static func _sum(notes: Array) -> Array:
	var points := 0.0
	var draws := 0.0
	var rounds := 0.0
	for n in notes:
		points += [1.0, 0.0, 0.5][n.winner]
		draws += float(n.winner == D.DRAW)
		rounds += n.round
	return [points / notes.size(), draws / notes.size(), rounds / notes.size()]


static func _error(n: int) -> float:
	return 50.0 / sqrt(n)


# --- tables ----------------------------------------------------------------

func _levels() -> void:
	print("\nLEVELS, keeper pack on both sides")
	print("%-24s %8s %10s %10s %10s %7s %7s %8s" % ["first v second", "matches", "as you", "as rival", "both", "+-", "draws", "rounds"])
	for row in [["apprentice", "apprentice", 200], ["keeper", "keeper", 200], ["storm", "storm", 12],
			["keeper", "apprentice", 150], ["storm", "apprentice", 16], ["storm", "keeper", 24]]:
		var n := _count(row[2])
		var you := _sum(_run(n, [row[0], row[1]], ["keeper", "keeper"]))
		if row[0] == row[1]:
			print("%-24s %8d %9.1f%% %10s %10s %6.1f%% %6.1f%% %8.2f" % ["%s mirror" % row[0], n, you[0] * 100, "", "",
				_error(n), you[1] * 100, you[2]])
			continue
		var they := _sum(_run(n, [row[1], row[0]], ["keeper", "keeper"]))
		print("%-24s %8d %9.1f%% %9.1f%% %9.1f%% %6.1f%% %6.1f%% %8.2f" % ["%s v %s" % [row[0], row[1]], n * 2,
			you[0] * 100, 100 - they[0] * 100, 50 + (you[0] - they[0]) * 50, _error(n * 2),
			(you[1] + they[1]) * 50, (you[2] + they[2]) / 2])


func _packs() -> void:
	var level: String = options.level
	# Storm thinks for much longer, so it gets a smaller sample for the same minute.
	var n := _count(200 if level != "storm" else 12)
	var all := {}
	print("\nPACKS, %s level on both sides, %d matches a cell, +-%.1f%%" % [level, n, _error(n)])
	print("Points for the pack on the left sitting in your seat")
	print("%-12s" % "" + "".join(ids.map(func(id): return "%14s" % C.PACKS[id].name)))
	var table := {}
	for a in ids:
		var line := "%-12s" % C.PACKS[a].name
		for b in ids:
			all[[a, b]] = _run(n, [level, level], [a, b])
			table[[a, b]] = _sum(all[[a, b]])
			line += "%13.1f%%" % (table[[a, b]][0] * 100)
		print(line)
	print("\nBoth seats together, +-%.1f%%" % _error(n * 2))
	for k in ids.size():
		for j in range(k + 1, ids.size()):
			var a: String = ids[k]
			var b: String = ids[j]
			print("  %-26s %5.1f%% to %.1f%%, %.1f rounds" % ["%s v %s" % [C.PACKS[a].name, C.PACKS[b].name],
				50 + (table[[a, b]][0] - table[[b, a]][0]) * 50, 50 - (table[[a, b]][0] - table[[b, a]][0]) * 50,
				(table[[a, b]][2] + table[[b, a]][2]) / 2])
	_lengths(all)
	_cards(all)
	_initiative(all)


func _lengths(all: Dictionary) -> void:
	var by_round := {}
	var total := 0
	var margin := 0.0
	var draws := 0
	for notes in all.values():
		for m in notes:
			by_round[m.round] = by_round.get(m.round, 0) + 1
			margin += absi(m.light[0] - m.light[1])
			draws += int(m.winner == D.DRAW)
			total += 1
	print("\nMATCH LENGTH, all pairings above")
	var line := "  "
	for r in range(1, D.LAST_ROUND + 1):
		if by_round.has(r):
			line += "round %d %.0f%%   " % [r, by_round[r] * 100.0 / total]
	print(line)
	print("  draws %.1f%%, average winning margin %.1f light" % [draws * 100.0 / total, margin / maxi(1, total - draws)])


func _cards(all: Dictionary) -> void:
	print("\nCARDS by pack: copies in the pack, plays per match, and of the copies that reached")
	print("the hand the share that was played. The four opening cards always reach it.")
	print("%-14s" % "" + "".join(ids.map(func(id): return "%26s" % C.PACKS[id].name)))
	var sides := {}
	var played := {}
	var held := {}
	var crew_seen := {}
	var unspent := {}
	for key in all:
		for m in all[key]:
			for p in 2:
				var pack: String = key[p]
				sides[pack] = sides.get(pack, 0) + 1
				unspent[pack] = unspent.get(pack, 0.0) + float(m.unspent[p]) / m.round
				for id in C.LIST:
					var a: int = m.played[p].get(id, 0)
					played[[pack, id]] = played.get([pack, id], 0) + a
					held[[pack, id]] = held.get([pack, id], 0) + m.held[p].get(id, 0)
					if a > 0 or C.PACKS[pack].crew[p] == id:
						crew_seen[[pack, id]] = crew_seen.get([pack, id], 0) + 1
	var never := []
	for id in C.LIST:
		var line := "%-14s" % C.LIST[id].name
		for pack in ids:
			var copies: int = C.PACKS[pack].count.get(id, 2)
			var a: int = played[[pack, id]]
			var drawn: int = a + held[[pack, id]]
			line += "%26s" % ("-" if copies == 0 else "%d   %4.2f a match  %3.0f%%" % [copies, float(a) / sides[pack], a * 100.0 / maxi(1, drawn)])
			if copies > 0 and a == 0:
				never.append("%s in %s" % [C.LIST[id].name, C.PACKS[pack].name])
		print(line)
	print("  never played: ", "none" if never.is_empty() else ", ".join(never))
	print("  energy left unspent a round: ", ", ".join(ids.map(func(id): return "%s %.2f" % [C.PACKS[id].name, unspent[id] / sides[id]])))
	print("\nCREWS on the table at least once in a match, by pack, opening crew included")
	for id in C.LIST:
		if C.LIST[id].kind == "crew":
			print("%-14s" % C.LIST[id].name + "".join(ids.map(func(pack):
				return "%25.0f%%" % (crew_seen.get([pack, id], 0) * 100.0 / sides[pack]))))


func _initiative(all: Dictionary) -> void:
	print("\nINITIATIVE")
	var rounds := [0, 0, 0]
	var close := [0, 0]
	var shapes := 0
	var matches := 0
	for notes in all.values():
		for m in notes:
			matches += 1
			shapes += m.shapes
			for k in 3:
				rounds[k] += m.last_word[k]
			if m.winner != D.DRAW:
				close[int(m.winner == m.closer)] += 1
	var sum: float = rounds[0] + rounds[1] + rounds[2]
	print("  a round goes to the side with the last word %.0f%%, to the side that led it %.0f%%, level %.0f%%" % [
		rounds[0] * 100 / sum, rounds[1] * 100 / sum, rounds[2] * 100 / sum])
	print("  the winner had the last word in the final round in %.0f%% of decided matches" % (close[1] * 100.0 / maxi(1, close[0] + close[1])))
	print("  Shape was used %.1f times a match" % (float(shapes) / matches))


## One call after another on this thread, the way the game asks. Close other programs first:
## this is wall time, and a busy machine shows up in the longest call.
func _speed() -> void:
	print("\nTHINKING TIME per action, milliseconds")
	print("%-14s %8s %9s %9s %9s" % ["", "calls", "average", "95th", "longest"])
	for level in ["apprentice", "keeper", "storm"]:
		var times := []
		for k in _count(12):
			var s := D.start(options.from + k, [ids[k % 3], ids[(k / 3) % 3]])
			while s.winner == D.LIVE:
				for turn in 2:
					var p: int = s.side
					while true:
						var start := Time.get_ticks_usec()
						var m := Rival.next(s, p, level)
						times.append((Time.get_ticks_usec() - start) / 1000.0)
						if m.is_empty():
							break
						D.play(s, p, m[0], m[1])
					D.commit(s, p)
				D.clash(s)
				D.next_round(s)
		times.sort()
		print("%-14s %8d %9.1f %9.1f %9.1f" % [level, times.size(),
			times.reduce(func(a, b): return a + b) / times.size(), times[int(times.size() * 0.95)], times[-1]])
