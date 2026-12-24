shader_type spatial;
// Dust hanging in the lamplight. INSTANCE_CUSTOM is four random numbers.
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, shadows_disabled;
uniform float air = 0.0;
uniform vec3 lamp_at = vec3(-8.95, 0.3, -4.75);
uniform float flicker = 1.0;
varying float bright;

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	float t = air * (0.05 + r.x * 0.05);
	// Each speck wanders a private loop and slowly sinks, then begins again.
	float life = fract(r.y + air * (0.010 + 0.008 * r.z));
	vec3 at = MODEL_MATRIX[3].xyz;
	at += vec3(sin(t * 3.1 + r.x * 40.0), 0.0, cos(t * 2.3 + r.z * 40.0)) * (0.35 + r.w * 0.5);
	at += vec3(sin(t * 7.0 + r.w * 40.0) * 0.12, 0.5 - life * 1.5, 0.0);
	float d = distance(at, lamp_at);
	bright = smoothstep(4.6, 0.3, d) * smoothstep(0.0, 0.2, life) * smoothstep(1.0, 0.75, life);
	bright *= 0.45 + 0.55 * sin(t * 9.0 + r.y * 30.0) * sin(t * 5.0 + r.x * 20.0) + 0.25;
	float s = 0.009 + 0.016 * r.w * r.w;
	vec3 view = (VIEW_MATRIX * vec4(at, 1.0)).xyz;
	view.xy += VERTEX.xy * s * 2.0;
	POSITION = PROJECTION_MATRIX * vec4(view, 1.0);
}

void fragment() {
	float d = length(UV * 2.0 - 1.0);
	ALBEDO = vec3(1.0, 0.72, 0.42) * max(bright, 0.0) * smoothstep(1.0, 0.1, d) * 0.62 * flicker;
}
