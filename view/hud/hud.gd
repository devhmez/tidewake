extends CanvasLayer
## The whole 2D interface. It draws a view dictionary and reports intent through signals.
## It never touches the rules: every number shown comes from the state it is given.
const Look = preload("res://view/look.gd")
const Kit = preload("res://view/hud/kit.gd")
const D = preload("res://game/duel.gd")
const Cards = preload("res://game/cards.gd")
const Hand = preload("res://view/hud/hand.gd")
const Face = preload("res://view/hud/card_face.gd")
const Status = preload("res://view/hud/status.gd")
const Command = preload("res://view/hud/command.gd")
const ScoreBar = preload("res://view/hud/score_bar.gd")
const Header = preload("res://view/hud/island_header.gd")
const CrewPlate = preload("res://view/hud/crew_plate.gd")
const Mark = preload("res://view/hud/island_mark.gd")
const Press = preload("res://view/hud/press.gd")
const Plaque = preload("res://view/hud/plaque.gd")
const Row = preload("res://view/hud/row.gd")
const Pops = preload("res://view/hud/pops.gd")
const Coach = preload("res://view/hud/coach.gd")
const Sheet = preload("res://view/hud/sheet.gd")
const Portrait = preload("res://view/hud/portrait.gd")
const Subtitle = preload("res://view/hud/subtitle.gd")
const Cursor = preload("res://view/hud/cursor.gd")
const PANELS := {
	"title": preload("res://view/hud/panel_title.gd"), "rules": preload("res://view/hud/panel_rules.gd"),
	"log": preload("res://view/hud/panel_log.gd"), "settings": preload("res://view/hud/panel_settings.gd"),
	"online": preload("res://view/hud/panel_online.gd"),
	"confirm": preload("res://view/hud/panel_notice.gd"), "result": preload("res://view/hud/panel_notice.gd"),
}

signal card_pressed(slot: int)
signal card_hovered(slot: int)
signal card_left(slot: int)
signal island_hovered(i: int)
signal island_left(i: int)
signal island_pressed(i: int)
signal shape_hovered(i: int)
signal shape_left(i: int)
signal shape_pressed(i: int)
signal commit_pressed
signal rival_poked
signal emoted(id: String)
signal menu(action: String, value)

const HEADER_Y := 82.0
## Height of the dark bands that frame a close-up.
const BAR := 58.0
const RIVAL_TOP := 128.0
## Screen height of a crew above its pad, in board units.
const CREW_HIGH := 2.06

var card_buttons: Array = []
var buttons: Array = []
var shapes: Array = []
var commit_button: Button
var plates := [[], []]
var headers: Array = []
var menu_buttons := {}
var score: ScoreBar
var hand: Hand
var status: Status
var command: Command
var portrait := Portrait.new()
var subtitle := Subtitle.new()
var cursor := Cursor.new()
## Who sits across the table: the keeper of the north light, or a friend by name.
var rival_name := "Brannock"
var emotes: Array = []
var _notice := Subtitle.new()

var _camera: Camera3D
var _v := {}
var _still := false
var _marks: Array = []
var _board := Control.new()
var _dash := Control.new()
var _air := Control.new()
var _pops := Pops.new()
var _sheets := Control.new()
var _coach := Coach.new()
var _bars: Array[ColorRect] = []
var _cinema := false
var _cinema_tween: Tween
## True when the current note was given while the table was already busy.
var _coach_mid := false
var _tip := Plaque.new("deep")
var _tip_row := Row.new()
var _panels := {}
var _stack: Array[String] = []
var _wordmark: Row
var _round_row: Row
var _seen := Transform3D()
var _seen_fov := 0.0
var _drag := -1
var _drag_over := -1
var _ghost: Control


func _init() -> void:
	var root := Control.new()
	root.size = Kit.SCREEN
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	for k in 2:
		var bar := ColorRect.new()
		bar.color = Color(0.012, 0.02, 0.045)
		bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
		bar.size = Vector2(Kit.SCREEN.x + Kit.BLEED.x * 2.0, BAR + Kit.BLEED.y)
		bar.position = Vector2(-Kit.BLEED.x, -bar.size.y - Kit.BLEED.y if k == 0 else Kit.SCREEN.y + Kit.BLEED.y)
		root.add_child(bar)
		_bars.append(bar)
	for n: Control in [_board, _dash, _air, _pops, _coach, _sheets]:
		n.size = Kit.SCREEN
		n.mouse_filter = Control.MOUSE_FILTER_IGNORE
		root.add_child(n)
	_air.z_index = 10
	_pops.z_index = 12
	_sheets.z_index = 20
	# Below the panels, so a lesson never covers their buttons.
	_coach.z_index = 16
	_build_board()
	_build_dash()
	_build_tip(root)
	root.add_child(subtitle)
	subtitle.z_index = 14
	root.add_child(_notice)
	_notice.z_index = 22
	root.add_child(cursor)
	cursor.scope = func(): return [_dash, _coach] if _stack.is_empty() else [_panels[_stack[-1]]]
	# A question that can lose something starts on the safe answer.
	cursor.first = func(): return null if _stack.is_empty() or _stack[-1] == "confirm" else _panels[_stack[-1]].primary
	_coach.chosen.connect(func(a): menu.emit(a, null))


func _build_board() -> void:
	for i in 3:
		var m := Mark.new(i)
		add_child(m)
		_marks.append(m)
		var b := Button.new()
		b.focus_mode = Control.FOCUS_NONE
		b.flat = true
		for key in ["normal", "hover", "pressed", "disabled", "focus", "hover_pressed"]:
			b.add_theme_stylebox_override(key, StyleBoxEmpty.new())
		_board.add_child(b)
		b.size = Vector2(400, 478)
		b.position = Vector2(720.0 + (i - 1) * 417.6 - 200.0, 126)
		b.mouse_entered.connect(island_hovered.emit.bind(i))
		b.mouse_exited.connect(island_left.emit.bind(i))
		b.pressed.connect(island_pressed.emit.bind(i))
		buttons.append(b)
	for i in 3:
		var h := Header.new(i)
		_board.add_child(h)
		h.position = Vector2(720.0 + (i - 1) * 417.6 - Header.SIZE.x * 0.5, HEADER_Y)
		headers.append(h)
		for p in 2:
			var tag := CrewPlate.new(p, i)
			_board.add_child(tag)
			plates[p].append(tag)
		var s := Press.make(_board, Rect2(0, 530, 300, 40), "enamel", shape_pressed.emit.bind(i))
		s.mouse_entered.connect(shape_hovered.emit.bind(i))
		s.mouse_exited.connect(shape_left.emit.bind(i))
		s.visible = false
		shapes.append(s)


func _build_dash() -> void:
	Kit.fade(_dash, 0.0, 96.0, true, [0.88, 0.70])
	Kit.fade(_dash, 566.0, 334.0, false, [0.88, 0.70])
	_wordmark = Row.new(0.0)
	_dash.add_child(_wordmark)
	_wordmark.position = Vector2(28, 8)
	_wordmark.size = Vector2(300, 38)
	_wordmark.set_items([Row.title("Tidewake", 36, Look.IVORY, 1)])
	_round_row = Row.new(0.0)
	_dash.add_child(_round_row)
	_round_row.position = Vector2(29, 44)
	_round_row.size = Vector2(300, 22)
	score = ScoreBar.new()
	_dash.add_child(score)
	score.position = Vector2((1440.0 - ScoreBar.SIZE.x) * 0.5, 9)
	_dash.add_child(portrait)
	portrait.position = Vector2(1046, 0)
	portrait.pressed.connect(rival_poked.emit)
	for k in 4:
		var id: String = ["cheer", "laugh", "shock", "grumble"][k]
		var face := Press.make(_dash, Rect2(1132 + (k % 2) * 39, 3 + (k / 2) * 38, 36, 35), "deep", emoted.emit.bind(id))
		face.plate.put("radius", 9.0)
		face.plate.put("scoop", 0.0)
		face.say("", id, 16, Look.GILT, 22)
		face.hint = ["Well played", "Laugh", "Shocked", "Grumble"][k]
		face.visible = false
		emotes.append(face)
	var tools := [["log", "log", "Duel log"], ["rules", "help", "How to play"],
		["settings", "settings", "Settings"], ["new", "new", "New duel"]]
	for k in tools.size():
		var b := Press.make(_dash, Rect2(1216 + k * 52, 15, 46, 46), "deep", menu.emit.bind(tools[k][0], null))
		b.say("", tools[k][1], 16, Look.GILT, 24)
		b.hint = tools[k][2]
		menu_buttons[tools[k][0]] = b
	status = Status.new()
	_dash.add_child(status)
	status.position = Vector2(20, 622)
	command = Command.new()
	_dash.add_child(command)
	command.position = Vector2(1208, 622)
	commit_button = command.commit
	commit_button.pressed.connect(_commit)
	hand = Hand.new()
	hand.air = _air
	_dash.add_child(hand)
	card_buttons = hand.cards
	for j in 4:
		var c = card_buttons[j]
		c.pressed.connect(card_pressed.emit.bind(j))
		c.mouse_entered.connect(card_hovered.emit.bind(j))
		c.mouse_exited.connect(card_left.emit.bind(j))
		c.drag_began.connect(_drag_from.bind(j))


## One button, three jobs: end the turn, skip a replay, or start again after a result.
func _commit() -> void:
	if _v.get("phase", "") == "over":
		menu.emit("play", null)
	elif _v.get("mode", "") == "replay":
		menu.emit("skip", null)
	else:
		commit_pressed.emit()


func _ready() -> void:
	get_viewport().size_changed.connect(_fit)
	_fit()


## The page stays 1440 by 900 in the middle of any window; the table fills the rest.
func _fit() -> void:
	offset = ((get_viewport().get_visible_rect().size - Kit.SCREEN) * 0.5).max(Vector2.ZERO).round()
	Kit.margin = offset
	_seen_fov = 0.0
	get_tree().call_group("hud_rows", "queue_redraw")


## Where a point of the table appears on the page.
func _spot(at: Vector3) -> Vector2:
	return _camera.unproject_position(at) - offset


func setup(camera: Camera3D) -> void:
	_camera = camera
	_place()


# --- state ------------------------------------------------------------------

## Full redraw from a view dictionary. Safe to call at any time and as often as needed.
func show_state(v: Dictionary) -> void:
	_v = {"p": null, "selected": -1, "target": -1, "shaping": -1, "mode": "", "busy": false, "phase": "you", "message": "", "detail": "",
		"log": [], "settings": {}}
	_v.merge(v, true)
	# "Do this next" is answered once the move begins. Its shade would hide the result.
	if _v.busy and _coach.visible and not _coach_mid:
		_coach.off()
	var s: Dictionary = _v.s
	var p = _v.p
	var slot: int = _v.selected
	var mine: bool = _v.phase == "you" and not _v.busy and s.winner == D.LIVE
	for i in 3:
		headers[i].refresh(s, p)
		for q in 2:
			plates[q][i].refresh(s, p, i if p == null or q == 1 else D.lands_on(s, 0, slot, _v.target, i))
			# Empty places are only pointed out when there is something to put there.
			plates[q][i].visible = not (plates[q][i].empty and _v.busy)
		var legal: bool = mine and slot >= 0 and D.legal(s, 0, slot, i)
		var forming: bool = mine and _v.shaping == i
		_marks[i].refresh(legal or forming, _v.target == i or forming, 0 if forming else _slot_side(s, slot))
		var can: bool = mine and D.legal(s, 0, D.SHAPE, i)
		shapes[i].visible = can
		if can:
			var wet: bool = not s.wet[i]
			shapes[i].row.set_items([Row.pic("shape", 19, Look.GILT), Row.gap(9),
				Row.num("Shape %s," % ("wet" if wet else "dry"), 15, Look.IVORY, 700), Row.gap(5),
				Row.num("no strike this round", 15, Look.PARCH, 500)])
			shapes[i].size.x = roundf(shapes[i].row.width + 34.0)
	_gate_clicks()
	score.refresh(s)
	score.call_rival(rival_name if rival_name != "Brannock" else "Rival")
	hand.refresh(s, slot, _v.busy or _v.phase in ["rival", "clash", "over"])
	status.refresh(_v.phase, s.winner, _v.message, _v.detail, _v.mode, rival_name if _v.mode == "online" else "")
	for face in emotes:
		face.visible = _v.mode == "online"
	command.refresh(_v)
	_round_row.set_items([Row.num("Round", 15, Look.MUTED, 500), Row.gap(6),
		Row.num("%d / %d" % [s.round, D.LAST_ROUND], 15, Look.IVORY, 700)])
	_place()


## Which seat's pad a card lands on. Weather touches the island, not a pad.
func _slot_side(s: Dictionary, slot: int) -> int:
	if slot < 0 or slot >= s.hands[0].size():
		return -1
	var id: String = s.hands[0][slot]
	if Cards.LIST[id].kind == "weather" or id == "spire":
		return -1
	return 1 if id == "bolt" else 0


## While a move plays out, clicks fall through so the table can hurry it along.
## A tutorial note may ask about an island at any time, so then they stay live.
func _gate_clicks() -> void:
	var open_air: bool = _v.get("busy", false) and not _coach.visible
	for c in buttons + card_buttons:
		c.mouse_filter = Control.MOUSE_FILTER_IGNORE if open_air else Control.MOUSE_FILTER_STOP


func _process(_delta: float) -> void:
	if _camera and is_instance_valid(_camera) and _camera.is_inside_tree():
		if _camera.global_transform != _seen or _camera.fov != _seen_fov:
			_place()


## Hangs plates and headers on the projected pads, so they ride along with camera moves.
func _place() -> void:
	if _camera == null or not is_instance_valid(_camera) or not _camera.is_inside_tree():
		return
	_seen = _camera.global_transform
	_seen_fov = _camera.fov
	for i in 3:
		var o := Vector3(Look.ISLAND_X[i], 0, 0)
		var mid := _spot(o)
		headers[i].position.x = roundf(clampf(mid.x - Header.SIZE.x * 0.5, 4.0, 1436.0 - Header.SIZE.x))
		buttons[i].position.x = roundf(mid.x - buttons[i].size.x * 0.5)
		var head: Vector2 = _spot(o + Look.PAD[1] + Vector3(0, CREW_HIGH, 0))
		var foot: Vector2 = _spot(o + Look.PAD[0] + Vector3(0, 0, Look.PAD_RADIUS))
		var rival = plates[1][i]
		var own = plates[0][i]
		var top := maxf(head.y - CrewPlate.HIGH, RIVAL_TOP)
		if rival.empty:
			# An empty slot is marked where the crew would stand, not where a name would hang.
			top = _spot(o + Look.PAD[1]).y - rival.size.y * 0.5
		rival.position = Vector2(clampf(head.x - rival.size.x * 0.5, 4.0, 1436.0 - rival.size.x), top).round()
		var low := minf(foot.y + 6.0, 528.0)
		if own.empty:
			low = _spot(o + Look.PAD[0]).y - own.size.y * 0.5
		own.position = Vector2(clampf(foot.x - own.size.x * 0.5, 4.0, 1436.0 - own.size.x), low).round()
		shapes[i].position = Vector2(clampf(foot.x - shapes[i].size.x * 0.5, 4.0, 1436.0 - shapes[i].size.x), low + own.size.y + 5.0).round()


## Screen point just above a crew, where its numbers rise. The rival's own plate hangs
## close overhead, so its numbers start lower and stack downward.
func _over(side: int, island: int) -> Vector2:
	if _camera == null or not _camera.is_inside_tree():
		return Vector2(720.0 + (island - 1) * 417.6, 400 if side == 0 else 260)
	return _spot(Vector3(Look.ISLAND_X[island], 0, 0) + Look.PAD[side] + Vector3(0, 1.75 if side == 0 else 1.52, 0))


# --- moments ----------------------------------------------------------------

func pop(side: int, island: int, text: String, tone: String) -> void:
	_pops.pop("%d/%d" % [side, island], _over(side, island), text, tone, 1.0 if side == 0 else -1.0)


func score_point(side: int) -> Vector2:
	return score.point(side) + offset


func tick_score(side: int, total: int) -> void:
	score.tick(side, total)


## Raises a card out of the hand and returns where on screen it ends up.
func lift_card(slot: int, id: String, time: float) -> Vector2:
	return hand.lift_card(slot, id, time) + offset


func say(text: String) -> float:
	return subtitle.say(rival_name, text) if text != "" else 0.0


## A standing line about the connection. Empty text takes it down.
func notice(text: String) -> void:
	if text == "":
		_notice.hush()
	else:
		_notice.pin(text, 128.0)


## Clears the table of interface for a close-up. Numbers and words still appear.
func cinema(on: bool) -> void:
	if on == _cinema:
		return
	_cinema = on
	subtitle.sit(on)
	if _cinema_tween:
		_cinema_tween.kill()
	var time := 0.22
	if on and "title" in _stack:
		# Nothing of the duel was showing, so nothing should flash past on the way.
		_board.modulate.a = 0.0
		_dash.modulate.a = 0.0
	_cinema_tween = create_tween().set_parallel()
	for n: Control in [_board, _dash]:
		_cinema_tween.tween_property(n, "modulate:a", 0.0 if on else 1.0, time)
	for m in _marks:
		m.visible = not on and not "title" in _stack
	for k in 2:
		# Starts from just outside this window, however tall it is.
		var out: float = -_bars[0].size.y - offset.y if k == 0 else Kit.SCREEN.y + offset.y
		var shown: float = -Kit.BLEED.y if k == 0 else Kit.SCREEN.y - BAR
		if on:
			_bars[k].position.y = maxf(_bars[k].position.y, out) if k == 0 else minf(_bars[k].position.y, out)
		_cinema_tween.tween_property(_bars[k], "position:y", shown if on else out, time * 1.6).set_trans(Tween.TRANS_SINE)
	if on:
		_cinema_tween.chain().tween_callback(_curtain)
	else:
		_curtain()


func deal(count: int) -> void:
	hand.deal(count)


func banner(title: String, subtitle := "", tone := "") -> void:
	_pops.banner(title, subtitle, tone)


func set_still(on: bool) -> void:
	_still = on
	hand.set_still(on)
	score.still = on
	command.still = on
	_pops.still = on
	subtitle.still = on
	portrait.still = on
	_coach.still = on
	for m in _marks:
		m.set_still(on)
	for k in _panels:
		_panels[k].still = on


# --- panels -----------------------------------------------------------------

func open(panel: String, data := {}) -> void:
	if not PANELS.has(panel):
		push_warning("Unknown panel: " + panel)
		return
	_hide_tip()
	_end_drag()
	if not _panels.has(panel):
		var made = PANELS[panel].new(panel) if panel in ["confirm", "result"] else PANELS[panel].new()
		made.still = _still
		_sheets.add_child(made)
		made.act.connect(_acted.bind(panel))
		_hints(made)
		_panels[panel] = made
	if panel == "title":
		for other in _stack:
			if other != "title":
				_panels[other].vanish()
		_stack = []
	_stack.erase(panel)
	_stack.append(panel)
	var sheet = _panels[panel]
	sheet.restore()
	_sheets.move_child(sheet, -1)
	sheet.fill(data, _v)
	sheet.appear()
	_curtain()


## Closes the top panel. One opened over the title returns to the title, unless `all`.
func close(all := false) -> void:
	if _stack.is_empty():
		return
	_panels[_stack.pop_back()].vanish()
	while all and not _stack.is_empty():
		_panels[_stack.pop_back()].vanish()
	_hide_tip()
	_curtain()


func is_open() -> bool:
	return not _stack.is_empty()


func top_panel() -> String:
	return "" if _stack.is_empty() else _stack[-1]


## What Enter should do while a panel is open. False when there is nothing to press.
func press_primary() -> bool:
	var top := top_panel()
	var key: Button = null if top == "" else _panels[top].primary
	if key == null or key.disabled or not key.is_visible_in_tree():
		return false
	key.pressed.emit()
	return true


func _acted(action: String, value, panel: String) -> void:
	menu.emit(action, value)
	# The table normally closes the panel itself; this keeps a stray "close" from doing nothing.
	if action == "close" and top_panel() == panel:
		close()


## Keys for a panel lying over another, such as settings on the title. The table owns
## every other key and only knows about one panel at a time.
func _unhandled_key_input(e: InputEvent) -> void:
	if e.pressed and e.keycode in [KEY_UP, KEY_DOWN, KEY_PAGEUP, KEY_PAGEDOWN] and top_panel() == "log":
		_panels.log.turn({KEY_UP: -60, KEY_DOWN: 60, KEY_PAGEUP: -420, KEY_PAGEDOWN: 420}[e.keycode])
		get_viewport().set_input_as_handled()
	if _stack.size() < 2 or not e.pressed or e.echo:
		return
	# These two answer to the table: one keeps its keys for a code, the other must stay.
	if top_panel() in ["online", "result"]:
		return
	if e.keycode in [KEY_ESCAPE, KEY_ENTER, KEY_KP_ENTER, KEY_H, KEY_L]:
		_acted("close", null, top_panel())
		get_viewport().set_input_as_handled()


## The title shows the board alone, so everything about a duel steps aside.
func _curtain() -> void:
	var away := "title" in _stack
	var gone: bool = away or (_cinema and _board.modulate.a < 0.02)
	_board.visible = not gone
	_dash.visible = not gone
	for m in _marks:
		m.visible = not away and not _cinema


# --- tutorial ---------------------------------------------------------------

func coach(text: String, target: Rect2, button := "") -> void:
	_coach.say(text, target, button)
	_coach_mid = _v.get("busy", false)
	_gate_clicks()


## The three island nameplates as one target.
func headers_rect() -> Rect2:
	return headers[0].get_global_rect().merge(headers[2].get_global_rect())


func coach_off() -> void:
	_coach.off()
	_gate_clicks()


# --- tooltips ---------------------------------------------------------------

func _build_tip(root: Control) -> void:
	_tip.z_index = 40
	_tip.visible = false
	_tip.put("scoop", 0.0)
	_tip.put("radius", 7.0)
	_tip.add_child(_tip_row)
	root.add_child(_tip)
	_hints(_dash)


func _hints(n: Node) -> void:
	for c in n.get_children():
		if c is Press and c.hint != "":
			c.mouse_entered.connect(_ask_tip.bind(c))
			c.mouse_exited.connect(_hide_tip)
			c.pressed.connect(_hide_tip)
		_hints(c)


func _ask_tip(b: Control) -> void:
	_tip_row.set_items([Row.num(b.hint, 14, Look.IVORY, 600)])
	_tip.size = Vector2(_tip_row.width + 24.0, 32)
	_tip_row.size = _tip.size
	var r := b.get_global_rect()
	var x := clampf(r.get_center().x - _tip.size.x * 0.5, 8.0, 1432.0 - _tip.size.x)
	var y := r.end.y + 8.0 if r.end.y < 780.0 else r.position.y - 40.0
	_tip.position = Vector2(x, y).round()
	_tip.modulate.a = 0.0
	_tip.visible = true
	var t := Kit.tween(_tip)
	t.tween_interval(0.28)
	t.tween_property(_tip, "modulate:a", 1.0, 0.10)


func _hide_tip() -> void:
	_tip.visible = false


# --- dragging a card onto an island -----------------------------------------

func _drag_from(slot: int) -> void:
	if _v.is_empty() or _v.busy or is_open():
		return
	if _v.selected != slot:
		card_pressed.emit(slot)
	if _v.selected != slot:
		return
	_drag = slot
	_drag_over = -1
	_ghost = Face.new()
	_air.add_child(_ghost)
	_ghost.show_card(_v.s.hands[0][slot])
	_ghost.scale = Vector2(0.46, 0.46)
	_ghost.paper.put("rise", 1.0)
	_ghost.paper.put("glow", 0.7)
	_ghost.position = get_viewport().get_mouse_position() - offset - Face.SIZE * 0.5
	hand.held = slot
	card_buttons[slot].face.visible = false


func _input(e: InputEvent) -> void:
	if _drag < 0:
		return
	if not e is InputEventMouse:
		return
	var at: Vector2 = e.position - offset
	if e is InputEventMouseMotion:
		_ghost.position = at - Face.SIZE * 0.5
		var over := -1
		for i in 3:
			if buttons[i].get_global_rect().has_point(at):
				over = i
		if over != _drag_over:
			if _drag_over >= 0:
				island_left.emit(_drag_over)
			_drag_over = over
			if over >= 0:
				island_hovered.emit(over)
	elif e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and not e.pressed:
		var slot := _drag
		var over := _drag_over
		var home: bool = card_buttons[slot].get_global_rect().has_point(at)
		if over >= 0:
			hand.launch_from = at
		_end_drag()
		if over >= 0:
			island_pressed.emit(over)
			hand.launch_from = Vector2.INF
		elif not home and _v.selected == slot:
			# Dropped on nothing: put it back. Over its own slot the button does this.
			card_pressed.emit(slot)


func _end_drag() -> void:
	if _drag < 0:
		return
	card_buttons[_drag].face.visible = true
	hand.held = -1
	_drag = -1
	_drag_over = -1
	if is_instance_valid(_ghost):
		_ghost.queue_free()
