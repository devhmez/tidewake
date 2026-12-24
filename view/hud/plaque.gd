extends Control
## An engraved plate drawn by one shader. Pick a skin, then size it like any control.
const Look = preload("res://view/look.gd")
const PLATE = preload("res://shaders/ui_plate.gdshader")
const PAPER = preload("res://shaders/ui_paper.gdshader")
const PAD := 18.0

var mat := ShaderMaterial.new()


func _init(skin := "enamel") -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	material = mat
	resized.connect(queue_redraw)
	wear(skin)


func wear(skin: String) -> void:
	mat.shader = PAPER if skin == "paper" else PLATE
	mat.set_shader_parameter("pad", PAD)
	match skin:
		"enamel":
			_paint(Color("1b3156"), Color("0d1a33"), Look.BRASS, 1.4, 0.45, 0.05)
		"deep":
			_paint(Color("13233f"), Color("091227"), Look.BRASS, 1.4, 0.5, 0.05)
		"quiet":
			_paint(Color(0.05, 0.09, 0.18, 0.72), Color(0.03, 0.06, 0.13, 0.72), Color(0.79, 0.59, 0.29, 0.0), 0.0, 0.0, 0.0)
		"gilt":
			_paint(Color("f6dca0"), Color("c38d3d"), Color("7a5220"), 1.2, 0.5, 0.07)
		"socket":
			_paint(Color("0a1428"), Color("13213d"), Color("6d5633"), 1.2, 0.0, 0.0)
		"chip":
			_paint(Color("d9c69c"), Color("cdb584"), Color("8b6a35"), 1.0, 0.0, 0.0)
		"parch":
			_paint(Color("efe2c3"), Color("dcc697"), Color("9a7237"), 1.2, 0.18, 0.02)
		"navy_on_paper":
			_paint(Color("223a63"), Color("132242"), Color("b48540"), 1.2, 0.22, 0.05)


func _paint(top: Color, bottom: Color, edge: Color, width: float, shadow: float, grain: float) -> void:
	for pair in [["fill_top", top], ["fill_bottom", bottom], ["edge_color", edge], ["edge", width],
			["shadow", shadow], ["grain", grain]]:
		mat.set_shader_parameter(pair[0], pair[1])


func put(key: String, value) -> void:
	mat.set_shader_parameter(key, value)


func get_put(key: String) -> float:
	var v = mat.get_shader_parameter(key)
	return 0.0 if v == null else v


func _draw() -> void:
	mat.set_shader_parameter("size", size)
	draw_rect(Rect2(Vector2(-PAD, -PAD), size + Vector2(PAD, PAD) * 2.0), Color.WHITE)
