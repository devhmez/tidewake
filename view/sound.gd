extends Node
## Everything the player hears: a fixed pool of voices for cues, three music layers locked
## together, and the sea outside the cabin. It never reads or decides rules.
## Without a real audio device (headless runs) every call is accepted and nothing plays.

const DIR := "res://assets/audio/"
const CUES := [
	"ui_hover", "ui_click", "ui_open", "ui_close", "card_lift", "card_drop", "card_play", "deal", "summon",
	"call_ray", "call_ram", "call_turtle", "call_fox", "call_owl", "call_beetle",
	"flood", "dry", "pulse_0", "pulse_1", "pulse_2", "stat_up", "stat_down", "shape", "spire",
	"bolt_fall", "bolt_hit", "heal", "wind", "lunge", "impact", "impact_heavy", "guard", "ko",
	"mote_1", "mote_2", "beacon", "round", "commit", "refuse", "rival", "victory", "defeat", "draw",
]
## Cues in the key of the music keep their pitch; everything else drifts a little each time.
const PITCHED := ["pulse_0", "pulse_1", "pulse_2", "stat_up", "stat_down", "spire", "heal", "ko", "mote_1", "mote_2",
	"beacon", "round", "commit", "rival", "victory", "defeat", "draw", "shape"]
## Small talk gives way first when every voice is busy.
const QUIET := ["ui_hover", "card_lift", "card_drop", "deal", "lunge"]
const ENDINGS := ["victory", "defeat", "draw"]
const VOICES := 16
const SAME_CUE := 3
const GAP := {"ui_hover": 0.05, "deal": 0.03, "refuse": 0.2, "victory": 8.0, "defeat": 8.0, "draw": 8.0}
## Pan is snapped to a few lanes so voices share buses instead of owning one each.
const LANES := [-0.7, -0.35, 0.0, 0.35, 0.7]

## The piece is 64 beats at 50 a minute, so 76.8 s. The files run on past that point and the player
## returns to the start on the exact sample; the overlap is blended by the engine.
const BPM := 50.0
const MUSIC_BEATS := 64
const SEA_BEATS := 48
const LAYERS := ["music_base", "music_melody", "music_pulse"]
const SECTION := 19.2
## Gains for base, melody, pulse and sea. `song` says in which 8-bar sections the melody sings.
const MOODS := {
	"title": {"mix": [1.0, 1.0, 0.0, 0.8], "song": [1], "fade": 2.5},
	"calm": {"mix": [0.85, 0.75, 0.0, 1.0], "song": [0, 1, 0, 0, 1, 1, 0], "fade": 3.0},
	"tense": {"mix": [0.85, 0.5, 1.0, 0.6], "song": [0, 0, 1, 0, 0], "fade": 1.6},
	"victory": {"mix": [0.6, 0.7, 0.0, 1.0], "song": [1], "fade": 4.0, "ending": "victory"},
	"defeat": {"mix": [0.4, 0.0, 0.0, 1.0], "song": [0], "fade": 5.0, "ending": "defeat"},
	"off": {"mix": [0.0, 0.0, 0.0, 0.0], "song": [0], "fade": 1.2},
}
const MUSIC_TRIM := -1.0
const DUCKED := 0.35
## Blows press the music down a little, for this many seconds, so contact always reads.
const PRESS := {"impact": 0.35, "impact_heavy": 0.55, "bolt_hit": 0.45, "ko": 0.7}
const PRESSED := 0.6
## Pitched cues may only move by these steps (semitones), which keep them in the music's scale.
const STEPS := [-12, -7, -5, -2, 0, 2, 5, 7, 12]

## Tests set this before adding the node, to exercise the real players on the dummy driver.
var force_live := false
var live := false
var current := "off"

var _streams := {}
var _last := {}
var _when := {}
var _voices: Array[AudioStreamPlayer] = []
var _busy: Array[Dictionary] = []
var _music: AudioStreamPlayer
var _layers: AudioStreamSynchronized
var _sea: AudioStreamPlayer
var _gain := PackedFloat32Array([0.0, 0.0, 0.0, 0.0])
var _song := 0
var _section := -1
var _hold := 0.0
var _duck := 1.0
var _duck_left := 0.0
var _press_left := 0.0
var _clock := 0.0
# A private generator: sound must never advance the match's random stream.
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	live = force_live or DisplayServer.get_name() != "headless"
	set_process(live)
	if not live:
		return
	_rng.randomize()
	_build_buses()
	for cue: String in CUES:
		_streams[cue] = _find(cue)
	for i in VOICES:
		var p := AudioStreamPlayer.new()
		p.bus = &"Effects"
		add_child(p)
		_voices.append(p)
		_busy.append({"cue": "", "rank": 0, "at": 0.0})
	_layers = AudioStreamSynchronized.new()
	_layers.stream_count = LAYERS.size()
	for i in LAYERS.size():
		_layers.set_sync_stream(i, _loop(LAYERS[i], MUSIC_BEATS))
		_layers.set_sync_stream_volume(i, -80.0)
	_music = _long_player(_layers, &"Music")
	_sea = _long_player(_loop("ambience", SEA_BEATS), &"Effects")


func _exit_tree() -> void:
	_stop_all()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and live:
		# The mixer needs one short block to let go of what it was playing, or the engine reports leaks.
		_stop_all()
		OS.delay_msec(120)


func _stop_all() -> void:
	set_process(false)
	for p in _voices:
		p.stop()
	if _music:
		_music.stop()
		_sea.stop()


## Plays a cue. pan runs from -1 (left island side) to 1. Unknown names are reported once.
func play(cue: String, pitch := 1.0, pan := 0.0, volume_db := 0.0) -> void:
	if not cue in CUES:
		if not _when.has(cue):
			_when[cue] = 0.0
			push_warning("No sound cue named '%s'" % cue)
		return
	if not live or _streams[cue].is_empty():
		return
	if _clock - _when.get(cue, -100.0) < GAP.get(cue, 0.035):
		return
	var rank := 0 if cue in QUIET else (2 if cue in ENDINGS else 1)
	var i := _voice_for(cue, rank)
	if i < 0:
		return
	_when[cue] = _clock
	_press_left = maxf(_press_left, PRESS.get(cue, 0.0))
	if cue in ENDINGS:
		# The endings are in the music's key but not its tempo: the layers wait until they are over.
		_hold = maxf(_hold, _streams[cue][0].get_length() - 2.2)
	if _busy[i].has("fade"):
		_busy[i].fade.kill()
	_busy[i] = {"cue": cue, "rank": rank, "at": _clock}
	var p := _voices[i]
	p.stream = _pick(cue)
	p.bus = _lane(pan)
	if cue in PITCHED:
		p.pitch_scale = _in_scale(pitch)
		p.volume_db = volume_db
	else:
		p.pitch_scale = clampf(pitch * _rng.randf_range(0.97, 1.03), 0.25, 4.0)
		p.volume_db = volume_db + _rng.randf_range(-1.2, 0.0)
	p.play()


## Crossfades the music: title, calm, tense, victory, defeat or off. The two endings play their own cue.
func mood(kind: String) -> void:
	if not MOODS.has(kind):
		push_warning("No music mood named '%s'" % kind)
		return
	if kind == current:
		return
	var was: Dictionary = MOODS[current]
	current = kind
	if not live:
		return
	var m: Dictionary = MOODS[kind]
	_section = -1
	if was.has("ending"):
		_cut_ending(was.ending)
	if m.has("ending"):
		play(m.ending)
	if kind != "off" and not _music.playing:
		_song = 0
		_music.play()
		_sea.play()


## Slider positions, 0 to 1. Squared, so the middle of the slider sounds like the middle.
func set_levels(sfx: float, music: float) -> void:
	if not live:
		return
	for pair: Array in [["Effects", sfx], ["Music", music]]:
		var bus := AudioServer.get_bus_index(pair[0])
		var level := clampf(pair[1], 0.0, 1.0)
		AudioServer.set_bus_mute(bus, level < 0.005)
		AudioServer.set_bus_volume_db(bus, linear_to_db(maxf(level * level, 0.0001)))


## Leaves room for an important moment: the music steps back, then returns by itself.
func duck(seconds: float) -> void:
	_duck_left = maxf(_duck_left, seconds)


func _process(delta: float) -> void:
	_clock += delta
	_duck_left = maxf(0.0, _duck_left - delta)
	_press_left = maxf(0.0, _press_left - delta)
	var room := DUCKED if _duck_left > 0.0 else (PRESSED if _press_left > 0.0 else 1.0)
	_duck = move_toward(_duck, room, delta * (5.0 if room < _duck else 0.7))
	if not _music.playing:
		return
	_hold = maxf(0.0, _hold - delta)
	var m: Dictionary = MOODS[current]
	_follow_sections(m)
	var silent := true
	for i in 4:
		var want: float = m.mix[i]
		var fade: float = m.fade
		if i == 1:
			want *= m.song[_song % m.song.size()]
			fade = minf(fade, 1.4)
		if _hold > 0.0 and i < 3:
			want = 0.0
			fade = 0.5
		_gain[i] = move_toward(_gain[i], want, delta / fade)
		silent = silent and _gain[i] < 0.0005
		if i < 3:
			_layers.set_sync_stream_volume(i, _db(_gain[i]))
	_music.volume_db = MUSIC_TRIM + _db(_duck)
	_sea.volume_db = _db(_gain[3])
	if silent and current == "off":
		_music.stop()
		_sea.stop()


## The melody joins or rests by whole sections. It turns just before the bar line, so the first
## note of a section is never cut.
func _follow_sections(m: Dictionary) -> void:
	var now := int(fposmod(_music.get_playback_position() + 1.5, SECTION * 4.0) / SECTION)
	if now != _section:
		if _section >= 0:
			_song += 1
		_section = now


## A new duel can begin while an ending still rings: fade it and let the music in.
func _cut_ending(cue: String) -> void:
	_hold = minf(_hold, 0.6)
	for i in VOICES:
		if _busy[i].cue == cue and _voices[i].playing:
			var tw := create_tween()
			tw.tween_property(_voices[i], "volume_db", -60.0, 1.2)
			tw.tween_callback(_voices[i].stop)
			_busy[i]["fade"] = tw


func _in_scale(pitch: float) -> float:
	var want := 12.0 * log(maxf(pitch, 0.01)) / log(2.0)
	var best := 0.0
	for step: int in STEPS:
		if absf(step - want) < absf(best - want):
			best = step
	return pow(2.0, best / 12.0)


func _db(gain: float) -> float:
	return linear_to_db(gain) if gain > 0.0001 else -80.0


func _voice_for(cue: String, rank: int) -> int:
	var free := -1
	var same := 0
	var oldest_same := -1
	var victim := -1
	for i in VOICES:
		var b := _busy[i]
		if not _voices[i].playing:
			free = i if free < 0 else free
			continue
		if b.cue == cue:
			same += 1
			if oldest_same < 0 or b.at < _busy[oldest_same].at:
				oldest_same = i
		if b.rank <= rank and (victim < 0 or b.rank < _busy[victim].rank or (b.rank == _busy[victim].rank and b.at < _busy[victim].at)):
			victim = i
	if same >= SAME_CUE:
		return oldest_same
	return free if free >= 0 else victim


func _pick(cue: String) -> AudioStream:
	var all: Array = _streams[cue]
	var n := all.size()
	var k := 0
	if n > 1:
		# Step past the last take: any of the others, never the same one twice.
		k = (_last.get(cue, _rng.randi_range(0, n - 1)) + _rng.randi_range(1, n - 1)) % n
	_last[cue] = k
	return all[k]


func _find(cue: String) -> Array:
	var out := []
	for tail: String in [".wav", ".mp3", "_a.wav", "_b.wav", "_c.wav"]:
		if ResourceLoader.exists(DIR + cue + tail):
			out.append(load(DIR + cue + tail))
	if out.is_empty():
		push_warning("Missing sound files for '%s'" % cue)
	return out


func _loop(file: String, beats: int) -> AudioStream:
	var s: AudioStreamMP3 = load(DIR + file + ".mp3")
	# Set here and not in the import file, so a fresh import can never lose the loop.
	s.loop = true
	s.bpm = BPM
	s.beat_count = beats
	return s


func _long_player(stream: AudioStream, bus: StringName) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.stream = stream
	p.bus = bus
	p.volume_db = -80.0
	add_child(p)
	return p


func _lane(pan: float) -> StringName:
	var best := 0
	for i in LANES.size():
		if absf(LANES[i] - pan) < absf(LANES[best] - pan):
			best = i
	return &"Effects" if is_zero_approx(LANES[best]) else StringName("Effects %d" % best)


## Buses outlive scene reloads, so build them once.
func _build_buses() -> void:
	if AudioServer.get_bus_index("Effects") >= 0:
		return
	_bus("Music", "Master")
	_bus("Effects", "Master")
	for i in LANES.size():
		if not is_zero_approx(LANES[i]):
			var side := AudioEffectPanner.new()
			side.pan = LANES[i]
			AudioServer.add_bus_effect(_bus("Effects %d" % i, "Effects"), side)
	# A pile of blows is caught here, so it cannot pull the music down with it.
	_limit("Effects", -2.0)
	_limit("Master", -1.0)


func _bus(title: String, target: String) -> int:
	var i := AudioServer.bus_count
	AudioServer.add_bus(i)
	AudioServer.set_bus_name(i, title)
	AudioServer.set_bus_send(i, target)
	return i


func _limit(bus: String, ceiling: float) -> void:
	var l := AudioEffectHardLimiter.new()
	l.ceiling_db = ceiling
	l.release = 0.15
	AudioServer.add_bus_effect(AudioServer.get_bus_index(bus), l)
