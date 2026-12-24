extends SceneTree
## Frame cost with the heaviest legal board: six crew, six spires, a clash.
##   Godot --path . --resolution 1440x900 --script tests/tools/bench.gd
## Vsync is off, so the numbers show headroom rather than the display's cap.
const D = preload("res://game/duel.gd")
var t


func _initialize() -> void:
	_run.call_deferred()


func board() -> Dictionary:
	var s: Dictionary = t.s
	var a := ["ray", "turtle", "owl"]
	var b := ["ram", "beetle", "fox"]
	for i in 3:
		s.units[0][i] = D.crew(a[i])
		s.units[1][i] = D.crew(b[i])
		s.sites[0][i] = true
		s.sites[1][i] = true
	return s


func measure(label: String, seconds: float) -> void:
	var vp := root.get_viewport_rid()
	var ms: Array[float] = []
	var gpu := 0.0
	var cpu := 0.0
	var last := Time.get_ticks_usec()
	var from := last
	var stop := last + int(seconds * 1e6)
	var slow := []
	while Time.get_ticks_usec() < stop:
		await process_frame
		var now := Time.get_ticks_usec()
		ms.append((now - last) / 1000.0)
		if ms[-1] > 25.0:
			slow.append("%.0f ms at %.2f s" % [ms[-1], (now - from) / 1e6])
		last = now
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(vp)
		cpu += RenderingServer.viewport_get_measured_render_time_cpu(vp) + RenderingServer.get_frame_setup_time_cpu()
	ms.sort()
	var n := ms.size()
	var mean := 0.0
	for x in ms:
		mean += x
	print("%-34s %6.1f fps  mean %5.2f ms  p95 %5.2f  p99 %5.2f  worst %6.2f  gpu %5.2f  cpu %5.2f  draws %d  tris %dk" % [
		label, 1000.0 * n / mean, mean / n, ms[int(n * 0.95)], ms[int(n * 0.99)], ms[-1], gpu / n, cpu / n,
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000])
	if not slow.is_empty():
		print("    slow frames: ", ", ".join(slow))


func _run() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
	t = load("res://table.tscn").instantiate()
	t.persist = false
	t.skip_title = true
	root.add_child(t)
	while t.busy:
		await process_frame
	for low in [false, true]:
		t._on_menu("quality", low)
		await t.new_duel(4)
		t.stage.reset(board())
		await create_timer(1.5).timeout
		var tag: String = "low" if low else "high"
		await measure("%s, full board idle" % tag, 5.0)
		t.s.side = 2
		var run := func(): await t.stage.present(t.duel.clash(), t.s)
		run.call()
		await measure("%s, clash on three islands" % tag, 5.0)
	print("window %s  3D scale %.2f  video memory %d MB" % [str(root.size), root.scaling_3d_scale,
		Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576])
	quit()
