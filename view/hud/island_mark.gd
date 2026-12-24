extends Node3D
## The legal-target bezel around an island, and a small one around the slot a card will use.
## It lies in the scene so miniatures stand in front of it instead of being drawn over.
const Look = preload("res://view/look.gd")
const RING = preload("res://shaders/ui_ring.gdshader")

var _outer: MeshInstance3D
var _slots: Array[MeshInstance3D] = []


func _init(i: int) -> void:
	position.x = Look.ISLAND_X[i]
	_outer = _ring(Vector2(2.38, 3.08), 0.19, 72.0)
	_outer.position.y = 0.05
	for p in 2:
		var m := _ring(Vector2.ONE * Look.PAD_RADIUS, 0.13, 36.0)
		m.position = Look.PAD[p] + Vector3(0, 0.05, 0)
		_slots.append(m)


func _ring(r: Vector2, half: float, ticks: float) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for k in 129:
		var a := TAU * k / 128.0
		var out := Vector3(sin(a), 0, cos(a))
		var normal := Vector3(out.x / r.x, 0, out.z / r.y).normalized()
		var at := Vector3(out.x * r.x, 0, out.z * r.y)
		for v in 2:
			st.set_uv(Vector2(k / 128.0, v))
			st.add_vertex(at + normal * half * (v * 2.0 - 1.0))
	var m := MeshInstance3D.new()
	m.mesh = st.commit()
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mat := ShaderMaterial.new()
	mat.shader = RING
	mat.set_shader_parameter("ticks", ticks)
	m.material_override = mat
	m.visible = false
	add_child(m)
	return m


func set_still(on: bool) -> void:
	for m in [_outer] + _slots:
		m.material_override.set_shader_parameter("motion", 0.0 if on else 1.0)


## `slot_side` is the seat whose pad the card touches, or -1 for the whole island only.
func refresh(legal: bool, hot: bool, slot_side: int) -> void:
	_aim(_outer, 0.0 if not legal else (1.0 if hot else 0.8), 1.0 if hot else 0.0)
	for p in 2:
		_aim(_slots[p], (1.0 if hot else 0.62) if legal and slot_side == p else 0.0, 0.8 if hot else 0.0)


func _aim(m: MeshInstance3D, strength: float, hot: float) -> void:
	var mat: ShaderMaterial = m.material_override
	var now = mat.get_shader_parameter("strength")
	var from: float = 0.0 if now == null else now
	mat.set_shader_parameter("hot", hot)
	if is_equal_approx(from, strength) and m.visible == (strength > 0.0):
		return
	if strength > 0.0:
		m.visible = true
	if not is_inside_tree():
		mat.set_shader_parameter("strength", strength)
		m.visible = strength > 0.0
		return
	var t := preload("res://view/hud/kit.gd").tween(m)
	t.tween_method(func(v): mat.set_shader_parameter("strength", v), from, strength, 0.16)
	t.tween_callback(func(): m.visible = strength > 0.0)
