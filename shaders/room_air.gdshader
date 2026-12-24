shader_type spatial;
// Light standing in the air: beams through the real window shapes, and the sweep of the
// great lens. Drawn on a curved sheet between the opponent and the wall; each pixel
// walks back to the wall asking which lamps can see it.
render_mode unshaded, shadows_disabled, blend_add, depth_draw_never, cull_disabled, fog_disabled;
#include "res://shaders/room_light.gdshaderinc"
uniform sampler2D noise_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform sampler2D gobo_tex : hint_default_black, filter_linear_mipmap, repeat_disable;   // the windows as the low sun sees them
const vec3 TOWARD = vec3(-0.3924, -0.1710, 0.9037);   // the way the outside light travels; also in art/world/room_noise.py
const vec3 ACROSS = vec3(0.9173, 0.0, 0.3983);
const vec3 UPWARD = vec3(-0.0681, 0.9853, 0.1569);
uniform vec3 shaft = vec3(0.0);                   // its colour and strength
uniform vec4 sweep = vec4(0.0);                   // lens beam: angle, tilt, strength, width
uniform vec3 sweep_tint = vec3(1.0, 0.70, 0.32);
varying vec3 world;
const vec3 HEART = vec3(15.6, 3.0, -17.6);

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float lit(vec3 p) {
	vec3 q = p - AXIS;
	float gone = dot(q, TOWARD) + 26.0;                // how far the beam has come from the wall
	vec2 at = vec2(dot(q, ACROSS), dot(q, UPWARD) - 3.0) / 56.0;
	// Bars blur with distance, so only the window shapes stay sharp.
	float m = textureLod(gobo_tex, vec2(0.5 + at.x, 0.5 - at.y), clamp(1.5 + gone * 0.055, 1.5, 4.0)).r;
	return m * exp(-max(gone, 0.0) * 0.030);
}

void fragment() {
	vec3 rd = normalize(world - CAMERA_POSITION_WORLD);
	float far_;
	room_hit(world, rd, WALL, far_);
	far_ = min(far_, 30.0);
	// Start in front of the sheet, over the table, so beams cross the whole room.
	float near_ = min(distance(world, CAMERA_POSITION_WORLD) - 2.0, 15.0);
	float dither = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	const int STEPS = 20;
	float hop = (far_ + near_) / float(STEPS);
	float beam = 0.0;
	bool shafts = dot(shaft, vec3(1.0)) > 0.002;
	for (int i = 0; i < STEPS && shafts; i++) {
		beam += lit(world + rd * (hop * (float(i) + dither) - near_));
	}
	// The lens throws one long cone each way. Its glow along the view ray has a closed
	// form at the point where ray and axis pass closest, so it stays clean.
	float lens = 0.0;
	if (sweep.z > 0.001) {
		vec3 ax = vec3(sin(sweep.x) * cos(sweep.y), sin(sweep.y), cos(sweep.x) * cos(sweep.y));
		vec3 from = CAMERA_POSITION_WORLD - HEART;
		float b = dot(rd, ax);
		float slant = max(1.0 - b * b, 0.02);
		float t = clamp((b * dot(ax, from) - dot(rd, from)) / slant, 1.0, distance(world, CAMERA_POSITION_WORLD) + far_);
		vec3 q = from + rd * t;
		float along = dot(q, ax);
		float off = length(q - ax * along);
		float wide = 1.0 + abs(along) * sweep.w;
		float k = off / wide;
		lens = (exp(-k * k * 2.2) + 0.55 * exp(-k * k * 14.0)) / max(sqrt(slant), 0.60);
		lens *= exp(-abs(along) * 0.030) * smoothstep(0.5, 4.0, abs(along)) * (along > 0.0 ? 1.0 : 0.7);
	}
	// Looking straight down the beam must dazzle, not fog the picture.
	lens = lens / (1.0 + 0.55 * lens);
	vec3 mid = world + rd * far_ * 0.35;
	float dust = 0.72 + 0.56 * texture(noise_tex, mid.xy * 0.035 + vec2(clock * 0.004, clock * -0.006)).r;
	vec3 c = shaft * beam * hop * 0.024;
	c += sweep_tint * lens * sweep.z * 0.30;
	// Let the sheet's own edges melt.
	float edge = smoothstep(16.0, 12.0, world.y) * smoothstep(-9.0, -5.0, world.y);
	ALBEDO = c * dust * edge;
}
