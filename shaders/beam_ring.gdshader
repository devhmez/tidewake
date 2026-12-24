shader_type spatial;
// A ring of light running out over the ground when a spire is set down.
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, shadows_disabled;
uniform vec3 tint : source_color = vec3(0.38, 0.94, 0.83);
instance uniform float grow = 0.0;   // 0 at the foot, 1 at the edge and gone
instance uniform float power = 1.0;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float at = mix(0.22, 0.92, 1.0 - pow(1.0 - grow, 2.4));
	float line = exp(-pow((r - at) / 0.035, 2.0)) + exp(-pow((r - at) / 0.14, 2.0)) * step(r, at) * 0.35;
	float ticks = 0.75 + 0.25 * cos(atan(p.y, p.x) * 24.0);
	ALBEDO = mix(tint, vec3(1.0), 0.25) * line * ticks * pow(1.0 - grow, 1.4) * power * 1.3;
}
