shader_type spatial;
// The great lens. Rings of prisms bend the view sideways and up, so each one shows the
// lamp inside and an upside-down sliver of the windows behind it. UV: around, up.
render_mode unshaded, shadows_disabled, cull_back;
#include "res://shaders/room_light.gdshaderinc"
uniform sampler2D noise_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform float turn = 0.0;            // the light inside rotates when it wakes
uniform float blaze = 0.0;
varying vec3 world;
const vec3 HEART = vec3(15.6, 3.0, -17.6);

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float line(float x, float at, float wide, float px) {
	return smoothstep(wide + px, max(wide - px, 0.0), abs(x - at));
}

void fragment() {
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 v = normalize(CAMERA_POSITION_WORLD - world);
	vec3 out_ = normalize(vec3(world.x - HEART.x, 0.0, world.z - HEART.z));
	float round_ = clamp(dot(out_, normalize(vec3(v.x, 0.0, v.z))), 0.0, 1.0);
	// Eight bull's-eyes round the belt, each a set of concentric prisms.
	vec2 q = vec2((fract(UV.x * 8.0 + 0.5) - 0.5) * 3.35, world.y - 2.8);
	float rr = length(q);
	float px = fwidth(world.y) * 1.3;
	float belt = smoothstep(2.0 + px, 2.0 - px, rr);
	float saw = mix(fract(UV.y * 13.0), fract(rr * 2.35), belt);
	float sharp = mix(0.80, 0.425, belt);             // height of one prism in world units
	float ax = px / sharp;
	// A lamp this near would only burn white; keep its colour when it blazes.
	vec3 lamp = c_lens / (1.0 + 0.30 * dot(c_lens, vec3(0.33)));
	// Which way this prism throws the view: outward rings throw it further.
	float throw_ = mix((world.y - 2.8) * 0.16, 0.0, belt);
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), out_));
	vec3 radial = normalize(side * q.x + vec3(0.0, 1.0, 0.0) * q.y + vec3(0.0001));
	vec3 bent = normalize(out_ + vec3(0.0, throw_, 0.0) + radial * belt * (rr < 0.60 ? rr * 0.5 : 0.30 + 0.25 * saw));
	// The lamp inside, multiplied by every ring: hottest where a prism faces us.
	float face = clamp(dot(bent, v), 0.0, 1.0);
	float core = pow(face, 11.0) * exp(-pow((world.y - 3.0) * 0.22, 2.0));
	float band = smoothstep(0.0, 0.85, saw) * smoothstep(1.0, 0.90, saw);
	// Old crown glass: nearly black sea-green where no lamp reaches.
	vec3 col = vec3(0.0022, 0.0085, 0.0095) * (0.4 + 1.2 * saw);
	float eye_ = belt * exp(-rr * rr * 0.55) * pow(round_, 3.0);
	col += lamp * (0.012 + 1.05 * core * (0.14 + 0.86 * band * band) + 0.42 * eye_ * (0.10 + 0.90 * band * band));
	// Red and blue part company at the prism edges.
	col *= mix(vec3(1.0), mix(vec3(0.62, 1.0, 1.50), vec3(1.30, 0.92, 0.55), saw), 0.60);
	// Upside-down slivers of the windows, sliding against the camera.
	vec3 r = refract(-v, normalize(bent + n * 0.35), 0.70);
	vec3 back = room_mirror(world, vec3(r.x, -r.y * 0.6, r.z), 0.22);
	col += (c_left + c_mid + c_right) * vec3(0.7, 1.0, 0.95) * 0.018 * (1.0 - saw);
	col += back * vec3(0.75, 1.0, 0.95) * (0.10 + 0.40 * (1.0 - saw)) * (0.25 + 0.55 * round_);
	// Bull's-eye heart: a little flame standing on its head.
	float flame = smoothstep(0.20, 0.02, length(vec2(q.x, (q.y + 0.05) * 0.50))) * step(rr, 0.60);
	col += lamp * flame * 2.6 * smoothstep(0.35, 0.95, round_);
	// Joints and lit lips.
	float joint = max(line(saw, 0.0, 0.05, ax), line(saw, 1.0, 0.05, ax)) * step(mix(0.0, 0.55, belt), mix(1.0, rr, belt));
	joint = max(joint, line(rr, 2.0, 0.05, px));
	col *= 1.0 - 0.72 * joint;
	col += (lamp * (0.10 + 0.40 * core + 0.35 * eye_) + (c_right + c_mid + c_left) * 0.055) * line(saw, 0.88, 0.022, ax) * (1.0 - joint);
	float fres = pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 3.0);
	col += room_mirror(world, reflect(-v, normalize(mix(out_, n, 0.5))), 0.08) * (0.05 + 0.55 * fres);
	// Awake: two bright faces go round.
	float a = atan(out_.x, out_.z);
	float beam = pow(0.5 + 0.5 * cos((a - turn) * 2.0), 14.0);
	col += lamp * blaze * (beam * 0.85 * (0.35 + belt) + 0.05 + 0.20 * core) * (0.35 + 0.85 * band);
	ALBEDO = col;
}
