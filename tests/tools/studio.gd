extends SceneTree
## Renders a harness scene off to the side and saves PNGs.
##   Godot --path . --resolution 64x64 --script tests/tools/studio.gd -- res://path/harness.gd
## The harness extends Node3D and implements `func shoot(studio)`; inside it call
## `await studio.snap("name")` and `await studio.wait(seconds)`. Files land in _shots/.
var view: SubViewport


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var a := OS.get_cmdline_user_args()
	view = SubViewport.new()
	view.size = Vector2i(1440, 900)
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	view.msaa_3d = Viewport.MSAA_4X
	view.own_world_3d = true
	root.add_child(view)
	var h: Node = load(a[0]).new()
	view.add_child(h)
	await wait(0.3)
	await h.shoot(self)
	quit()


func wait(seconds: float) -> void:
	await create_timer(seconds).timeout


func snap(shot: String) -> void:
	await RenderingServer.frame_post_draw
	var path := ProjectSettings.globalize_path("res://_shots/%s.png" % shot)
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	view.get_texture().get_image().save_png(path)
	print("saved ", path)


## The game's main camera, for harnesses that want the exact framing.
static func game_camera() -> Camera3D:
	var Look = load("res://view/look.gd")
	var c := Camera3D.new()
	c.keep_aspect = Camera3D.KEEP_WIDTH
	c.fov = rad_to_deg(2.0 * atan(Look.CAM_WIDTH * 0.5 / Look.CAM_DISTANCE))
	c.near = 5.0
	c.far = 120.0
	c.rotation_degrees.x = -Look.CAM_PITCH
	c.position = c.basis.z * Look.CAM_DISTANCE + c.basis.y * Look.CAM_SHIFT
	return c
