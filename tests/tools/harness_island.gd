extends Node3D
## The three islands at game framing in both weathers, through a change, and close.
##   studio.gd -- res://tests/tools/harness_island.gd [shot ...]
## Shots: board, change, close, title (low angle), life (animals, puffs), stress, modes, cost. Default is all of them.
const Look = preload("res://view/look.gd")
const Island = preload("res://view/island.gd")
const Crew = preload("res://view/crew.gd")
var isles := []
var crews := []
var cam: Camera3D
var home: Transform3D
var home_fov := 0.0


func shoot(studio) -> void:
	add_child(load("res://view/lighting.gd").new())
	cam = studio.game_camera()
	add_child(cam)
	home = cam.transform
	home_fov = cam.fov
	var table := MeshInstance3D.new()
	table.mesh = PlaneMesh.new()
	table.mesh.size = Vector2(40, 30)
	var m := StandardMaterial3D.new()
	m.albedo_color = Look.ENAMEL
	m.roughness = 0.6
	table.material_override = m
	table.position.y = Look.TABLE_Y
	add_child(table)
	for i in 3:
		if not ResourceLoader.exists("res://assets/models/island_%s.glb" % Island.NAMES[i]):
			continue
		var isle = Island.new()
		add_child(isle)
		isle.setup(i)
		isle.position.x = Look.ISLAND_X[i]
		isle.set_wet(i == 2, Vector3.ZERO, false)
		isle.set_holder([0, -1, 1][i], false)
		isles.append(isle)
		var crew = Crew.new()
		add_child(crew)
		crew.setup("ray", i % 2, isle.position + Look.PAD[i % 2])
		crews.append(crew)
	var want := Array(OS.get_cmdline_user_args()).slice(1)
	for s in ["board", "change", "close", "title", "life", "stress", "modes", "cost"]:
		if want.is_empty() or s in want:
			await call(s, studio)


func board(studio) -> void:
	for wet in [false, true]:
		for isle in isles:
			isle.set_wet(wet, Vector3.ZERO, false)
		await studio.wait(0.4)
		await studio.snap("island_board_%s" % ("wet" if wet else "dry"))


func frame(at: Vector3, zoom: float) -> void:
	cam.transform = home
	cam.position += Vector3(at.x, 0, 0) - home.basis.y * (Look.CAM_SHIFT - at.y)
	cam.fov = home_fov / zoom


func close(studio) -> void:
	for c in crews:
		c.visible = false
	for isle in isles:
		frame(isle.position + Vector3(0, -0.35, 0), 2.9)
		for wet in [false, true]:
			isle.set_wet(wet, Vector3.ZERO, false)
			await studio.wait(0.4)
			await studio.snap("island_%s_%s" % [Island.NAMES[isle.index], "wet" if wet else "dry"])
	frame(Vector3(0, Look.CAM_SHIFT, 0), 1.0)
	for c in crews:
		c.visible = true


## A strip of moments: 0.1, 0.25 and 0.4 s into a flood and into a drying.
func change(studio) -> void:
	for wet in [true, false]:
		for isle in isles:
			isle.set_wet(not wet, Vector3.ZERO, false)
		await studio.wait(0.2)
		for isle in isles:
			isle.set_process(false)
			isle.set_wet(wet, [Vector3(0, 0, 0), Look.PAD[0], Look.PAD[1]][isle.index], true)
		var was := 0.0
		for t in [0.1, 0.25, 0.4, 0.6]:
			for isle in isles:
				isle._process(t - was)
			was = t
			await studio.wait(0.1)
			await studio.snap("island_%s_%02d" % ["flood" if wet else "drain", roundi(t * 100)])
		for isle in isles:
			isle.set_process(true)


## Interrupt and reverse as fast as possible, then compare with a clean state.
func stress(studio) -> void:
	for isle in isles:
		isle.set_wet(false, Vector3.ZERO, false)
		for k in 9:
			isle.set_wet(k % 2 == 0, Vector3(randf_range(-2, 2), 0, randf_range(-2, 2)), true)
			await studio.wait(0.07)
			var a: float = isle.wet_at(Vector3(1, 0, 1))
			assert(a >= 0.0 and a <= 1.0)
	await studio.wait(1.4)
	for isle in isles:
		print("stress island ", isle.index, " wet=", isle.is_wet, " base=", isle._base, " fronts=", isle._fronts.size())
	await studio.snap("island_stress")


## The title pose looks across the table from much lower, so the cliffs matter there.
func title(studio) -> void:
	for isle in isles:
		isle.set_wet(isle.index != 1, Vector3.ZERO, false)
		var b := Basis(Vector3.UP, deg_to_rad(-17)) * Basis(Vector3.RIGHT, deg_to_rad(-21))
		cam.fov = 21.0
		cam.transform = Transform3D(b, isle.position + Vector3(0, -0.1, 0) + b.z * 19.0)
		await studio.wait(0.3)
		await studio.snap("island_title_%s" % Island.NAMES[isle.index])
	frame(Vector3(0, Look.CAM_SHIFT, 0), 1.0)


## Force the rare moments: a leaping fish, a roll of dry grass, rings and a puff.
func life(studio) -> void:
	for c in crews:
		c.visible = false
	for wet in [true, false]:
		for isle in isles:
			isle.set_wet(wet, Vector3.ZERO, false)
			isle._fish_job.wait = 0.0
			isle._tumble_job.wait = 0.0
		await studio.wait(0.3 if wet else 1.7)
		for isle in isles:
			isle.ripple(Look.PAD[0], 1.0)
			if isle.index == 1:
				isle.ripple(Vector3(0.1, 0, 0.1), 1.0)
		await studio.wait(0.22)
		for isle in isles:
			frame(isle.position + Vector3(0, -0.35, 0), 2.9)
			await studio.snap("island_life_%s_%s" % [Island.NAMES[isle.index], "wet" if wet else "dry"])
	frame(Vector3(0, Look.CAM_SHIFT, 0), 1.0)
	for c in crews:
		c.visible = true


## Draw calls, triangles and frame time for the three islands alone. Metal gives no
## GPU timer here, so a run of frames is timed and compared with an empty table.
func cost(studio) -> void:
	for c in crews:
		c.visible = false
	var rid: RID = studio.view.get_viewport_rid()
	for mode in ["empty", "rest", "low", "change"]:
		for isle in isles:
			isle.visible = mode != "empty"
			isle.set_low(mode == "low")
			isle.set_wet(isle.index != 1, Vector3.ZERO, false)
		await studio.wait(0.4)
		# A covered window stops drawing, so draw by force and wait for the last image.
		for i in 10:
			RenderingServer.force_draw(false, 0.016)
		studio.view.get_texture().get_image()
		var began := Time.get_ticks_usec()
		for i in 90:
			if mode == "change":
				for isle in isles:
					if i % 30 == 0:
						isle.set_wet(not isle.is_wet, Vector3.ZERO, true)
					isle._process(0.016)
			RenderingServer.force_draw(false, 0.016)
		studio.view.get_texture().get_image()
		var line := "cost %s: %.2f ms a frame" % [mode, (Time.get_ticks_usec() - began) / 90000.0]
		for kind in [RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW]:
			line += " | %s draws %d, tris %d" % ["main" if kind == 0 else "shadow",
				RenderingServer.viewport_get_render_info(rid, kind, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME),
				RenderingServer.viewport_get_render_info(rid, kind, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)]
		print(line)
	for isle in isles:
		isle.set_low(false)
	for c in crews:
		c.visible = true


## Still (a plain fade, caught halfway), low, calm, and every holder colour at full frame.
func modes(studio) -> void:
	for c in crews:
		c.visible = false
	for isle in isles:
		isle.set_wet(false, Vector3.ZERO, false)
		isle.set_still(true)
	await studio.wait(0.3)
	for isle in isles:
		isle.set_wet(true, Vector3.ZERO, true)
		isle.set_process(false)
		isle._process(0.1)
	await studio.wait(0.1)
	await studio.snap("island_still_mid")
	for isle in isles:
		isle.set_process(true)
	await studio.wait(0.4)
	await studio.snap("island_still_end")
	for isle in isles:
		isle.set_still(false)
		isle.set_low(true)
	await studio.wait(0.3)
	await studio.snap("island_low")
	for isle in isles:
		isle.set_low(false)
		isle.set_calm(1.0)
		isle.set_wet(isle.index != 1, Vector3.ZERO, false)
	for turn in 3:
		for isle in isles:
			isle.set_holder([0, 1, -1][(isle.index + turn) % 3], true)
		await studio.wait(0.7)
		await studio.snap("island_holder_%d" % turn)
	for isle in isles:
		isle.set_calm(0.0)
	for c in crews:
		c.visible = true
