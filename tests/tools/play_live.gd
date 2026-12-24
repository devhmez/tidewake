extends SceneTree
## Plays with full staging in accelerated time and checks that what the player
## sees never drifts from the rules, including restarts in the middle of a beat.
##   Godot --headless --path . --script tests/tools/play_live.gd
## Parts can run side by side: `-- opening`, `-- duel 0` to `-- duel 3`, `-- restart`.
##   Godot --headless --path . --fixed-fps 60 --script tests/tools/play_live.gd -- duel 2
## Add `-- shots` with a real window to save pictures of the opening round.
const D = preload("res://game/duel.gd")
const Match = preload("res://game/match.gd")
const Rival = preload("res://game/rival.gd")
## Each staged duel runs under other settings and against another level. None may matter.
const WAYS := [{}, {"still": true}, {"shots": false, "low": true}, {"still": true, "level": "keeper"}]
var t
var problems := 0
var shots := false


func _initialize() -> void:
	_run.call_deferred()


func check(ok: bool, what: String) -> void:
	if not ok:
		problems += 1
		printerr("Failed: ", what)


func snap(n: String) -> void:
	if not shots:
		return
	await RenderingServer.frame_post_draw
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://_shots/live"))
	root.get_texture().get_image().save_png("res://_shots/live/%s.png" % n)


func w(x: float) -> void:
	await create_timer(x).timeout


func idle() -> void:
	var t0 := Time.get_ticks_msec()
	while t.busy and Time.get_ticks_msec() - t0 < 60000:
		if not shots:
			Engine.time_scale = 12.0
		await process_frame
	check(not t.busy, "table stayed busy")


func same() -> void:
	check(t.stage.shown == t.s, "shown state differs from the rules in round %d" % t.s.round)
	for p in 2:
		for i in 3:
			var u: Dictionary = t.s.units[p][i]
			var c = t.world.crews[p][i]
			check((c == null) == u.is_empty() and (c == null or c.id == u.id), "scene differs at %d,%d" % [p, i])
			if c != null and not u.is_empty():
				check(c.spent == u.shaped, "spent mark differs at %d,%d" % [p, i])


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	shots = "shots" in a
	var part: String = a[0] if a.size() > 0 and not shots else ""
	t = load("res://table.tscn").instantiate()
	t.persist = false
	t.skip_title = true
	root.add_child(t)
	await idle()
	if part in ["", "opening"]:
		await _opening()
	for k in 4 if not shots else 0:
		if part == "" or (part == "duel" and a.size() > 1 and int(a[1]) == k):
			await _duel(100 + k, WAYS[k])
	if not shots and part in ["", "restart"]:
		await _restart()
	print("staged play %s: %d problems" % [" ".join(a), problems])
	quit(int(problems > 0))


func _opening() -> void:
	await t.new_duel(31)
	await idle()
	await w(0.6)
	await snap("01_opening")
	t.select_card(0)
	t.aim(1)
	await w(0.4)
	await snap("02_preview")
	t.press_island(1)
	for k in 9:
		await w(0.17)
		await snap("03_flood_%d" % k)
	await idle()
	same()
	t.select_card(0)
	t.press_island(0)
	await w(0.75)
	await snap("04_spire")
	await idle()
	# A double click commits once: the second press lands while the table is busy.
	t.commit_turn()
	t.commit_turn()
	check(t.s.commits == 1, "double commit")
	for k in 90 if shots else 0:
		await w(0.2)
		await snap("05_%02d" % k)
		if t.stage.shown.round == 2 or not t.busy:
			break
	await idle()
	await snap("06_round2")
	check(t.s.light == [0, 3], "section 5 score is %s" % str(t.s.light))
	same()


## The same duel from the rules alone: no table, no animation, no clock.
func _bare(seed_value: int, packs: Array, level: String) -> Dictionary:
	var m = Match.new(seed_value, packs)
	while m.state.winner == D.LIVE:
		if m.state.side == 3:
			m.next_round()
		var p: int = m.state.side
		for k in 8:
			var move := D.choose(m.state, 0) if p == 0 else Rival.next(m.state, 1, level)
			if move.is_empty():
				break
			m.act(p, move[0], move[1])
		m.commit(p)
		if m.state.side == 2:
			m.clash()
	return m.record()


## A whole duel, comparing the scene with the rules after every action.
func _duel(seed_value: int, way: Dictionary) -> void:
	t.settings.merge(way, true)
	t._apply_settings()
	await t.new_duel(seed_value)
	await idle()
	while t.s.winner == D.LIVE:
		for k in 8:
			var move := D.choose(t.s, 0)
			if move.is_empty():
				break
			t.act(move[0], move[1])
			await idle()
			same()
		var before: int = t.s.round
		t.commit_turn()
		await idle()
		same()
		if t.s.round == before and t.s.winner == D.LIVE:
			check(false, "commit did nothing: open %s mode %s side %d" % [t.hud.is_open(), t.mode, t.s.side])
			break
	var bare := _bare(seed_value, t.duel.packs, t.settings.level)
	check(JSON.stringify(t.duel.record()) == JSON.stringify(bare), "the staging changed the duel")
	print("Staged duel %d %s: %s in %d rounds, %d actions" % [seed_value, way, str(t.s.light), t.s.round, bare.actions.size()])
	for k in ["still", "low"]:
		t.settings[k] = false
	t.settings.shots = true
	t.settings.level = "apprentice"
	t._apply_settings()


## Starting over in the middle of a performance.
func _restart() -> void:
	for k in 6:
		await t.new_duel(200 + k)
		t.busy = false
		t.act(0, 1)
		await w(0.1 + k * 0.12)
		await t.new_duel(300 + k)
		await idle()
		check(t.s.round == 1 and t.s.energy == [3, 3], "restart left old state behind")
		same()
	# Changing one's mind while another start is still travelling: the last one wins.
	var old = load("res://game/match.gd").new(7)
	while old.state.winner == D.LIVE:
		if old.state.side == 3:
			old.next_round()
		var p: int = old.state.side
		var m := D.choose(old.state, p)
		if m.is_empty():
			old.commit(p)
		else:
			old.act(p, m[0], m[1])
		if old.state.side == 2:
			old.clash()
	t.keep_record(old.record())
	check(not t._saved().is_empty(), "a finished duel can be watched")
	for other in ["replay", "practice", "play"]:
		t._on_menu("title")
		await w(0.4)
		t._on_menu(other)
		await w(0.3)
		t.new_duel(400)
		await idle()
		await w(1.0)
		check(t.mode == "duel" and t.history.is_empty() and t.s.round == 1, "%s took over a new duel" % other)
		check(not t.tutor.waiting() and not t.gate.is_valid() and t.can_act(), "%s left its lesson behind" % other)
	# The rival is no longer thinking about a duel that is gone.
	t.commit_turn()
	await w(0.7)
	t.new_duel(401)
	await idle()
	check(t.hud.portrait._glow_to == 0.0, "the porthole is still lit")
	await w(2.0)
	check(t.world.fx.live_count() == 0, "%d effects never freed" % t.world.fx.live_count())
