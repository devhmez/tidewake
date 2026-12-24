shader_type spatial;
// A living flame on an upright card: teardrop body, blue root, soft halo.
// INSTANCE_CUSTOM: x phase, y halo strength, z sway.
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, shadows_disabled;
uniform sampler2D drift_tex : hint_default_white, filter_linear_mipmap, repeat_enable;
uniform float fire = 0.0;
uniform float flicker = 1.0;
varying float phase;
varying float halo_k;
varying float sway;

void vertex() {
	phase = INSTANCE_CUSTOM.x;
	halo_k = INSTANCE_CUSTOM.y;
	sway = INSTANCE_CUSTOM.z;
	// Turn the card to the camera about the vertical, then lean it back a little.
	vec3 at = MODEL_MATRIX[3].xyz;
	float s = length(MODEL_MATRIX[1].xyz);
	vec3 to = normalize(CAMERA_POSITION_WORLD - at);
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), to));
	vec3 up = normalize(mix(vec3(0.0, 1.0, 0.0), cross(to, side), 0.55));
	vec3 w = at + (side * VERTEX.x + up * VERTEX.y) * s + to * 0.05;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(w, 1.0);
}

void fragment() {
	// The card spans -1..1; the flame occupies the middle, foot at -0.22.
	vec2 p = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y * 2.0);
	float h = (p.y + 0.22) / 0.62;
	float n1 = texture(drift_tex, vec2(p.x * 0.35 + phase, p.y * 0.30 - fire * 0.55)).b - 0.5;
	float n2 = texture(drift_tex, vec2(phase * 3.1, fire * 0.13)).r - 0.5;
	float lean = (n2 * 0.55 + sin(fire * 2.3 + phase * 9.0) * 0.05) * sway;
	float x = p.x - lean * h * h * 0.5 - n1 * 0.16 * smoothstep(0.15, 1.0, h) * sway;
	float tall = 1.0 + n2 * 0.35 * sway;
	h /= tall;
	float width = 0.150 * pow(clamp(h, 0.0, 1.0), 0.42) * pow(clamp(1.0 - h, 0.0, 1.0), 0.72) * 1.75;
	float body = smoothstep(0.0, 0.055, width - abs(x)) * step(0.0, h) * step(h, 1.0);
	float core = smoothstep(0.02, 0.12, width - abs(x)) * smoothstep(0.08, 0.35, h) * smoothstep(1.0, 0.45, h);
	vec3 col = mix(vec3(1.0, 0.36, 0.07), vec3(1.0, 0.74, 0.30), core);
	col = mix(col, vec3(1.0, 0.93, 0.72), core * core * 0.8);
	col = mix(vec3(0.16, 0.30, 0.95), col, smoothstep(0.02, 0.22, h));
	float r = length(p - vec2(0.0, 0.08));
	float halo = exp(-r * r * 9.0) * 0.30 + exp(-r * r * 2.6) * 0.085 * smoothstep(1.0, 0.7, r);
	ALBEDO = col * body * (0.9 + core * 1.9) * flicker + vec3(1.0, 0.52, 0.20) * halo * halo_k * flicker;
}
