extends Control
## Right of the hand: energy, deck and the commit button.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const D = preload("res://game/duel.gd")
const Cards = preload("res://game/cards.gd")
const Plaque = preload("res://view/hud/plaque.gd")
const Row = preload("res://view/hud/row.gd")
const Press = preload("res://view/hud/press.gd")
const SIZE := Vector2(212, 262)
const GEM := 38.0

var plate := Plaque.new("deep")
var gems: Array[TextureRect] = []
var energy := Row.new(0.5)
var deck := Row.new(0.5)
var commit: Button
var keys_a := Row.new()
var keys_b := Row.new()
var beat := 0.0
var _urge := false
var still := false


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = SIZE
	add_child(plate)
	plate.size = SIZE
	plate.put("radius", 13.0)
	plate.put("inset", 3.4)
	for k in D.ENERGY:
		var g := TextureRect.new()
		g.mouse_filter = Control.MOUSE_FILTER_IGNORE
		g.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		g.texture = Kit.icon("energy", GEM)
		add_child(g)
		g.size = Vector2(GEM, GEM)
		g.pivot_offset = g.size * 0.5
		g.position = Vector2(SIZE.x * 0.5 + (k - 1) * 48 - GEM * 0.5, 18)
		gems.append(g)
	_put(energy, Rect2(12, 60, SIZE.x - 24, 24))
	_put(deck, Rect2(12, 84, SIZE.x - 24, 24))
	commit = Press.make(self, Rect2(14, 120, SIZE.x - 28, 66), "gilt", Callable())
	commit.plate.put("radius", 11.0)
	commit.plate.put("inset", 3.0)
	_put(keys_a, Rect2(8, 196, SIZE.x - 16, 24))
	_put(keys_b, Rect2(8, 222, SIZE.x - 16, 24))
	keys_a.set_items(_keys([["1-4", "Card"], ["QWE", "Island"]]))
	keys_b.set_items(_keys([["ASD", "Shape"], ["Enter", "End"]]))


func _put(n: Control, r: Rect2) -> void:
	add_child(n)
	n.position = r.position
	n.size = r.size


func _keys(pairs: Array) -> Array:
	var list := []
	for pair in pairs:
		if not list.is_empty():
			list.append(Row.gap(11))
		list += [Row.num(pair[0], 14, Look.GILT, 650), Row.gap(5), Row.num(pair[1], 14, Look.MUTED, 500)]
	return list


func refresh(v: Dictionary) -> void:
	var s: Dictionary = v.s
	var have: int = s.energy[0]
	var cost := 0
	var slot: int = v.selected
	if slot >= 0 and slot < s.hands[0].size():
		cost = Cards.LIST[s.hands[0][slot]].cost
	var mine: bool = v.phase == "you" and not v.busy
	for k in D.ENERGY:
		var lit := k < have
		var promised := lit and k >= have - cost
		gems[k].modulate = Color("8d7447", 0.36) if not lit else (Color("b98a4a") if promised else Look.GILT)
		gems[k].scale = Vector2.ONE * (0.84 if promised else 1.0)
	var words := "%d of %d energy" % [have, D.ENERGY]
	if cost > 0 and cost <= have:
		energy.set_items([Row.num(str(have), 15, Look.MUTED, 600), Row.gap(5), Row.pic("to", 9, Look.MUTED), Row.gap(5),
			Row.num("%d energy" % (have - cost), 15, Look.IVORY, 700)])
	else:
		energy.set_items([Row.num(words, 15, Look.IVORY, 600)])
	var left: int = s.decks[0].size()
	deck.set_items([Row.pic("deck", 16, Look.MUTED), Row.gap(7),
		Row.num("1 card in deck" if left == 1 else "%d cards in deck" % left, 14, Look.MUTED, 500)])

	var ink := Color("2a1c08")
	var replay: bool = v.get("mode", "") == "replay"
	commit.disabled = (v.busy or v.phase in ["rival", "clash"]) and not replay
	match "replay" if replay and v.phase != "over" else v.phase:
		"replay":
			_state("gilt", "Skip replay", "right", ink)
		"rival":
			_state("socket", "Rival plans", "", Look.MUTED)
		"clash":
			_state("socket", "Clash", "strike", Look.MUTED)
		"over":
			_state("gilt", "Play again", "new", ink)
		_:
			_state("socket" if v.busy else "gilt", "Commit", "check", Look.MUTED if v.busy else ink)
	# With nothing left to do the button asks for attention, quietly.
	_urge = mine and s.winner == D.LIVE and not _any_move(s)
	if not _urge:
		commit.plate.put("glow", 0.0)


func _state(skin: String, words: String, icon_id: String, tint: Color) -> void:
	commit.wear(skin)
	commit.plate.put("radius", 11.0)
	commit.plate.put("inset", 3.0)
	commit.say(words, icon_id, 21, tint, 22)
	commit.text = ""
	commit.set_meta("caption", words)


func _any_move(s: Dictionary) -> bool:
	for slot in range(-1, s.hands[0].size()):
		for i in 3:
			if D.legal(s, 0, slot, i):
				return true
	return false


func _process(delta: float) -> void:
	if not _urge:
		return
	beat += delta
	commit.plate.put("glow", 0.55 if still else 0.40 + 0.30 * sin(beat * 2.6))
