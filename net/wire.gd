extends RefCounted
## What travels between a table and the server: one JSON object per text frame.
const D = preload("res://game/duel.gd")
const Cards = preload("res://game/cards.gd")

const PROTOCOL := 1
const PORT := 8787
## Largest frame a client may send. Everything it has to say fits in a fraction of this.
const MAX_FRAME := 2048
## No I, L or O, so a code survives being read out loud or written by hand.
const LETTERS := "ABCDEFGHJKMNPQRSTUVWXYZ2"
const CODE_SIZE := 6
const NEAR_CODE_SIZE := 7
const NAME_SIZE := 14
## Close codes. A clean goodbye means the player got up; anything else is a dropped line.
const BYE := 1000
const REFUSED := 4001
## The server itself went away, and every table with it. Not 1001: a web server in
## front may send that while the table still stands.
const STOPPED := 4002
## Seconds a dropped player has to come back before the duel is given to the other.
const GRACE := 120.0
const EMOTES := ["cheer", "laugh", "shock", "grumble"]


## Two builds can only meet when this matches: same rules, same cards, same packs.
static func digest() -> String:
	return ("%d|%s|%s" % [D.RULES_VERSION, JSON.stringify(Cards.LIST), JSON.stringify(Cards.PACKS)]).sha256_text().left(16)


static func pack(message: Dictionary) -> String:
	return JSON.stringify(message)


## Returns {} for anything that is not one JSON object.
static func unpack(text: String) -> Dictionary:
	var json := JSON.new()
	if json.parse(text) != OK or not json.data is Dictionary:
		return {}
	return whole(json.data)


## JSON has one kind of number. The rules only use whole ones, so they come back as int.
static func whole(v: Variant) -> Variant:
	match typeof(v):
		TYPE_FLOAT:
			return int(v) if is_finite(v) and v == floorf(v) and absf(v) < 9.0e15 else v
		TYPE_ARRAY:
			return v.map(whole)
		TYPE_DICTIONARY:
			var out := {}
			for k in v:
				out[k] = whole(v[k])
			return out
	return v


static func random_code() -> String:
	var code := ""
	for b in Crypto.new().generate_random_bytes(CODE_SIZE):
		code += LETTERS[b % LETTERS.length()]
	return code


## Upper case, without the spaces and dashes people add when they write a code down.
static func clean_code(text: String) -> String:
	var out := ""
	for c in text.to_upper():
		if LETTERS.contains(c):
			out += c
	return out


## Printable, short, on one line. Never empty.
static func clean_name(text: Variant, fallback := "Friend") -> String:
	var out := ""
	for c in str(text).strip_edges():
		var u := c.unicode_at(0)
		if u >= 32 and u != 127 and not (u >= 0x80 and u < 0xa0) and not (u >= 0x200b and u <= 0x202e) \
				and not (u >= 0x2060 and u <= 0x2069) and u != 0xfeff:
			out += c
		if out.length() >= NAME_SIZE:
			break
	out = out.strip_edges()
	return out if out != "" else fallback


# --- tables on the same network ---------------------------------------------

## A table hosted by a player is found by its address, and the address is the code.
static func near_code(ip: String) -> String:
	var parts := ip.split(".")
	if parts.size() != 4:
		return ""
	var n := 0
	for p in parts:
		if not p.is_valid_int() or int(p) < 0 or int(p) > 255:
			return ""
		n = n * 256 + int(p)
	var code := ""
	for k in NEAR_CODE_SIZE:
		code = LETTERS[n % LETTERS.length()] + code
		n /= LETTERS.length()
	return code


static func near_address(code: String) -> String:
	if code.length() != NEAR_CODE_SIZE:
		return ""
	var n := 0
	for c in code:
		var at := LETTERS.find(c)
		if at < 0:
			return ""
		n = n * LETTERS.length() + at
	if n > 0xffffffff:
		return ""
	return "%d.%d.%d.%d" % [n >> 24, (n >> 16) & 255, (n >> 8) & 255, n & 255]


static func is_private(ip: String) -> bool:
	var p := ip.split(".")
	if p.size() != 4:
		return false
	var a := int(p[0])
	var b := int(p[1])
	return a == 10 or a == 127 or (a == 192 and b == 168) or (a == 172 and b >= 16 and b <= 31) or (a == 100 and b >= 64 and b <= 127)


## The address another machine on this network can reach, or "".
static func own_address() -> String:
	var best := ""
	for ip in IP.get_local_addresses():
		if ip.contains(":") or ip.begins_with("127.") or ip.begins_with("169.254."):
			continue
		if ip.begins_with("192.168.") or ip.begins_with("10."):
			return ip
		if best == "" and is_private(ip):
			best = ip
	return best


## Accepts what people type: a bare host, host:port, or a full ws:// or wss:// address.
static func url(address: String) -> String:
	var a := address.strip_edges()
	if a == "":
		return ""
	if a.begins_with("ws://") or a.begins_with("wss://"):
		return a
	for prefix in ["https://", "http://"]:
		a = a.trim_prefix(prefix)
	a = a.trim_suffix("/")
	var host := a.get_slice(":", 0)
	if host == "localhost" or host.is_valid_ip_address():
		return "ws://" + (a if a.contains(":") else "%s:%d" % [a, PORT])
	return "wss://" + a
