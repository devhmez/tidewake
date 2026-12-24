shader_type spatial;
// Bloom around a lamp room; swells as a beam sweeps past the viewer.
render_mode blend_add, depth_draw_never, unshaded, shadows_disabled;
uniform vec3 tint : source_color = vec3(1.0, 0.80, 0.48);
uniform float power = 1.0;

void vertex() {
	vec3 view = (MODELVIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	// Far enough forward that the tower never cuts the glow.
	view += normalize(-view) * 0.38;
	view.xy += VERTEX.xy;
	POSITION = PROJECTION_MATRIX * vec4(view, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float streak = exp(-abs(p.y) * 34.0) * exp(-abs(p.x) * 4.5) * max(power - 1.0, 0.0) * 0.35;
	ALBEDO = tint * ((exp(-r * r * 60.0) * 0.20 + exp(-r * r * 7.0) * 0.085) * smoothstep(1.0, 0.6, r) * power + streak);
}
