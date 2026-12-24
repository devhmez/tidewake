extends "res://view/hud/sheet.gd"
## Title screen. Words above, choices below, the living board untouched in between.
const Cards = preload("res://game/cards.gd")
const Segment = preload("res://view/hud/segment.gd")
const Stepper = preload("res://view/hud/stepper.gd")
const LEVELS := [["apprentice", "Apprentice"], ["keeper", "Keeper"], ["storm", "Storm"]]
const ABOUT := {
	"apprentice": "Plans one move at a time. A fair first rival.",
	"keeper": "Plans whole turns and defends the beacon.",
	"storm": "Reads your answer before it moves.",
}

var level: Segment
var packs: Array = []
var level_note: Label
var pack_notes: Array[Label] = []
var learn: Button
var friend: Button
var again: Button


func _init() -> void:
	super()
	shade.visible = false
	Kit.fade(self, 0.0, 150.0, true, [0.60, 0.36])
	Kit.fade(self, 560.0, 340.0, false, [0.86, 0.62])
	page = Kit.holder(self, Rect2(Vector2.ZERO, Kit.SCREEN))
	page.pivot_offset = Kit.SCREEN * 0.5
	# The name sits left, clear of the rival, who fills the right of the picture.
	put_row(Rect2(96, 70, 640, 116), 0.0).set_items([Row.title("Tidewake", 124, Look.IVORY, 3)])
	put_row(Rect2(102, 198, 640, 28), 0.0).set_items([
		Row.num("Two keepers, three drifting islands.", 19, Look.PARCH, 500)])
	put_row(Rect2(102, 226, 640, 28), 0.0).set_items([
		Row.num("Gather eight light before the fog closes.", 19, Look.PARCH, 500)])

	var desk := Kit.holder(page, Rect2(100, 652, 1240, 212))
	var plate := Plaque.new("deep")
	desk.add_child(plate)
	plate.size = desk.size
	plate.put("radius", 16.0)
	plate.put("inset", 4.0)
	primary = Press.make(desk, Rect2(30, 24, 240, 68), "gilt", act.emit.bind("play", null))
	primary.plate.put("radius", 12.0)
	primary.plate.put("inset", 3.0)
	primary.say("Play", "play", 26, Color("2a1c08"), 22)
	friend = Press.make(desk, Rect2(30, 100, 240, 48), "enamel", act.emit.bind("friend", null))
	friend.say("Play a friend", "friend", 18, Look.IVORY, 21)
	friend.hint = "Online or on the same Wi-Fi"
	learn = Press.make(desk, Rect2(30, 156, 240, 38), "enamel", act.emit.bind("practice", null))
	learn.hint = "A short guided duel"

	var rule := ColorRect.new()
	desk.add_child(rule)
	rule.color = Color(Look.BRASS, 0.4)
	rule.position = Vector2(298, 34)
	rule.size = Vector2(1, 144)
	rule.mouse_filter = Control.MOUSE_FILTER_IGNORE

	_caption(desk, Rect2(326, 26, 380, 26), "strike", "Rival")
	level = Segment.new(LEVELS, 384)
	level.ticks = false
	desk.add_child(level)
	level.position = Vector2(326, 60)
	level.picked.connect(func(v): level_note.text = ABOUT[v]; act.emit("level", v))
	level_note = _note(desk, Rect2(328, 118, 380, 64))
	for p in 2:
		var x := 738.0 + p * 244.0
		_caption(desk, Rect2(x, 26, 228, 26), "deck", ["Your pack", "Rival pack"][p], Kit.team(p))
		var st := Stepper.new(228)
		desk.add_child(st)
		st.position = Vector2(x, 60)
		st.picked.connect(_pack.bind(p))
		packs.append(st)
		pack_notes.append(_note(desk, Rect2(x + 2, 118, 226, 78)))

	again = Press.make(page, Rect2(20, 18, 196, 46), "deep", act.emit.bind("replay", null))
	again.say("Watch last duel", "replay", 15, Look.IVORY, 20)
	for k in 2:
		var id: String = ["help", "settings"][k]
		var b := Press.make(page, Rect2(1320 + k * 54, 18, 46, 46), "deep", act.emit.bind(["rules", "settings"][k], null))
		b.say("", id, 16, Look.GILT, 24)
		b.hint = ["How to play", "Settings"][k]


func _caption(parent: Node, r: Rect2, icon_id: String, text: String, tint := Look.GILT) -> void:
	put_row(r, 0.0, parent).set_items([Row.pic(icon_id, 17, tint), Row.gap(8), Row.title(text, 23, Look.IVORY)])


func _note(parent: Node, r: Rect2) -> Label:
	return Kit.label(parent, r, "", Look.text(500), 15, Look.MUTED, HORIZONTAL_ALIGNMENT_LEFT, true)


func _pack(id: String, p: int) -> void:
	_describe(p, id)
	act.emit(["pack", "rival_pack"][p], id)


func _describe(p: int, id: String) -> void:
	var d: Dictionary = Cards.PACKS.get(id, {})
	var lead: String = Cards.LIST[d.crew[p]].name if d.has("crew") else ""
	pack_notes[p].text = d.get("text", d.get("note", "Opens with %s." % lead if lead != "" else ""))


## Reads the current choices from `data`, then the view's settings, then defaults.
func fill(data: Dictionary, v: Dictionary) -> void:
	var set_by: Dictionary = data.get("settings", v.get("settings", {}))
	again.visible = data.get("replay", false)
	var fresh: bool = not set_by.get("practiced", true)
	learn.say("Practice first" if fresh else "Practice", "practice", 16, Look.IVORY, 18)
	learn.plate.put("glow", 0.5 if fresh else 0.0)
	var chosen: Array = ["keeper", "keeper"]
	chosen[0] = data.get("pack", set_by.get("pack", chosen[0]))
	chosen[1] = data.get("rival_pack", set_by.get("rival_pack", chosen[1]))
	var now: String = data.get("level", set_by.get("level", "apprentice"))
	level.set_value(now)
	level_note.text = ABOUT.get(now, "")
	var list := []
	for id in Cards.PACKS:
		list.append([id, Cards.PACKS[id].name])
	for p in 2:
		packs[p].offer(list, chosen[p])
		_describe(p, chosen[p])
