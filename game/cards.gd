extends RefCounted
## Static definitions only. Never store mutable health here.
## Card IDs are stable keys; display names and text may change.
const LIST = {
	"ray": {"name": "Stormray", "cost": 2, "kind": "crew", "wet": true, "atk": 1, "hp": 4,
		"text": "+1 power per wet island, anywhere on the board."},
	"ram": {"name": "Ember Ram", "cost": 2, "kind": "crew", "wet": false, "atk": 1, "hp": 4,
		"text": "+1 power per dry island, anywhere on the board."},
	"turtle": {"name": "Reef Shell", "cost": 3, "kind": "crew", "wet": true, "atk": 2, "hp": 6,
		"text": "Takes 1 less clash damage on a wet island."},
	"fox": {"name": "Dune Fox", "cost": 1, "kind": "crew", "wet": false, "atk": 1, "hp": 2,
		"text": "+2 power on a dry island."},
	"owl": {"name": "Mist Owl", "cost": 1, "kind": "crew", "wet": true, "atk": 1, "hp": 2,
		"text": "+2 power on a wet island."},
	"beetle": {"name": "Kiln Beetle", "cost": 3, "kind": "crew", "wet": false, "atk": 2, "hp": 6,
		"text": "Takes 1 less clash damage on a dry island."},
	"rain": {"name": "Cloudburst", "cost": 1, "kind": "weather", "wet": true,
		"text": "Flood a dry island. All weather bonuses update at once."},
	"heat": {"name": "Sunbreak", "cost": 1, "kind": "weather", "wet": false,
		"text": "Dry a wet island. All weather bonuses update at once."},
	"bolt": {"name": "Starfall", "cost": 2, "kind": "spell",
		"text": "Deal 2 damage to one rival crew. Ignores guard."},
	"mend": {"name": "Kelp Wrap", "cost": 1, "kind": "spell",
		"text": "Heal a wounded crew of yours by up to 3."},
	"spire": {"name": "Signal Spire", "cost": 2, "kind": "site",
		"text": "Your crew here has +1 power. The spire stays if the crew falls."},
	"swap": {"name": "Crosswind", "cost": 1, "kind": "spell",
		"text": "Swap your crew here with your next island to the right. Haven wraps to Shoal."},
}
const NAMES = ["Shoal", "Crown", "Haven"]

## Starting packs. `crew` and `hand` are indexed by seat (0 human, 1 rival).
## `count` lists only the entries that differ from two copies; every pack holds 24.
## The seat hands differ on purpose: they are what keeps the pairings level.
const PACKS = {
	"keeper": {"name": "Even Keel",
		"text": "Two of every card. The pack the practice duel teaches.",
		"count": {}, "crew": ["ray", "ram"],
		"hand": [["rain", "spire", "owl", "fox"], ["fox", "owl", "spire", "mend"]]},
	"tide": {"name": "High Water",
		"text": "Flood the board. Rays grow and owls strike hard while the water stands.",
		"count": {"ray": 3, "owl": 3, "rain": 3, "mend": 3, "spire": 3, "swap": 3,
			"ram": 0, "beetle": 0, "fox": 1, "heat": 1}, "crew": ["turtle", "ray"],
		"hand": [["rain", "swap", "spire", "turtle"], ["owl", "rain", "bolt", "owl"]]},
	"drought": {"name": "Dry Season",
		"text": "Burn it dry. Rams, foxes and armored beetles own the sand.",
		"count": {"ram": 3, "fox": 3, "beetle": 3, "heat": 3, "spire": 3, "swap": 3,
			"ray": 0, "turtle": 1, "owl": 1, "rain": 1, "mend": 1}, "crew": ["beetle", "ram"],
		"hand": [["heat", "swap", "spire", "fox"], ["fox", "heat", "spire", "mend"]]},
}
