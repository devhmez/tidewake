extends Control
## Nameplate over one island: name, weather, what it pays, and who holds it if both commit now.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const D = preload("res://game/duel.gd")
const Cards = preload("res://game/cards.gd")
const Plaque = preload("res://view/hud/plaque.gd")
const Row = preload("res://view/hud/row.gd")
const SIZE := Vector2(392, 40)

var island := 0
var summary := ""
var plate := Plaque.new("enamel")
var row := Row.new(0.0)
var chip := Plaque.new("socket")
var call_row := Row.new()


func _init(i: int) -> void:
	island = i
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = SIZE
	add_child(plate)
	plate.size = SIZE
	plate.put("radius", 9.0)
	plate.put("inset", 2.6)
	add_child(row)
	row.position = Vector2(20, 0)
	add_child(chip)
	chip.put("scoop", 0.0)
	chip.put("radius", 6.0)
	add_child(call_row)


func refresh(s: Dictionary, p) -> void:
	var t: Dictionary = s if p == null else p
	var wet: bool = t.wet[island]
	var turned: bool = s.wet[island] != wet
	var tint := Kit.weather_tint(wet)
	var pay := D.reward(t, island)
	var list := [Row.title(Cards.NAMES[island], 26, Look.IVORY), Row.gap(14)]
	if turned:
		list += [Row.pic(Kit.weather_icon(not wet), 16, Look.MUTED), Row.gap(5), Row.pic("to", 10, Look.MUTED), Row.gap(5)]
	list += [Row.pic(Kit.weather_icon(wet), 18, tint), Row.gap(6), Row.num("WET" if wet else "DRY", 16, tint, 750), Row.gap(16)]
	list += [Row.pic("beacon" if pay == 2 else "light", 20, Look.GILT), Row.gap(6)]
	var gold := Look.GILT if pay == 2 else Look.PARCH
	var heavy := 750 if pay == 2 else 600
	# While the weather change is shown there is less room, so the word gives way first.
	list.append(Row.num(str(pay) if turned else "%d light" % pay, 16, gold, heavy))
	row.set_items(list)

	var was: int = D.forecast(s)[island]
	var holds: int = D.forecast(t)[island]
	var who: String = ["Nobody", "You", "Rival"][holds + 1]
	call_row.set_items([Row.pic("flag" if holds >= 0 else "none", 15, Kit.team(holds)), Row.gap(7),
		Row.num(who, 15, Kit.team(holds) if holds >= 0 else Look.MUTED, 700)])
	var w := call_row.width + 22.0
	chip.size = Vector2(roundf(w), 26)
	chip.position = Vector2(SIZE.x - chip.size.x - 13.0, 7)
	chip.put("glow", 0.6 if holds != was else 0.0)
	row.size = Vector2(chip.position.x - row.position.x - 8.0, SIZE.y)
	call_row.position = chip.position
	call_row.size = chip.size
	plate.put("glow", 0.5 if turned else 0.0)
	summary = "%s %s %d light, %s" % [Cards.NAMES[island], "wet" if wet else "dry", pay, who]
