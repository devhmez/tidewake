shader_type canvas_item;
#include "res://shaders/ui_mount.gdshaderinc"
// Stand-in picture: banknote rays over a horizon, used until a card has its painting.
uniform vec2 size = vec2(212.0, 100.0);
uniform vec4 sky : source_color = vec4(0.10, 0.19, 0.33, 1.0);
uniform vec4 low : source_color = vec4(0.06, 0.43, 0.52, 1.0);
uniform vec4 line_color : source_color = vec4(0.94, 0.81, 0.54, 1.0);

void fragment() {
	vec2 p = UV * size;
	vec2 c = vec2(size.x * 0.5, size.y * 0.56);
	vec2 q = p - c;
	float r = length(q);
	vec3 col = mix(sky.rgb, low.rgb, smoothstep(0.1, 1.0, UV.y));
	col = mix(col, low.rgb * 1.55 + 0.04, exp(-r * r / (size.y * size.y * 0.20)) * 0.75);
	float a = atan(q.y, q.x) / 6.28318 * 64.0;
	float aw = fwidth(a) ;
	float ray = 1.0 - smoothstep(0.16, 0.16 + min(aw, 0.5), abs(fract(a) - 0.5));
	col = mix(col, line_color.rgb, ray * 0.20 * smoothstep(size.y * 0.34, size.y * 0.62, r));
	float wave = p.y + sin(p.x * 0.085) * 2.2;
	float w = 1.0 - smoothstep(0.35, 1.25, abs(mod(wave, 6.0) - 3.0));
	col = mix(col, line_color.rgb, w * 0.26 * smoothstep(size.y * 0.74, size.y * 0.80, p.y));
	float e = min(min(p.x, size.x - p.x), min(p.y, size.y - p.y));
	col *= mix(0.62, 1.0, smoothstep(0.0, 22.0, e));
	COLOR = mount(col, p, size) * COLOR;
}
