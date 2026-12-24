extends Node3D
## Creature check: every available crew at game framing, then a close look.
const Look = preload("res://view/look.gd")
const Crew = preload("res://view/crew.gd")

func shoot(studio) -> void:
	add_child(load("res://view/lighting.gd").new())
	var cam: Camera3D = studio.game_camera()
	add_child(cam)
	var ids := []
	for id in ["ray", "ram", "turtle", "fox", "owl", "beetle"]:
		if ResourceLoader.exists("res://assets/models/%s.glb" % id):
			ids.append(id)
	for i in 3:
		var disc := MeshInstance3D.new()
		var c := CylinderMesh.new()
		c.top_radius = 2.3; c.bottom_radius = 1.9; c.height = 0.8; c.radial_segments = 48
		var m := StandardMaterial3D.new()
		m.albedo_color = Look.WATER if i == 2 else Look.SAND
		m.albedo_color = m.albedo_color.darkened(0.25)
		m.roughness = 0.8
		disc.mesh = c; disc.material_override = m; disc.scale.z = 1.28
		disc.position = Vector3(Look.ISLAND_X[i], -0.26, 0)
		add_child(disc)
		for p in 2:
			var crew = Crew.new()
			add_child(crew)
			crew.setup(ids[(i * 2 + p) % ids.size()], p, Vector3(Look.ISLAND_X[i], 0, 0) + Look.PAD[p])
			crew.fx("glow_level", float(i + 1))
	await studio.wait(0.5)
	await studio.snap("crew_board")
	cam.fov *= 0.33
	cam.position += Vector3(Look.ISLAND_X[0], 1.0, 0)
	await studio.wait(0.2)
	await studio.snap("crew_close")
