extends SceneTree
## Films a scripted moment in a real window at a fixed frame rate and saves every
## Nth frame, so staging can be judged as a strip instead of one lucky still.
##   Godot --path . --fixed-fps 30 --resolution 1440x900 --script tests/tools/film.gd -- <scene> [every] [settings]
## Scenes: opening flood spire rival clash title greet end lose draw summon panels keys online. Files go to _shots/film/<scene>/.
const D = preload("res://game/duel.gd")
var t
var scene := "opening"
var every := 6
var _frame := 0
var _on := false


func _initialize() -> void:
	_run.call_deferred()


func w(x: float) -> void:
	await create_timer(x).timeout


func idle() -> void:
	var guard := 0
	while t.busy and guard < 3000:
		guard += 1
		await process_frame


func press(codes: Array) -> void:
	for code in codes:
		for down in [true, false]:
			var e := InputEventKey.new()
			e.keycode = code
			e.pressed = down
			root.push_input(e, true)
		await w(0.15)


func roll() -> void:
	_on = true
	while _on:
		await RenderingServer.frame_post_draw
		if _on and _frame % every == 0:
			save("f%03d" % (_frame / every))
		_frame += 1


func save(n: String) -> void:
	var dir := ProjectSettings.globalize_path("res://_shots/film/" + scene)
	DirAccess.make_dir_recursive_absolute(dir)
	root.get_texture().get_image().save_jpg("%s/%s.jpg" % [dir, n], 0.92)


## Puts a chosen position on the table without playing up to it.
func setup(change: Callable) -> void:
	change.call(t.s)
	t.stage.reset(t.s)
	t._prompt()
	t.refresh()
	await w(1.2)


## A duel against a second, invisible table that plays by itself.
func _online() -> void:
	var server = load("res://net/server.gd").new()
	server.quiet = true
	root.add_child(server)
	server.start(0, "127.0.0.1")
	var at := "127.0.0.1:%d" % server.port()
	var foe = load("res://net/client.gd").new()
	root.add_child(foe)
	var seen := [{}, 0]
	foe.heard.connect(func(m):
		if m.has("view"):
			seen[0] = m.view
			seen[1] = m.n)
	t.settings.server = at
	await w(0.6)
	t._on_menu("online_open", "far")
	while t.online.state != "waiting":
		await process_frame
	foe.join(at, t.online.line.code, ["Sam", "Maximilian Jo"][int(every > 90)], "tide")
	roll()
	while t.busy or t.mode != "online":
		await process_frame
	t.select_card(0)
	t.press_island(1)
	await w(3.0)
	t.commit_turn()
	await w(4.0)
	foe.send({"t": "emote", "id": "laugh"})
	await w(1.5)
	for k in 3:
		var choice: Array = D.choose(seen[0], 0) if seen[0].side == 0 else []
		if not choice.is_empty():
			foe.send({"t": "act", "n": seen[1], "slot": choice[0], "island": choice[1]})
			await w(3.5)
	foe.send({"t": "act", "n": seen[1], "commit": true})
	await idle()
	foe._ws.close(-1)
	foe.set_process(false)
	await w(1.5)


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 0:
		scene = a[0]
	if a.size() > 1:
		every = maxi(1, int(a[1]))
	t = load("res://table.tscn").instantiate()
	t.persist = false
	t.skip_title = not scene in ["title", "greet", "panels", "keys", "online"]
	root.add_child(t)
	if a.size() > 2:
		for k in a[2].split(","):
			t.settings[k] = true
		t._apply_settings()
	if t.skip_title:
		await t.new_duel(31)
		await idle()
		await w(0.8)
	match scene:
		"title":
			await w(1.5)
			save("title")
		"greet":
			await w(0.5)
			roll()
			await t.new_duel(31)
			await idle()
		"opening":
			save("still")
			t.select_card(0)
			t.aim(1)
			await w(0.5)
			save("preview")
		"flood":
			t.select_card(0)
			t.aim(1)
			roll()
			t.press_island(1)
			await idle()
		"summon":
			t.select_card(3)
			roll()
			t.press_island(2)
			await idle()
		"spire":
			t.select_card(1)
			roll()
			t.press_island(0)
			await idle()
		"rival":
			roll()
			t.commit_turn()
			await idle()
		"clash":
			await setup(func(s):
				s.wet = [true, true, false]
				s.sites[0][0] = true
				s.units[0][1] = D.crew("turtle")
				s.units[1][1] = D.crew("beetle")
				s.units[0][2] = D.crew("owl")
				s.units[1][2] = D.crew("fox")
				s.side = 1
				s.commits = 1
				s.energy = [3, 0]
				s.units[1][0].hp = 2)
			roll()
			t._advance(t._epoch)
			await idle()
		"icon":
			# Square window. The best of these becomes assets/ui/icon.png.
			t.hud.visible = false
			t.world.rig._go({"target": Vector3(0.12, 5.05, -10.4), "pitch": 4.0, "yaw": -16.0, "dist": 16.6, "fov": 25.0}, 0.01)
			await w(1.0)
			t.world.keeper.react("gloat")
			for k in 6:
				await w(0.18)
				save("i%d" % k)
		"keys":
			# What a player without a mouse sees.
			await w(1.2)
			await press([KEY_TAB])
			save("a_title")
			await press([KEY_TAB, KEY_TAB, KEY_TAB])
			save("b_title")
			t._on_menu("settings")
			await w(0.4)
			await press([KEY_TAB, KEY_TAB, KEY_TAB])
			save("c_settings")
			t._on_menu("close")
			await t.new_duel(31)
			await idle()
			await setup(func(s):
				s.wet = [false, false, true]
				s.units = [[D.crew("fox"), {}, D.crew("owl")], [D.crew("beetle"), {}, {}]]
				s.hands[0] = ["swap", "rain", "mend", "ray"])
			await press([KEY_1, KEY_E])
			await w(0.4)
			save("d_crosswind")
			t.practice()
			await w(0.6)
			await idle()
			await press([KEY_ENTER])
			await w(0.4)
			save("e_lesson")
			t._on_menu("rules")
			await w(0.4)
			save("f_lesson_rules")
		"panels":
			await w(1.2)
			t.settings.name = "Ann"
			t._on_menu("friend")
			await w(0.5)
			save("choose")
			t.online.state = "waiting"
			for code in ["KT2WMQ", "BQWERTA"]:
				t.online.line.code = code
				t.online.panel()
				await w(0.4)
				save("wait%d" % code.length())
			t._on_menu("online_cancel")
			t.hud.close(true)
			for k in ["rules", "log", "settings", "confirm"]:
				t.hud.open(k, {"settings": t.settings, "log": [], "friend": "Sam" if k == "confirm" else ""})
				await w(0.4)
				save(k)
				t.hud.close(true)
				await w(0.2)
		"online":
			await _online()
		"end", "lose", "draw":
			await setup(func(s):
				s.light = {"end": [7, 3], "lose": [3, 7], "draw": [7, 7]}[scene]
				s.wet = [scene == "end", scene == "end", scene != "lose"]
				s.units[0 if scene == "lose" else 1][0].hp = 1
				if scene == "draw":
					s.units = [[D.crew("ram"), {}, {}], [{}, {}, D.crew("owl")]]
				s.side = 1
				s.commits = 1
				s.energy = [3, 0])
			roll()
			t._advance(t._epoch)
			await idle()
			await w(1.0)
	_on = false
	await process_frame
	t.queue_free()
	await process_frame
	quit()
