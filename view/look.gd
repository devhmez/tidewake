extends RefCounted
## Shared visual constants: palette, board layout and fonts.

const NIGHT := Color("070c18")
const NAVY := Color("0f1b34")
const ENAMEL := Color("16294a")
const INK := Color("1a2138")
const BRASS := Color("c9974a")
const GILT := Color("f0cf8a")
const IVORY := Color("f4ead2")
const PARCH := Color("e6d6b4")
const MUTED := Color("9fb2cc")
const WATER := Color("2fc0c4")
const DEEP := Color("0f6d86")
const SAND := Color("eec27c")
const OCHRE := Color("d08a3e")
const MINT := Color("62f0d3")
const CORAL := Color("ff947a")
## Seat colours: 0 is the player, 1 is the rival.
const TEAM := [MINT, CORAL]

## Island centres on the table. Island 0 is Shoal, 1 Crown, 2 Haven.
const ISLAND_X := [-5.22, 0.0, 5.22]
## Island-local anchors, indexed by seat where relevant. The player sits at +Z.
const PAD := [Vector3(-0.45, 0.14, 1.30), Vector3(0.45, 0.14, -1.30)]
const PAD_RADIUS := 0.92
const SPIRE := [Vector3(1.38, 0.08, 1.45), Vector3(-1.38, 0.08, -1.45)]
const BEACON := Vector3(-1.55, 0.08, -0.05)
const LANDMARK := Vector3(1.50, 0.08, 0.10)
## Crew yaw in degrees. A model faces +Z at zero; the seats face each other at a
## three-quarter angle so both faces stay readable.
const FACING := [100.0, -24.0]
const TABLE_Y := -1.55

## Main camera. Narrow perspective, close to orthographic: 18 units wide at the board.
const CAM_PITCH := 39.0
const CAM_DISTANCE := 40.0
const CAM_WIDTH := 18.0
## Moves the board up the frame to leave room for the hand.
const CAM_SHIFT := -0.94

const DISPLAY_FONT = preload("res://assets/fonts/CormorantGaramond-VF.ttf")
const TEXT_FONT = preload("res://assets/fonts/Montserrat-VF.ttf")
static var _fonts := {}


## Cormorant Garamond for names and titles. Weight 300 to 700.
static func display(weight := 700, spacing := 0) -> Font:
	return _font(DISPLAY_FONT, weight, spacing)


## Montserrat for rules text, numbers and buttons. Weight 100 to 900.
static func text(weight := 500, spacing := 0) -> Font:
	return _font(TEXT_FONT, weight, spacing)


static func _font(base: Font, weight: int, spacing: int) -> Font:
	var key := "%s/%d/%d" % [base.resource_path, weight, spacing]
	if not _fonts.has(key):
		var f := FontVariation.new()
		f.base_font = base
		f.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): weight}
		f.spacing_glyph = spacing
		_fonts[key] = f
	return _fonts[key]
