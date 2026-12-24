shader_type spatial;
// All plants of one weather in one mesh. Each plant grows from its own pivot, a
// little after the front has passed it, and folds away when the weather turns.
// COLOR rgb paint (sRGB), a pivot height; UV bend, phase; UV2 pivot x, z.
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx;
#include "res://shaders/island_front.gdshaderinc"

uniform float grows_wet = 1.0;  // 1: stands while wet, 0: stands while dry

varying vec3 paint;
varying float grown;

void vertex() {
	vec3 pivot = vec3(UV2.x * 8.0 - 4.0, COLOR.a - 0.5, UV2.y * 8.0 - 4.0);
	float phase = UV.y;
	float w = wet_at(pivot.xz, 0.015 + phase * 0.05);
	float g = mix(1.0 - w, w, grows_wet);
	grown = g;
	vec3 off = VERTEX - pivot;
	if (fade_only < 0.5) {
		float k = g - 1.0;
		float spring = 1.0 + 2.6 * k * k * k + 1.6 * k * k;
		off.y *= spring;
		off.xz *= smoothstep(0.0, 0.75, g);
		// Folding over sideways reads as wilting rather than shrinking.
		float lean = (1.0 - g) * 1.1;
		float a = phase * 40.0;
		off += vec3(cos(a), 0.0, sin(a)) * off.y * lean;
		off.y *= 1.0 - 0.45 * (1.0 - g);
	}
	float wind = sin(clock * 1.25 + phase * 6.28 + pivot.x * 1.4 + pivot.z * 0.8) * 0.65
		+ sin(clock * 2.7 + phase * 17.0) * 0.25;
	off.x += wind * UV.x * 0.042 * motion;
	off.z += wind * UV.x * 0.020 * motion;
	VERTEX = pivot + off;
	NORMAL = normalize(NORMAL + vec3(0.0, 0.7, 0.0));
	paint = pow(COLOR.rgb, vec3(2.2));
}

void fragment() {
	if (fade_only > 0.5) {
		vec2 c = floor(mod(FRAGCOORD.xy, 4.0));
		float order = mod(c.x * 5.0 + c.y * 9.0 + floor(c.y * 0.5) * 2.0, 16.0) / 16.0;
		if (grown <= order + 0.02) {
			discard;
		}
	}
	ALBEDO = paint;
	ROUGHNESS = 0.62;
	SPECULAR = 0.35;
	BACKLIGHT = paint * 0.35;
	EMISSION = paint * 0.05;
}
