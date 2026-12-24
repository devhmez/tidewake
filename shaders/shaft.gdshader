shader_type spatial;
// A soft vertical column of light: summons, sunbreaks.
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

instance uniform vec4 tint : source_color = vec4(1.0);
instance uniform float fade = 0.0;
instance uniform float drift = 0.6;

void fragment() {
	float rim = pow(clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 1.6);
	float up = 1.0 - UV.y;
	float rays = 0.72 + 0.28 * sin(UV.x * 50.0 + sin(UV.x * 21.0 + TIME * drift) * 2.0);
	ALBEDO = tint.rgb;
	ALPHA = tint.a * fade * rim * rays * smoothstep(1.0, 0.25, up) * smoothstep(0.0, 0.08, up);
}
