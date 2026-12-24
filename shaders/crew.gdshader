shader_type spatial;
// Painted ceramic miniature. Supports glow tiers, a damage flash, a cool "spent"
// tint and breaking apart into the shards baked into vertex colour by kit.py.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D mask_tex : hint_default_black, filter_linear_mipmap; // R occlusion, G roughness, B glow tier
uniform vec3 glow_color : source_color = vec3(0.45, 0.95, 1.0);
uniform vec3 rim_color : source_color = vec3(0.55, 0.78, 1.0);
instance uniform float glow_level = 0.0;   // 0..3, fractional while a tier fades in
instance uniform float glow_boost = 0.0;   // short flare on a power change
instance uniform float flash = 0.0;        // 0..1 white hit flash
instance uniform float spent = 0.0;        // 0..1 resting after Shape
instance uniform float shatter = 0.0;      // 0 whole, 1 fully dispersed
instance uniform float wet_sheen = 0.0;    // 0..1 rain-slick surface
instance uniform float drawn = 1.0;        // 0 nothing, 0.5 a drawing in light, 1 solid
uniform vec3 seat_color : source_color = vec3(0.4, 0.94, 0.83);
uniform float tall = 1.4;                  // model height, so every species draws at one pace

varying float up;

vec3 spin(vec3 v, vec3 axis, float a) {
	return v * cos(a) + cross(axis, v) * sin(a) + axis * dot(axis, v) * (1.0 - cos(a));
}

void vertex() {
	up = VERTEX.y / tall;
	if (shatter > 0.0) {
		// Blender (x, y, z) centre to Godot (x, z, -y).
		vec3 b = COLOR.rgb * 4.0 - vec3(2.0, 2.0, 1.0);
		vec3 centre = vec3(b.x, b.z, -b.y);
		float r = COLOR.a;
		float t = shatter * (0.75 + r * 0.5);
		vec3 out_dir = normalize(centre - vec3(0.0, 0.55, 0.0) + vec3(r - 0.5, 0.25, fract(r * 7.3) - 0.5) * 0.6);
		vec3 axis = normalize(vec3(fract(r * 13.1) - 0.5, fract(r * 5.7) - 0.5, fract(r * 9.2) - 0.5) + 0.001);
		VERTEX = spin((VERTEX - centre) * (1.0 - smoothstep(0.55, 1.0, shatter)), axis, t * 7.0) + centre;
		VERTEX += out_dir * t * 1.15;
		VERTEX.y += t * 1.1 - t * t * 2.6;
		VERTEX.y = max(VERTEX.y, 0.02 + r * 0.05);
		NORMAL = spin(NORMAL, axis, t * 7.0);
	}
}

// The creature as the chart would draw it: contour lines, an outline and the
// painter's own edges, all in light. 1 on a line, 0 between.
float chart_lines(vec3 col, float facing) {
	float h = up * 13.0;
	float contour = 1.0 - smoothstep(0.5, 1.3, abs(fract(h) - 0.5) / max(fwidth(h), 0.0001));
	float outline = smoothstep(0.62, 0.86, 1.0 - facing);
	float ink = smoothstep(0.05, 0.16, fwidth(dot(col, vec3(0.3, 0.55, 0.15))));
	return clamp(contour * 0.75 + outline + ink * 0.8, 0.0, 1.0);
}

void fragment() {
	vec3 col = texture(albedo_tex, UV).rgb;
	float traced = 0.0;
	if (drawn < 1.0) {
		// Lines climb first, glaze follows half a body behind.
		float line_front = drawn * 2.2;
		float glaze_front = drawn * 2.2 - 1.1;
		if (up > line_front) {
			discard;
		}
		float lines = chart_lines(col, abs(dot(normalize(NORMAL), VIEW)));
		if (up > glaze_front) {
			if (lines < 0.35) {
				discard;
			}
			traced = 1.0;
		} else {
			traced = (1.0 - smoothstep(0.0, 0.22, glaze_front - up)) * 0.6;
		}
	}
	vec3 m = texture(mask_tex, UV).rgb;
	if (!FRONT_FACING) {
		col = vec3(0.93, 0.89, 0.82); // bare ceramic inside
		m = vec3(0.8, 0.7, 0.0);
	}
	float grey = dot(col, vec3(0.3, 0.55, 0.15));
	col = mix(col, vec3(grey) * vec3(0.62, 0.74, 0.96), spent * 0.55);
	col *= 1.0 - wet_sheen * 0.14;
	ALBEDO = mix(col, vec3(1.0, 0.95, 0.86), flash * 0.4);
	ROUGHNESS = mix(m.g, 0.16, wet_sheen * 0.7);
	SPECULAR = 0.5;
	AO = m.r;
	AO_LIGHT_AFFECT = 0.35;
	float tier = m.b * 3.0;
	float lit = tier > 0.5 ? clamp(glow_level - tier + 1.0, 0.0, 1.0) : 0.0;
	float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	EMISSION = glow_color * lit * (1.5 + glow_boost * 3.0) * (1.0 - spent * 0.85)
		+ rim_color * fres * (0.16 + glow_boost * 0.7) + vec3(0.24, 0.2, 0.15) * flash;
	EMISSION += mix(seat_color, glow_color, 0.35) * traced * 2.6;
	ALBEDO *= 1.0 - traced;
}
