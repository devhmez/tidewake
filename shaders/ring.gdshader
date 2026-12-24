shader_type spatial;
// Flat expanding ring on the ground.
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

instance uniform vec4 tint : source_color = vec4(1.0);
instance uniform float grow = 0.0;   // 0..1
instance uniform float thick = 0.16;

void fragment() {
	float r = length(UV * 2.0 - 1.0);
	float edge = mix(0.12, 0.96, grow);
	float w = thick * (1.0 - grow * 0.6);
	float ring = smoothstep(edge - w, edge, r) * (1.0 - smoothstep(edge, edge + 0.03, r));
	float inner = (1.0 - smoothstep(0.0, edge, r)) * 0.18;
	ALBEDO = tint.rgb;
	ALPHA = (ring + inner) * tint.a * (1.0 - smoothstep(0.55, 1.0, grow));
}
