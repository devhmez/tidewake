shader_type spatial;
// Vertex-painted fittings that stay in both weathers: posts, lanterns, vines, boats.
// COLOR rgb paint (sRGB), a lamp glass; UV bend, phase.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#include "res://shaders/island_front.gdshaderinc"

uniform vec3 lamp_color : source_color = vec3(1.0, 0.72, 0.38);
uniform float lamp_level = 0.4;
instance uniform vec2 place = vec2(0.0); // island-local spot of a mesh that moves
instance uniform float stride = 0.0; // leg swing for small animals

varying vec3 paint;
varying float glass;
varying float wet;
varying float phase;

void vertex() {
	phase = UV.y;
	wet = wet_at(VERTEX.xz + place, 0.0);
	float wind = sin(clock * 1.1 + UV.y * 20.0);
	VERTEX.x += wind * UV.x * 0.020 * motion;
	VERTEX.z += wind * UV.x * 0.010 * motion;
	VERTEX.y += abs(sin(clock * 26.0 + UV.y * 40.0)) * UV.x * 0.02 * stride;
	paint = pow(COLOR.rgb, vec3(2.2));
	glass = COLOR.a;
}

void fragment() {
	ALBEDO = mix(paint * mix(1.0, 0.72, wet), lamp_color * 0.25, glass);
	ROUGHNESS = mix(0.8, 0.45, wet);
	SPECULAR = mix(0.3, 0.55, wet);
	float flicker = 1.0 + (sin(clock * 5.0 + phase * 50.0) * 0.05 + sin(clock * 11.3 + phase * 80.0) * 0.04) * motion;
	EMISSION = lamp_color * lamp_color * glass * (0.25 + 2.1 * lamp_level) * flicker;
}
