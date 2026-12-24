extends RefCounted
## What Brannock Tull, keeper of the north light, says across the table. He only
## ever comments on what both players can see. The loser polishes the great lens.
const LINES := {
	"greet": ["Evening. Loser polishes the great lens.", "Sit down. Mind the chart, it's older than you.",
		"I've oiled the lens. You'll be wiping it off."],
	"rematch": ["Again? Good. I was just getting comfortable.", "The cloth is still wet from last time.",
		"Shuffle properly this time."],
	"summon": ["Go on, little one. Look fierce.", "This one bites. Mostly me.", "I raised this one on kippers.",
		"Mind the claws. And the pond.", "Isn't it handsome? Don't answer."],
	"rain": ["Listen to that. Proper weather.", "My knees said it would rain.", "Bring a bucket."],
	"heat": ["Ahh. Warm feet at last.", "Let's dry that puddle.", "Somebody left the sun on."],
	"spire": ["A light in the right place. That's the whole job.", "Built to last. Unlike your plan."],
	"bolt": ["Make a wish!", "Oh, that was a big one.", "I aimed. More or less."],
	"mend": ["There, there. Kelp fixes everything.", "Good as new. Smells worse."],
	"swap": ["The wind works for me tonight.", "Shuffle along, now."],
	"shape": ["Sometimes you give up a punch to move the sea.", "Patience is a weapon. Ask any rock."],
	"turned": ["You changed THAT one? But that means... oh no.", "From all the way over there?!", "Wait. Wait. Put it back.",
		"I felt that in my feathers."],
	"turns": ["Look at your island. Now look at mine.", "One small splash, eh?", "Didn't see that coming? I did. Just now."],
	"lost": ["My miniature! I painted that one myself!", "Ohh. Right in the glaze.", "He had a name, you know."],
	"broke": ["Sweep up the pieces, would you?", "That's what the table is for.", "Hah! Ceramic."],
	"scored": ["More light for the north.", "Straight into my pocket. My lamp pocket.", "I'll just put these in my lamp."],
	"outscored": ["Enjoy it. It flickers.", "You're blocking my light.", "Beginner's tide."],
	"behind": ["I'm not losing. I'm building tension.", "Quiet. I'm counting."],
	"ahead": ["The cloth is on the hook, by the stove.", "The lens is very large, you know."],
	"idle": ["The tide won't wait. I might.", "Take your time. I'm only old.", "Tea's going cold.", "You're staring at my hat."],
	"poke": ["Hands on your own side.", "That's a beak, not a button.", "Yes, it's real. Yes, it's waterproof."],
	"win": ["Cloth's on the hook. Mind the smudges.", "The north light stays lit! Polish well."],
	"lose": ["...Fetch me the cloth.", "The lens. The whole lens. Fine."],
	"draw": ["We'll polish half each. My half first."],
}

## What a friend's gesture says. Fixed lines, so nobody can be made to read anything else.
const EMOTES := {"cheer": "Well played!", "laugh": "Hah!", "shock": "You did NOT just do that.", "grumble": "Hmph."}

var _rng := RandomNumberGenerator.new()
var _left := {}


func _init() -> void:
	_rng.randomize()


## A line for the moment, without repeats until that topic runs out.
func pick(topic: String) -> String:
	if not LINES.has(topic):
		return ""
	if _left.get(topic, []).is_empty():
		_left[topic] = LINES[topic].duplicate()
	var bag: Array = _left[topic]
	return bag.pop_at(_rng.randi() % bag.size())
