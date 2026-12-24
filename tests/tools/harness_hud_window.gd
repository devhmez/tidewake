extends SceneTree
## The interface in a real window at several shapes: letterboxing, hit areas, cost.
##   Godot --path . --quit-after 4000 --script tests/tools/harness_hud_window.gd
const States = preload("res://tests/tools/harness_hud_states.gd")
const SHAPES := [Vector2i(1152, 720), Vector2i(1440, 900), Vector2i(1280, 720)]
var hits := []


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var host := Node3D.new()
	root.add_child(host)
	host.add_child(load("res://view/lighting.gd").new())
	var cam: Camera3D = load("res://tests/tools/studio.gd").game_camera()
	root.add_child(cam)
	cam.current = true
	var hud = load("res://view/hud/hud.gd").new()
	root.add_child(hud)
	hud.setup(cam)
	hud.island_pressed.connect(func(i): hits.append("island %d" % i))
	hud.card_pressed.connect(func(j): hits.append("card %d" % j))
	hud.commit_pressed.connect(func(): hits.append("commit"))
	var s := States.full()
	States.stage(host, s)
	hud.show_state(States.view(s, {"selected": 0, "p": States.after(s, 0, 0), "target": 0}))
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	Engine.max_fps = 0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	for shape in SHAPES:
		root.size = shape
		await create_timer(0.5).timeout
		var fit := root.get_final_transform()
		hits.clear()
		for c in [hud.buttons[1], hud.card_buttons[2], hud.commit_button]:
			for down in [true, false]:
				var m := InputEventMouseMotion.new()
				m.position = fit * c.get_global_rect().get_center()
				root.push_input(m)
				var e := InputEventMouseButton.new()
				e.button_index = MOUSE_BUTTON_LEFT
				e.position = m.position
				e.pressed = down
				root.push_input(e)
				await process_frame
		var costs := []
		for on in [true, false]:
			hud.visible = on
			for m in hud._marks:
				m.visible = on
			await create_timer(0.25).timeout
			var gpu := 0.0
			var cpu := 0.0
			for k in 60:
				await process_frame
				gpu += RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid())
				cpu += RenderingServer.viewport_get_measured_render_time_cpu(root.get_viewport_rid())
			costs.append([RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), gpu / 60.0, cpu / 60.0])
		hud.visible = true
		for m in hud._marks:
			m.visible = true
		print("%s scale %.2f  hits %s  draws %d with, %d without  gpu %.2f / %.2f ms  cpu %.2f / %.2f ms" % [shape, fit.get_scale().x, hits,
			costs[0][0], costs[1][0], costs[0][1], costs[1][1], costs[0][2], costs[1][2]])
		await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://_shots/hud"))
		img.save_png(ProjectSettings.globalize_path("res://_shots/hud/window_%dx%d.png" % [shape.x, shape.y]))
	quit()
