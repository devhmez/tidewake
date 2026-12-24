shader_type spatial;
// A strip along a curve with a bright head travelling from UV.x = 0 to 1.
// Used for weather pulses, wind, strikes, falling stars and score motes.
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

instance uniform vec4 tint : source_color = vec4(1.0);
instance uniform float head = 0.0;
instance uniform float tail = 0.45;
instance uniform float fade = 1.0;
instance uniform float grain = 0.0; // 0 smooth light, 1 broken into droplets or sparks

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5);
}

void fragment() {
	float behind = head - UV.x;
	float body = smoothstep(0.0, 0.03, behind) * (1.0 - smoothstep(0.0, tail, behind));
	float across = 1.0 - abs(UV.y * 2.0 - 1.0);
	float core = pow(across, 2.2);
	float hot = smoothstep(0.10, 0.0, behind) * step(0.0, behind) * pow(across, 1.2);
	float n = hash(floor(vec2(UV.x * 46.0 - TIME * 3.0, UV.y * 5.0)));
	float broken = mix(1.0, step(0.45, n) * 1.7, grain * smoothstep(0.02, 0.2, behind));
	ALBEDO = tint.rgb * (1.0 + hot * 2.2);
	ALPHA = clamp((body * core * broken + hot) * tint.a * fade, 0.0, 1.0);
}
