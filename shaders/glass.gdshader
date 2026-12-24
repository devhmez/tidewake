shader_type spatial;
// Thin blown glass: clear in the middle, bright at the turning edges.
render_mode blend_add, depth_draw_never, cull_back, unshaded, shadows_disabled;
uniform vec3 tint : source_color = vec3(1.0, 0.78, 0.5);
uniform float power = 1.0;
varying vec3 local;

void vertex() {
	local = VERTEX;
}

void fragment() {
	float f = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float edge = pow(f, 3.2);
	// Two upright reflections, left from the window and right from the flame.
	float s1 = smoothstep(0.10, 0.0, abs(NORMAL.x + 0.55)) * smoothstep(-0.2, 0.3, NORMAL.y + 0.3);
	float s2 = smoothstep(0.06, 0.0, abs(NORMAL.x - 0.68)) * 0.5;
	ALBEDO = tint * power * (0.018 + edge * 0.42) + vec3(0.75, 0.86, 1.0) * (s1 * 0.16 + s2 * 0.10);
}
