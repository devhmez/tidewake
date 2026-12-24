shader_type canvas_item;
render_mode unshaded;
// Dims everything except one rounded window, with a thin lit edge around it.
uniform vec2 view = vec2(1440.0, 900.0);
uniform vec4 window = vec4(400.0, 200.0, 300.0, 200.0);
uniform float dim = 0.46;
uniform vec4 tint : source_color = vec4(0.94, 0.81, 0.54, 1.0);
uniform float beat = 1.0;
void fragment() {
	vec2 p = UV * view - window.xy - window.zw * 0.5;
	float r = min(18.0, min(window.z, window.w) * 0.5);
	vec2 k = abs(p) - window.zw * 0.5 + r;
	float d = length(max(k, 0.0)) + min(max(k.x, k.y), 0.0) - r;
	float shade = smoothstep(0.0, 60.0, d) * dim;
	float ring = exp(-pow((d - 3.0) / 1.5, 2.0)) * (0.75 + 0.25 * sin(TIME * 2.6) * beat);
	float halo = exp(-max(d - 3.0, 0.0) / 9.0) * 0.20 * step(0.0, d);
	float a = max(shade, (ring + halo) * tint.a);
	COLOR = vec4(mix(vec3(0.01, 0.02, 0.05), tint.rgb, clamp((ring + halo) / max(a, 0.001), 0.0, 1.0)), a) * COLOR;
}
