extends Node3D
## The rival keeper in his place, from every camera he is seen by.
##   studio.gd -- res://tests/tools/harness_keeper.gd [cams] [acting] [slap] [portraits] [silhouettes] [check]
##   and on request only: [room] his cabin behind him, [live] a busy turn as a film strip, [states] gaze, reduced motion, low quality.
## With no words after the path it renders everything. Shots land in _shots/keeper_*.png.
const Look = preload("res://view/look.gd")
const Keeper = preload("res://view/keeper.gd")
const CREW := [["ray", "ram"], ["turtle", "fox"], ["owl", "beetle"]]
const ALL := ["idle", "think", "place", "smug", "laugh", "shock", "grumble", "nod", "cheer", "defeat_rest"]
const STRIP := {
	"idle": [0.0, 1.0, 1.7, 2.6, 3.2], "think": [0.0, 0.40, 0.56, 1.9, 2.5], "place": [0.12, 0.25, 0.36, 0.42, 0.74],
	"smug": [0.12, 0.46, 0.66, 0.86, 1.4], "laugh": [0.14, 0.30, 0.40, 0.72, 1.2], "shock": [0.07, 0.17, 0.31, 0.60, 1.05],
	"grumble": [0.12, 0.42, 0.66, 1.0, 1.4], "nod": [0.15, 0.32, 0.50, 0.66, 0.92], "cheer": [0.0, 0.2, 0.4, 0.6, 1.0],
	"defeat": [0.22, 0.85, 1.12, 1.58, 2.4], "defeat_rest": [0.0, 1.15, 1.42, 1.85, 2.4]}

var cam := Camera3D.new()
var keeper: Node3D
var studio


func shoot(p_studio) -> void:
	studio = p_studio
	var want := Array(OS.get_cmdline_user_args()).slice(1)
	var on := func(word: String) -> bool: return want.is_empty() or word in want
	studio.view.size = Vector2i(960, 600)
	add_child(load("res://view/lighting.gd").new())
	add_child(cam)
	_board()
	if "room" in want and ResourceLoader.exists("res://view/room.gd"):
		var room = load("res://view/room.gd").new()
		add_child(room)
		room.setup()
	keeper = Keeper.new()
	add_child(keeper)
	keeper.setup()
	if on.call("check"):
		await _check()
	if on.call("cams"):
		await _cams()
	if on.call("slap"):
		await _slap()
	if "live" in want:
		await _live()
	if "states" in want:
		await _states()
	if on.call("acting"):
		var clips: Array = want.filter(func(w): return w in STRIP)
		await _acting(clips if not clips.is_empty() else STRIP.keys())
	if on.call("portraits"):
		await _portraits("keeper_portraits", false)
	if on.call("silhouettes"):
		await _portraits("keeper_silhouettes", true)


func _board() -> void:
	if ResourceLoader.exists("res://view/table_set.gd"):
		add_child(load("res://view/table_set.gd").new())
	for i in 3:
		if ResourceLoader.exists("res://view/island.gd") and ResourceLoader.exists("res://assets/models/island_crown.glb"):
			var isle = load("res://view/island.gd").new()
			add_child(isle)
			isle.setup(i)
			isle.position.x = Look.ISLAND_X[i]
			isle.set_wet(i != 1, Vector3.ZERO, false)
		for p in 2:
			if ResourceLoader.exists("res://assets/models/%s.glb" % CREW[i][p]):
				var crew = load("res://view/crew.gd").new()
				add_child(crew)
				crew.setup(CREW[i][p], p, Vector3(Look.ISLAND_X[i], 0, 0) + Look.PAD[p])


## A title, B creature level, C across the table, D the ordinary play camera.
func _aim(which: String) -> void:
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.near = 0.5
	cam.far = 140.0
	match which:
		"A": _from(Vector3(-7.5, 7.5, 17), Vector3(-2.3, 0.6, 0.4), 34)
		"B": _from(Vector3(-1.6, 1.5, 7.2), Vector3(0.2, 1.7, -4), 32)
		"C": _from(Vector3(0, 4.2, 9), Vector3(0, 3.6, -14), 34)
		"face": _from(Vector3(-2.2, 5.0, -1.5), Vector3(0, 4.9, -13.5), 34)
		"D":
			var g: Camera3D = studio.game_camera()
			cam.keep_aspect = g.keep_aspect
			cam.fov = g.fov
			cam.transform = g.transform
			g.free()


func _from(at: Vector3, to: Vector3, fov: float) -> void:
	cam.fov = fov
	cam.look_at_from_position(at, to)


func _cams() -> void:
	keeper.pose("idle", 0.0)
	for w in ["A", "B", "C", "D", "face"]:
		_aim(w)
		await studio.wait(0.4)
		await studio.snap("keeper_%s" % w)


func _slap() -> void:
	keeper.unpose()
	keeper.keep_card = true
	await studio.wait(0.2)
	for w in ["D", "C"]:
		_aim(w)
		keeper.place()
		await studio.wait(0.50)
		await studio.snap("keeper_slap_%s" % w)
		await studio.wait(1.4)


## Real playback, blends and all: a frame every tenth of a second through a busy turn.
func _live() -> void:
	_aim("C")
	studio.view.size = Vector2i(400, 250)
	keeper.unpose()
	var script := [[0.0, func(): keeper.look_toward(Vector3(5.2, 0, 0))], [0.7, func(): keeper.look_home(); keeper.think(true)], [1.6, func(): keeper.place(); keeper.set_cards(3)],
		[3.0, func(): keeper.react("shock")], [3.4, func(): keeper.react("grumble")], [5.0, func(): keeper.think(false)], [5.3, func(): keeper.mood_hold("cheer")], [6.6, func(): keeper.mood_hold("")]]
	var sheet := Image.create(200 * 12, 250 * 6, false, Image.FORMAT_RGBA8)
	var t := 0.0
	for i in 72:
		while not script.is_empty() and script[0][0] <= t + 0.001:
			script.pop_front()[1].call()
		await studio.wait(0.1)
		t += 0.1
		await RenderingServer.frame_post_draw
		var im: Image = studio.view.get_texture().get_image()
		im.convert(Image.FORMAT_RGBA8)
		sheet.blit_rect(im, Rect2i(100, 0, 200, 250), Vector2i(i % 12 * 200, i / 12 * 250))
	_save(sheet, "keeper_live")
	studio.view.size = Vector2i(960, 600)


## Looking at either outer island, reduced motion, and low quality, side by side.
func _states() -> void:
	_aim("C")
	var cell := Vector2i(360, 324)
	studio.view.size = Vector2i(518, 324)
	keeper.unpose()
	var sheet := Image.create(cell.x * 5, cell.y, false, Image.FORMAT_RGBA8)
	var steps := [
		func(): keeper.look_toward(Vector3(Look.ISLAND_X[0], 0, 1)),
		func(): keeper.look_toward(Vector3(Look.ISLAND_X[2], 0, 1)),
		func(): keeper.look_home(); keeper.set_still(true); keeper.react("laugh"),
		func(): keeper.react("nod"),
		func(): keeper.set_still(false); keeper.set_low(true); keeper.react("smug")]
	for i in steps.size():
		steps[i].call()
		await studio.wait([1.2, 1.4, 1.0, 1.0, 0.7][i])
		sheet.blit_rect(await _grab(studio.view), Rect2i((518 - cell.x) / 2, 0, cell.x, cell.y), Vector2i(i * cell.x, 0))
	keeper.set_low(false)
	_save(sheet, "keeper_states")
	studio.view.size = Vector2i(960, 600)


## One row of moments per clip, from across the table.
func _acting(clips: Array) -> void:
	_aim("C")
	var cell := Vector2i(360, 324)
	studio.view.size = Vector2i(518, 324)
	for n in range(0, clips.size(), 3):
		var part := clips.slice(n, n + 3)
		var sheet := Image.create(cell.x * 5, cell.y * part.size(), false, Image.FORMAT_RGBA8)
		for r in part.size():
			for c in 5:
				keeper.pose(part[r], STRIP[part[r]][c])
				var im := await _grab(studio.view)
				sheet.blit_rect(im, Rect2i((518 - cell.x) / 2, 0, cell.x, cell.y), Vector2i(c * cell.x, r * cell.y))
		_save(sheet, "keeper_act_" + "_".join(part))
	studio.view.size = Vector2i(960, 600)


## The interface portrait: only layer 2, plain navy ground, 160 px and round.
func _portraits(shot: String, black: bool) -> void:
	var px := 100 if black else 160
	var v := SubViewport.new()
	v.size = Vector2i(px, px) * 2
	v.msaa_3d = Viewport.MSAA_4X
	v.world_3d = studio.view.find_world_3d()
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	studio.root.add_child(v)
	var c := Camera3D.new()
	v.add_child(c)
	var env: Environment = Keeper.portrait_environment()
	if black:
		env.background_color = Color.WHITE
		env.adjustment_enabled = false
	c.environment = env
	keeper.frame_portrait(c)
	var flat := StandardMaterial3D.new()
	flat.albedo_color = Color.BLACK
	flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var paint: Material = keeper.body.material_override
	var gilt: Material = keeper.played.material_override
	if black:
		for m in [keeper.body] + keeper.cards:
			m.material_override = flat
	var sheet := Image.create(px * 5, px * 2, false, Image.FORMAT_RGBA8)
	for i in ALL.size():
		var t: float = keeper.PEAK[ALL[i]]
		keeper.pose(ALL[i], t)
		keeper.frame_portrait(c)
		var im := await _grab(v)
		im.resize(px, px, Image.INTERPOLATE_LANCZOS)
		if not black:
			for y in px:
				for x in px:
					if Vector2(x - px * 0.5 + 0.5, y - px * 0.5 + 0.5).length() > px * 0.485:
						im.set_pixel(x, y, Look.NIGHT)
		sheet.blit_rect(im, Rect2i(0, 0, px, px), Vector2i(i % 5, i / 5) * px)
	_save(sheet, shot)
	keeper.body.material_override = paint
	for m in keeper.cards:
		m.material_override = gilt
	v.queue_free()


func _grab(v: SubViewport) -> Image:
	for k in 3:
		await RenderingServer.frame_post_draw
	var im := v.get_texture().get_image()
	im.convert(Image.FORMAT_RGBA8)
	return im


func _save(im: Image, shot: String) -> void:
	var path := ProjectSettings.globalize_path("res://_shots/%s.png" % shot)
	im.save_png(path)
	print("saved ", path)


## Numbers the pictures cannot prove.
func _check() -> void:
	var a: AnimationPlayer = keeper.anim
	for c in ["idle", "think", "place", "smug", "laugh", "shock", "grumble", "nod", "cheer", "defeat", "defeat_rest"]:
		assert(a.has_animation(c), c)
	var lengths := []
	for c in a.get_animation_list():
		lengths.append("%s %.2f%s" % [c, a.get_animation(c).length, " loop" if a.get_animation(c).loop_mode else ""])
	print("clips: ", ", ".join(lengths))
	keeper.pose("place", 0.42)
	await studio.wait(0.05)
	print("tip at contact ", keeper.tip(), "  before ", _tip_at(0.36), "  after ", _tip_at(0.55))
	keeper.pose("idle", 0.0)
	print("tip at rest ", keeper.tip(), "  face ", keeper.face_point())
	print("tris ", keeper.body.mesh.get_faces().size() / 3, "  surfaces ", keeper.body.mesh.get_surface_count())
	keeper.unpose()
	var got := []
	keeper.slapped.connect(func(at): got.append(at))
	var start := Time.get_ticks_msec()
	var eta: float = keeper.place()
	while got.is_empty() and Time.get_ticks_msec() - start < 2000:
		await studio.process_frame
	print("place() said %.2f, slapped after %.2f at %s" % [eta, (Time.get_ticks_msec() - start) / 1000.0, got])
	await studio.wait(1.0)
	print("then ", keeper.clip)
	for n in [2, 0, 4]:
		keeper.set_cards(n)
		await studio.wait(0.4)
		print("cards ", n, " showing ", keeper.cards.filter(func(c): return c.visible).size())
	keeper.look_toward(Vector3(Look.ISLAND_X[2], 0, 0))
	await studio.wait(0.8)
	keeper.look_home()
	keeper.mood_hold("defeat")
	await studio.wait(2.7)
	print("defeat settles into ", keeper.clip)
	keeper.react("laugh")
	print("reaction refused while holding: ", keeper.clip)
	keeper.set_still(true)
	await studio.wait(0.6)
	keeper.mood_hold("")
	keeper.react("shock")
	await studio.wait(0.6)
	print("still mode holds ", keeper.anim.current_animation)
	await studio.wait(1.4)
	print("still mode returns to ", keeper.anim.current_animation)
	keeper.set_still(false)
	keeper.set_low(true)
	await studio.wait(0.1)
	keeper.set_low(false)


func _tip_at(t: float) -> Vector3:
	keeper.pose("place", t)
	return keeper.tip()
