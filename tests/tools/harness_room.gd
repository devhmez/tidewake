extends Node3D
## The lamp room from every camera that will ever see it, in every mood.
##   studio.gd -- res://tests/tools/harness_room.gd [small] [bare] [shot ...]
## Shots: any of `title creature across home` joined to a mood with a dash, for example
## across-dry title-wet creature-storm. Moods: dry half wet storm sun star win lose plain (no room).
## `perf` needs Godot's --disable-vsync, or every frame reads as 16.7 ms.
## Sheets: `moods` (all moods, cameras A and C), `drift` (title camera at its limits), `strip-<surge>`
## (a surge as eight moments), `culled` (is it safe to hide the room in play), `cut` (a hard cut into the room),
## `modes` (still, low, calm), `lights` (each baked lamp alone), `perf`.
## `small` renders 640x400, `bare` leaves out the islands and the stand-in opponent, `me` drops only the opponent.
const Look = preload("res://view/look.gd")
const MOODS := ["dry", "half", "wet", "storm", "sun", "star", "win", "lose"]
const VIEWS := {
	"title": [Vector3(-7.5, 7.5, 17), Vector3(-2.3, 0.6, 0.4), 34.0],
	"creature": [Vector3(-1.6, 1.5, 7.2), Vector3(0.2, 1.7, -4), 32.0],
	"across": [Vector3(0, 4.2, 9), Vector3(0, 3.6, -14), 34.0],
}
## The moment of each surge that shows it at its height: [length, time].
const PEAK := {"storm": [3.2, 0.09], "sun": [4.0, 1.7], "star": [3.0, 1.36], "win": [5.0, 2.05], "lose": [5.0, 3.0]}

var cam := Camera3D.new()
var room
var lighting
var studio_ref


func shoot(studio) -> void:
	studio_ref = studio
	var want := Array(OS.get_cmdline_user_args()).slice(1)
	if want.has("small"):
		studio.view.size = Vector2i(640, 400)
	lighting = load("res://view/lighting.gd").new()
	add_child(lighting)
	cam.near = 0.3
	cam.far = 140.0
	add_child(cam)
	if ResourceLoader.exists("res://view/table_set.gd"):
		add_child(load("res://view/table_set.gd").new())
	if not want.has("bare"):
		_islands()
		if not want.has("me"):
			_stand_in()
	var started := Time.get_ticks_msec()
	room = load("res://view/room.gd").new()
	add_child(room)
	room.setup()
	print("saved room setup %d ms" % (Time.get_ticks_msec() - started))
	await studio.wait(0.4)
	room.set_process(false)
	for w in want:
		if w in ["small", "bare", "me"]:
			continue
		if w == "moods":
			for view in ["across", "title"]:
				await _sheet("room_%s_moods" % view, MOODS, func(m): _view(view); _mood(m))
		elif w == "drift":
			await _sheet("room_title_drift", [[-10, 19.8], [-10, 22.2], [-17, 21.0], [-24, 19.8], [-24, 22.2], [-20, 20.4], [-13, 21.6], [-17, 22.2]], func(m): _mood("dry"); _drift(m[0], m[1]))
		elif w.begins_with("strip-"):
			var kind: String = w.get_slice("-", 1)
			var view: String = w.get_slice("-", 2) if w.count("-") > 1 else "across"
			_view(view)
			_mood("dry")
			room.surge(kind, PEAK[kind][0])
			await _sheet("room_strip_%s_%s" % [kind, view], [0, 1, 2, 3, 4, 5, 6, 7], func(_i): _advance(PEAK[kind][0] / 8.0))
		elif w == "lights":
			await _lights()
		elif w == "modes":
			await _modes()
		elif w == "perf":
			await _perf()
		elif w == "culled":
			await _culled()
		elif w == "cut":
			await _cut()
		elif w == "swoop":
			var rig = load("res://view/camera_rig.gd").new()
			add_child(rig)
			rig.set_process(false)
			await _sheet("room_swoop", [1.0, 0.85, 0.7, 0.55, 0.4, 0.25, 0.1, 0.0], func(t): _mood("dry"); rig._title = t; rig._place(); cam.current = true; cam.keep_aspect = rig.cam.keep_aspect; cam.fov = rig.cam.fov; cam.transform = rig.cam.transform)
			rig.queue_free()
			cam.keep_aspect = Camera3D.KEEP_HEIGHT
		elif w.contains("-"):
			_view(w.get_slice("-", 0))
			_mood(w.get_slice("-", 1))
			await studio.wait(0.15)
			await studio.snap("room_" + w.replace("-", "_"))


func _advance(seconds: float) -> void:
	# Small steps, as in play: springs and swings behave.
	var left := seconds
	while left > 0.0:
		room.step(minf(left, 0.04))
		left -= 0.04


func _view(view: String) -> void:
	cam.current = true
	if view == "home":
		var c: Camera3D = studio_ref.game_camera()
		cam.keep_aspect = c.keep_aspect
		cam.transform = c.transform
		cam.fov = c.fov
		c.free()
		return
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.fov = VIEWS[view][2]
	cam.look_at_from_position(VIEWS[view][0], VIEWS[view][1])


## The title camera's own arithmetic, from view/camera_rig.gd.
func _drift(yaw: float, pitch: float) -> void:
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.fov = 34.0
	var b := Basis(Vector3.UP, deg_to_rad(yaw)) * Basis(Vector3.RIGHT, -deg_to_rad(pitch))
	cam.transform = Transform3D(b, Vector3(-2.3, 0.55, 0.4) + b.z * 19.0)


func _mood(mood: String) -> void:
	room.visible = mood != "plain"
	room._surges.clear()
	room.set_weather({"half": 0.5, "wet": 1.0, "storm": 0.6}.get(mood, 0.0), false)
	room.step(0.3)
	if PEAK.has(mood):
		room.surge(mood, PEAK[mood][0])
		_advance(PEAK[mood][1])


func _sheet(title: String, items: Array, pose: Callable) -> void:
	var w := 640
	var h := 400
	var was: Vector2i = studio_ref.view.size
	studio_ref.view.size = Vector2i(w, h)
	var rows := ceili(items.size() / 2.0)
	var sheet := Image.create(w * 2, h * rows, false, Image.FORMAT_RGBA8)
	for i in items.size():
		pose.call(items[i])
		await get_tree().process_frame
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im: Image = studio_ref.view.get_texture().get_image()
		im.convert(Image.FORMAT_RGBA8)
		sheet.blit_rect(im, Rect2i(0, 0, w, h), Vector2i(i % 2 * w, int(i / 2.0) * h))
	studio_ref.view.size = was
	var path := ProjectSettings.globalize_path("res://_shots/%s.png" % title)
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	sheet.save_png(path)
	print("saved ", path)


func _lights() -> void:
	_view("across")
	_mood("dry")
	var keys: Array = room.DRY.keys()
	keys.erase("haze")
	await _sheet("room_lights", keys.slice(0, 8), func(key):
		for k in room.DRY:
			for m in room._mats:
				m.set_shader_parameter(k, Vector3.ONE if k == key else Vector3.ZERO))
	_mood("dry")


func _modes() -> void:
	_view("across")
	await _sheet("room_modes", ["still", "still-storm", "still-star", "still-win", "low", "low-sun", "calm", "wet"], func(m: String):
		room.set_still(m.begins_with("still"))
		room.set_low(m.begins_with("low"))
		room.set_calm(1.0 if m == "calm" else 0.0)
		_mood("dry")
		var kind := m.get_slice("-", 1)
		if PEAK.has(kind):
			room.surge(kind, 4.0)
			_advance(1.9)
		elif m == "wet":
			_mood("wet"))
	room.set_still(false)
	room.set_low(false)
	room.set_calm(0.0)


## Uncapped frame times with and without the room, and what it costs in the play view.
func _perf() -> void:
	room.set_process(true)
	var rid: RID = studio_ref.view.get_viewport_rid()
	var spans := {}
	var info := {}
	for lap in 3:
		for item in ["across:off", "across:dry", "across:wet", "across:sun", "title:off", "title:dry", "title:wet", "home:off", "home:dry"]:
			_view(item.get_slice(":", 0))
			var mood: String = item.get_slice(":", 1)
			_mood("plain" if mood == "off" else mood)
			if mood == "sun":
				room.surge("sun", 60.0)
				room.step(24.0)
			await studio_ref.wait(0.25)
			var last := Time.get_ticks_usec()
			var list: Array = spans.get_or_add(item, [])
			for i in 60:
				await get_tree().process_frame
				var now := Time.get_ticks_usec()
				list.append((now - last) / 1000.0)
				last = now
			var sum := [0, 0]
			for kind in 2:
				sum[0] += RenderingServer.viewport_get_render_info(rid, kind, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
				sum[1] += RenderingServer.viewport_get_render_info(rid, kind, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
			info[item] = sum + [room.on_screen, room.is_processing()]
	for item in spans:
		spans[item].sort()
		print("saved perf %s: median %.2f ms, best tenth %.2f ms, %d draws, %d triangles, on screen %s, processing %s" % [item, spans[item][spans[item].size() / 2], spans[item][spans[item].size() / 10], info[item][0], info[item][1], info[item][2], info[item][3]])
	room.set_process(false)


## Hiding the room in the play view is only right if none of it would have shown.
## Compares the home camera with and without it, for several window shapes.
func _culled() -> void:
	var was: Vector2i = studio_ref.view.size
	for size in [Vector2i(960, 600), Vector2i(960, 540), Vector2i(1050, 450), Vector2i(800, 600), Vector2i(600, 800)]:
		studio_ref.view.size = size
		_view("home")
		_mood("dry")
		await studio_ref.wait(0.3)
		var seen: bool = room.on_screen
		var pics := []
		for shown in [false, true]:
			room._body.visible = shown
			await RenderingServer.frame_post_draw
			await RenderingServer.frame_post_draw
			pics.append(studio_ref.view.get_texture().get_image())
		var top := 0
		var worst := 0.0
		for y in range(0, size.y, 2):
			for x in range(0, size.x, 2):
				var a: Color = pics[0].get_pixel(x, y)
				var b: Color = pics[1].get_pixel(x, y)
				var d := maxf(absf(a.r - b.r), maxf(absf(a.g - b.g), absf(a.b - b.b)))
				# Only the rim of the picture: the middle moves by itself between frames.
				if (y < size.y * 0.12 or x < size.x * 0.03 or x > size.x * 0.97) and d > 0.06:
					top += 1
				worst = maxf(worst, d)
		print("saved culled %s: on screen %s, rim pixels that differ %d, worst %.2f" % [size, seen, top, worst])
		room._body.visible = seen
	studio_ref.view.size = was


## A card is played in the play view and the camera cuts across the table half a second
## later: the surge must still be young, and no frame may show an empty room.
func _cut() -> void:
	for warned in [false, true]:
		_view("home")
		_mood("dry")
		room.set_process(room.on_screen)
		await studio_ref.wait(4.0)
		var hidden: bool = not room.on_screen
		room.surge("storm", 3.2)
		await studio_ref.wait(0.5)
		if warned and room.has_method("wake"):
			room.wake()
		_view("across")
		var empty := 0
		for i in 6:
			if not room._body.visible:
				empty += 1
			await RenderingServer.frame_post_draw
			await get_tree().process_frame
		var age: float = room._surges[0].t if room._surges.size() > 0 else -1.0
		print("saved cut, wake %s: hidden before %s, empty frames %d, storm age %.2f s (-1 is lost)" % [warned, hidden, empty, age])
	room.set_process(false)


func _islands() -> void:
	for i in 3:
		if ResourceLoader.exists("res://view/island.gd") and ResourceLoader.exists("res://assets/models/island_haven.glb"):
			var isle = load("res://view/island.gd").new()
			add_child(isle)
			isle.position.x = Look.ISLAND_X[i]
			isle.setup(i)
			isle.set_wet(i == 2, Vector3.ZERO, false)
			if ResourceLoader.exists("res://assets/models/ray.glb") and i < 2:
				var c = load("res://view/crew.gd").new()
				isle.add_child(c)
				c.setup("ray", i, Look.PAD[i])
			continue
		var disc := MeshInstance3D.new()
		var c := CylinderMesh.new()
		c.top_radius = 2.25; c.bottom_radius = 1.7; c.height = 1.1
		var m := StandardMaterial3D.new()
		m.albedo_color = Look.SAND.darkened(0.3)
		disc.mesh = c
		disc.material_override = m
		disc.scale.z = 1.31
		disc.position = Vector3(Look.ISLAND_X[i], -0.55, 0)
		add_child(disc)


## A plain clay figure of the opponent's size, only to judge how a silhouette reads.
func _stand_in() -> void:
	if ResourceLoader.exists("res://view/keeper.gd") and ResourceLoader.exists("res://assets/models/keeper.glb"):
		var keeper = load("res://view/keeper.gd").new()
		add_child(keeper)
		keeper.setup()
		return
	var m := StandardMaterial3D.new()
	m.albedo_color = Color("5d6b7c")
	m.roughness = 0.9
	var cap := StandardMaterial3D.new()
	cap.albedo_color = Color("22304f")
	for part in [[SphereMesh.new(), Vector3(0, 0.0, -13.8), Vector3(7.0, 8.4, 4.6), m], [SphereMesh.new(), Vector3(0, 5.0, -13.3), Vector3(3.9, 3.9, 3.7), m],
			[CylinderMesh.new(), Vector3(0, 6.35, -13.3), Vector3(5.0, 0.20, 4.6), cap], [CylinderMesh.new(), Vector3(0, 7.35, -13.4), Vector3(3.2, 1.0, 3.0), cap]]:
		var n := MeshInstance3D.new()
		n.mesh = part[0]
		n.position = part[1]
		n.scale = part[2]
		n.material_override = part[3]
		add_child(n)
