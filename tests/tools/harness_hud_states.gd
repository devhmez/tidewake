extends RefCounted
## Realistic interface states, built with the real rules, shared by the HUD harnesses.
const D = preload("res://game/duel.gd")
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const Crew = preload("res://view/crew.gd")
const LOG := [
	"R1|You|Cloudburst on Crown|Stormray +1 strike, Ember Ram -1 strike",
	"R1|You|Signal Spire on Shoal|Stormray +1 strike",
	"R1|Rival|Mist Owl on Crown",
	"R1|Rival|Dune Fox on Haven",
	"R1|Rival|Shape on Haven|Haven turned dry. Stormray -1 strike, Ember Ram +1 strike",
	"R1|Clash|Shoal: both crews hold. Crown: rival +2. Haven: rival +1",
	"R2|Rival|Starfall on Shoal|Stormray took 2 and fell",
	"R2|You|Reef Shell on Shoal",
	"R2|You|Crosswind on Shoal|Reef Shell moved to Crown, Mist Owl moved to Shoal",
	"R2|Clash|Shoal: nobody. Crown: you +1. Haven: rival +2",
	"R3|You|Kelp Wrap on Crown|Reef Shell healed 3",
	"R3|You|Kiln Beetle on Haven|Guard is up on dry ground",
	"R3|Rival|Sunbreak on Crown|Reef Shell lost its guard, Kiln Beetle keeps its guard, Ember Ram +1 strike",
	"R3|Clash|Shoal: you +2. Crown: nobody. Haven: you +1",
]


static func view(s: Dictionary, extra := {}) -> Dictionary:
	var v := {"s": s, "p": null, "selected": -1, "target": -1, "busy": false, "phase": "you",
		"message": "Choose a card, or commit when you are ready.", "detail": "Crown holds the lighthouse and pays 2 light this round.",
		"log": LOG, "settings": {"still": false, "low": false, "music": 0.6, "sfx": 0.8, "level": "keeper", "pack": "keeper",
			"rival_pack": "keeper", "practiced": false}}
	v.merge(extra, true)
	return v


static func after(s: Dictionary, slot: int, i: int) -> Dictionary:
	var t := s.duplicate(true)
	D.play(t, 0, slot, i)
	return t


static func opening() -> Dictionary:
	return D.start(7)


## Every crew slot taken, all spires up, wounds, one crew resting, guard on both sides.
static func full() -> Dictionary:
	var s := D.start(7)
	s.round = 6
	s.side = 1
	s.wet = [true, false, true]
	s.light = [5, 6]
	s.units[0] = [D.crew("ray"), D.crew("beetle"), D.crew("turtle")]
	s.units[1] = [D.crew("ram"), D.crew("fox"), D.crew("owl")]
	s.sites = [[true, true, true], [true, true, true]]
	s.units[0][0].hp = 2
	s.units[0][1].hp = 5
	s.units[1][0].hp = 1
	s.side = 0
	s.energy[0] = 2
	s.hands[0] = ["bolt", "mend", "swap", "turtle"]
	return s


## The widest text the plates ever hold: long names, a guard change and a strike change at once.
static func widest() -> Dictionary:
	var s := D.start(7)
	s.wet = [false, false, false]
	s.units[0] = [D.crew("beetle"), D.crew("beetle"), D.crew("beetle")]
	s.units[1] = [D.crew("beetle"), D.crew("beetle"), D.crew("beetle")]
	s.sites = [[true, true, true], [true, true, true]]
	s.hands[0] = ["rain", "heat", "spire", "beetle"]
	return s


static func resting() -> Dictionary:
	var s := D.start(7)
	D.play(s, 0, D.SHAPE, 0)
	return s


## Night light, dark blue ground, three plain discs and whatever crew models exist.
static func stage(host: Node3D, s: Dictionary) -> void:
	for old in host.get_children():
		if old.has_meta("prop"):
			host.remove_child(old)
			old.queue_free()
	for i in 3:
		var disc := MeshInstance3D.new()
		var c := CylinderMesh.new()
		c.top_radius = 2.25
		c.bottom_radius = 1.7
		c.height = 0.9
		var m := StandardMaterial3D.new()
		m.albedo_color = (Look.WATER if s.wet[i] else Look.SAND).darkened(0.3)
		m.roughness = 0.8
		disc.mesh = c
		disc.material_override = m
		disc.scale.z = 1.31
		disc.position = Vector3(Look.ISLAND_X[i], -0.45, 0)
		disc.set_meta("prop", true)
		host.add_child(disc)
		for p in 2:
			if s.units[p][i].is_empty():
				continue
			var at: Vector3 = Vector3(Look.ISLAND_X[i], 0, 0) + Look.PAD[p]
			var id: String = s.units[p][i].id
			var n: Node3D
			if ResourceLoader.exists("res://assets/models/%s.glb" % id):
				n = Crew.new()
				host.add_child(n)
				n.setup(id, p, at)
			else:
				n = MeshInstance3D.new()
				n.mesh = CapsuleMesh.new()
				n.mesh.radius = 0.6
				n.mesh.height = 1.6
				at.y += 0.8
				host.add_child(n)
			n.position = at
			n.set_meta("prop", true)


## Every visible line of text must fit its own box and stay on the screen. Returns the failures.
static func misfits(hud: Node) -> Array:
	var bad := []
	_walk(hud, bad, hud)
	return bad


static func _walk(n: Node, bad: Array, hud: Node) -> void:
	for c in n.get_children():
		if c is Control and not c.visible:
			continue
		if c is Label and c.text != "":
			var where := "%s '%s'" % [c.get_parent().get_script().resource_path.get_file() if c.get_parent().get_script() else "", c.text.left(34)]
			var st: LabelSettings = c.label_settings
			if st.font_size < 14:
				bad.append("small text " + where)
			if c.autowrap_mode != TextServer.AUTOWRAP_OFF:
				var need := Kit.tall(st.font, c.text, c.size.x, st.font_size)
				if need > c.size.y + 1.0 or c.get_visible_line_count() < c.get_line_count():
					bad.append("tall %s needs %d has %d" % [where, need, c.size.y])
			elif st.font.get_string_size(c.text, HORIZONTAL_ALIGNMENT_LEFT, -1, st.font_size).x > c.size.x + 1.0:
				bad.append("wide " + where)
			_on_screen(c, Rect2(Vector2.ZERO, c.size), where, bad)
		elif c.has_method("plain") and c.items.size() > 0:
			var where := "row '%s'" % c.plain()
			if c.width > c.size.x + 1.0:
				bad.append("wide %s needs %d has %d" % [where, c.width, c.size.x])
			for it in c.items:
				if it.has("text") and it.px < 14:
					bad.append("small text " + where)
			_on_screen(c, Rect2((c.size.x - c.width) * c.align, 0, c.width, c.size.y), where, bad)
		_walk(c, bad, hud)


static func _on_screen(c: Control, r: Rect2, where: String, bad: Array) -> void:
	var up := c.get_parent()
	while up:
		if up is ScrollContainer:
			return
		up = up.get_parent()
	var g: Rect2 = c.get_global_transform() * r
	if not Rect2(-1, -1, 1442, 902).encloses(g):
		bad.append("off screen %s %s" % [where, g])


## Text plates that must not sit on top of one another.
static func overlaps(hud) -> Array:
	var boxes := []
	for i in 3:
		boxes.append(["header %d" % i, hud.headers[i]])
		for p in 2:
			boxes.append(["plate %d/%d" % [p, i], hud.plates[p][i]])
		if hud.shapes[i].visible:
			boxes.append(["shape %d" % i, hud.shapes[i]])
	for j in 4:
		if hud.card_buttons[j].visible:
			boxes.append(["card %d" % j, hud.card_buttons[j]])
	boxes += [["status", hud.status], ["command", hud.command], ["score", hud.score]]
	for k in hud.menu_buttons:
		boxes.append([k, hud.menu_buttons[k]])
	var bad := []
	for a in boxes.size():
		for b in range(a + 1, boxes.size()):
			if boxes[a][1].get_global_rect().intersects(boxes[b][1].get_global_rect()):
				bad.append("%s over %s" % [boxes[a][0], boxes[b][0]])
	return bad
