extends Node3D
## The table set at game framing, then close-ups. Uses the real islands and crew
## when they exist, placeholder discs otherwise.
## Pass names after the harness path to shoot only some: board bare lamp right ...
## Extra: `motion` (timed moves as contact sheets), `modes` (still, calm, low), `perf`.
## `discs` forces placeholders.
const Look = preload("res://view/look.gd")

var cam: Camera3D
var home: Transform3D
var home_fov := 0.0
var beacon
var lighting
var spires := []


func shoot(studio) -> void:
	var args := OS.get_cmdline_user_args()
	var want := args.slice(1)
	var plain := want.has("discs")
	want.erase("discs")
	lighting = load("res://view/lighting.gd").new()
	add_child(lighting)
	cam = studio.game_camera()
	add_child(cam)
	home = cam.transform
	home_fov = cam.fov
	var table = load("res://view/table_set.gd").new()
	add_child(table)
	await studio.wait(0.4)
	if want.is_empty() or want.has("bare"):
		await studio.snap("set_bare")
	if plain or not ResourceLoader.exists("res://view/island.gd"):
		_discs()
	else:
		_living()
	if ResourceLoader.exists("res://view/beacon.gd"):
		beacon = load("res://view/beacon.gd").new()
		add_child(beacon)
		beacon.position = Vector3(Look.ISLAND_X[1], 0, 0) + Look.BEACON
		beacon.rise(false)
		for side in 2:
			var spire = load("res://view/spire.gd").new()
			add_child(spire)
			spire.position = Vector3(Look.ISLAND_X[0], 0, 0) + Look.SPIRE[side]
			spire.setup(side)
			spire.place(false)
			spires.append(spire)
	await studio.wait(0.4)
	var views := {
		"board": [],
		"lamp": [Vector3(-8.7, -0.4, -4.6), 0.30],
		"left": [Vector3(-8.0, -1.4, -0.6), 0.34],
		"right": [Vector3(8.6, -1.2, -5.0), 0.32],
		"lens": [Vector3(8.0, -1.4, 0.6), 0.32],
		"beacon": [Vector3(-1.55, 0.7, 0.0), 0.16],
		"cap": [Vector3(-1.55, 1.3, -0.05), 0.05],
		"spires": [Vector3(-5.22, 0.75, 0.0), 0.29],
		"mint": [Vector3(-3.84, 0.7, 1.45), 0.14],
		"coral": [Vector3(-6.60, 0.7, -1.45), 0.14],
	}
	for view in views:
		if not want.is_empty() and not want.has(view):
			continue
		_look(views[view])
		await studio.wait(0.25)
		await studio.snap("set_" + view)
	if want.has("motion"):
		await _motion(studio)
	if want.has("modes"):
		_look([Vector3(-8.7, -0.4, -4.6), 0.30])
		table.set_still(true)
		await studio.wait(0.3)
		await studio.snap("set_still")
		table.set_still(false)
		table.set_calm(1.0)
		await studio.wait(0.8)
		await studio.snap("set_calm")
		table.set_calm(0.0)
		_look([])
		table.set_low(true)
		lighting.set_quality(false)
		await studio.wait(0.3)
		await studio.snap("set_low")
		table.set_low(false)
		lighting.set_quality(true)
	if want.has("perf"):
		await _perf(studio, table)


## Contact sheets of the timed moves: beacon up and down, both spires set down, pulse.
func _motion(studio) -> void:
	_look([Vector3(-1.55, 0.75, 0.0), 0.16])
	await _strip(studio, "motion_rise", func(): beacon.sink(false); beacon.rise(true), [0.08, 0.2, 0.32, 0.44, 0.52, 0.62, 0.78, 1.1])
	await _strip(studio, "motion_sink", func(): beacon.sink(true), [0.05, 0.15, 0.25, 0.35, 0.42, 0.48, 0.55, 0.7])
	beacon.rise(false)
	for side in 2:
		_look([Vector3(Look.ISLAND_X[0], 0.75, 0) + Look.SPIRE[side], 0.16])
		var s = spires[side]
		await _strip(studio, "motion_place_%d" % side, func(): s.place(true), [0.06, 0.14, 0.2, 0.25, 0.32, 0.42, 0.55, 0.75])
		await _strip(studio, "motion_pulse_%d" % side, func(): s.pulse(), [0.0, 0.04, 0.08, 0.14, 0.2, 0.28, 0.36, 0.5])


func _strip(studio, title: String, act: Callable, times: Array) -> void:
	var sheet := Image.create(1440, 900, false, Image.FORMAT_RGBA8)
	await studio.wait(0.3)
	var start := Time.get_ticks_msec()
	act.call()
	for i in times.size():
		while Time.get_ticks_msec() - start < times[i] * 1000.0:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im: Image = studio.view.get_texture().get_image()
		im.convert(Image.FORMAT_RGBA8)
		sheet.blit_rect(im, Rect2i(540, 225, 360, 450), Vector2i(i % 4 * 360, int(i / 4.0) * 450))
	sheet.save_png(ProjectSettings.globalize_path("res://_shots/set_%s.png" % title))
	print("saved ", title)


## Uncapped frame time and draw counts: full quality, the game's low mode, and no set at all.
## Launch with --disable-vsync, otherwise this only reports the display rate.
func _perf(studio, table) -> void:
	_look([])
	var rid: RID = studio.view.get_viewport_rid()
	var spans := {"high": [], "low": [], "off": []}
	var info := {}
	for lap in 4:
		for mode in spans:
			table.visible = mode != "off"
			table.set_low(mode == "low")
			lighting.set_quality(mode != "low")
			await studio.wait(0.25)
			var last := Time.get_ticks_usec()
			for i in 90:
				await get_tree().process_frame
				var now := Time.get_ticks_usec()
				spans[mode].append((now - last) / 1000.0)
				last = now
			var sum := [0, 0]
			for kind in 2:
				sum[0] += RenderingServer.viewport_get_render_info(rid, kind, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)
				sum[1] += RenderingServer.viewport_get_render_info(rid, kind, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME)
			info[mode] = sum
	for mode in spans:
		spans[mode].sort()
		print("saved perf set %s: median %.2f ms, best tenth %.2f ms, %d draws, %d triangles, shadows included" % [mode, spans[mode][180], spans[mode][36], info[mode][0], info[mode][1]])
	table.visible = true
	table.set_low(false)
	lighting.set_quality(true)


func _look(v: Array) -> void:
	cam.transform = home
	cam.fov = home_fov
	if v.is_empty():
		return
	# Slide the camera in its own plane so the target sits mid-frame, then narrow the lens.
	var local: Vector3 = home.affine_inverse() * v[0]
	cam.position += home.basis.x * local.x + home.basis.y * local.y
	cam.fov = home_fov * v[1]


func _living() -> void:
	var cast := ["ram", "ray", "owl", "fox", "beetle", "turtle"]
	for i in 3:
		var isle = load("res://view/island.gd").new()
		add_child(isle)
		isle.position.x = Look.ISLAND_X[i]
		isle.setup(i)
		isle.set_wet(i == 2, Vector3.ZERO, false)
		for side in 2:
			var id: String = cast[i * 2 + 1 - side]
			if ResourceLoader.exists("res://assets/models/%s.glb" % id):
				var c = load("res://view/crew.gd").new()
				isle.add_child(c)
				c.setup(id, side, Look.PAD[side])


func _discs() -> void:
	for i in 3:
		var disc := MeshInstance3D.new()
		var c := CylinderMesh.new()
		c.top_radius = 2.25; c.bottom_radius = 1.7; c.height = 1.1; c.radial_segments = 64
		var m := StandardMaterial3D.new()
		m.albedo_color = (Look.WATER if i == 2 else Look.SAND).darkened(0.3)
		m.roughness = 0.8
		disc.mesh = c
		disc.material_override = m
		disc.scale.z = 1.31
		disc.position = Vector3(Look.ISLAND_X[i], -0.55, 0)
		add_child(disc)
