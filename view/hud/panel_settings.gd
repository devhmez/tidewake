extends "res://view/hud/sheet.gd"
## Motion, close-ups, quality and the two sound levels. Every change applies at once.
## Sends "motion" true for reduced motion, "shots" true for close-ups and "quality"
## true for the lighter picture.
const Segment = preload("res://view/hud/segment.gd")
const BrassSlider = preload("res://view/hud/slider.gd")

var motion: Segment
var shots: Segment
var quality: Segment
var music: BrassSlider
var sfx: BrassSlider
var _reads := {}


func _init() -> void:
	super()
	make_page(Vector2(620, 540), "Settings")
	motion = _choice(0, "motion", "Motion", [[false, "Full"], [true, "Reduced"]])
	shots = _choice(1, "shots", "Close-ups", [[true, "On"], [false, "Off"]], "beacon")
	quality = _choice(2, "quality", "Picture", [[false, "High"], [true, "Low"]])
	music = _level(3, "music", "Music")
	sfx = _level(4, "sound", "Effects", "sfx")
	primary = Press.make(page, Rect2(220, 464, 180, 48), "navy_on_paper", act.emit.bind("close", null))
	primary.say("Done", "check", 17, Look.GILT, 18)


func _line(k: int, icon_id: String, title: String) -> float:
	var y := 98.0 + k * 70.0
	put_row(Rect2(46, y, 170, 46)).set_items([Row.pic(icon_id, 24, Look.INK), Row.gap(14), Row.num(title, 18, Look.INK, 650)])
	return y


func _choice(k: int, id: String, title: String, choices: Array, icon_id := "") -> Segment:
	var y := _line(k, icon_id if icon_id != "" else id, title)
	var s := Segment.new(choices, 340, true)
	page.add_child(s)
	s.position = Vector2(234, y)
	s.picked.connect(func(v): act.emit(id, v))
	return s


func _level(k: int, icon_id: String, title: String, id := "") -> BrassSlider:
	var key := id if id != "" else icon_id
	var y := _line(k, icon_id, title)
	var s := BrassSlider.new(272)
	page.add_child(s)
	s.position = Vector2(236, y + 1)
	var read := put_row(Rect2(518, y, 56, 46), 1.0)
	_reads[key] = read
	s.moved.connect(func(v): _read(key, v); act.emit(key, v))
	return s


func _read(key: String, v: float) -> void:
	_reads[key].set_items([Row.num("Off" if v <= 0.0 else "%d%%" % roundi(v * 100.0), 16, Look.INK, 650)])


func fill(data: Dictionary, v: Dictionary) -> void:
	var s: Dictionary = data.get("settings", v.get("settings", {}))
	motion.set_value(bool(s.get("still", false)))
	shots.set_value(bool(s.get("shots", true)))
	quality.set_value(bool(s.get("low", false)))
	for pair in [["music", music], ["sfx", sfx]]:
		var n := float(s.get(pair[0], 0.7))
		pair[1].set_value(n)
		_read(pair[0], n)
