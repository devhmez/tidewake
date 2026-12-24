extends Control
## Name, strike, health and guard for one crew slot. Empty slots only whisper.
## Preview values read "2 > 3" with an arrow, so colour is never the only cue.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const D = preload("res://game/duel.gd")
const Plaque = preload("res://view/hud/plaque.gd")
const Row = preload("res://view/hud/row.gd")
const HIGH := 38.0

var side := 0
var island := 0
## Plain summary for tests, tooltips and screen readers.
var summary := ""
var empty := true
var plate := Plaque.new("deep")
var row := Row.new()


func _init(p: int, i: int) -> void:
	side = p
	island = i
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(120, HIGH)
	add_child(plate)
	add_child(row)
	plate.put("radius", 7.0)


## `from` is where the previewed crew stands now, so a creature is compared with itself.
func refresh(s: Dictionary, p, from := island) -> void:
	var now: Dictionary = s.units[side][from]
	var next: Dictionary = now if p == null else p.units[side][island]
	var spire: bool = (s if p == null else p).sites[side][island]
	empty = now.is_empty() and next.is_empty()
	if empty:
		_show_empty(spire)
		return
	var tint := Kit.team(side)
	var u: Dictionary = next if not next.is_empty() else now
	var d: Dictionary = Kit.face(u.id)
	var list := [Row.pic("flag", 15, tint), Row.gap(8), Row.title(d.name, 22, Look.IVORY)]
	summary = d.name
	var changed := false
	if next.is_empty():
		# The previewed play would remove this crew.
		list += [Row.gap(12), Row.pic("health", 17, Kit.LOSS), Row.gap(5), Row.num(str(now.hp), 18, Look.MUTED),
			Row.gap(4), Row.pic("to", 10, Look.MUTED), Row.gap(4), Row.num("0", 18, Kit.LOSS, 800),
			Row.gap(8), Row.pic("ko", 17, Kit.LOSS), Row.gap(5), Row.num("Falls", 15, Kit.LOSS, 700)]
		summary += " falls"
		changed = true
	else:
		var same: bool = not now.is_empty() and now.id == next.id
		var hit := D.strike(s if p == null else p, side, island)
		var was_hit := D.strike(s, side, from) if same else hit
		list.append(Row.gap(12))
		if u.shaped:
			list += [Row.pic("rest", 18, Kit.STEEL), Row.gap(6), Row.num("Resting", 15, Kit.STEEL, 700)]
			summary += " resting, strike 0"
			changed = changed or (same and not now.shaped)
		else:
			list += _value("strike", 18, Look.GILT, was_hit, hit)
			summary += " strike %d" % hit
		list.append(Row.gap(12))
		var was_hp: int = now.hp if same else next.hp
		list += _value("health", 17, Color("ff8f82"), was_hp, next.hp)
		summary += " health %d" % next.hp
		var guard := D.armor(s if p == null else p, side, island)
		var was_guard := D.armor(s, side, from) if same else guard
		if guard > 0 or was_guard > 0:
			list.append(Row.gap(12))
			list += _value("guard", 18, Kit.STEEL, was_guard, guard)
			summary += " guard %d" % guard
		changed = changed or not same or from != island or was_hit != hit or was_hp != next.hp or was_guard != guard
	plate.visible = true
	plate.wear("deep")
	plate.put("scoop", 1.0)
	plate.put("radius", 7.0)
	plate.put("glow", 0.55 if p != null and changed else 0.0)
	plate.put("pips", float(d.hp))
	plate.put("pips_on", float(next.get("hp", 0)))
	plate.put("pip_color", tint)
	row.set_items(list)
	row.modulate.a = 1.0
	_resize(row.width + 34.0, -3.0)


func _show_empty(spire: bool) -> void:
	summary = "Spire waiting" if spire else "Open"
	var tint := Color(Look.IVORY, 0.62)
	var list := []
	if spire:
		list = [Row.pic("spire", 15, Kit.team(side)), Row.gap(7)]
	list.append(Row.num("Spire only" if spire else ("Your side" if side == 0 else "Rival side"), 14, tint, 550))
	row.set_items(list)
	plate.wear("quiet")
	plate.put("scoop", 0.0)
	plate.put("radius", 12.0)
	plate.put("pips", 0.0)
	plate.put("glow", 0.0)
	_resize(row.width + 24.0, 0.0)


func _resize(w: float, lift: float) -> void:
	var centre := position.x + size.x * 0.5
	size = Vector2(roundf(w), HIGH if not empty else 26.0)
	position.x = roundf(centre - size.x * 0.5)
	plate.size = size
	row.size = size
	row.position.y = lift


## `icon 2 > 3 up` when the preview differs, otherwise just `icon 2`.
static func _value(id: String, px: float, tint: Color, was: int, now: int) -> Array:
	var list := [Row.pic(id, px, tint), Row.gap(5)]
	if was == now:
		list.append(Row.num(str(now), 19, Look.IVORY, 750))
		return list
	var up := now > was
	var mark := Kit.GAIN if up else Kit.LOSS
	list += [Row.num(str(was), 17, Look.MUTED, 600), Row.gap(4), Row.pic("to", 10, Look.MUTED), Row.gap(4),
		Row.num(str(now), 20, mark, 800), Row.gap(3), Row.pic("up" if up else "down", 15, mark)]
	return list
