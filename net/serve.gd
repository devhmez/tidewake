extends SceneTree
## A server on its own, without a window:
##   Godot --headless --path . --script net/serve.gd -- [port] [address]
var server


func _initialize() -> void:
	Engine.max_fps = 60
	var a := OS.get_cmdline_user_args()
	server = load("res://net/server.gd").new()
	root.add_child(server)
	if server.start(int(a[0]) if a.size() > 0 else 8787, a[1] if a.size() > 1 else "*") != OK:
		quit(1)
		return
	# From here on the only thing that can raise an engine message is what strangers
	# send. Printing those would let anyone fill the log.
	Engine.print_error_messages = false
