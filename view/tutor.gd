extends Node
## The optional practice duel. It teaches one verb at a time on the fixed opening
## and then hands the table over. It only filters input; the rules are untouched.
const D = preload("res://game/duel.gd")
const Cards = preload("res://game/cards.gd")

var table
var _run := 0
var _active := false
var _waiting := false
var _pressed := -1
signal _step


func start() -> void:
	_run += 1
	_active = true
	_lesson(_run)


func stop() -> void:
	_run += 1
	_active = false
	_waiting = false
	_step.emit()


## Leaves the lesson and lets the same duel continue freely.
func skip() -> void:
	stop()
	table.gate = Callable()
	table.hud.coach_off()
	_mark_done()


func waiting() -> bool:
	return _active and _waiting


func next() -> void:
	if waiting():
		_waiting = false
		_step.emit()


func island_pressed(i: int) -> void:
	_pressed = i


func _mark_done() -> void:
	table.settings.practiced = true
	table._save_settings()


func _note(text: String, target: Rect2, button := "") -> void:
	table.hud.coach(text, target, button)


## Shows a note with a button and waits for it.
func _read(run: int, text: String, target: Rect2, button := "Next") -> bool:
	_waiting = true
	_note(text, target, button)
	while _waiting and run == _run:
		await _step
	return run == _run


func _until(run: int, done: Callable) -> bool:
	while run == _run and not done.call():
		await get_tree().process_frame
	return run == _run


func _plate(side: int, i: int) -> Rect2:
	return table.hud.plates[side][i].get_global_rect()


func _card(id: String) -> Rect2:
	var slot: int = table.s.hands[0].find(id)
	return table.hud.card_buttons[slot].get_global_rect() if slot >= 0 else Rect2(720, 760, 10, 10)


func _isle(i: int) -> Rect2:
	return table.hud.buttons[i].get_global_rect()


func _lesson(run: int) -> void:
	var h := func(id): return table.s.hands[0].find(id)
	table.gate = func(_k, _s, _i): return false
	if not await _read(run, "Two crews share Shoal. When both sides commit, they strike at the same moment. "
			+ "Your Stormray hits for 2. The Ember Ram hits for 3.", _plate(0, 0).merge(_plate(1, 0))):
		return
	table.gate = func(k, slot, _i): return k == "select" and slot == h.call("rain")
	_note("Stormray grows with every wet island, anywhere. Pick up Cloudburst.", _card("rain"))
	if not await _until(run, func(): return table.selected == h.call("rain")):
		return
	# Picking the card up again stays possible, in case it was put down.
	table.gate = func(k, slot, i): return slot == h.call("rain") and (k == "select" or (k == "play" and i == 1))
	_note("Point at Crown, the middle island. Don't press yet. Watch the numbers on Shoal.", _isle(1))
	if not await _until(run, func(): return (table.target == 1 and table.selected == h.call("rain")) or table.s.wet[1]):
		return
	_note("Crown is an island away, yet Shoal changes: Stormray 2 to 3, Ember Ram 3 to 2. Nothing is spent yet. "
			+ "Press Crown to pour.", _isle(1))
	if not await _until(run, func(): return table.s.wet[1] and not table.busy):
		return
	table.gate = func(k, slot, i): return slot == h.call("spire") and (k == "select" or (k == "play" and i == 0))
	_note("The flood reached both creatures. Now play Signal Spire on Shoal. It lends +1 strike there for good.", _card("spire"))
	if not await _until(run, func(): return table.s.sites[0][0] and not table.busy):
		return
	table.gate = func(k, _s, _i): return k == "commit"
	_note("Your energy is spent. Commit your turn. The rival answers next, then both sides clash.",
			table.hud.commit_button.get_global_rect())
	if not await _until(run, func(): return table.s.commits >= 1):
		return
	table.hud.coach_off()
	if not await _until(run, func(): return table.s.round == 2 and table.s.side == 0 and not table.busy):
		return
	table.gate = Callable()
	# The lesson is over here. Playing on does as well as pressing the button.
	_mark_done()
	var played: int = table.duel.actions.size()
	_waiting = true
	_note("Rounds swap who plays first, so the rival just led this one and you have the last word. "
			+ "A crew alone on an island earns its light. First to 8 wins. The table is yours.",
			table.hud.commit_button.get_global_rect(), "Play on")
	if not await _until(run, func(): return not _waiting or table.duel.actions.size() > played):
		return
	table.hud.coach_off()
	_waiting = false
	_active = false


## Called by the table after each rival action, so the lesson can pause on the reversal.
func rival_moved(events: Array) -> void:
	if not _active or table.s.round != 1:
		return
	var run := _run
	var dried := false
	for e in events:
		dried = dried or (e.kind == "weather" and not e.wet)
	if not dried:
		return
	var ram: Dictionary = table.s.units[1][0]
	if ram.is_empty():
		return
	if not await _read(run, "The rival's fox gave up its strike to dry Haven, two islands away. That fed the Ember Ram and "
			+ "starved your Stormray. Shoal is even again: 3 against 3, so both will survive.", _plate(0, 0).merge(_plate(1, 0))):
		return
	_pressed = -1
	_note("One more thing. Which island is worth 2 light this round? Press it.", table.hud.headers_rect())
	table.gate = func(_k, _s, _i): return false
	while run == _run and _pressed != 1:
		await get_tree().process_frame
		if _pressed >= 0 and _pressed != 1:
			_pressed = -1
			_note("Look for the brass lighthouse. It moves one island to the right every round.", table.hud.headers_rect())
	if run != _run:
		return
	await _read(run, "Crown, where the lighthouse stands. The rival's owl is alone there, so it will collect 2.", _isle(1), "Clash")
	table.hud.coach_off()
