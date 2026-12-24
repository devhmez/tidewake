extends Control
## The rival's live face in a brass porthole beside the score. It is the same
## character who sits across the table, seen by a second small camera that he keeps
## framed himself.
const Look = preload("res://view/look.gd")
const PORT = preload("res://shaders/ui_port.gdshader")
const WIDE := 80.0

var keeper
var low := false
var still := false
var _view: SubViewport
var _cam: Camera3D
var _glass := ColorRect.new()
var _glow := 0.0
var _glow_to := 0.0
var _beat := 0
signal pressed


func _init() -> void:
	size = Vector2(WIDE, WIDE)
	mouse_filter = Control.MOUSE_FILTER_STOP
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	_glass.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_glass.size = size
	_glass.material = ShaderMaterial.new()
	_glass.material.shader = PORT
	_glass.material.set_shader_parameter("ring", Look.CORAL)
	add_child(_glass)


func watch(p_keeper) -> void:
	keeper = p_keeper
	if DisplayServer.get_name() == "headless":
		return
	_cam = Camera3D.new()
	_view = SubViewport.new()
	_view.size = Vector2i(224, 224)
	_view.msaa_3d = Viewport.MSAA_2X
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_view.positional_shadow_atlas_size = 0
	add_child(_view)
	_view.add_child(_cam)
	_cam.environment = keeper.portrait_environment()
	keeper.frame_portrait(_cam)
	_glass.material.set_shader_parameter("scene", _view.get_texture())


## Lights the ring while the rival is thinking or talking.
func attend(on: bool) -> void:
	_glow_to = 1.0 if on else 0.0


func _process(delta: float) -> void:
	_glow = move_toward(_glow, _glow_to, delta * 5.0)
	_glass.material.set_shader_parameter("lit", _glow)
	if _view == null or keeper == null or not is_visible_in_tree():
		return
	_beat += 1
	if _beat % (4 if low or still else 2) != 0:
		return
	_view.render_target_update_mode = SubViewport.UPDATE_ONCE


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		pressed.emit()
