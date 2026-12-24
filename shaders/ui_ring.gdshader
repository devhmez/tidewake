shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
// A graduated brass bezel lying around an island. Real geometry, so pieces stand in front of it.
uniform vec4 tint : source_color = vec4(0.94, 0.81, 0.54, 1.0);
uniform float strength = 0.0;
uniform float hot = 0.0;
uniform float ticks = 72.0;
uniform float motion = 1.0;
void fragment() {
	float v = UV.y * 2.0 - 1.0;
	float aa = fwidth(v);
	float core = 1.0 - smoothstep(0.10 + hot * 0.07, 0.10 + hot * 0.07 + aa * 1.5, abs(v));
	float t = fract(UV.x * ticks);
	float ta = fwidth(UV.x * ticks);
	float major = step(fract(floor(UV.x * ticks) / 6.0), 0.05);
	float tick = (1.0 - smoothstep(0.06, 0.06 + ta * 1.5, abs(t - 0.5))) * step(0.22, v) * step(v, mix(0.50, 0.80, major));
	float glow = exp(-v * v * 5.0) * (0.20 + 0.28 * hot);
	float run = fract(UV.x * 2.0 - TIME * 0.16 * motion);
	float shimmer = pow(max(0.0, 1.0 - abs(run - 0.5) * 5.0), 2.0) * motion;
	float a = max(max(core, tick * 0.75), glow);
	ALBEDO = tint.rgb * (1.0 + shimmer * 0.9 + hot * 0.45);
	ALPHA = clamp(a * strength * (0.72 + 0.28 * shimmer + 0.28 * hot), 0.0, 1.0);
}
